"""Automated static, asset, and simulator pre-flight tester for WeChat MP articles.

Usage:
    python test_wechat_article.py --dir <project_dir> [--strict] [--json]
"""

from __future__ import annotations

import argparse
import json
import re
import struct
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


FORBIDDEN_TAGS = {"style", "script", "link", "iframe", "object", "embed"}
RISKY_TAGS = {"svg", "video", "audio", "form", "input", "button"}
SOF_MARKERS = {
    0xC0, 0xC1, 0xC2, 0xC3,
    0xC5, 0xC6, 0xC7,
    0xC9, 0xCA, 0xCB,
    0xCD, 0xCE, 0xCF,
}


@dataclass
class Finding:
    level: str  # "ERROR" | "WARN" | "INFO"
    code: str
    message: str
    line: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "level": self.level,
            "code": self.code,
            "message": self.message,
            "line": self.line,
        }


@dataclass
class DomNode:
    tag: str
    attrs: dict[str, str]
    line: int
    parent: DomNode | None = None
    children: list[DomNode] = field(default_factory=list)
    text_chunks: list[str] = field(default_factory=list)

    @property
    def own_text(self) -> str:
        return "".join(self.text_chunks)

    def full_text(self) -> str:
        parts = [self.own_text]
        for child in self.children:
            parts.append(child.full_text())
        return "".join(parts)

    def has_descendant(self, tag_name: str) -> bool:
        for child in self.children:
            if child.tag == tag_name or child.has_descendant(tag_name):
                return True
        return False

    def collect(self, tag_name: str) -> list[DomNode]:
        found: list[DomNode] = []
        for child in self.children:
            if child.tag == tag_name:
                found.append(child)
            found.extend(child.collect(tag_name))
        return found

    def has_ancestor(self, tag_name: str) -> bool:
        cur = self.parent
        while cur is not None:
            if cur.tag == tag_name:
                return True
            cur = cur.parent
        return False


VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class MiniDomParser(HTMLParser):
    """Minimal pure-stdlib HTML tree builder preserving source line numbers."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = DomNode(tag="__root__", attrs={}, line=1)
        self.stack: list[DomNode] = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, _ = self.getpos()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = DomNode(tag=tag.lower(), attrs=attr_map, line=line, parent=self.stack[-1])
        self.stack[-1].children.append(node)
        if tag.lower() not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line, _ = self.getpos()
        attr_map = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = DomNode(tag=tag.lower(), attrs=attr_map, line=line, parent=self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        target = tag.lower()
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == target:
                del self.stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        self.stack[-1].text_chunks.append(data)


def parse_inline_style(style_str: str) -> tuple[dict[str, str], list[str]]:
    """Parse inline CSS style into lowercase property dict and list of '!important' props."""
    props: dict[str, str] = {}
    important_props: list[str] = []
    for raw_decl in style_str.split(";"):
        decl = raw_decl.strip()
        if not decl or ":" not in decl:
            continue
        key, val = decl.split(":", 1)
        k = key.strip().lower()
        v = val.strip()
        if "!important" in v.lower():
            important_props.append(k)
        props[k] = v
    return props, important_props


def _read_jpeg_exif_orientation(app1_data: bytes) -> int | None:
    if not app1_data.startswith(b"Exif\x00\x00") or len(app1_data) < 14:
        return None
    tiff = app1_data[6:]
    endian = "<" if tiff[:2] == b"II" else (">" if tiff[:2] == b"MM" else "")
    if not endian:
        return None
    ifd0_offset = struct.unpack_from(endian + "I", tiff, 4)[0]
    if ifd0_offset + 2 > len(tiff):
        return None
    count = struct.unpack_from(endian + "H", tiff, ifd0_offset)[0]
    for i in range(count):
        entry = ifd0_offset + 2 + i * 12
        if entry + 12 > len(tiff):
            break
        tag, _typ, _cnt, val_bytes = (
            struct.unpack_from(endian + "HHI", tiff, entry)[0],
            struct.unpack_from(endian + "H", tiff, entry + 2)[0],
            struct.unpack_from(endian + "I", tiff, entry + 4)[0],
            tiff[entry + 8 : entry + 12],
        )
        if tag == 0x0112:
            return struct.unpack_from(endian + "H", val_bytes, 0)[0]
    return None


def parse_image_metadata(img_path: Path) -> dict[str, Any]:
    """Read image dimensions & JPEG EXIF orientation using pure Python stdlib."""
    data = img_path.read_bytes()
    size_bytes = len(data)
    info: dict[str, Any] = {
        "width": None,
        "height": None,
        "format": img_path.suffix.lower().lstrip("."),
        "exif_orientation": None,
        "size_bytes": size_bytes,
    }

    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        w, h = struct.unpack(">II", data[16:24])
        info.update({"width": w, "height": h, "format": "png"})
        return info

    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        w, h = struct.unpack("<HH", data[6:10])
        info.update({"width": w, "height": h, "format": "gif"})
        return info

    if data.startswith(b"RIFF") and data[8:12] == b"WEBP" and len(data) >= 30:
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = 1 + int.from_bytes(data[24:27], "little")
            h = 1 + int.from_bytes(data[27:30], "little")
            info.update({"width": w, "height": h, "format": "webp"})
        elif chunk == b"VP8 " and len(data) >= 30 and data[23:26] == b"\x9d\x01\x2a":
            w, h = struct.unpack("<HH", data[26:30])
            info.update({"width": w & 0x3FFF, "height": h & 0x3FFF, "format": "webp"})
        elif chunk == b"VP8L" and len(data) >= 25 and data[20] == 0x2F:
            bits = struct.unpack("<I", data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
            info.update({"width": w, "height": h, "format": "webp"})
        return info

    if data.startswith(b"\xff\xd8"):
        info["format"] = "jpeg"
        pos = 2
        length = len(data)
        while pos + 4 <= length:
            if data[pos] != 0xFF:
                pos += 1
                continue
            while pos < length and data[pos] == 0xFF:
                pos += 1
            if pos >= length:
                break
            marker = data[pos]
            pos += 1
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                continue
            if pos + 2 > length:
                break
            seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
            if seg_len < 2 or pos + seg_len > length:
                break
            seg_data = data[pos + 2 : pos + seg_len]
            if marker == 0xE1 and info["exif_orientation"] is None:
                orient = _read_jpeg_exif_orientation(seg_data)
                if orient is not None:
                    info["exif_orientation"] = orient
            if marker in SOF_MARKERS and len(seg_data) >= 5:
                h, w = struct.unpack(">HH", seg_data[1:5])
                info["width"] = w
                info["height"] = h
                break
            pos += seg_len
        return info

    return info


def _parse_px_or_pct(val: str | None) -> tuple[str, float] | None:
    if not val:
        return None
    m = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*(px|%)?\s*$", val.lower())
    if not m:
        return None
    return (m.group(2) or "px", float(m.group(1)))


def _node_in_multicolumn_td(node: DomNode) -> bool:
    cur = node.parent
    while cur is not None:
        if cur.tag == "td" and cur.parent and cur.parent.tag == "tr":
            sibling_tds = [c for c in cur.parent.children if c.tag == "td"]
            if len(sibling_tds) >= 2:
                return True
        cur = cur.parent
    return False


def _visual_char_len(text: str) -> float:
    total = 0.0
    for ch in text.strip():
        total += 1.0 if ord(ch) > 127 else 0.56
    return total


def audit_fragment(project_dir: Path) -> tuple[list[Finding], dict[str, Any]]:
    frag_path = project_dir / "wechat_fragment.html"
    findings: list[Finding] = []
    if not frag_path.exists():
        findings.append(Finding("ERROR", "MISSING_FRAGMENT", f"未找到 {frag_path}"))
        return findings, {}

    raw_html = frag_path.read_text(encoding="utf-8")
    parser = MiniDomParser()
    parser.feed(raw_html)
    parser.close()

    top_elements = [c for c in parser.root.children if c.tag != "__root__"]
    root_el = top_elements[0] if len(top_elements) == 1 else parser.root

    all_nodes: list[DomNode] = []

    def walk(node: DomNode) -> None:
        if node.tag != "__root__":
            all_nodes.append(node)
        for child in node.children:
            walk(child)

    walk(parser.root)

    img_meta_cache: dict[str, dict[str, Any]] = {}
    img_count = 0
    table_count = 0
    total_img_bytes = 0

    for node in all_nodes:
        style_str = node.attrs.get("style", "")
        props, important_props = parse_inline_style(style_str)

        # 1. Tag whitelist
        if node.tag in FORBIDDEN_TAGS:
            findings.append(
                Finding("ERROR", "FORBIDDEN_TAG", f"禁用标签 <{node.tag}>：微信后台会直接过滤", node.line)
            )
        elif node.tag in RISKY_TAGS:
            findings.append(
                Finding("WARN", "RISKY_TAG", f"高风险标签 <{node.tag}>：富文本粘贴到公众号可能丢失或变形", node.line)
            )

        # 2. Class / inner ID stripping
        if "class" in node.attrs:
            findings.append(
                Finding("ERROR", "CLASS_ATTR", f"<{node.tag}> 使用了 class=\"{node.attrs['class']}\"，微信会剥离 class 选择器", node.line)
            )
        if "id" in node.attrs and node is not root_el:
            findings.append(
                Finding("WARN", "INNER_ID_ATTR", f"内部元素 <{node.tag}> 包含 id=\"{node.attrs['id']}\"，微信可能清理 id", node.line)
            )

        # 3. Important & forbidden CSS
        if important_props:
            findings.append(
                Finding("ERROR", "IMPORTANT_CSS", f"<{node.tag}> 样式包含 !important（{', '.join(important_props)}），微信可能连带丢弃该样式", node.line)
            )
        pos_val = props.get("position", "").lower()
        if pos_val in ("absolute", "fixed"):
            findings.append(
                Finding("ERROR", "RISKY_POSITION", f"<{node.tag}> 使用 position: {pos_val}，粘贴到公众号会被剥离或无法选中编辑", node.line)
            )
        if "object-fit" in props:
            findings.append(
                Finding("ERROR", "OBJECT_FIT", f"<{node.tag}> 使用 object-fit，微信会强制剥离并改写为 height: auto", node.line)
            )
        disp_val = props.get("display", "").lower()
        if "flex" in disp_val or "grid" in disp_val:
            findings.append(
                Finding("WARN", "FLEX_OR_GRID", f"<{node.tag}> 使用 display: {disp_val}，多栏排版建议改用纯 2 列 <table>", node.line)
            )

        # 4. Rotate overflow margin check
        if "rotate(" in props.get("transform", "").lower():
            m_val = props.get("margin", "")
            if not m_val or m_val in ("0", "0px"):
                findings.append(
                    Finding("WARN", "ROTATE_MARGIN", f"<{node.tag}> 使用了 rotate() 但未留左右 margin（建议至少 8px 防止 319px/345px 裁切）", node.line)
                )

        # 5. Nowrap length budget warning on mobile
        if props.get("white-space", "").lower() == "nowrap":
            vis_len = _visual_char_len(node.full_text())
            in_multi = _node_in_multicolumn_td(node)
            if in_multi and vis_len > 11.5:
                findings.append(
                    Finding("WARN", "NOWRAP_NARROW", f"双列卡片内的 nowrap 文本偏长（约 {vis_len:.1f} 字宽）：「{node.full_text().strip()}」，319px 手机端可能撑破列宽", node.line)
                )
            elif not in_multi and vis_len > 22.0:
                findings.append(
                    Finding("WARN", "NOWRAP_WIDE", f"单行 nowrap 文本偏长（约 {vis_len:.1f} 字宽）：「{node.full_text().strip()}」，319px 手机端存在溢出风险", node.line)
                )

        # 6. Dark mode & gradient heuristics
        color_val = props.get("color", "").upper()
        if color_val == "#64748B":
            findings.append(
                Finding("INFO", "DARKMODE_MUTED_COLOR", "检测到 color: #64748B，实测微信深色模式下该色值不会自动提亮，对比度偏低（浅灰建议用 #475569 或 #334155）", node.line)
            )
        bg_val = props.get("background-image", "") + " " + props.get("background", "")
        if "linear-gradient" in bg_val.lower() and "#103a82" in bg_val.lower() and "#e61e2a" in bg_val.lower():
            findings.append(
                Finding("INFO", "DARKMODE_GRADIENT", "检测到红蓝跨色阶 linear-gradient，实测部分微信深色模式可能将其渲染为纯红背景", node.line)
            )

        # 7. Topic hashtag & unresolved placeholder check in own text
        own_text = node.own_text
        if own_text.strip():
            for m in re.finditer(r"(?<![&\w])#([^\s#<>{}\[\]()（）:：.,;!?，。；！？]{1,24})", own_text):
                findings.append(
                    Finding("INFO", "WECHAT_TOPIC_LINK", f"正文含 #{m.group(1)}，微信公众号发布后会自动转为蓝字话题链接（#576B95）", node.line)
                )
            for m in re.finditer(r"【[^】]*(待补充|待定|TBD|XXX)[^】]*】", own_text, re.IGNORECASE):
                findings.append(
                    Finding("INFO", "PLACEHOLDER_TEXT", f"存在待补充占位符：{m.group(0)}", node.line)
                )

        # 8. Table & TD rules
        if node.tag == "table":
            table_count += 1
            if "min-width" in props and "100%" in props["min-width"]:
                findings.append(
                    Finding("ERROR", "TABLE_MIN_WIDTH", "<table> 包含 min-width: 100%，iOS WebKit 与微信端会因此锁死并破坏多栏比例", node.line)
                )
            if props.get("table-layout", "").lower() == "fixed" and node.has_descendant("img"):
                findings.append(
                    Finding("ERROR", "FIXED_TABLE_WITH_IMG", "含图片的 <table> 不应使用 table-layout: fixed，易导致微信端图片缩放异常", node.line)
                )
            if "max-width" not in props:
                findings.append(
                    Finding("WARN", "TABLE_NO_MAX_WIDTH", "<table> 缺少 max-width: 100%，建议补齐以防止拷贝固化像素宽后在手机端横向溢出", node.line)
                )
            if "border-collapse" not in props or "collapse" not in props["border-collapse"]:
                findings.append(
                    Finding("WARN", "TABLE_BORDER_COLLAPSE", "<table> 建议显式声明 border-collapse: collapse; border: none;", node.line)
                )
            if _node_in_multicolumn_td(node):
                findings.append(
                    Finding("WARN", "NESTED_TABLE_IN_CARD", "多栏卡片 <td> 内再次嵌套 <table>，微信后台可能会在表格下方注入默认白缝", node.line)
                )

        if node.tag == "td":
            if "border" not in props or props["border"] != "none":
                findings.append(
                    Finding("WARN", "TD_NO_BORDER_NONE", "<td> 未显式写 border: none，微信默认样式可能会显示灰色表格边框", node.line)
                )
            if "background-color" not in props and "background" not in props:
                findings.append(
                    Finding("WARN", "TD_NO_BG_TRANSPARENT", "<td> 建议显式写 background-color: transparent", node.line)
                )

        if node.tag == "tr":
            tds = [c for c in node.children if c.tag == "td"]
            if len(tds) >= 2:
                pct_sum = 0.0
                pct_count = 0
                row_imgs: list[tuple[DomNode, dict[str, Any]]] = []
                for td in tds:
                    td_text = td.full_text().replace("\xa0", "").strip()
                    if not td_text and not td.has_descendant("img") and not td.has_descendant("section") and not td.has_descendant("span"):
                        findings.append(
                            Finding("ERROR", "EMPTY_TD_SPACER", "检测到空 <td> 占位列：微信粘贴后会将多列强制均分（例如 3 列变成 33%|33%|33%），导致出现大白缝", td.line)
                        )
                    td_props, _ = parse_inline_style(td.attrs.get("style", ""))
                    w_attr = _parse_px_or_pct(td.attrs.get("width"))
                    w_css = _parse_px_or_pct(td_props.get("width"))
                    if w_css and w_css[0] == "%":
                        pct_sum += w_css[1]
                        pct_count += 1
                    elif w_attr and w_attr[0] == "%":
                        pct_sum += w_attr[1]
                        pct_count += 1
                    for img in td.collect("img"):
                        src = img.attrs.get("src", "")
                        if src in img_meta_cache and img_meta_cache[src].get("width"):
                            row_imgs.append((img, img_meta_cache[src]))

                if pct_count == len(tds) and abs(pct_sum - 100.0) > 1.5:
                    findings.append(
                        Finding("WARN", "TD_PCT_SUM", f"该行 <td> 百分比列宽总和为 {pct_sum:.1f}%（非 100%），可能导致列宽错乱", node.line)
                    )

        # 9. Image contract & binary audit
        if node.tag == "img":
            img_count += 1
            if not node.parent or node.parent.tag != "p":
                findings.append(
                    Finding("ERROR", "BARE_IMG", "<img> 未包裹在 <p style=\"margin: 0; padding: 0; line-height: 0; font-size: 0;\"> 内，微信会自动包默认 <p> 造成图片上方白缝", node.line)
                )
            else:
                p_props, _ = parse_inline_style(node.parent.attrs.get("style", ""))
                if p_props.get("margin", "") not in ("0", "0px", "0 0 0 0") and not p_props.get("margin", "").startswith("0 "):
                    findings.append(
                        Finding("WARN", "IMG_WRAPPER_MARGIN", "包裹 <img> 的 <p> 建议设置 margin: 0，防止图片上下出现多余白缝", node.line)
                    )

            if node.attrs.get("width") != "100%":
                findings.append(
                    Finding("WARN", "IMG_WIDTH_ATTR", "<img> 建议显式设置 HTML 属性 width=\"100%\"", node.line)
                )
            if "max-width" not in props:
                findings.append(
                    Finding("WARN", "IMG_NO_MAX_WIDTH", "<img> style 缺少 max-width: 100%", node.line)
                )
            if props.get("height", "").lower() != "auto":
                findings.append(
                    Finding("ERROR", "IMG_HEIGHT_NOT_AUTO", "<img> style 必须包含 height: auto（固定像素高会被微信剥离改写）", node.line)
                )
            if props.get("display", "").lower() != "block":
                findings.append(
                    Finding("WARN", "IMG_NOT_BLOCK", "<img> 建议设置 display: block 消除底部基线缝隙", node.line)
                )

            src = node.attrs.get("src", "")
            if src.startswith("file:///") or re.match(r"^[A-Za-z]:\\", src):
                findings.append(
                    Finding("ERROR", "LOCAL_FILE_URI", f"<img> src 使用本地绝对路径 ({src})，粘贴进公众号必丢图", node.line)
                )
            elif not src.startswith("data:") and not src.startswith("http"):
                img_path = (project_dir / src).resolve()
                if not img_path.exists():
                    findings.append(
                        Finding("ERROR", "MISSING_IMAGE_FILE", f"找不到图片文件：{src}", node.line)
                    )
                else:
                    meta = parse_image_metadata(img_path)
                    img_meta_cache[src] = meta
                    total_img_bytes += meta["size_bytes"]
                    w, h = meta.get("width"), meta.get("height")
                    in_multi = _node_in_multicolumn_td(node)
                    if meta.get("exif_orientation") not in (None, 1):
                        findings.append(
                            Finding("WARN", "EXIF_ORIENTATION", f"图片 {src} EXIF Orientation={meta['exif_orientation']}，建议先用脚本物理旋转顺正并清除 EXIF", node.line)
                        )
                    if w is not None:
                        min_rec = 400 if in_multi else 680
                        if w < min_rec:
                            findings.append(
                                Finding("WARN", "UNDERSIZED_IMAGE", f"图片 {src} 实际像素宽为 {w}px（{'双栏' if in_multi else '全宽'}建议 >= {min_rec}px），微信按原图锁定宽度后可能右侧留白", node.line)
                            )

    # Second pass on <tr> sibling image aspect ratios now that img_meta_cache is populated
    for node in all_nodes:
        if node.tag != "tr":
            continue
        tds = [c for c in node.children if c.tag == "td"]
        if len(tds) < 2:
            continue
        row_ratios: list[tuple[str, float, int]] = []
        for td in tds:
            for img in td.collect("img"):
                src = img.attrs.get("src", "")
                meta = img_meta_cache.get(src)
                if meta and meta.get("width") and meta.get("height"):
                    row_ratios.append((src, meta["width"] / meta["height"], img.line))
        if len(row_ratios) >= 2:
            base_src, base_ratio, _ = row_ratios[0]
            for other_src, other_ratio, line in row_ratios[1:]:
                diff = abs(other_ratio - base_ratio) / max(base_ratio, other_ratio)
                if diff > 0.03:
                    findings.append(
                        Finding(
                            "ERROR",
                            "ASPECT_RATIO_MISMATCH",
                            f"同排并列图片宽高比不一致：{base_src} ({base_ratio:.3f}) vs {other_src} ({other_ratio:.3f})，微信会剥离 object-fit 导致左右高低不齐",
                            line,
                        )
                    )

    # Workbench index.html audit if already built
    index_path = project_dir / "index.html"
    if index_path.exists():
        index_html = index_path.read_text(encoding="utf-8")
        exec_pos = index_html.find("document.execCommand('copy')")
        clip_pos = index_html.find("navigator.clipboard.write(")
        if exec_pos != -1 and (clip_pos == -1 or exec_pos < clip_pos):
            findings.append(
                Finding("ERROR", "EXEC_COMMAND_PRIMARY", "index.html 中的 copyRichText() 仍优先调用 document.execCommand('copy')，这会把计算像素写死进剪贴板导致 375px 手机端溢出！请重新生成工作台")
            )
        if "wxSanitizeToggle" not in index_html:
            findings.append(
                Finding("WARN", "OLD_WORKBENCH", "index.html 尚未包含最新公众号仿真沙盒与自动自检面板，请运行 build_wechat_workbench.py 重新构建")
            )

    if total_img_bytes > 8 * 1024 * 1024:
        findings.append(
            Finding("INFO", "LARGE_IMAGE_PAYLOAD", f"内嵌图片总体积约 {total_img_bytes / (1024*1024):.1f} MB；整篇粘贴若被微信后台拦截，请用工作台顶部「单张复制照片面板」逐张贴图")
        )

    errors = sum(1 for f in findings if f.level == "ERROR")
    warns = sum(1 for f in findings if f.level == "WARN")
    infos = sum(1 for f in findings if f.level == "INFO")

    stats = {
        "tables": table_count,
        "images": img_count,
        "unique_local_images": len(img_meta_cache),
        "total_image_mb": round(total_img_bytes / (1024 * 1024), 2),
        "errors": errors,
        "warnings": warns,
        "infos": infos,
    }
    return findings, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Automated WeChat MP pre-flight test runner.")
    parser.add_argument("--dir", required=True, help="Project folder containing wechat_fragment.html and images/")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 when WARN is also present (default: fail only on ERROR)")
    parser.add_argument("--json", action="store_true", help="Print JSON report instead of plain text")
    args = parser.parse_args()

    project_dir = Path(args.dir)
    findings, stats = audit_fragment(project_dir)

    if args.json:
        print(json.dumps({"stats": stats, "findings": [f.to_dict() for f in findings]}, ensure_ascii=False, indent=2))
    else:
        print("=" * 60)
        print(f"微信公众号推文自动体检报告: {project_dir}")
        print(f"统计: 表格 {stats.get('tables', 0)} 个 | 图片 {stats.get('images', 0)} 张 ({stats.get('total_image_mb', 0)} MB)")
        print(f"结果: ERROR {stats.get('errors', 0)} | WARN {stats.get('warnings', 0)} | INFO {stats.get('infos', 0)}")
        print("=" * 60)
        if not findings:
            print("[PASS] 全部静态规则与素材尺寸检查通过，未发现公众号兼容性问题。")
        else:
            for f in findings:
                loc = f" (L{f.line})" if f.line else ""
                print(f"[{f.level}] {f.code}{loc}: {f.message}")

    has_fail = stats.get("errors", 0) > 0 or (args.strict and stats.get("warnings", 0) > 0)
    return 1 if has_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
