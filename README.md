# WeChat Article Typesetting Kit（微信公众号排版工作流与仿真自检套件）

一个面向 **AI Agent / 开发者 / 新媒体运营** 的微信公众号图文排版套件（Agent Skill + 仿真工作台 + 自动体检工具 + 演示样例），覆盖 **“多风格定调 → 素材预处理 → 内联 HTML 编码 → 本地公众号仿真 & 自动自检 → 一键干净剪贴板复制”** 全流程。支持按文章内容、品牌色调或在线配色灵感自由设计任意视觉风格（不局限固定模板）。

---

## 核心特性

- **端到端 Skill 规范（`SKILL.md`）**
  - 先定调再编码：支持多方案视觉探索（`style_references.html`）、60-30-10 动态配色与在线抄色网站推荐（不把配色写死）。
  - 图片工程化规范：物理顺正 EXIF、同排多栏图强制等比、全宽 `>= 680px` / 双栏 `>= 400px` 防留白。
  - 微信公众号实测避坑规则沉淀：手机 `#js_content` **`319px`** / PC **`677px`** 双基准、纯 2 列 `<table>` 布局（禁用空 `<td>` 占位列与 `min-width: 100%`）、`<p>` 清零包图、`#64748B` 深色模式对比度避坑等。
- **内置仿真工作台生成器（`scripts/build_wechat_workbench.py`）**
  - 自动将本地 `./images/*` 转为 Base64 内嵌，解决本地路径粘贴丢图问题。
  - 修复传统 `document.execCommand('copy')` 将计算像素写死进剪贴板导致 375px 手机溢出的问题，优先通过 `navigator.clipboard.write` 写入干净百分比 HTML。
  - 工作台页面直接集成：
    - **PC `677px` / 标准 `620px` / 窄屏 `345px` / 手机实测 `319px`** 一键视口切换；
    - **公众号清洗仿真开关**（模拟过滤禁用样式、裸 `<img>` 自动包 `<p>` 留白、空 `<td>` 均分、`#话题` 转蓝字链接）；
    - **模拟深色模式预览**；
    - **剪贴板粘贴靶场**（当场检验复制出的 HTML 是否干净无写死像素）；
    - **单张图片独立复制面板**；
    - **占位符点击 / 拖拽直接插图**：点击推文内任意 `🖼️` 图片占位框或直接拖入图片即可本地选图插入（超大图自动按比例压缩至最大 `1200px` 宽，保持标准 `<p><img>` 嵌套并自动同步至单张复制照片面板；若占位框带录像取景角标 `┌ ┐ └ ┘` 或半透明字幕条，工作台会自动将其无黑边合成到画面画布上；点击已插图可更换图片或恢复占位框）；
    - **完整纯内联富文本文字编辑组件**：点击「开启网页直接改字」自动展开吸顶排版工具栏，支持撤销/重做、加粗/斜体/下划线/删除线、字号选择与 `A-/A+` 微调、主题色与高亮底色、对齐、行高/段距/字距、`+ 插段落` 与 `清格式`，输出 100% 微信兼容纯内联 CSS 且复制时自动清理所有编辑标记；
    - **一键协作分享导出（防丢图）**：支持 **「💾 导出分享HTML」**（把当前网页已插照片与文字改动保存成单文件可继续编辑 HTML）与 **「📦 打包导出(含图)」**（纯前端零依赖导出 `.zip` 分享包，内含可编辑 `index.html`、纯正文离线预览页、`wechat_fragment.html`、使用说明及 `images/` 全量独立高清图片，方便同事在秀米、135编辑器、微信公众号等工具继续编辑）。
- **零依赖自动体检 CLI（`scripts/test_wechat_article.py`）**
  - 仅用 Python 标准库运行，构建工作台后默认自动触发体检（也可单独命令行运行）。
  - 自动检测禁用标签/样式、`!important`、`object-fit`、`min-width: 100%`、空 `<td>`、裸 `<img>`、同排卡片图片宽高比差异、JPEG EXIF 方向及深色模式弱对比色。
- **风格不设限，按需自由定制**
  - 本套件本身**不锁定任何固定模板或风格**——实际使用时可根据你的稿件主题、品牌调性、设计参考图或任意在线配色站自由组合出无限多种版式与配色；
  - `demos/` 目录里仅附带 **3 篇不同方向的演示样例**（`ERROR 0 | WARN 0`），用于直观展示部分排版可能性与工作台/自动体检效果。

---

## 目录结构

```text
wechat-article-typesetting-kit/
├── SKILL.md                        # Agent Skill 主文档（全流程指南）
├── README.md                       # 项目说明文档
├── LICENSE                         # MIT 开源协议
├── .gitignore
├── assets/
│   └── previews/                   # GitHub README 直接预览的实机渲染截图
├── references/
│   ├── color_palettes.md           # 在线抄色站点推荐 + 7大场景17套兼容参考色盘
│   └── wechat_pitfalls.md          # 微信公众号后台/预览实机避坑手册
├── scripts/
│   ├── build_wechat_workbench.py   # 工作台生成脚本（含 Base64 内嵌 + 自动调用体检）
│   └── test_wechat_article.py      # 独立 CLI 兼容性自动体检脚本
└── demos/
    ├── index.html                  # 示例展厅页面（下列 3 篇仅作演示，不代表风格上限）
    ├── demo-01-tech-ai/            # 示例 1：极客电光靛 × 赛博青（AI 工作流效率专栏风）
    ├── demo-02-culture-coffee/     # 示例 2：法式深烘焦糖 × 燕麦暖米（城市人文杂志风）
    └── demo-03-youth-festival/     # 示例 3：克莱因蓝 × 霓虹活力橙（青年夜跑市集票根风）
```

---

## 快速开始

### 1. 环境要求
- Python 3.10+（纯标准库即可运行，无需额外安装第三方依赖包）
- 现代浏览器（Chrome / Edge 等，用于打开工作台预览及使用 `navigator.clipboard.write` 一键复制）

### 2. 作为 Agent Skill 安装使用
将本仓库直接放到你的 Agent Skills 目录（例如 `~/.gemini/config/skills/wechat-article-typesetting` 或 `.agents/skills/wechat-article-typesetting`），Agent 即可自动读取 `SKILL.md` 及配套脚本完成排版与自动测试。

### 3. 本地构建工作台并自动体检

```bash
# 为任意推文目录（含 wechat_fragment.html 与 images/）生成 index.html 并自动运行体检
python scripts/build_wechat_workbench.py --dir demos/demo-01-tech-ai --title "Demo 1 · AI工作流"

# 单独执行严格模式体检（有 ERROR 或 WARN 时返回非零退出码）
python scripts/test_wechat_article.py --dir demos/demo-01-tech-ai --strict
```

### 4. 查看随附演示样例（Demo）
在浏览器中打开 `demos/index.html`（或各自目录下的 `index.html`），即可直接体验视口切换、清洗仿真、深色预览和一键复制效果。下面 3 篇仅作为**抛砖引玉的示例演示**，实际制作时可按每篇文章气质自由设计全新风格与配色。

---

## 演示样例效果预览（以下 3 篇仅作示例演示，实际可自由定制任意风格）

### 示例展厅与仿真工作台总览
![演示样例展厅](./assets/previews/showcase_hub.png)

### 示例实拍截图（科技效率 / 城市人文 / 潮流活动）

| Demo 01｜科技效率（极客电光靛 × 赛博青） | Demo 02｜城市人文（法式深烘焦糖 × 燕麦暖米） | Demo 03｜潮流招募（克莱因蓝 × 霓虹活力橙） |
| :---: | :---: | :---: |
| ![Demo 01 Tech AI](./assets/previews/demo_01_tech_ai.png) | ![Demo 02 Culture Coffee](./assets/previews/demo_02_culture_coffee.png) | ![Demo 03 Youth Festival](./assets/previews/demo_03_youth_festival.png) |
| **主题**：AI 工作流效率复盘<br>**体检**：`ERROR 0 \| WARN 0 \| 0px 溢出` | **主题**：城市老街手冲漫步<br>**体检**：`ERROR 0 \| WARN 0 \| 0px 溢出` | **主题**：城市夜跑 × 创意市集<br>**体检**：`ERROR 0 \| WARN 0 \| 0px 溢出` |
| [查看源码](./demos/demo-01-tech-ai/wechat_fragment.html) | [查看源码](./demos/demo-02-culture-coffee/wechat_fragment.html) | [查看源码](./demos/demo-03-youth-festival/wechat_fragment.html) |

---

## License

[MIT](./LICENSE)
