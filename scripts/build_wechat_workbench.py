"""Build a self-contained WeChat MP preview, copy, simulator & auto-test workbench (index.html)."""

from __future__ import annotations

import argparse
import html as html_lib
import re
import base64
import sys
from pathlib import Path

try:
    from test_wechat_article import audit_fragment
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_wechat_article import audit_fragment


def to_data_uri(img_path: Path) -> str:
    ext = img_path.suffix.lower().lstrip(".")
    mime = (
        "image/png"
        if ext == "png"
        else ("image/gif" if ext == "gif" else ("image/webp" if ext == "webp" else "image/jpeg"))
    )
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


WORKBENCH_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__WORKBENCH_TITLE__</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 0;
      background: #ECEAE4;
      color: #1E293B;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
    }
    .toolbar {
      position: sticky;
      top: 0;
      z-index: 999;
      background: #1B2749;
      color: #fff;
      padding: 10px 18px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.18);
    }
    .toolbar-title { font-size: 14px; font-weight: 700; letter-spacing: 0.2px; }
    .toolbar-sub { font-size: 11px; color: #CBD5E1; font-weight: 400; margin-left: 6px; }
    .toolbar-actions { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .btn {
      border: none;
      border-radius: 6px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: opacity 0.15s ease;
    }
    .btn:hover { opacity: 0.9; }
    .btn-primary { background: #E61E2A; color: #fff; }
    .btn-secondary { background: #FFD426; color: #103A82; }
    .btn-ghost { background: rgba(255,255,255,0.14); color: #fff; }
    .btn-active { background: #16A34A; color: #fff; }
    .btn-sim-active { background: #0EA5E9; color: #fff; }
    .btn-dark-active { background: #334155; color: #F8FAFC; border: 1px solid #64748B; }
    .btn-mini { background: #253769; color: #fff; padding: 5px 10px; font-size: 12px; width: 100%; margin-top: 6px; }

    .panel-shell {
      max-width: 720px;
      margin: 12px auto 8px auto;
      padding: 0 12px;
    }
    .tip-bar {
      background: #FFF9E6;
      border: 1px solid #E6CC6B;
      border-radius: 8px;
      padding: 9px 13px;
      font-size: 12px;
      color: #4A3E12;
      line-height: 1.6;
      margin-bottom: 8px;
    }

    /* 自动体检与仿真状态栏 */
    .autotest-bar {
      background: #FFFFFF;
      border: 1px solid #CBD5E1;
      border-radius: 8px;
      padding: 10px 13px;
      margin-bottom: 8px;
      box-shadow: 0 1px 4px rgba(15,23,42,0.06);
    }
    .autotest-head {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .autotest-status {
      font-size: 13px;
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .pill {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
    }
    .pill-pass { background: #DCFCE7; color: #166534; }
    .pill-warn { background: #FEF3C7; color: #92400E; }
    .pill-err { background: #FEE2E2; color: #991B1B; }
    .pill-info { background: #E0F2FE; color: #075985; }
    .autotest-controls { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .btn-sm {
      border: 1px solid #CBD5E1;
      background: #F8FAFC;
      color: #1E293B;
      border-radius: 5px;
      padding: 4px 10px;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .btn-sm:hover { background: #E2E8F0; }
    .btn-sm.active { background: #103A82; color: #fff; border-color: #103A82; }

    .autotest-details {
      margin-top: 10px;
      border-top: 1px dashed #E2E8F0;
      padding-top: 8px;
      display: none;
      max-height: 280px;
      overflow-y: auto;
    }
    .autotest-details.open { display: block; }
    .test-item {
      font-size: 12px;
      line-height: 1.5;
      padding: 5px 8px;
      border-radius: 5px;
      margin-bottom: 5px;
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: flex-start;
    }
    .test-item.ERROR { background: #FEF2F2; color: #991B1B; border-left: 3px solid #DC2626; }
    .test-item.WARN { background: #FFFBEB; color: #92400E; border-left: 3px solid #D97706; }
    .test-item.INFO { background: #F0F9FF; color: #075985; border-left: 3px solid #0284C7; }
    .test-item.PASS { background: #F0FDF4; color: #166534; border-left: 3px solid #16A34A; }

    /* 照片抽屉 & 粘贴靶场 */
    .drawer-box {
      background: #FFFFFF;
      border: 1px solid #D3CFC7;
      border-radius: 8px;
      padding: 13px;
      margin-bottom: 10px;
      display: none;
    }
    .drawer-box.open { display: block; }
    .drawer-head { font-size: 13px; font-weight: 700; color: #1B2749; margin-bottom: 8px; }
    .photo-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(126px, 1fr)); gap: 10px; }
    .photo-item {
      border: 1px solid #E0DDD6;
      border-radius: 6px;
      overflow: hidden;
      background: #FAF9F6;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }
    .photo-item img { width: 100%; height: 104px; object-fit: cover; object-position: center 15%; display: block; background: #E4E3DE; }
    .photo-meta { padding: 8px; }
    .photo-file { font-size: 11px; color: #444; font-weight: 600; word-break: break-all; }

    .paste-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    @media (max-width: 640px) { .paste-grid { grid-template-columns: 1fr; } }
    .paste-box {
      border: 2px dashed #94A3B8;
      border-radius: 6px;
      min-height: 150px;
      max-height: 280px;
      overflow: auto;
      padding: 10px;
      background: #F8FAFC;
      font-size: 12px;
    }
    .paste-box:focus { outline: none; border-color: #103A82; background: #FFFFFF; }
    .paste-raw {
      border: 1px solid #CBD5E1;
      border-radius: 6px;
      background: #0F172A;
      color: #E2E8F0;
      font-family: Consolas, Monaco, monospace;
      font-size: 11px;
      padding: 10px;
      min-height: 150px;
      max-height: 280px;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-all;
    }

    /* 阅读舞台 */
    .canvas-wrap { padding: 8px 12px 48px 12px; }
    .stage-label {
      text-align: center;
      font-size: 11px;
      color: #475569;
      margin-bottom: 6px;
      font-weight: 600;
    }
    .vp-desktop677 { max-width: 677px !important; width: 100%; margin: 0 auto !important; box-shadow: 0 4px 20px rgba(0,0,0,0.12); }
    .vp-desktop620 { max-width: 620px !important; width: 100%; margin: 0 auto !important; box-shadow: 0 4px 20px rgba(0,0,0,0.12); }
    .vp-mobile345  { max-width: 345px !important; width: 100%; margin: 0 auto !important; box-shadow: 0 4px 20px rgba(0,0,0,0.15); }
    .vp-mobile319  { max-width: 319px !important; width: 100%; margin: 0 auto !important; box-shadow: 0 4px 20px rgba(0,0,0,0.18); }

    /* 仿真容器（仅作用于 #wxSimStage，绝不污染原稿 DOM） */
    #wxSimStage { display: none; }
    #wxSimStage.active { display: block; }
    #wxSimOuter.dark-sim {
      background-color: #191919 !important;
      padding: 14px 10px;
      border-radius: 10px;
      max-width: 720px;
      margin: 0 auto;
    }
    .wx-sim-default p { margin-bottom: 1em; }
    .wx-sim-default table { margin-bottom: 10px; border-spacing: 0; }
    .wx-flash-highlight { outline: 3px solid #E61E2A !important; outline-offset: 2px; }
    [contenteditable="true"] { outline: 2px dashed #16A34A; outline-offset: 4px; }

    /* 占位框点击/拖拽插图交互 */
    [data-wx-placeholder="1"] {
      cursor: pointer;
      transition: outline 0.15s ease, filter 0.15s ease;
    }
    [data-wx-placeholder="1"]:hover {
      outline: 2px dashed #E61E2A !important;
      outline-offset: 2px;
      filter: brightness(0.96);
    }
    [data-wx-placeholder="1"].wx-drag-over {
      outline: 3px solid #16A34A !important;
      outline-offset: 2px;
      filter: brightness(0.92);
    }
    [data-wx-replaced="1"] {
      cursor: pointer;
      transition: outline 0.15s ease;
    }
    [data-wx-replaced="1"]:hover {
      outline: 2px solid #0EA5E9 !important;
      outline-offset: 2px;
    }
    .wx-slot-popover {
      position: fixed;
      z-index: 1200;
      background: #1B2749;
      color: #fff;
      padding: 6px 8px;
      border-radius: 8px;
      box-shadow: 0 6px 20px rgba(0,0,0,0.28);
      display: none;
      gap: 6px;
      align-items: center;
      font-size: 12px;
    }
    .wx-slot-popover.open { display: flex; }
    .wx-slot-popover button {
      border: none;
      border-radius: 5px;
      padding: 4px 10px;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
    }
    .wx-pop-replace { background: #FFD426; color: #103A82; }
    .wx-pop-restore { background: rgba(255,255,255,0.16); color: #fff; }
    .wx-pop-close { background: transparent; color: #CBD5E1; padding: 4px 6px !important; }

    /* 文字编辑工具栏（仅开启直接改字时显示，吸顶跟随） */
    .editor-bar {
      width: 100%;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid rgba(255,255,255,0.18);
      display: none;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
    }
    .editor-bar.open { display: flex; }
    .ed-group {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      background: rgba(255,255,255,0.08);
      padding: 3px 5px;
      border-radius: 6px;
    }
    .ed-label {
      font-size: 10px;
      color: #CBD5E1;
      margin: 0 3px;
      white-space: nowrap;
    }
    .ed-btn {
      border: 1px solid rgba(255,255,255,0.16);
      background: rgba(255,255,255,0.1);
      color: #fff;
      border-radius: 4px;
      padding: 3px 7px;
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
      line-height: 1.3;
    }
    .ed-btn:hover { background: rgba(255,255,255,0.22); }
    .ed-btn.active { background: #FFD426; color: #103A82; border-color: #FFD426; }
    .ed-select {
      border: 1px solid rgba(255,255,255,0.22);
      background: #0F172A;
      color: #F8FAFC;
      border-radius: 4px;
      padding: 3px 5px;
      font-size: 11px;
      cursor: pointer;
    }
    .ed-swatch {
      width: 16px;
      height: 16px;
      border-radius: 4px;
      border: 1px solid rgba(255,255,255,0.5);
      cursor: pointer;
      padding: 0;
      display: inline-block;
      vertical-align: middle;
    }
    .ed-swatch:hover { transform: scale(1.12); }
    .ed-color-input {
      width: 22px;
      height: 18px;
      border: none;
      background: transparent;
      padding: 0;
      cursor: pointer;
      vertical-align: middle;
    }
    .ed-status {
      font-size: 10px;
      color: #FFD426;
      font-weight: 600;
      margin-left: auto;
      white-space: nowrap;
    }

    #toast {
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(27,39,73,0.95);
      color: #fff;
      padding: 10px 18px;
      border-radius: 999px;
      font-size: 13px;
      display: none;
      z-index: 1000;
    }
  </style>
</head>
<body>
  <div class="toolbar">
    <div class="toolbar-title">
      微信公众号排版 & 仿真测试工作台
      <span class="toolbar-sub">Clean Clipboard + 319px/677px 实机基准</span>
    </div>
    <div class="toolbar-actions">
      <button class="btn btn-primary" onclick="copyRichText()">一键复制推文（粘贴到公众号）</button>
      <button class="btn btn-secondary" id="editBtn" onclick="toggleEdit()">开启网页直接改字</button>
      <button class="btn btn-ghost" id="wxSanitizeToggle" onclick="toggleWxSanitize()">开启公众号清洗仿真</button>
      <button class="btn btn-ghost" id="wxDarkToggle" onclick="toggleWxDark()">模拟深色模式</button>
      <button class="btn btn-ghost" id="photoBtn" onclick="toggleDrawer('photoDrawer', 'photoBtn', '单张复制照片面板', '收起照片面板')">单张复制照片面板</button>
      <button class="btn btn-ghost" id="pasteBtn" onclick="toggleDrawer('pasteDrawer', 'pasteBtn', '粘贴靶场对比', '收起粘贴靶场')">粘贴靶场对比</button>
      <button class="btn btn-ghost" onclick="copyHtmlSource()">复制 HTML 源码</button>
      <button class="btn btn-ghost" title="把当前已插图和已改文字保存成单个独立 HTML 发给同事" onclick="exportSavedWorkbenchHtml()">💾 导出分享HTML</button>
      <button class="btn btn-ghost" title="打包导出纯正文HTML + 可编辑工作台 + 全部高清图片文件夹" onclick="exportShareZip()">📦 打包导出(含图)</button>
    </div>

    <!-- 文字编辑组件工具栏 -->
    <div class="editor-bar" id="textEditorBar" onmousedown="if(!event.target.matches('select,input')) event.preventDefault();">
      <div class="ed-group">
        <button type="button" class="ed-btn" title="撤销 (Ctrl+Z)" onclick="edUndoRedo('undo')">↩ 撤销</button>
        <button type="button" class="ed-btn" title="重做 (Ctrl+Y)" onclick="edUndoRedo('redo')">↪ 重做</button>
      </div>

      <div class="ed-group">
        <button type="button" class="ed-btn" id="edBtnBold" title="加粗" onclick="edToggleMark('bold')"><strong>B</strong></button>
        <button type="button" class="ed-btn" id="edBtnItalic" title="斜体" onclick="edToggleMark('italic')"><em>I</em></button>
        <button type="button" class="ed-btn" id="edBtnUnderline" title="下划线" onclick="edToggleMark('underline')"><u>U</u></button>
        <button type="button" class="ed-btn" id="edBtnStrike" title="删除线" onclick="edToggleMark('strike')"><s>S</s></button>
      </div>

      <div class="ed-group">
        <span class="ed-label">字号</span>
        <button type="button" class="ed-btn" title="减小字号" onclick="edStepFontSize(-1)">A-</button>
        <select class="ed-select" id="edFontSize" onchange="edSetFontSize(this.value)">
          <option value="10px">10px</option>
          <option value="11px">11px</option>
          <option value="12px">12px</option>
          <option value="13px">13px</option>
          <option value="14px">14px</option>
          <option value="15px">15px</option>
          <option value="16px" selected>16px 正文</option>
          <option value="18px">18px</option>
          <option value="20px">20px</option>
          <option value="24px">24px</option>
          <option value="28px">28px</option>
          <option value="34px">34px</option>
          <option value="46px">46px</option>
        </select>
        <button type="button" class="ed-btn" title="增大字号" onclick="edStepFontSize(1)">A+</button>
      </div>

      <div class="ed-group">
        <span class="ed-label">字色</span>
        <button type="button" class="ed-swatch" style="background:#1E293B;" title="深灰正文 #1E293B" onclick="edSetColor('#1E293B')"></button>
        <button type="button" class="ed-swatch" style="background:#B63136;" title="主题红 #B63136" onclick="edSetColor('#B63136')"></button>
        <button type="button" class="ed-swatch" style="background:#F9DE5D;" title="金黄 #F9DE5D" onclick="edSetColor('#F9DE5D')"></button>
        <button type="button" class="ed-swatch" style="background:#FAFAFA;" title="亮白 #FAFAFA" onclick="edSetColor('#FAFAFA')"></button>
        <button type="button" class="ed-swatch" style="background:#334155;" title="副文灰 #334155" onclick="edSetColor('#334155')"></button>
        <button type="button" class="ed-swatch" style="background:#103A82;" title="深蓝 #103A82" onclick="edSetColor('#103A82')"></button>
        <input type="color" class="ed-color-input" id="edColorPicker" value="#B63136" title="自定义字色" onchange="edSetColor(this.value)" />
      </div>

      <div class="ed-group">
        <span class="ed-label">高亮</span>
        <button type="button" class="ed-btn" title="清除底色" onclick="edSetHighlight('transparent')">无</button>
        <button type="button" class="ed-swatch" style="background:#FEF3C7;" title="暖黄高亮" onclick="edSetHighlight('#FEF3C7')"></button>
        <button type="button" class="ed-swatch" style="background:#F3DCE2;" title="淡粉高亮" onclick="edSetHighlight('#F3DCE2')"></button>
        <button type="button" class="ed-swatch" style="background:#FEE2E2;" title="浅红高亮" onclick="edSetHighlight('#FEE2E2')"></button>
        <button type="button" class="ed-swatch" style="background:#E0F2FE;" title="浅蓝高亮" onclick="edSetHighlight('#E0F2FE')"></button>
        <input type="color" class="ed-color-input" id="edBgPicker" value="#FEF3C7" title="自定义高亮色" onchange="edSetHighlight(this.value)" />
      </div>

      <div class="ed-group">
        <button type="button" class="ed-btn" id="edAlignLeft" title="左对齐" onclick="edSetBlockStyle('textAlign', 'left')">居左</button>
        <button type="button" class="ed-btn" id="edAlignCenter" title="居中对齐" onclick="edSetBlockStyle('textAlign', 'center')">居中</button>
        <button type="button" class="ed-btn" id="edAlignRight" title="右对齐" onclick="edSetBlockStyle('textAlign', 'right')">居右</button>
        <button type="button" class="ed-btn" id="edAlignJustify" title="两端对齐" onclick="edSetBlockStyle('textAlign', 'justify')">两端</button>
      </div>

      <div class="ed-group">
        <select class="ed-select" id="edLineHeight" title="行高" onchange="edSetBlockStyle('lineHeight', this.value)">
          <option value="">行高</option>
          <option value="1.35">行高 1.35</option>
          <option value="1.5">行高 1.5</option>
          <option value="1.65">行高 1.65</option>
          <option value="1.8">行高 1.8</option>
          <option value="1.85">行高 1.85</option>
          <option value="2.0">行高 2.0</option>
        </select>
        <select class="ed-select" id="edMarginBottom" title="段后间距" onchange="edSetBlockStyle('marginBottom', this.value)">
          <option value="">段距</option>
          <option value="0px">段距 0px</option>
          <option value="8px">段距 8px</option>
          <option value="14px">段距 14px</option>
          <option value="18px">段距 18px</option>
          <option value="24px">段距 24px</option>
        </select>
        <select class="ed-select" id="edLetterSpacing" title="字间距" onchange="edSetInlineStyle({ letterSpacing: this.value })">
          <option value="">字距</option>
          <option value="0px">字距 0px</option>
          <option value="0.5px">字距 0.5px</option>
          <option value="1px">字距 1px</option>
          <option value="2px">字距 2px</option>
        </select>
      </div>

      <div class="ed-group">
        <button type="button" class="ed-btn" title="在当前段后插入16px正文段落" onclick="edInsertParagraph()">+ 插段落</button>
        <button type="button" class="ed-btn" title="清除选中文字样式" onclick="edClearFormatting()">清格式</button>
      </div>

      <span class="ed-status" id="edCursorInfo">点击推文文字即可编辑与排版</span>
    </div>
  </div>

  <div class="panel-shell">
    <div class="tip-bar">
      <strong>使用提示：</strong>① 本工作台默认使用 <code>navigator.clipboard.write</code> 写入干净百分比源码（避免 <code>execCommand</code> 写死像素宽高）；② 重贴前请在公众号后台先 <code>Ctrl+A</code> 清空旧内容再 <code>Ctrl+V</code>；③ 点击推文内任意 <strong>🖼️ 图片占位框</strong>（或直接将本地图片拖入框内）即可选图插入，点击已插照片可更换或恢复占位；④ 若个别大图未自动上传，请点顶部「单张复制照片面板」逐张复制贴入。
    </div>

    <div class="autotest-bar" id="autoTestPanel">
      <div class="autotest-head">
        <div class="autotest-status" id="autoTestSummary">
          <span>正在运行公众号兼容性自动体检...</span>
        </div>
        <div class="autotest-controls">
          <button class="btn-sm active" data-vp="desktop677" onclick="setViewport('desktop677')">PC实测 677px</button>
          <button class="btn-sm" data-vp="desktop620" onclick="setViewport('desktop620')">标准 620px</button>
          <button class="btn-sm" data-vp="mobile345" onclick="setViewport('mobile345')">窄屏 345px</button>
          <button class="btn-sm" data-vp="mobile319" onclick="setViewport('mobile319')">手机实测 319px</button>
          <button class="btn-sm" onclick="runWeChatAutoTest(true)">重新体检</button>
          <button class="btn-sm" id="detailToggleBtn" onclick="toggleDetails()">展开报告</button>
        </div>
      </div>
      <div class="autotest-details" id="autoTestDetails"></div>
    </div>

    <div class="drawer-box" id="photoDrawer">
      <div class="drawer-head">照片单独复制面板（点「复制此图」后，在公众号对应位置按 Ctrl+V 即可自动上传）</div>
      <div class="photo-grid">
__PHOTO_GRID__
      </div>
    </div>

    <div class="drawer-box" id="pasteDrawer">
      <div class="drawer-head">剪贴板粘贴靶场（点击「一键复制推文」后，在左侧虚线框按 Ctrl+V，立刻检验剪贴板真实 HTML 有没有混入写死像素）</div>
      <div id="pasteAuditLine" style="font-size:12px; margin-bottom:8px; color:#475569;">等待粘贴测试...</div>
      <div class="paste-grid">
        <div id="pasteTarget" class="paste-box" contenteditable="true">点这里，然后按 Ctrl+V 粘贴刚复制的推文...</div>
        <pre id="pasteRawHtml" class="paste-raw">粘贴后这里会显示浏览器实际写入剪贴板的 HTML 片段及像素固化检查结果。</pre>
      </div>
    </div>
  </div>

  <div class="canvas-wrap">
    <div class="stage-label" id="stageLabel">当前视图：原稿预览（PC 实测 #js_content 677px）</div>
    <div id="wxSimOuter">
      <div id="cleanStage">
__FRAGMENT_HTML__
      </div>
      <div id="wxSimStage" class="wx-sim-default"></div>
    </div>
  </div>

  <script id="autoTestJson" type="application/json">{}</script>
  <script id="savedSlotStateJson" type="application/json">{}</script>
  <input id="slotFileInput" type="file" accept="image/*" style="display: none;" />
  <div id="slotActionPop" class="wx-slot-popover">
    <button type="button" class="wx-pop-replace" onclick="popReplaceSlot()">更换图片</button>
    <button type="button" class="wx-pop-restore" onclick="popRestoreSlot()">恢复占位框</button>
    <button type="button" class="wx-pop-close" onclick="closeSlotPopover()">✕</button>
  </div>
  <div id="toast"></div>

  <script>
    const article = document.getElementById('__ROOT_ID__');
    const cleanStage = document.getElementById('cleanStage');
    const wxSimStage = document.getElementById('wxSimStage');
    const wxSimOuter = document.getElementById('wxSimOuter');

    let currentViewport = 'desktop677';
    let wxSanitizeOn = false;
    let wxDarkOn = false;
    let lastHighlightedEl = null;

    function showToast(msg) {
      const t = document.getElementById('toast');
      t.textContent = msg;
      t.style.display = 'block';
      clearTimeout(window.__toastTimer);
      window.__toastTimer = setTimeout(() => { t.style.display = 'none'; }, 3200);
    }

    function toggleDrawer(drawerId, btnId, closedText, openText) {
      const d = document.getElementById(drawerId);
      const b = document.getElementById(btnId);
      d.classList.toggle('open');
      if (b) b.textContent = d.classList.contains('open') ? openText : closedText;
    }

    function toggleDetails() {
      const box = document.getElementById('autoTestDetails');
      const btn = document.getElementById('detailToggleBtn');
      box.classList.toggle('open');
      btn.textContent = box.classList.contains('open') ? '收起报告' : '展开报告';
    }

    function updateStageLabel() {
      const vpLabels = {
        desktop677: 'PC 实测 #js_content 677px',
        desktop620: '标准版心 620px',
        mobile345: '窄屏基准 345px',
        mobile319: '手机实测 #js_content 319px'
      };
      const modeText = wxSanitizeOn ? '公众号清洗仿真模式（只读预览）' : '干净原稿模式';
      const darkText = wxDarkOn ? ' + 深色模式仿真' : '';
      document.getElementById('stageLabel').textContent =
        '当前视图：' + modeText + darkText + ' ｜ ' + (vpLabels[currentViewport] || currentViewport);
    }

    function applyViewportClass(el) {
      if (!el) return;
      el.classList.remove('vp-desktop677', 'vp-desktop620', 'vp-mobile345', 'vp-mobile319');
      el.classList.add('vp-' + currentViewport);
    }

    function setViewport(vp) {
      currentViewport = vp;
      document.querySelectorAll('.autotest-controls [data-vp]').forEach((btn) => {
        btn.classList.toggle('active', btn.getAttribute('data-vp') === vp);
      });
      applyViewportClass(article);
      if (wxSanitizeOn) {
        renderWxSimulation();
      }
      updateStageLabel();
    }

    function getCleanArticleHtml() {
      const clone = article.cloneNode(true);
      clone.classList.remove('vp-desktop677', 'vp-desktop620', 'vp-mobile345', 'vp-mobile319', 'wx-flash-highlight', 'wx-drag-over');
      if (!clone.getAttribute('class')) clone.removeAttribute('class');
      clone.removeAttribute('contenteditable');
      clone.querySelectorAll('.wx-flash-highlight, .wx-drag-over').forEach((el) => {
        el.classList.remove('wx-flash-highlight', 'wx-drag-over');
        if (!el.getAttribute('class')) el.removeAttribute('class');
      });
      clone.querySelectorAll('[data-wx-hidden-strip="1"]').forEach((el) => el.remove());
      clone.querySelectorAll('[data-wx-placeholder], [data-wx-slot-id], [data-wx-replaced], [data-wx-orig-bg], [contenteditable]').forEach((el) => {
        el.removeAttribute('data-wx-placeholder');
        el.removeAttribute('data-wx-slot-id');
        el.removeAttribute('data-wx-replaced');
        el.removeAttribute('data-wx-orig-bg');
        el.removeAttribute('contenteditable');
        el.removeAttribute('title');
      });
      return clone.outerHTML;
    }

    // ---------- 微信公众号清洗 + 深色模式仿真引擎 ----------
    function sanitizeStyleString(styleStr, tagName, wxDark) {
      if (!styleStr) return '';
      const kept = [];
      const decls = styleStr.split(';');
      for (const raw of decls) {
        const idx = raw.indexOf(':');
        if (idx === -1) continue;
        const prop = raw.slice(0, idx).trim().toLowerCase();
        const val = raw.slice(idx + 1).trim();
        if (!prop || !val) continue;
        // 微信解析器会丢弃含 !important、position:absolute/fixed、object-fit 等声明
        if (val.toLowerCase().includes('!important')) continue;
        if (prop === 'position' && /^(absolute|fixed)$/i.test(val)) continue;
        if (prop === 'object-fit') continue;
        if (tagName === 'IMG' && prop === 'height' && /\d+px/i.test(val)) {
          kept.push('height: auto');
          continue;
        }
        kept.push(prop + ': ' + val);
      }
      if (wxDark) {
        // 按实测 js_darkmode 规律近似转换常见颜色，辅助预检对比度
        let s = kept.join('; ');
        s = s.replace(/#FFFFFF/gi, '#191919')
             .replace(/#F7F9FC/gi, '#212631')
             .replace(/#F4F7FC/gi, '#20242E')
             .replace(/#FFF5F5/gi, '#2C1E22')
             .replace(/#F8FAFC/gi, '#232730')
             .replace(/#1E293B/gi, '#E2E8F0')
             .replace(/#334155/gi, '#CBD5E1')
             .replace(/#475569/gi, '#94A3B8')
             .replace(/#103A82/gi, '#5A8DEE')
             .replace(/#D6E2F5/gi, '#334155');
        return s;
      }
      return kept.join('; ');
    }

    function simulateTopicLinks(rootEl) {
      const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, null);
      const textNodes = [];
      let n;
      while ((n = walker.nextNode())) {
        if (n.nodeValue && n.nodeValue.includes('#')) {
          textNodes.push(n);
        }
      }
      const topicRe = /(^|[\s\u3000])(#[^\s#<>{}\[\]()（）:：.,;!?，。；！？]{1,24})/g;
      for (const tn of textNodes) {
        const val = tn.nodeValue;
        if (!topicRe.test(val)) continue;
        topicRe.lastIndex = 0;
        const frag = document.createDocumentFragment();
        let lastIdx = 0;
        let m;
        while ((m = topicRe.exec(val)) !== null) {
          const prefix = m[1];
          const tag = m[2];
          if (m.index > lastIdx) {
            frag.appendChild(document.createTextNode(val.slice(lastIdx, m.index)));
          }
          if (prefix) frag.appendChild(document.createTextNode(prefix));
          const a = document.createElement('a');
          a.textContent = tag;
          a.setAttribute('style', 'color: #576B95; text-decoration: none; cursor: pointer;');
          frag.appendChild(a);
          lastIdx = m.index + m[0].length;
        }
        if (lastIdx < val.length) {
          frag.appendChild(document.createTextNode(val.slice(lastIdx)));
        }
        tn.parentNode.replaceChild(frag, tn);
      }
    }

    function buildSimulatedDom(sourceEl, targetMaxPx, darkMode) {
      const sim = sourceEl.cloneNode(true);
      sim.removeAttribute('id');
      sim.removeAttribute('contenteditable');
      sim.classList.remove('vp-desktop677', 'vp-desktop620', 'vp-mobile345', 'vp-mobile319', 'wx-flash-highlight');
      sim.style.maxWidth = targetMaxPx + 'px';
      sim.style.width = '100%';
      sim.style.margin = '0 auto';

      // 移除被禁用标签与 class/id
      sim.querySelectorAll('style, script, link, iframe, svg, [data-wx-hidden-strip="1"]').forEach((el) => el.remove());
      sim.querySelectorAll('*').forEach((el) => {
        el.removeAttribute('class');
        el.removeAttribute('id');
        el.removeAttribute('data-wx-placeholder');
        el.removeAttribute('data-wx-slot-id');
        el.removeAttribute('data-wx-replaced');
        el.removeAttribute('data-wx-orig-bg');
        el.removeAttribute('contenteditable');
        el.removeAttribute('title');
        const cleaned = sanitizeStyleString(el.getAttribute('style') || '', el.tagName, darkMode);
        if (cleaned) el.setAttribute('style', cleaned);
        else el.removeAttribute('style');
      });
      if (darkMode) {
        const cleanedRoot = sanitizeStyleString(sim.getAttribute('style') || '', sim.tagName, true);
        sim.setAttribute('style', cleanedRoot + '; max-width: ' + targetMaxPx + 'px; background-color: #191919;');
      }

      // 裸 <img> 自动包裹微信默认 <p>
      sim.querySelectorAll('img').forEach((img) => {
        if (!img.parentElement || img.parentElement.tagName !== 'P') {
          const p = document.createElement('p');
          p.setAttribute('style', 'margin: 0 0 14px 0; padding: 0;');
          img.parentNode.insertBefore(p, img);
          p.appendChild(img);
        }
      });

      // 模拟空 <td> 三栏均分 bug
      sim.querySelectorAll('tr').forEach((tr) => {
        const tds = Array.from(tr.children).filter((c) => c.tagName === 'TD');
        if (tds.length >= 2) {
          const hasEmpty = tds.some((td) => {
            const txt = (td.textContent || '').replace(/\u00a0/g, '').trim();
            return !txt && !td.querySelector('img, section, span');
          });
          if (hasEmpty) {
            const equalPct = (100 / tds.length).toFixed(2) + '%';
            tds.forEach((td) => {
              td.setAttribute('width', equalPct);
              td.style.width = equalPct;
            });
          }
        }
      });

      simulateTopicLinks(sim);
      return sim;
    }

    function renderWxSimulation() {
      const vpPx = currentViewport === 'mobile319' ? 319 : (currentViewport === 'mobile345' ? 345 : (currentViewport === 'desktop620' ? 620 : 677));
      wxSimStage.innerHTML = '';
      const simDom = buildSimulatedDom(article, vpPx, wxDarkOn);
      wxSimStage.appendChild(simDom);
      wxSimStage.classList.add('active');
      cleanStage.style.display = 'none';
      wxSimOuter.classList.toggle('dark-sim', wxDarkOn);

      // 模拟微信加载期锁定图片像素宽（若原图小于容器则暴露右侧留白）
      requestAnimationFrame(() => {
        simDom.querySelectorAll('img').forEach((img) => {
          const parentW = img.parentElement ? img.parentElement.clientWidth : vpPx;
          if (img.naturalWidth > 0 && img.naturalWidth < parentW) {
            img.style.width = img.naturalWidth + 'px';
            img.style.maxWidth = '100%';
          }
        });
      });
    }

    function toggleWxSanitize() {
      wxSanitizeOn = !wxSanitizeOn;
      const btn = document.getElementById('wxSanitizeToggle');
      btn.classList.toggle('btn-sim-active', wxSanitizeOn);
      btn.classList.toggle('btn-ghost', !wxSanitizeOn);
      btn.textContent = wxSanitizeOn ? '关闭公众号清洗仿真' : '开启公众号清洗仿真';
      if (wxSanitizeOn) {
        if (article.getAttribute('contenteditable') === 'true') toggleEdit();
        renderWxSimulation();
      } else {
        wxSimStage.classList.remove('active');
        cleanStage.style.display = 'block';
        wxSimOuter.classList.toggle('dark-sim', wxDarkOn);
      }
      updateStageLabel();
    }

    function toggleWxDark() {
      wxDarkOn = !wxDarkOn;
      const btn = document.getElementById('wxDarkToggle');
      btn.classList.toggle('btn-dark-active', wxDarkOn);
      btn.classList.toggle('btn-ghost', !wxDarkOn);
      btn.textContent = wxDarkOn ? '退出深色模式预览' : '模拟深色模式';
      if (wxDarkOn && !wxSanitizeOn) {
        toggleWxSanitize();
        return;
      }
      if (wxSanitizeOn) {
        renderWxSimulation();
      } else {
        wxSimOuter.classList.toggle('dark-sim', wxDarkOn);
      }
      updateStageLabel();
    }

    // ---------- 自动排版与 DOM 实测引擎 ----------
    function highlightElement(el) {
      if (lastHighlightedEl) lastHighlightedEl.classList.remove('wx-flash-highlight');
      if (el && el.scrollIntoView) {
        el.classList.add('wx-flash-highlight');
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        lastHighlightedEl = el;
      }
    }

    function runWeChatAutoTest(expandIfIssues = false) {
      const results = [];
      const add = (level, code, message, targetEl = null) => {
        results.push({ level, code, message, targetEl });
      };

      // 1. 静态 DOM 与样式检查
      article.querySelectorAll('style, script, svg').forEach((el) => {
        add(el.tagName === 'SVG' ? 'WARN' : 'ERROR', 'TAG_' + el.tagName, '存在风险标签 <' + el.tagName.toLowerCase() + '>，微信粘贴可能过滤', el);
      });
      article.querySelectorAll('*').forEach((el) => {
        const s = el.getAttribute('style') || '';
        if (el.hasAttribute('class')) {
          add('ERROR', 'HAS_CLASS', '<' + el.tagName.toLowerCase() + '> 包含 class，微信会剥离', el);
        }
        if (/!important/i.test(s)) {
          add('ERROR', 'HAS_IMPORTANT', '<' + el.tagName.toLowerCase() + '> 样式包含 !important，微信可能丢弃整条声明', el);
        }
        if (/position\s*:\s*(absolute|fixed)/i.test(s)) {
          add('ERROR', 'BAD_POSITION', '<' + el.tagName.toLowerCase() + '> 使用了 position: absolute/fixed', el);
        }
        if (/object-fit\s*:/i.test(s)) {
          add('ERROR', 'HAS_OBJECT_FIT', '<' + el.tagName.toLowerCase() + '> 使用了 object-fit（微信会剥离）', el);
        }
        if (/display\s*:\s*(flex|grid)/i.test(s)) {
          add('WARN', 'HAS_FLEX', '<' + el.tagName.toLowerCase() + '> 使用 flex/grid，多栏建议改用 2 列 table', el);
        }
      });

      // 2. 表格检查
      article.querySelectorAll('table').forEach((tbl) => {
        const s = tbl.getAttribute('style') || '';
        if (/min-width\s*:\s*100%/i.test(s)) {
          add('ERROR', 'TABLE_MIN_WIDTH', '<table> 含 min-width: 100%，会导致 iOS WebKit 多栏错乱', tbl);
        }
        if (/table-layout\s*:\s*fixed/i.test(s) && tbl.querySelector('img')) {
          add('ERROR', 'TABLE_FIXED_IMG', '含图片的 <table> 不应设置 table-layout: fixed', tbl);
        }
        if (!/max-width\s*:/i.test(s)) {
          add('WARN', 'TABLE_NO_MAX_WIDTH', '<table> 缺少 max-width: 100%', tbl);
        }
      });

      article.querySelectorAll('tr').forEach((tr) => {
        const tds = Array.from(tr.children).filter((c) => c.tagName === 'TD');
        if (tds.length >= 2) {
          const ratios = [];
          tds.forEach((td) => {
            const txt = (td.textContent || '').replace(/\u00a0/g, '').trim();
            if (!txt && !td.querySelector('img, section, span')) {
              add('ERROR', 'EMPTY_TD', '检测到空 <td> 占位列，微信会把多列强制均分（如 33%|33%|33%）', td);
            }
            const img = td.querySelector('img');
            if (img && img.naturalWidth > 0 && img.naturalHeight > 0) {
              ratios.push({ img, ratio: img.naturalWidth / img.naturalHeight });
            }
          });
          if (ratios.length >= 2) {
            const base = ratios[0].ratio;
            for (let i = 1; i < ratios.length; i++) {
              const diff = Math.abs(ratios[i].ratio - base) / Math.max(base, ratios[i].ratio);
              if (diff > 0.03) {
                add('ERROR', 'IMG_RATIO_MISMATCH', '同排图片宽高比不一致，微信剥离 object-fit 后会一高一矮', ratios[i].img);
              }
            }
          }
        }
      });

      // 3. 图片规范与像素尺寸检查
      article.querySelectorAll('img').forEach((img) => {
        if (!img.parentElement || img.parentElement.tagName !== 'P') {
          add('ERROR', 'BARE_IMG', '<img> 未包裹在 <p style="margin:0;..."> 中，微信会自动加边距造成上方白缝', img);
        }
        if (img.complete && img.naturalWidth === 0) {
          add('ERROR', 'BROKEN_IMG', '图片加载失败：' + (img.getAttribute('alt') || img.src.slice(0, 40)), img);
        } else if (img.naturalWidth > 0) {
          const inMulti = img.closest('tr') && Array.from(img.closest('tr').children).filter((c) => c.tagName === 'TD').length >= 2;
          const minW = inMulti ? 400 : 680;
          if (img.naturalWidth < minW) {
            add('WARN', 'SMALL_IMG', '图片「' + (img.getAttribute('alt') || '未命名') + '」像素宽仅 ' + img.naturalWidth + 'px（' + (inMulti ? '双栏' : '全宽') + '建议 >= ' + minW + 'px）', img);
          }
        }
      });

      // 4. 在离屏 319px (真实手机 #js_content) 与 677px (真实PC) 沙盒中实测溢出与折行
      const sandboxHost = document.createElement('div');
      sandboxHost.style.cssText = 'position:fixed; left:-99999px; top:0; visibility:hidden; pointer-events:none;';
      document.body.appendChild(sandboxHost);

      const vpChecks = [
        { name: '319px 手机实测宽度', width: 319 },
        { name: '677px PC实测宽度', width: 677 }
      ];
      const layoutMetrics = {};

      for (const vp of vpChecks) {
        const box = document.createElement('div');
        box.style.width = vp.width + 'px';
        const simNode = buildSimulatedDom(article, vp.width, false);
        box.appendChild(simNode);
        sandboxHost.appendChild(box);

        const rootOverflow = simNode.scrollWidth - simNode.clientWidth;
        layoutMetrics[vp.width] = {
          clientWidth: simNode.clientWidth,
          scrollWidth: simNode.scrollWidth,
          overflowPx: rootOverflow
        };
        if (rootOverflow > 2) {
          add('ERROR', 'OVERFLOW_' + vp.width, vp.name + ' 出现横向溢出：scrollWidth=' + simNode.scrollWidth + 'px > clientWidth=' + simNode.clientWidth + 'px（多出 ' + rootOverflow + 'px）');
        }
        if (vp.width === 319) {
          simNode.querySelectorAll('*').forEach((el) => {
            const st = el.getAttribute('style') || '';
            if (/white-space\s*:\s*nowrap/i.test(st)) {
              const r = el.getBoundingClientRect();
              const pr = el.parentElement ? el.parentElement.getBoundingClientRect() : null;
              if (pr && r.width > pr.width + 2) {
                add('WARN', 'NOWRAP_CLIP_319', '319px 下 nowrap 文案「' + (el.textContent || '').trim().slice(0, 18) + '」宽 ' + Math.round(r.width) + 'px 超出父容器 ' + Math.round(pr.width) + 'px');
              }
            }
          });
        }
      }
      document.body.removeChild(sandboxHost);

      // 5. 剪贴板净度自检（验证导出 HTML 不含计算像素宽与 !important）
      const cleanHtml = getCleanArticleHtml();
      const leakedImportant = /!important/i.test(cleanHtml);
      if (leakedImportant) {
        add('WARN', 'CLIPBOARD_IMPORTANT', '导出剪贴板源码中检测到 !important，请清理源 HTML 样式');
      }

      // 统计与渲染报告 UI
      const errCount = results.filter((r) => r.level === 'ERROR').length;
      const warnCount = results.filter((r) => r.level === 'WARN').length;
      const infoCount = results.filter((r) => r.level === 'INFO').length;

      const summaryEl = document.getElementById('autoTestSummary');
      const pills = [];
      if (errCount === 0 && warnCount === 0) {
        pills.push('<span class="pill pill-pass">ALL PASS 全部体检通过</span>');
      } else {
        if (errCount > 0) pills.push('<span class="pill pill-err">ERROR ' + errCount + ' 项</span>');
        if (warnCount > 0) pills.push('<span class="pill pill-warn">WARN ' + warnCount + ' 项</span>');
      }
      if (infoCount > 0) pills.push('<span class="pill pill-info">INFO ' + infoCount + ' 项</span>');
      pills.push('<span style="font-size:12px; color:#475569; font-weight:500;">实测溢出: 319px(' + layoutMetrics[319].overflowPx + 'px) · 677px(' + layoutMetrics[677].overflowPx + 'px)</span>');
      summaryEl.innerHTML = pills.join(' ');

      const detailsEl = document.getElementById('autoTestDetails');
      detailsEl.innerHTML = '';
      if (results.length === 0) {
        const okDiv = document.createElement('div');
        okDiv.className = 'test-item PASS';
        okDiv.textContent = '✅ 静态白名单、多栏表格、图片尺寸比、319px 手机与 677px PC 布局、剪贴板源码全部校验通过！';
        detailsEl.appendChild(okDiv);
      } else {
        results.forEach((item) => {
          const row = document.createElement('div');
          row.className = 'test-item ' + item.level;
          const msgSpan = document.createElement('span');
          msgSpan.textContent = '[' + item.level + '] ' + item.code + '：' + item.message;
          row.appendChild(msgSpan);
          if (item.targetEl) {
            const locBtn = document.createElement('button');
            locBtn.className = 'btn-sm';
            locBtn.textContent = '定位';
            locBtn.onclick = () => highlightElement(item.targetEl);
            row.appendChild(locBtn);
          }
          detailsEl.appendChild(row);
        });
      }
      if (expandIfIssues && (errCount > 0 || warnCount > 0)) {
        detailsEl.classList.add('open');
        document.getElementById('detailToggleBtn').textContent = '收起报告';
      }

      // 供无头浏览器 / 自动化测试读取 JSON 结果
      document.getElementById('autoTestJson').textContent = JSON.stringify({
        errors: errCount,
        warnings: warnCount,
        infos: infoCount,
        metrics: layoutMetrics,
        findings: results.map(({ level, code, message }) => ({ level, code, message }))
      });
    }

    // ---------- 粘贴靶场实时检查 ----------
    document.getElementById('pasteTarget').addEventListener('paste', (e) => {
      const html = (e.clipboardData || window.clipboardData).getData('text/html') || '';
      const rawBox = document.getElementById('pasteRawHtml');
      const auditLine = document.getElementById('pasteAuditLine');
      rawBox.textContent = html ? html.slice(0, 6000) + (html.length > 6000 ? '\n... (已截断显示前 6000 字符)' : '') : '(剪贴板中未读取到 text/html)';
      const fixedPxMatches = html.match(/width:\s*\d+(?:\.\d+)?px\s*!important/gi) || [];
      const tablePxMatches = html.match(/<table[^>]*style="[^"]*width:\s*\d+(?:\.\d+)?px/gi) || [];
      if (fixedPxMatches.length > 0 || tablePxMatches.length > 0) {
        auditLine.innerHTML = '<strong style="color:#DC2626;">❌ 警告：检测到剪贴板 HTML 混入写死像素宽（!important px ' + fixedPxMatches.length + ' 处，table px ' + tablePxMatches.length + ' 处），粘贴后在手机端可能溢出！</strong>';
      } else if (html) {
        auditLine.innerHTML = '<strong style="color:#16A34A;">✅ 剪贴板源码干净：未发现写死的像素宽度与 !important，百分比自适应保留完整。</strong>';
      }
    });

    // ---------- 原生功能：单张复制、改字、复制全文、复制源码 ----------
    async function copySingleImage(btn, label) {
      const img = btn.closest('.photo-item').querySelector('img');
      try {
        const canvas = document.createElement('canvas');
        canvas.width = img.naturalWidth;
        canvas.height = img.naturalHeight;
        canvas.getContext('2d').drawImage(img, 0, 0);
        const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
        await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]);
        showToast('已复制「' + label + '」，到公众号按 Ctrl+V 即可上传');
      } catch (e) {
        showToast('请右键图片「复制图片」或直接从 images/ 文件夹拖入公众号');
      }
    }

    // ---------- 完整文字编辑组件（纯内联样式，兼容微信后台） ----------
    let savedEditRange = null;
    const edUndoStack = [];
    const edRedoStack = [];
    const textEditorBar = document.getElementById('textEditorBar');
    const edCursorInfo = document.getElementById('edCursorInfo');

    function edPushUndo() {
      const snap = article.innerHTML;
      if (edUndoStack.length === 0 || edUndoStack[edUndoStack.length - 1] !== snap) {
        edUndoStack.push(snap);
        if (edUndoStack.length > 40) edUndoStack.shift();
        edRedoStack.length = 0;
      }
    }

    function isNodeInArticle(node) {
      return node && (node === article || article.contains(node));
    }

    function saveSelectionIfInArticle() {
      if (article.getAttribute('contenteditable') !== 'true') return;
      const sel = window.getSelection();
      if (!sel || sel.rangeCount === 0) return;
      const r = sel.getRangeAt(0);
      if (isNodeInArticle(r.commonAncestorContainer)) {
        savedEditRange = r.cloneRange();
        syncEditorToolbarState();
      }
    }

    function restoreSavedSelection() {
      if (!savedEditRange) return null;
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(savedEditRange);
      return savedEditRange;
    }

    function getSelectedBlock(node) {
      let cur = node && node.nodeType === 3 ? node.parentElement : node;
      while (cur && cur !== article) {
        if (cur.tagName === 'P') return cur;
        if (cur.tagName === 'SECTION' && !cur.querySelector('p, section, table')) return cur;
        cur = cur.parentElement;
      }
      return null;
    }

    function syncEditorToolbarState() {
      if (!savedEditRange) return;
      const anchorEl = savedEditRange.startContainer.nodeType === 3
        ? savedEditRange.startContainer.parentElement
        : savedEditRange.startContainer;
      if (!anchorEl || !isNodeInArticle(anchorEl)) return;
      const cs = window.getComputedStyle(anchorEl);
      const px = Math.round(parseFloat(cs.fontSize)) + 'px';
      const fsSel = document.getElementById('edFontSize');
      if (fsSel) {
        const hasOpt = Array.from(fsSel.options).some((o) => o.value === px);
        if (hasOpt) fsSel.value = px;
      }
      const fw = parseInt(cs.fontWeight, 10);
      document.getElementById('edBtnBold').classList.toggle('active', cs.fontWeight === 'bold' || (!isNaN(fw) && fw >= 600));
      document.getElementById('edBtnItalic').classList.toggle('active', cs.fontStyle === 'italic');
      document.getElementById('edBtnUnderline').classList.toggle('active', cs.textDecorationLine.includes('underline'));
      document.getElementById('edBtnStrike').classList.toggle('active', cs.textDecorationLine.includes('line-through'));

      const blk = getSelectedBlock(anchorEl);
      const align = blk ? (blk.style.textAlign || window.getComputedStyle(blk).textAlign) : cs.textAlign;
      document.getElementById('edAlignLeft').classList.toggle('active', align === 'left' || align === 'start');
      document.getElementById('edAlignCenter').classList.toggle('active', align === 'center');
      document.getElementById('edAlignRight').classList.toggle('active', align === 'right');
      document.getElementById('edAlignJustify').classList.toggle('active', align === 'justify');

      edCursorInfo.textContent = '当前: ' + px + (blk ? ' · ' + blk.tagName.toLowerCase() : '');
    }

    function edSetInlineStyle(styleObj) {
      if (article.getAttribute('contenteditable') !== 'true') {
        showToast('请先点击「开启网页直接改字」');
        return;
      }
      const range = restoreSavedSelection();
      if (!range) {
        showToast('请先在推文中选中要设置的文字');
        return;
      }
      const applyProps = (el) => {
        Object.entries(styleObj).forEach(([k, v]) => {
          if (v === null || v === '') el.style[k] = '';
          else el.style[k] = v;
        });
      };

      if (range.collapsed) {
        const anchorEl = range.startContainer.nodeType === 3 ? range.startContainer.parentElement : range.startContainer;
        const blk = getSelectedBlock(anchorEl) || anchorEl;
        if (blk && blk !== article) {
          edPushUndo();
          applyProps(blk);
          syncEditorToolbarState();
          runWeChatAutoTest(false);
          showToast('已更新当前段落样式');
        }
        return;
      }

      edPushUndo();
      const commonEl = range.commonAncestorContainer.nodeType === 3
        ? range.commonAncestorContainer.parentElement
        : range.commonAncestorContainer;

      if (commonEl && commonEl.tagName === 'SPAN' && commonEl.textContent === range.toString() && isNodeInArticle(commonEl)) {
        applyProps(commonEl);
      } else {
        const span = document.createElement('span');
        applyProps(span);
        const frag = range.extractContents();
        span.appendChild(frag);
        range.insertNode(span);
        const newRange = document.createRange();
        newRange.selectNodeContents(span);
        const sel = window.getSelection();
        sel.removeAllRanges();
        sel.addRange(newRange);
        savedEditRange = newRange.cloneRange();
      }
      syncEditorToolbarState();
      runWeChatAutoTest(false);
    }

    function edToggleMark(kind) {
      if (article.getAttribute('contenteditable') !== 'true') return;
      const range = restoreSavedSelection();
      if (!range || range.collapsed) {
        showToast('请先选中需要加粗或修饰的文字');
        return;
      }
      const anchorEl = range.startContainer.nodeType === 3 ? range.startContainer.parentElement : range.startContainer;
      const cs = window.getComputedStyle(anchorEl);
      if (kind === 'bold') {
        const isBold = cs.fontWeight === 'bold' || parseInt(cs.fontWeight, 10) >= 600;
        edSetInlineStyle({ fontWeight: isBold ? '400' : '800' });
      } else if (kind === 'italic') {
        edSetInlineStyle({ fontStyle: cs.fontStyle === 'italic' ? 'normal' : 'italic' });
      } else if (kind === 'underline') {
        const hasU = cs.textDecorationLine.includes('underline');
        edSetInlineStyle({ textDecoration: hasU ? 'none' : 'underline' });
      } else if (kind === 'strike') {
        const hasS = cs.textDecorationLine.includes('line-through');
        edSetInlineStyle({ textDecoration: hasS ? 'none' : 'line-through' });
      }
    }

    function edSetFontSize(pxVal) {
      if (!pxVal) return;
      edSetInlineStyle({ fontSize: pxVal });
    }

    function edStepFontSize(delta) {
      if (!savedEditRange) {
        showToast('请先在推文中点击或选中文字');
        return;
      }
      const anchorEl = savedEditRange.startContainer.nodeType === 3 ? savedEditRange.startContainer.parentElement : savedEditRange.startContainer;
      const cur = Math.round(parseFloat(window.getComputedStyle(anchorEl).fontSize)) || 16;
      const next = Math.max(10, Math.min(60, cur + delta));
      edSetInlineStyle({ fontSize: next + 'px' });
    }

    function edSetColor(hex) {
      edSetInlineStyle({ color: hex });
    }

    function edSetHighlight(bg) {
      if (bg === 'transparent') {
        edSetInlineStyle({ backgroundColor: 'transparent', padding: '' });
      } else {
        edSetInlineStyle({ backgroundColor: bg, padding: '1px 4px', borderRadius: '3px' });
      }
    }

    function edSetBlockStyle(prop, val) {
      if (article.getAttribute('contenteditable') !== 'true') {
        showToast('请先点击「开启网页直接改字」');
        return;
      }
      const range = restoreSavedSelection();
      if (!range) {
        showToast('请先点击需要调整的段落');
        return;
      }
      const blk = getSelectedBlock(range.startContainer);
      if (!blk || blk === article) {
        showToast('未定位到可调整的段落');
        return;
      }
      edPushUndo();
      if (val) blk.style[prop] = val;
      syncEditorToolbarState();
      runWeChatAutoTest(false);
    }

    function edInsertParagraph() {
      if (article.getAttribute('contenteditable') !== 'true') return;
      edPushUndo();
      const range = restoreSavedSelection();
      const blk = range ? getSelectedBlock(range.startContainer) : null;
      const inheritedColor = blk ? window.getComputedStyle(blk).color : '#1E293B';
      const newP = document.createElement('p');
      newP.setAttribute('style', 'margin: 0 0 16px 0; font-size: 16px; line-height: 1.85; color: ' + inheritedColor + ';');
      newP.textContent = '请输入新段落内容...';
      if (blk && blk.parentNode && isNodeInArticle(blk)) {
        blk.parentNode.insertBefore(newP, blk.nextSibling);
      } else {
        article.appendChild(newP);
      }
      const r = document.createRange();
      r.selectNodeContents(newP);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(r);
      savedEditRange = r.cloneRange();
      syncEditorToolbarState();
      runWeChatAutoTest(false);
      showToast('已插入 16px 正文新段落');
    }

    function edClearFormatting() {
      if (article.getAttribute('contenteditable') !== 'true') return;
      const range = restoreSavedSelection();
      if (!range || range.collapsed) {
        showToast('请先选中需要清除样式的文字');
        return;
      }
      const txt = range.toString();
      if (!txt) {
        showToast('请先选中需要清除样式的文字');
        return;
      }
      edPushUndo();
      let commonEl = range.commonAncestorContainer.nodeType === 3
        ? range.commonAncestorContainer.parentElement
        : range.commonAncestorContainer;
      while (
        commonEl &&
        commonEl.parentElement &&
        isNodeInArticle(commonEl.parentElement) &&
        /^(SPAN|STRONG|B|EM|I|U|S|FONT)$/.test(commonEl.parentElement.tagName) &&
        commonEl.parentElement.textContent === txt
      ) {
        commonEl = commonEl.parentElement;
      }

      const tn = document.createTextNode(txt);
      if (
        commonEl &&
        isNodeInArticle(commonEl) &&
        /^(SPAN|STRONG|B|EM|I|U|S|FONT)$/.test(commonEl.tagName) &&
        commonEl.textContent === txt
      ) {
        commonEl.parentNode.replaceChild(tn, commonEl);
      } else {
        const frag = range.extractContents();
        range.insertNode(tn);
        if (tn.parentElement && /^(SPAN|STRONG|B|EM|I|U|S|FONT)$/.test(tn.parentElement.tagName)) {
          const inlineAncestor = tn.parentElement;
          if (inlineAncestor.textContent === txt && inlineAncestor.parentNode) {
            inlineAncestor.parentNode.replaceChild(tn, inlineAncestor);
          }
        }
        void frag;
      }

      const r = document.createRange();
      r.selectNodeContents(tn);
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(r);
      savedEditRange = r.cloneRange();
      syncEditorToolbarState();
      runWeChatAutoTest(false);
      showToast('已清除选中文字内联格式');
    }

    function edUndoRedo(cmd) {
      if (article.getAttribute('contenteditable') !== 'true') return;
      if (cmd === 'undo' && edUndoStack.length > 0) {
        edRedoStack.push(article.innerHTML);
        article.innerHTML = edUndoStack.pop();
        initPlaceholderSlots();
        article.querySelectorAll('[data-wx-placeholder], [data-wx-replaced]').forEach((slotEl) => {
          slotEl.setAttribute('contenteditable', 'false');
        });
        runWeChatAutoTest(false);
        showToast('已撤销上一步排版修改');
        return;
      }
      if (cmd === 'redo' && edRedoStack.length > 0) {
        edUndoStack.push(article.innerHTML);
        article.innerHTML = edRedoStack.pop();
        initPlaceholderSlots();
        article.querySelectorAll('[data-wx-placeholder], [data-wx-replaced]').forEach((slotEl) => {
          slotEl.setAttribute('contenteditable', 'false');
        });
        runWeChatAutoTest(false);
        showToast('已重做上一步排版修改');
        return;
      }
      article.focus();
      try {
        document.execCommand(cmd, false, null);
      } catch (e) {}
      saveSelectionIfInArticle();
    }

    document.addEventListener('selectionchange', saveSelectionIfInArticle);

    function toggleEdit() {
      if (wxSanitizeOn) toggleWxSanitize();
      const btn = document.getElementById('editBtn');
      const isEditing = article.getAttribute('contenteditable') === 'true';
      const nextEdit = !isEditing;
      article.setAttribute('contenteditable', nextEdit ? 'true' : 'false');
      article.querySelectorAll('[data-wx-placeholder], [data-wx-replaced]').forEach((slotEl) => {
        if (nextEdit) slotEl.setAttribute('contenteditable', 'false');
        else slotEl.removeAttribute('contenteditable');
      });
      textEditorBar.classList.toggle('open', nextEdit);
      btn.textContent = nextEdit ? '完成改字（点击退出）' : '开启网页直接改字';
      btn.classList.toggle('btn-active', nextEdit);
      btn.classList.toggle('btn-secondary', !nextEdit);
      if (!nextEdit) runWeChatAutoTest(false);
      showToast(nextEdit ? '已开启文字编辑组件，选中文字或点击段落即可排版' : '已退出编辑并刷新体检');
    }

    async function copyRichText() {
      const wasEditable = article.getAttribute('contenteditable') === 'true';
      if (wasEditable) article.setAttribute('contenteditable', 'false');
      const cleanHtml = getCleanArticleHtml();
      try {
        await navigator.clipboard.write([
          new ClipboardItem({
            'text/html': new Blob([cleanHtml], { type: 'text/html' }),
            'text/plain': new Blob([article.innerText], { type: 'text/plain' }),
          }),
        ]);
        showToast('✅ 已用干净源码写入剪贴板！请到公众号编辑器 Ctrl+V 粘贴');
      } catch (e) {
        try {
          const range = document.createRange();
          range.selectNode(article);
          const sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(range);
          if (!document.execCommand('copy')) throw new Error('execCommand copy failed');
          sel.removeAllRanges();
          showToast('⚠️ 已用兼容模式复制（若出现留白请改用 Chrome/Edge 或粘贴靶场检查）');
        } catch (err) {
          showToast('复制失败，请手动选中推文区域后 Ctrl+C 复制');
        }
      } finally {
        if (wasEditable) article.setAttribute('contenteditable', 'true');
      }
    }

    async function copyHtmlSource() {
      try {
        await navigator.clipboard.writeText(getCleanArticleHtml());
        showToast('已复制干净 HTML 内联样式源码');
      } catch (e) {
        showToast('复制源码失败，请直接打开 wechat_fragment.html');
      }
    }

    // ---------- 导出可分享自包含 HTML 与 ZIP（含独立图片文件夹） ----------
    function buildSavedWorkbenchHtmlString() {
      const wasEditable = article.getAttribute('contenteditable') === 'true';
      if (wasEditable) toggleEdit();
      const wasSanitize = wxSanitizeOn;
      if (wasSanitize) toggleWxSanitize();
      closeSlotPopover();

      const savedOrig = {};
      slotOriginalState.forEach((v, k) => { savedOrig[k] = v; });
      const savedIns = {};
      insertedSlotImages.forEach((v, k) => {
        savedIns[k] = { label: v.label, fileName: v.fileName, width: v.width, height: v.height };
      });
      const stateEl = document.getElementById('savedSlotStateJson');
      const prevStateText = stateEl.textContent;
      stateEl.textContent = JSON.stringify({ originals: savedOrig, inserted: savedIns }).replace(/<\//g, '<\\/');

      const docClone = document.documentElement.cloneNode(true);
      const cloneSim = docClone.querySelector('#wxSimStage');
      if (cloneSim) { cloneSim.innerHTML = ''; cloneSim.classList.remove('active'); }
      const clonePaste = docClone.querySelector('#pasteTarget');
      if (clonePaste) clonePaste.textContent = '点这里，然后按 Ctrl+V 粘贴刚复制的推文...';
      const cloneRaw = docClone.querySelector('#pasteRawHtml');
      if (cloneRaw) cloneRaw.textContent = '粘贴后这里会显示浏览器实际写入剪贴板的 HTML 片段及像素固化检查结果。';
      const cloneToast = docClone.querySelector('#toast');
      if (cloneToast) { cloneToast.style.display = 'none'; cloneToast.textContent = ''; }
      const clonePop = docClone.querySelector('#slotActionPop');
      if (clonePop) clonePop.classList.remove('open');
      docClone.querySelectorAll('[data-dynamic-slot="1"]').forEach((n) => n.remove());
      const cloneArt = docClone.querySelector('#__ROOT_ID__');
      if (cloneArt) {
        cloneArt.classList.remove('vp-desktop677', 'vp-desktop620', 'vp-mobile345', 'vp-mobile319', 'wx-flash-highlight');
        cloneArt.removeAttribute('contenteditable');
      }
      stateEl.textContent = prevStateText;

      if (wasSanitize) toggleWxSanitize();
      if (wasEditable) toggleEdit();
      return '<!DOCTYPE html>\n' + docClone.outerHTML;
    }

    function triggerDownloadBlob(blob, filename) {
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      setTimeout(() => URL.revokeObjectURL(url), 4000);
    }

    function exportSavedWorkbenchHtml() {
      const htmlStr = buildSavedWorkbenchHtmlString();
      const blob = new Blob([htmlStr], { type: 'text/html;charset=utf-8' });
      triggerDownloadBlob(blob, '推文可编辑分享版.html');
      showToast('✅ 已导出单文件「推文可编辑分享版.html」（含全部已插图片与文字改动）');
    }

    function dataUrlToBytes(dataUrl) {
      const m = /^data:([^;]+);base64,(.*)$/i.exec(dataUrl);
      if (!m) return null;
      const mime = m[1].toLowerCase();
      const ext = mime.includes('png') ? 'png' : (mime.includes('gif') ? 'gif' : (mime.includes('webp') ? 'webp' : 'jpg'));
      const bin = atob(m[2]);
      const arr = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
      return { bytes: arr, ext };
    }

    function crc32Bytes(buf) {
      let crc = 0xFFFFFFFF;
      for (let i = 0; i < buf.length; i++) {
        crc ^= buf[i];
        for (let j = 0; j < 8; j++) {
          crc = (crc >>> 1) ^ (crc & 1 ? 0xEDB88320 : 0);
        }
      }
      return (crc ^ 0xFFFFFFFF) >>> 0;
    }

    function buildStoreZipBlob(entries) {
      const enc = new TextEncoder();
      const parts = [];
      const central = [];
      let offset = 0;
      for (const entry of entries) {
        const nameBytes = enc.encode(entry.name);
        const data = entry.data instanceof Uint8Array ? entry.data : enc.encode(entry.data);
        const crc = crc32Bytes(data);

        const lh = new Uint8Array(30 + nameBytes.length);
        const lhv = new DataView(lh.buffer);
        lhv.setUint32(0, 0x04034b50, true);
        lhv.setUint16(4, 20, true);
        lhv.setUint16(6, 0x0800, true); // UTF-8 filename flag
        lhv.setUint16(8, 0, true);      // STORE
        lhv.setUint16(10, 0, true);
        lhv.setUint16(12, 0, true);
        lhv.setUint32(14, crc, true);
        lhv.setUint32(18, data.length, true);
        lhv.setUint32(22, data.length, true);
        lhv.setUint16(26, nameBytes.length, true);
        lhv.setUint16(28, 0, true);
        lh.set(nameBytes, 30);

        parts.push(lh, data);

        const ch = new Uint8Array(46 + nameBytes.length);
        const chv = new DataView(ch.buffer);
        chv.setUint32(0, 0x02014b50, true);
        chv.setUint16(4, 20, true);
        chv.setUint16(6, 20, true);
        chv.setUint16(8, 0x0800, true);
        chv.setUint16(10, 0, true);
        chv.setUint16(12, 0, true);
        chv.setUint16(14, 0, true);
        chv.setUint32(16, crc, true);
        chv.setUint32(20, data.length, true);
        chv.setUint32(24, data.length, true);
        chv.setUint16(28, nameBytes.length, true);
        chv.setUint16(30, 0, true);
        chv.setUint16(32, 0, true);
        chv.setUint16(34, 0, true);
        chv.setUint16(36, 0, true);
        chv.setUint32(38, 0, true);
        chv.setUint32(42, offset, true);
        ch.set(nameBytes, 46);

        central.push(ch);
        offset += lh.length + data.length;
      }

      const centralSize = central.reduce((s, c) => s + c.length, 0);
      const eocd = new Uint8Array(22);
      const ev = new DataView(eocd.buffer);
      ev.setUint32(0, 0x06054b50, true);
      ev.setUint16(4, 0, true);
      ev.setUint16(6, 0, true);
      ev.setUint16(8, entries.length, true);
      ev.setUint16(10, entries.length, true);
      ev.setUint32(12, centralSize, true);
      ev.setUint32(16, offset, true);
      ev.setUint16(20, 0, true);

      return new Blob([...parts, ...central, eocd], { type: 'application/zip' });
    }

    function exportShareZip() {
      const workbenchHtml = buildSavedWorkbenchHtmlString();
      const cleanBase64Html = getCleanArticleHtml();
      const parsedDoc = new DOMParser().parseFromString('<div id="__zipWrap">' + cleanBase64Html + '</div>', 'text/html');
      const docWrap = parsedDoc.getElementById('__zipWrap');

      const zipEntries = [];
      const seenImages = new Map();
      let imgSeq = 0;

      docWrap.querySelectorAll('img').forEach((img) => {
        const src = img.getAttribute('src') || '';
        if (src.startsWith('data:')) {
          if (seenImages.has(src)) {
            img.setAttribute('src', seenImages.get(src));
            return;
          }
          const decoded = dataUrlToBytes(src);
          if (decoded) {
            imgSeq += 1;
            const rawAlt = (img.getAttribute('alt') || ('image_' + imgSeq))
              .replace(/[\\/:*?"<>|\s]+/g, '_')
              .replace(/^_+|_+$/g, '')
              .slice(0, 24) || ('image_' + imgSeq);
            const fname = String(imgSeq).padStart(2, '0') + '_' + rawAlt + '.' + decoded.ext;
            const relPath = './images/' + fname;
            seenImages.set(src, relPath);
            img.setAttribute('src', relPath);
            zipEntries.push({ name: 'images/' + fname, data: decoded.bytes });
          }
        }
      });

      const fragmentWithRelImgs = docWrap.innerHTML;
      const standaloneHtml =
        '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="UTF-8" />\n' +
        '<meta name="viewport" content="width=device-width, initial-scale=1.0" />\n' +
        '<title>' + document.title + '</title>\n</head>\n' +
        '<body style="margin: 0; padding: 16px 8px; background-color: #F4F4F4;">\n' +
        cleanBase64Html +
        '\n</body>\n</html>\n';

      const readmeTxt =
        '【推文分享包使用说明】\n' +
        '1. 推文可编辑分享版（index.html）：用电脑浏览器双击打开，已包含全部文字与照片；点顶部「一键复制推文」即可直接 Ctrl+V 粘贴到微信公众号、秀米、135编辑器等排版软件。\n' +
        '2. 推文纯正文_含图预览.html：不含工作台按钮，可直接用浏览器打开全选复制。\n' +
        '3. images/ 文件夹 + wechat_fragment.html：如果目标排版软件拦截批量 Base64 粘贴，可直接从 images/ 文件夹把对应照片拖入编辑器。\n';

      zipEntries.unshift(
        { name: '使用说明.txt', data: readmeTxt },
        { name: 'index.html', data: workbenchHtml },
        { name: 'wechat_fragment.html', data: fragmentWithRelImgs },
        { name: '推文纯正文_含图预览.html', data: standaloneHtml }
      );

      const zipBlob = buildStoreZipBlob(zipEntries);
      triggerDownloadBlob(zipBlob, '推文完整分享包_含源码与图片.zip');
      showToast('📦 已打包导出（含 ' + imgSeq + ' 张高清图片 + 工作台 + 纯正文HTML）');
    }

    // ---------- 占位符点击/拖拽直接插图 ----------
    const slotOriginalState = new Map();
    const insertedSlotImages = new Map();
    const boundSlotNodes = new WeakSet();
    let activeSlotEl = null;
    const slotFileInput = document.getElementById('slotFileInput');
    const slotActionPop = document.getElementById('slotActionPop');

    function closeSlotPopover() {
      slotActionPop.classList.remove('open');
    }

    function openSlotPopover(slotEl, clientX, clientY) {
      activeSlotEl = slotEl;
      const rect = slotEl.getBoundingClientRect();
      const top = Math.max(56, Math.min(window.innerHeight - 52, (clientY || rect.top + 16)));
      const left = Math.max(12, Math.min(window.innerWidth - 230, (clientX || rect.left + 12) - 80));
      slotActionPop.style.top = top + 'px';
      slotActionPop.style.left = left + 'px';
      slotActionPop.classList.add('open');
    }

    function popReplaceSlot() {
      closeSlotPopover();
      if (activeSlotEl) {
        slotFileInput.value = '';
        slotFileInput.click();
      }
    }

    function popRestoreSlot() {
      closeSlotPopover();
      if (activeSlotEl) restoreSlot(activeSlotEl);
    }

    function fileToOptimizedDataUrl(file, overlayOpts) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onerror = () => reject(new Error('文件读取失败'));
        reader.onload = () => {
          const rawUrl = reader.result;
          const img = new Image();
          img.onerror = () => reject(new Error('图片解码失败'));
          img.onload = () => {
            const maxW = 1200;
            const hasOverlay = overlayOpts && (overlayOpts.hasBrackets || overlayOpts.subtitle);
            const needResize = hasOverlay || img.naturalWidth > maxW || file.size > 1.5 * 1024 * 1024;
            if (!needResize) {
              resolve({ dataUrl: rawUrl, width: img.naturalWidth, height: img.naturalHeight });
              return;
            }
            const scale = Math.min(1, maxW / img.naturalWidth);
            const w = Math.max(1, Math.round(img.naturalWidth * scale));
            const h = Math.max(1, Math.round(img.naturalHeight * scale));
            const canvas = document.createElement('canvas');
            canvas.width = w;
            canvas.height = h;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(img, 0, 0, w, h);

            // 若当前框带录像取景角标或底部字幕，直接无黑边合成到画面上
            if (overlayOpts && overlayOpts.subtitle) {
              const barH = Math.max(36, Math.round(h * 0.13));
              ctx.fillStyle = 'rgba(0, 0, 0, 0.56)';
              ctx.fillRect(0, h - barH, w, barH);
              const fontSize = Math.max(15, Math.round(barH * 0.44));
              ctx.font = '600 ' + fontSize + 'px -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif';
              ctx.fillStyle = '#FFFFFF';
              ctx.textAlign = 'center';
              ctx.textBaseline = 'middle';
              ctx.fillText(overlayOpts.subtitle, w / 2, h - barH / 2, w * 0.82);
            }
            if (overlayOpts && overlayOpts.hasBrackets) {
              const inset = Math.max(10, Math.round(w * (overlayOpts.isMulti ? 0.038 : 0.025)));
              const arm = Math.max(18, Math.round(w * (overlayOpts.isMulti ? 0.08 : 0.048)));
              const lw = Math.max(3, Math.round(w * (overlayOpts.isMulti ? 0.008 : 0.0045)));
              ctx.strokeStyle = 'rgba(255, 255, 255, 0.92)';
              ctx.lineWidth = lw;
              ctx.lineCap = 'square';
              const drawCorner = (cx, cy, dx, dy) => {
                ctx.beginPath();
                ctx.moveTo(cx + dx * arm, cy);
                ctx.lineTo(cx, cy);
                ctx.lineTo(cx, cy + dy * arm);
                ctx.stroke();
              };
              drawCorner(inset, inset, 1, 1);
              drawCorner(w - inset, inset, -1, 1);
              drawCorner(inset, h - inset, 1, -1);
              drawCorner(w - inset, h - inset, -1, -1);
            }

            const outMime = !hasOverlay && file.type === 'image/png' && file.size <= 1.2 * 1024 * 1024 ? 'image/png' : 'image/jpeg';
            resolve({ dataUrl: canvas.toDataURL(outMime, 0.91), width: w, height: h });
          };
          img.src = rawUrl;
        };
        reader.readAsDataURL(file);
      });
    }

    function refreshDynamicPhotoDrawer() {
      const grid = document.querySelector('#photoDrawer .photo-grid');
      if (!grid) return;
      grid.querySelectorAll('[data-dynamic-slot="1"]').forEach((n) => n.remove());
      insertedSlotImages.forEach((entry, slotId) => {
        const item = document.createElement('div');
        item.className = 'photo-item';
        item.setAttribute('data-dynamic-slot', '1');
        item.innerHTML =
          '<img src="' + entry.dataUrl + '" alt="' + entry.label.replace(/"/g, '&quot;') + '" />' +
          '<div class="photo-meta">' +
          '<div class="photo-file">' + entry.label + '（' + entry.fileName + '）</div>' +
          '<button class="btn btn-mini" onclick="copySingleImage(this, \'' + entry.label.replace(/'/g, "\\'") + '\')">复制此图</button>' +
          '</div>';
        grid.appendChild(item);
      });
    }

    function getSlotViewfinderContext(slotEl) {
      const prev = slotEl.previousElementSibling;
      const next = slotEl.nextElementSibling;
      const hasCornerStrips = Boolean(
        (prev && prev.querySelector('span[style*="border-top"]')) ||
        (next && next.querySelector('span[style*="border-bottom"]'))
      );
      const subP = next ? next.querySelector('p') : null;
      const subtitle = subP ? (subP.textContent || '').trim() : '';
      const inTr = slotEl.closest('tr');
      const isMulti = Boolean(inTr && Array.from(inTr.children).filter((c) => c.tagName === 'TD').length >= 2);
      return { prev, next, hasBrackets: hasCornerStrips, subtitle, isMulti };
    }

    async function applyFileToSlot(slotEl, file) {
      if (!file || !file.type.startsWith('image/')) {
        showToast('请选择图片文件（JPG / PNG / WebP）');
        return;
      }
      const slotId = slotEl.getAttribute('data-wx-slot-id');
      const state = slotOriginalState.get(slotId);
      const label = state ? state.label : '插入照片';
      const vfCtx = getSlotViewfinderContext(slotEl);
      try {
        const { dataUrl, width, height } = await fileToOptimizedDataUrl(file, vfCtx);
        if (state && /dashed/i.test(state.origBorder)) {
          slotEl.style.border = 'none';
        }
        slotEl.style.padding = '0';
        slotEl.style.backgroundColor = 'transparent';
        if (vfCtx.prev && vfCtx.prev.querySelector('span[style*="border-top"]')) {
          vfCtx.prev.setAttribute('data-wx-hidden-strip', '1');
          vfCtx.prev.style.display = 'none';
        }
        if (vfCtx.next && (vfCtx.next.querySelector('span[style*="border-bottom"]') || vfCtx.subtitle)) {
          vfCtx.next.setAttribute('data-wx-hidden-strip', '1');
          vfCtx.next.style.display = 'none';
        }
        slotEl.innerHTML =
          '<p style="margin: 0; padding: 0; line-height: 0; font-size: 0;">' +
          '<img src="' + dataUrl + '" alt="' + label.replace(/"/g, '&quot;') + '" width="100%" style="width: 100%; max-width: 100%; height: auto; display: block; margin: 0;" />' +
          '</p>';
        slotEl.removeAttribute('data-wx-placeholder');
        slotEl.setAttribute('data-wx-replaced', '1');
        slotEl.setAttribute('title', '已插入：' + file.name + '（点击可更换或恢复占位框）');

        insertedSlotImages.set(slotId, { dataUrl, label, fileName: file.name, width, height });
        refreshDynamicPhotoDrawer();
        if (wxSanitizeOn) renderWxSimulation();
        requestAnimationFrame(() => runWeChatAutoTest(false));
        showToast('✅ 已插入「' + label + '」(' + width + '×' + height + ')');
      } catch (err) {
        showToast('图片插入失败：' + (err && err.message ? err.message : '未知错误'));
      }
    }

    function restoreSlot(slotEl) {
      const slotId = slotEl.getAttribute('data-wx-slot-id');
      const state = slotOriginalState.get(slotId);
      if (!state) return;
      slotEl.setAttribute('style', state.origStyle);
      slotEl.innerHTML = state.origHtml;
      if (slotEl.previousElementSibling && slotEl.previousElementSibling.hasAttribute('data-wx-hidden-strip')) {
        slotEl.previousElementSibling.style.display = '';
        slotEl.previousElementSibling.removeAttribute('data-wx-hidden-strip');
      }
      if (slotEl.nextElementSibling && slotEl.nextElementSibling.hasAttribute('data-wx-hidden-strip')) {
        slotEl.nextElementSibling.style.display = '';
        slotEl.nextElementSibling.removeAttribute('data-wx-hidden-strip');
      }
      slotEl.removeAttribute('data-wx-replaced');
      slotEl.setAttribute('data-wx-placeholder', '1');
      slotEl.setAttribute('title', '点击选择本地图片插入（支持直接拖入图片）');
      insertedSlotImages.delete(slotId);
      refreshDynamicPhotoDrawer();
      if (wxSanitizeOn) renderWxSimulation();
      requestAnimationFrame(() => runWeChatAutoTest(false));
      showToast('已恢复「' + state.label + '」占位框');
    }

    function bindSlotEvents(sec) {
      if (boundSlotNodes.has(sec)) return;
      boundSlotNodes.add(sec);
      sec.addEventListener('click', (e) => {
        if (article.getAttribute('contenteditable') === 'true') return;
        e.stopPropagation();
        if (sec.getAttribute('data-wx-replaced') === '1') {
          openSlotPopover(sec, e.clientX, e.clientY);
        } else {
          closeSlotPopover();
          activeSlotEl = sec;
          slotFileInput.value = '';
          slotFileInput.click();
        }
      });

      sec.addEventListener('dragover', (e) => {
        if (article.getAttribute('contenteditable') === 'true') return;
        e.preventDefault();
        sec.classList.add('wx-drag-over');
      });
      sec.addEventListener('dragleave', () => {
        sec.classList.remove('wx-drag-over');
      });
      sec.addEventListener('drop', (e) => {
        sec.classList.remove('wx-drag-over');
        if (article.getAttribute('contenteditable') === 'true') return;
        e.preventDefault();
        e.stopPropagation();
        const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
        if (f) applyFileToSlot(sec, f);
      });
    }

    function initPlaceholderSlots() {
      // 若从「导出分享HTML」打开，先恢复保存的占位框初始态
      const savedStateEl = document.getElementById('savedSlotStateJson');
      if (savedStateEl && savedStateEl.textContent.trim() && savedStateEl.textContent.trim() !== '{}') {
        try {
          const parsed = JSON.parse(savedStateEl.textContent);
          if (parsed && parsed.originals) {
            Object.entries(parsed.originals).forEach(([k, v]) => slotOriginalState.set(k, v));
          }
          if (parsed && parsed.inserted) {
            Object.entries(parsed.inserted).forEach(([k, meta]) => {
              const slotEl = article.querySelector('[data-wx-slot-id="' + k + '"]');
              const imgEl = slotEl ? slotEl.querySelector('img') : null;
              if (imgEl && imgEl.src) {
                insertedSlotImages.set(k, {
                  dataUrl: imgEl.src,
                  label: meta.label || '插入照片',
                  fileName: meta.fileName || 'photo.jpg',
                  width: meta.width || 0,
                  height: meta.height || 0
                });
              }
            });
          }
        } catch (e) {}
      }

      let idx = 0;
      article.querySelectorAll('section').forEach((sec) => {
        if (sec.hasAttribute('data-wx-slot-id')) {
          bindSlotEvents(sec);
          return;
        }
        if (sec.querySelector('section')) return;
        const txt = (sec.textContent || '').trim();
        const styleAttr = sec.getAttribute('style') || '';
        const hasImgIcon = txt.includes('🖼️');
        const isDashedPhoto = /dashed/i.test(styleAttr) && /(照片|配图|合影|图)/.test(txt);
        if (!hasImgIcon && !isDashedPhoto) return;

        idx += 1;
        const slotId = 'wx-slot-' + idx;
        const cleanLabel = txt.replace(/🖼️/g, '').trim() || ('配图 ' + idx);
        slotOriginalState.set(slotId, {
          label: cleanLabel,
          origStyle: styleAttr,
          origBorder: sec.style.border || styleAttr,
          origHtml: sec.innerHTML
        });

        sec.setAttribute('data-wx-slot-id', slotId);
        sec.setAttribute('data-wx-placeholder', '1');
        sec.setAttribute('title', '点击选择本地图片插入（支持直接拖入图片）');
        bindSlotEvents(sec);
      });
      refreshDynamicPhotoDrawer();
    }

    slotFileInput.addEventListener('change', (e) => {
      const f = e.target.files && e.target.files[0];
      if (f && activeSlotEl) applyFileToSlot(activeSlotEl, f);
    });

    document.addEventListener('click', (e) => {
      if (slotActionPop.classList.contains('open') && !slotActionPop.contains(e.target)) {
        closeSlotPopover();
      }
    });

    initPlaceholderSlots();

    // 初始化默认视口与图片加载完成后的自动体检
    setViewport('desktop677');
    window.addEventListener('load', () => runWeChatAutoTest(true));
    if (document.readyState === 'complete') {
      runWeChatAutoTest(true);
    }
  </script>
</body>
</html>
"""


def build_workbench(
    project_dir: Path,
    title: str = "微信公众号可编辑推文预览",
    auto_test: bool = True,
    strict_test: bool = False,
) -> tuple[Path, int]:
    frag_path = project_dir / "wechat_fragment.html"
    if not frag_path.exists():
        raise FileNotFoundError(f"Missing {frag_path}")

    fragment = frag_path.read_text(encoding="utf-8")

    # Find root element id if present, fallback to wrapping
    id_match = re.search(r'<section[^>]*\sid=["\']([^"\']+)["\']', fragment)
    root_id = id_match.group(1) if id_match else "wechat-article-root"
    if not id_match:
        fragment = f'<section id="{root_id}">\n{fragment}\n</section>'

    def embed_base64(match: re.Match) -> str:
        rel_path = match.group(1)
        img_path = (project_dir / rel_path).resolve()
        if not img_path.exists():
            return match.group(0)
        return f'src="{to_data_uri(img_path)}"'

    fragment_b64 = re.sub(r'src="(\.?/?images/[^"]+)"', embed_base64, fragment)

    images_dir = project_dir / "images"
    photo_cards = []
    if images_dir.exists():
        for p in sorted(images_dir.iterdir()):
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
                data_uri = to_data_uri(p)
                photo_cards.append(
                    f"""      <div class="photo-item">
        <img src="{data_uri}" alt="{html_lib.escape(p.name)}" />
        <div class="photo-meta">
          <div class="photo-file">{html_lib.escape(p.name)}</div>
          <button class="btn btn-mini" onclick="copySingleImage(this, '{html_lib.escape(p.name)}')">复制此图</button>
        </div>
      </div>"""
                )

    photo_grid = "\n".join(photo_cards)

    html = (
        WORKBENCH_TEMPLATE
        .replace("__WORKBENCH_TITLE__", html_lib.escape(title))
        .replace("__ROOT_ID__", root_id)
        .replace("__PHOTO_GRID__", photo_grid)
        .replace("__FRAGMENT_HTML__", fragment_b64)
    )

    out_path = project_dir / "index.html"
    out_path.write_text(html, encoding="utf-8")

    exit_code = 0
    if auto_test:
        findings, stats = audit_fragment(project_dir)
        print("=" * 60)
        print(f"[AUTO-TEST] 微信公众号自动体检: {project_dir}")
        print(f"统计: 表格 {stats.get('tables', 0)} 个 | 图片 {stats.get('images', 0)} 张 ({stats.get('total_image_mb', 0)} MB)")
        print(f"结果: ERROR {stats.get('errors', 0)} | WARN {stats.get('warnings', 0)} | INFO {stats.get('infos', 0)}")
        for f in findings:
            loc = f" (L{f.line})" if f.line else ""
            print(f"[{f.level}] {f.code}{loc}: {f.message}")
        print("=" * 60)
        if stats.get("errors", 0) > 0 or (strict_test and stats.get("warnings", 0) > 0):
            exit_code = 1

    return out_path, exit_code


def main() -> int:
    parser = argparse.ArgumentParser(description="Build WeChat article preview, simulator & auto-test workbench.")
    parser.add_argument("--dir", required=True, help="Project folder containing wechat_fragment.html and images/")
    parser.add_argument("--title", default="微信公众号可编辑推文预览", help="Browser page title")
    parser.add_argument("--no-test", action="store_true", help="Skip automatic WeChat compatibility audit after build")
    parser.add_argument("--strict", action="store_true", help="Return non-zero exit code on WARN as well as ERROR")
    args = parser.parse_args()

    out, exit_code = build_workbench(
        Path(args.dir),
        title=args.title,
        auto_test=not args.no_test,
        strict_test=args.strict,
    )
    print(f"Generated {out}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
