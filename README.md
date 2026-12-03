# WeChat Article Typesetting Kit（微信公众号排版工作流与仿真自检套件）

一个面向 **AI Agent / 开发者 / 新媒体运营** 的微信公众号图文排版套件（Agent Skill + 仿真工作台 + 自动体检工具 + 多风格 Demo），覆盖 **“多风格定调 → 素材预处理 → 内联 HTML 编码 → 本地公众号仿真 & 自动自检 → 一键干净剪贴板复制”** 全流程。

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
    - **单张图片独立复制面板** + **网页直接改字开关**。
- **零依赖自动体检 CLI（`scripts/test_wechat_article.py`）**
  - 仅用 Python 标准库运行，构建工作台后默认自动触发体检（也可单独命令行运行）。
  - 自动检测禁用标签/样式、`!important`、`object-fit`、`min-width: 100%`、空 `<td>`、裸 `<img>`、同排卡片图片宽高比差异、JPEG EXIF 方向及深色模式弱对比色。
- **内置 3 套不同行业主题与风格 Demo（`demos/`）**
  - 打开 [demos/index.html](./demos/index.html) 即可同时对比预览 3 套风格，每篇均已通过 `--strict` 自动体检（`ERROR 0 | WARN 0`）。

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
    ├── index.html                  # 三风格 Demo 总览展厅
    ├── demo-01-tech-ai/            # 极客电光靛 × 赛博青（AI 工作流效率专栏风）
    ├── demo-02-culture-coffee/     # 法式深烘焦糖 × 燕麦暖米（城市人文杂志风）
    └── demo-03-youth-festival/     # 克莱因蓝 × 霓虹活力橙（青年夜跑市集票根风）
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

### 4. 直接预览随附 Demo
在浏览器中直接打开 `demos/index.html`（或分别打开各 Demo 目录下的 `index.html`），即可切换 `319px` / `677px` 视口、体验公众号清洗仿真与深色模式预览，并点顶部「一键复制推文」粘贴至公众号后台测试。

---

## 内置 Demo 视觉预览（GitHub 直接看效果）

### 三风格展厅与仿真工作台总览
![三风格 Demo 展厅](./assets/previews/showcase_hub.png)

### 三套不同风格推文实拍截图

| Demo 01｜科技效率（极客电光靛 × 赛博青） | Demo 02｜城市人文（法式深烘焦糖 × 燕麦暖米） | Demo 03｜潮流招募（克莱因蓝 × 霓虹活力橙） |
| :---: | :---: | :---: |
| ![Demo 01 Tech AI](./assets/previews/demo_01_tech_ai.png) | ![Demo 02 Culture Coffee](./assets/previews/demo_02_culture_coffee.png) | ![Demo 03 Youth Festival](./assets/previews/demo_03_youth_festival.png) |
| **主题**：AI 工作流效率复盘<br>**体检**：`ERROR 0 \| WARN 0 \| 0px 溢出` | **主题**：城市老街手冲漫步<br>**体检**：`ERROR 0 \| WARN 0 \| 0px 溢出` | **主题**：城市夜跑 × 创意市集<br>**体检**：`ERROR 0 \| WARN 0 \| 0px 溢出` |
| [查看源码](./demos/demo-01-tech-ai/wechat_fragment.html) | [查看源码](./demos/demo-02-culture-coffee/wechat_fragment.html) | [查看源码](./demos/demo-03-youth-festival/wechat_fragment.html) |

---

## License

[MIT](./LICENSE)
