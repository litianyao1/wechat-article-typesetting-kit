---
name: wechat-article-typesetting
description: >-
  End-to-end WeChat Official Account (微信公众号) typesetting workflow: multi-style & palette exploration,
  design mockup / Word (.docx) conversion to inline-CSS HTML, asset normalization, a built-in WeChat
  MP simulator & copy workbench (with 319px/677px preview, sanitizer simulation, dark mode preview,
  and paste sandbox), and automated pre-flight testing. Use when the user asks to design or format a
  WeChat article, explore styles/palettes, fix WeChat MP editor paste bugs (execCommand pixel-baking,
  disappearing images, table gap stretching, image shrink/top white gap, or mobile 319px/345px
  wrapping), or run automated WeChat compatibility checks.
---

# 微信公众号推文排版工作流 (WeChat Article Typesetting)

将设计长图、Word (`.docx`) 稿件或文字稿，经过**风格定调 → 素材预处理 → 微信兼容编码 → 仿真自检工作台**，输出可直接粘贴进微信公众号后台继续编辑、兼顾电脑端（`677px`）与手机端（`319px`）及深浅色模式的推文。

- 避坑原理与实机踩坑手册：[微信公众号排版避坑手册](./references/wechat_pitfalls.md)
- 在线抄色网站与动态配色参考库：[多场景配色与在线选色指南](./references/color_palettes.md)
- 自动体检 CLI 工具：[test_wechat_article.py](./scripts/test_wechat_article.py)
- 仿真工作台生成器（内置自动测试）：[build_wechat_workbench.py](./scripts/build_wechat_workbench.py)

---

## 核心步骤

### 1. 读取输入素材与设计定调（先对齐审美再写全篇）
- **超长设计图**：若原图高度极大（如 >1500px），**严禁直接看整图缩略图臆测文字**，必须先按 `~950px` 高度（保留 `80px` 重叠）切片后逐张读取，并采样精确色值。若用户发来的聊天压缩图宽度过窄（如 40px 宽），明确告知原因并请对方提供原图路径或分段截图。
- **Word (`.docx`) 稿件**：`.docx` 本质是 ZIP 压缩包，直接解压读取 `word/document.xml` 与 `word/_rels/document.xml.rels` 获取精准图文顺序，提取 `word/media/*` 全部图片到项目 `images/` 目录。
- **文本差异核对**：若同时存在参考图与 Word 稿，优先按用户指定版本排版，并显式向用户列出部门、地名、数据等不一致之处。
- **动态选色与多方案定调（不要把配色写死）**：
  1. 选色优先级：**① 封面/海报图吸色** → **② 用户从在线配色站（Color Hunt / Happy Hues / Realtime Colors / Coolors / Adobe Color / 中国色）选色或按主题实时搭配** → **③ 参考 [color_palettes.md](./references/color_palettes.md) 中的 17 套色盘自由变通**；
  2. 当视觉方向未定或用户想挑风格时，先产出轻量 `style_references.html`（提供 3 套色系与模块形式明显拉开的候选样例供拍板，例如杂志风 vs 极简风 vs 暖调气泡风）；
  3. 版式设计三原则：**统一 1 主色 + 1 强调色（60-30-10 法则）**、**同信息不重复堆叠**、**压缩卡片头部与纯装饰占比**，把面积留给核心图文与互动内容。

### 2. 图片预处理（粘贴不乱的关键）
在写入 HTML 前，先对 `images/` 中的图片做标准化处理（保留原图备份到 `images_raw/`）：
1. **检查并顺正方向**：检查像素宽高比与人物方向（即使 `EXIF_Orient=0` 也可能有横躺像素），将侧躺图片旋转顺正。
2. **统一多栏图片宽高比**：因为微信后台会强制剥离 `object-fit: cover` 和固定像素高度，所有并排卡片图片**必须预先裁剪为完全一致的宽高比**（如名鉴双栏统一裁为 `450×600` 3:4 竖版；专访分栏 `480×600` 4:5）。
3. **保证像素宽度大于展示容器**：全宽横图建议放大至 `750px–800px` 宽，半栏图至少 `450px` 宽，防止微信按原图小尺寸渲染导致右侧留白。

### 3. 编写微信兼容的 `wechat_fragment.html`
严格遵守以下 HTML/CSS 铁律（详见 [wechat_pitfalls.md](./references/wechat_pitfalls.md)）：
- **全内联样式**：只用 `<section>`、`<p>`、`<span>`、`<strong>`、`<table>`/`<tr>`/`<td>`、`<img>`，禁止 `<style>`、`class`、`<script>`、`position: absolute/fixed`。
- **纯 2 列表格，禁止“空 `<td>` 间距列”**：多栏布局用 `<table>` 替代 `display: flex`，只写 2 个 `<td>`（各 `width="50%"`），用 `<td>` 的左右 `padding` 留间隙，边框和背景放在内部 `<section>` 上；所有 `<table>`/`<td>` 必须显式清零 `border: none; margin: 0; padding: 0; background-color: transparent;`；所有 `<table>` 必须加 `max-width: 100%;`，**严禁**加 `min-width: 100%`（会破坏 iOS WebKit 列宽），含图片的表格**禁用** `table-layout: fixed`。
- **标准 `<img>` 写法**：
  - 去掉所有 `!important`（微信会丢弃含 `!important` 的声明）；
  - 必须同时设置 `width="100%"` 与 `style="width: 100%; max-width: 100%; height: auto; display: block; margin: 0;"`；
  - 外层必须包裹 `<p style="margin: 0; padding: 0; line-height: 0; font-size: 0;">...</p>`，防止微信自动套默认边距 `<p>` 产生白缝。
- **未提供图片用可替换占位框**：使用 `#F4F5F7` 浅灰虚线框 + Emoji（如 `🖼️`）+ `#334155` 说明文字（避免用复杂 `<svg>` 被微信过滤）。
- **深色模式与话题安全**：正文浅灰文字用 `#1E293B` 或 `#334155`（避开在微信深色模式未被自动提亮的 `#64748B`）；渐变优先同色系深浅渐变（避开蓝到红跨色阶渐变）；留意正文中无意出现的 `#...` 会被微信转为蓝字话题链接。
- **按 319px～345px 手机端阅读宽防折行**：实测 `375px` 手机在 `mp.weixin.qq.com` 内的 `#js_content` 净宽仅约 `319px`（含容器留白预算按 `319px–345px` 校验）。刊头/落款、板块标题、数据卡数值、卡片顶部角标及 `部门 · 入职年限` 等短文本，收紧 `letter-spacing`、调整字号（如卡片副文案 `10px`）并加 `white-space: nowrap;`。

### 4. 生成仿真工作台并自动运行体检 (`index.html`)
运行构建脚本生成 `index.html`。脚本会自动：① 将 `./images/*` 转为 Base64 内嵌；② 用 `navigator.clipboard.write` 写入干净百分比源码（避免 `execCommand` 写死像素）；③ 集成**公众号清洗仿真、深色模式预览、319px/345px/677px 视口切换、剪贴板粘贴靶场、网页 DOM 体检面板、占位符点击/拖拽直接插图（含录像取景框角标与半透明字幕条自动画布合成）、纯内联富文本文字编辑组件，以及「💾 导出分享HTML / 📦 打包导出(含图)」协作导出**；④ 构建完成后**自动执行静态 + 素材像素自检**并输出体检报告（也可单独运行 `test_wechat_article.py --strict`）：

```bash
python "<skill_dir>/scripts/build_wechat_workbench.py" --dir "<project_dir>" --title "<文章标题>"
```

若构建输出任何 `[ERROR]` 或 `[WARN]`（例如宽高比不一致、裸 `<img>`、空 `<td>`、`min-width: 100%`、`execCommand` 污染），必须先修复再交付；必要时可再单独运行：

```bash
python "<skill_dir>/scripts/test_wechat_article.py" --dir "<project_dir>" --strict
```

### 5. 验收与交付检查
1. **自动测试 & 窄屏验收**：确认 `build_wechat_workbench.py` 自动测试报告 `ERROR = 0`，并在浏览器（或 `browser` 子代理）中检查 `index.html` 顶部「自动体检面板」的 `319px` 手机端 / `677px` 桌面端实测溢出为 `0px`，开启「公众号清洗仿真」与「模拟深色模式」核对对比度与卡片留白。
2. **明确告知用户使用方法**：
   - 在电脑浏览器打开 `index.html`（不要在 IDE 代码视图中看源码），可直接点击推文内的 `🖼️` 占位框插图、点击「开启网页直接改字」调整文案与样式，完成后使用「一键复制推文」到公众号后台 `Ctrl+V` 粘贴；如需验证剪贴板是否干净，可先点工作台顶部「粘贴靶场对比」自测。
   - 若需发给同事在其他排版软件（秀米、135编辑器、公众号后台等）继续编辑，使用工作台顶部 **「💾 导出分享HTML」**（单文件保留全部已插照片与改动）或 **「📦 打包导出(含图)」**（零依赖导出 `.zip`，含可编辑 `index.html`、纯正文离线版、`wechat_fragment.html` 与独立 `images/` 高清图文件夹）。
   - 提醒用户重贴前先 `Ctrl+A` 清空编辑器旧内容；若整篇粘贴时个别 Base64 图片被微信拦截，使用顶部「单张复制照片面板」或直接拖入 `images/` 文件夹照片，手动插入后如未撑满可将图片宽设为 `100%` / 自适应。
