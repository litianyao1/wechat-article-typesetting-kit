# 微信公众号 HTML 排版避坑参考手册

本手册整理自实际生产环境（微信公众号后台图文编辑器 `mp.weixin.qq.com` 粘贴、图片上传与 375px 手机端预览实测）。

---

## 1. 语法与标签白名单原则

1. **必须使用 HTML + 内联 CSS（`style="..."`）**
   - 微信编辑器会过滤 `<style>` 标签、外链 CSS、`class`/`id` 选择器及 `<script>`。
   - 外层及模块化容器优先使用 `<section>`。
2. **高风险会被剥离或破坏编辑体验的写法**
   - `position: absolute` / `position: fixed`：粘贴后常被剥离或导致无法选中文字编辑。
   - 复杂或含文字的 `<svg>`：普通富文本 `Ctrl+V` 粘贴时可能被过滤；仅需简单占位图标时使用 Emoji（如 `🖼️`）或纯文本标签更稳妥。
   - CSS `object-fit: cover` 与图片固定像素高度（如 `height: 220px`）：微信后台会强制剥离并改写为 `height: auto`。
   - 样式值中的 `!important`：微信编辑器解析器遇到 `!important`（如 `width: 100% !important`）可能会连带丢弃该条样式属性。
3. **倾斜装饰元素防裁切**
   - 使用 `transform: rotate(-2deg)` 的标题或旗帜卡片，左右需保留 `margin: 0 8px` 以上外边距，防止在 345px 窄屏边缘被裁切。

---

## 2. 图片处理与粘贴规则（核心）

### 2.1 入稿前先统一图片尺寸与方向
- **先查实际像素与旋转方向**：部分手机拍摄或 Word 导出的照片虽然 `EXIF Orientation = 0`，但像素本身是横躺的，必须提前旋转顺正。
- **多栏并排图片必须预先裁成完全一致的宽高比**：因为微信会剥离 `object-fit`，若左右两张原图长宽比不同（如一张 `282×346`、一张 `231×346`），粘贴后卡片必然一高一矮。建议名鉴类竖图统一裁成 `450×600`（3:4）或 `480×600`（4:5）。
- **原图宽度必须大于展示区宽度**：全宽横图建议放大到 `750px–800px` 宽，半栏图至少 `450px` 宽。若原图小于展示容器（例如 `442px` 放进 `580px` 容器），微信可能会按原图宽度渲染并在右侧露出空白。

### 2.2 标准 `<img>` 嵌套写法
裸 `<img>` 直接放在 `<section>` 内时，微信会自动包一层带默认上下边距的 `<p>`，导致图片上方出现白缝。必须显式包裹清零 `<p>`，且不要写 `!important`：

```html
<p style="margin: 0; padding: 0; line-height: 0; font-size: 0;">
  <img src="./images/example.jpeg" alt="说明文字" width="100%" style="width: 100%; height: auto; display: block; margin: 0;" />
</p>
```

### 2.3 本地图片如何带入公众号后台
- 本地网页直接写 `file:///...` 路径时，浏览器和公众号后台出于安全策略无法自动上传，粘贴后会丢图。
- **双保险方案**：
  1. 预览页将本地图片转为 Base64 内嵌再一键复制全文；
  2. 若公众号编辑器拦截整篇批量 Base64 粘贴，通过「单张复制照片面板」（Canvas 转 `image/png` 写入剪贴板）单张 `Ctrl+V`，或直接将本地图片文件拖拽到公众号编辑区上传。
- 手动在后台替换图片后若宽度未撑满，点击图片在上方工具条选择 **`100%` / 自适应** 即可。

---

## 3. 多栏布局规则（防错位、防宽间距）

1. **多栏优先用 `<table>`，避免 `display: flex`**
   - `display: flex` 在微信后台遇到不同尺寸图片或跨端宽度变化时，子项容易 shrink-wrap 导致左右宽度不均。
2. **严禁使用“空 `<td>`”做列间距**
   - 写成 3 列（`左卡 | width:3%空td | 右卡`）时，微信粘贴后会过滤掉空列窄宽，把 3 列均分为 **`33% | 33% | 33%`**，导致两栏中间隔出巨大空白。
   - **正确写法**：只用**纯 2 列 `<td>`（各 `width="50%"`）**，通过 `<td>` 的左右 `padding` 制造固定间距，把边框与背景写在 `<td>` 里面的 `<section>` 上：

```html
<table width="100%" style="width: 100%; border-collapse: collapse; border: none; margin: 0 0 12px 0; background-color: transparent;">
  <tr>
    <td width="50%" style="width: 50%; border: none; padding: 0 5px 0 0; background-color: transparent; vertical-align: top;">
      <section style="border: 1.5px solid #253769; background-color: #F9F8F3; box-sizing: border-box;">
        <!-- 左卡内容 -->
      </section>
    </td>
    <td width="50%" style="width: 50%; border: none; padding: 0 0 0 5px; background-color: transparent; vertical-align: top;">
      <section style="border: 1.5px solid #253769; background-color: #F9F8F3; box-sizing: border-box;">
        <!-- 右卡内容 -->
      </section>
    </td>
  </tr>
</table>
```

3. **清零微信默认表格样式**
   - 微信正文默认会给 `<table>` 加 `margin-bottom`、给 `<td>` 加灰框与内边距。因此**所有** `<table>` 和 `<td>` 都必须显式声明 `border: none; margin: 0; padding: 0; background-color: transparent;`。
   - 卡片内部标题条不要再嵌套 `<table>`（改用 `<section>` + `float: right` 或单行文本），避免嵌套表格触发额外下边距白缝。

---

## 4. 手机端窄屏、剪贴板与深色模式实测规则（实机补充）

- **真实阅读宽基准**：`mp.weixin.qq.com` 实测 `375×812` 手机视口下 `#js_content` 正文净宽仅 **`319.43px`**，桌面 `1280×800` 下 `#js_content` 净宽为 **`677.00px`**；加上卡片左右内边距后，双列卡片每列内部文字净宽仅约 **`115px–130px`**。
- **严禁用 `document.execCommand('copy')` 作为主复制方式**：浏览器 `execCommand('copy')` 会把当前渲染出的计算像素宽度写进剪贴板 HTML（例如在 `<table>` 写死 `591.994px`、在 `<img>` 写死 `288.714px !important`），导致贴入公众号后手机端横滑溢出、桌面端图小留白。必须优先使用 `navigator.clipboard.write` 写入剥离工作台辅助类后的干净百分比 HTML。
- **禁用 `min-width: 100%` 与含图 `table-layout: fixed`**：表格与图片均需显式带 `max-width: 100%`，但 `<table>` 不可加 `min-width: 100%`（会破坏 iOS WebKit 列宽比例），含图片的 `<table>` 不可设 `table-layout: fixed`。
- **深色模式与 `#话题` 自动转链**：
  - 实测 `#64748B` 文本在部分微信深色模式下未被自动提亮而对比度偏低，重要正文字建议用 `#334155` / `#1E293B`；
  - 红蓝斜向 `linear-gradient` 在深色模式下可能退化为纯红背景；
  - 正文中类似 `#103A82` 或 `#跑者` 的 `#...` 片段会被微信自动转为蓝色 `.wx_topic_link`（`#576B95`）。
- 关键单行文案必须按 **319px–345px** 宽度预算字号：
  - 全局 `letter-spacing` 不宜过大（建议 `0`–`0.2px`）。
  - 板块标题、刊头/落款、数据卡片数字、卡片角标及长字段（如 `部门 · 入职年限`）要减小字号（卡片辅助文字可用 `10px`、`letter-spacing: 0`）并加 `white-space: nowrap;`。
  - 若角标在右（如 `2026排名 02` + `NEW! 首次出征`），字号控制在 `10px` 与 `9px` 以内并去除多余内边距，确保 `319px–345px` 宽度下仍保持单行不折行。
- 每次重贴新版代码到公众号后台前，先 `Ctrl+A` → `Delete` 清空旧内容，先用工作台内置「自动体检 + 公众号清洗仿真」检查，再用微信后台「手机预览」最终验收。
