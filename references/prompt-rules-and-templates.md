# Gemini / Nano Banana Prompt 编译规范、场景模板与视觉自审标准

本文档按需加载，服务于 `gemini-image-director` 的 Step 1~4。

---

## 一、Gemini 纠偏对照速查表

| 常见翻车原因 | 反面写法（容易返工） | 纠偏写法（稳出片） |
| :--- | :--- | :--- |
| **词汤堆砌** | `masterpiece, 8k, ultra detailed, photorealistic, trending on artstation, stunning tech cover` | `Editorial studio photograph, 50mm lens, soft diffused top-left key light, brushed anodized aluminum and matte frosted glass, crisp clean shadows` |
| **正文否定词反激活** | `no messy background, without text, no people, don't add clutter` | `Clean solid warm-white matte backdrop, completely empty upper-left copy area, object-only composition` |
| **文字未锁定层级** | `加一个标题叫智能检索系统，放在上面，再写点介绍` | `Centered at top third on solid deep navy space: exact Chinese headline "智能检索系统" in bold clean sans-serif white lettering, high contrast, generous margin, no other text anywhere` |
| **改图整段重抽** | `再画一张蓝色背景的咖啡机，刚刚那张背景太暗了` | `Reference the attached espresso machine image. Keep the machine silhouette, chrome dials, angle, and proportions strictly identical. Change only the backdrop to a bright sunlit matte travertine kitchen counter with soft morning shadows.` |
| **色板失控发脏** | `colorful, vibrant rainbow neon gradient futuristic style` | `Restrained 3-color palette: deep slate ink (#0F172A) background, crisp off-white (#F8FAFC) main geometry, single electric cyan (#06B6D4) focal accent` |
| **多参考图混淆** | `结合这三张图画一张产品场景图` | `Place the ceramic bottle from Image 1 on the oak table from Image 2, illuminated by the warm late-afternoon window light style of Image 3. Keep the bottle shape and label from Image 1 unchanged.` |

---

## 二、7 大高频中文实战场景模板

按用户需求挑选最贴合的骨架，填入实际主题后再编译为最终 Prompt。

### 1. 技术架构 / 概念封面图（非密集文字框图）
- **适用**：公众号/技术文档概念图、方案视觉隐喻、系统发布主视觉（注：密集节点连线图先建议走 SVG/Mermaid）
- **画幅**：`16:9`（横版）或 `2.35:1`（公众号头图）
- **版面骨架**：左文右图（左 40% 干净深/浅色留白放标题，右 60% 清晰等距/扁平分层概念体）或居中极简几何隐喻
- **风格栈**：`Isometric editorial technical illustration, clean crisp vector-like precision, matte paper/glass layered cards, soft ambient occlusion, subtle grid floor`
- **色板与文字**：≤3 主色（如深靛蓝 + 纯白 + 亮青/琥珀点缀）；标题 ≤10 字，副标题 ≤14 字，**绝不塞多行说明**
- **防翻车约束**：明确卡片/模块数量（如 `exactly 3 stacked translucent layers`），避免模型随机画满乱码小标签

### 2. 文章 / 博客 / 公众号横版头图
- **适用**：专栏文章封面、项目 README Banner、周报头图
- **画幅**：`16:9` 或 `21:9`
- **版面骨架**：三分法构图，主体落在右侧或中下部，顶部/左侧留足 ≥35% 纯净低噪区
- **风格栈**：`Modern editorial spot illustration (or minimalist 3D clay/paper craft), clean flat directional lighting, subtle grain texture, uncluttered composition`
- **文字边界**：建议优先出**纯视觉无字头图**，或仅留 1 句 ≤8 字大标题；避免把标题压在复杂纹理上

### 3. 知识卡片 / 信息图（轻文字视觉版）
- **适用**：3~4 个核心要点的总结图、步骤对比卡片、科普图解
- **画幅**：`3:4` 或 `4:5`（移动端阅读友好）
- **版面骨架**：顶部醒目大标题区 + 中部 `3` 或 `4` 个等宽圆角分区卡片（每卡 1 图标 + 1 短词）+ 统一浅米/浅灰底色
- **风格栈**：`Clean Swiss editorial infographic layout, crisp flat iconography, clear visual hierarchy, generous padding between cards, print-sharp edges`
- **防翻车约束**：严格控制每块文字 ≤6~8 个汉字，总模块数 ≤4；若信息量超过 4 块或单块超 15 字，立即分流改用 HTML/SVG 渲染

### 4. 商业活动 / 宣发海报
- **适用**：发布会海报、活动预告、课程宣传、节日视觉
- **画幅**：`3:4` 或 `9:16`
- **版面骨架**：上 25% 主标题视觉锚点 + 中 50% 强烈透视核心主体 + 下 25% 简洁时间/落款条（预留纯色安全带）
- **风格栈**：`Contemporary graphic design poster, bold typographic hierarchy, dramatic controlled studio lighting, tactile paper print finish`
- **文字边界**：最多保留 3 级文案（主标题 / 副标题 / 日期一行），逐条双引号锁定并指定字重大小关系

### 5. 电商产品主图 / 棚拍摄影
- **适用**：商品白底/场景主图、包装展示、质感升级
- **画幅**：`1:1` 或 `3:4`
- **版面骨架**：产品居中占画面高度 65%~75%，台面接触阴影自然扎实，背景虚化层次清晰
- **风格栈**：`Commercial product photography, 85mm macro lens, softbox key light from 45-degree left with subtle rim light, crisp material texture, authentic contact shadow`
- **防翻车约束**：若给了实拍产品参考图，**必须锁定产品外形、按键/接口数量与原始包装印刷文字不得改动**

### 6. UI / App 样机展示图
- **适用**：产品官网 Hero、App Store 预览、功能介绍配图
- **画幅**：`16:9`（桌面端展示）或 `9:16`（手机端展示）
- **版面骨架**：倾斜/正面干净设备机身，屏幕占视觉核心，背景柔和渐变或建筑石材桌面
- **风格栈**：`Minimalist industrial product mockup, clean matte aluminum hardware frame, soft architectural daylight, subtle reflection, ultra-clean uncluttered environment`
- **防翻车约束**：屏幕内严禁让像素模型编造密集真实 UI 小字；优先传真实截图作参考图，或仅保留大块几何界面色块示意

### 7. IP 角色一致性 / 多图系列与表情包
- **适用**：固定角色连续插画、绘本分镜、系列贴纸/表情包
- **画幅**：`1:1`（头像/表情包）或 `16:9`（故事分镜）
- **防翻车铁律**：
  1. 先写死一份**角色身份卡**放入 `locks`（发型/发色、眼型、标志性配饰、服装配色、线条粗细与上色风格）；
  2. 第二张起**必须传第一张定稿图作为参考图**，在 Prompt 明确要求保持角色面容、服饰与线条风格完全一致，仅变更动作、表情与背景；
  3. 表情包/贴纸任务显式指定 `centered single character on pure solid white background, crisp bold dark outline, generous outer margin`。

---

## 三、Visual Brief JSON 规范（与 `scripts/brief_tool.py` 对齐）

复杂任务、系列图或需要多轮冻结精修时，按以下结构记录 Brief：

```json
{
  "goal": "16:9 技术专栏概念封面图",
  "subject": "三层半透明磨砂玻璃模块自下而上连接成光脉通路，代表检索、重排与生成三阶段",
  "layout": "右侧 60% 放置等距三层视觉主体，左侧 40% 保持深蓝纯色干净留白用于标题排版",
  "style_stack": [
    "isometric editorial technical illustration",
    "clean matte glass and anodized slate materials",
    "soft directional top-left studio lighting",
    "crisp edges with subtle ambient occlusion"
  ],
  "exact_text": [
    "高可靠检索架构"
  ],
  "palette": [
    "#0F172A",
    "#F8FAFC",
    "#06B6D4"
  ],
  "locks": [
    "左侧 40% 保持无杂物深色留白区",
    "三层玻璃模块数量严格为 3 层",
    "主标题仅显示中文“高可靠检索架构”"
  ],
  "avoid": [
    "杂乱密集的小字标签",
    "过曝霓虹光晕"
  ]
}
```

---

## 四、像素级自检（Visual Review）分级标准

通过 `read_file` 打开成图后，按以下三级标准快速判定：

- **P0（阻塞，任一失败必须自修或重来，不可直接宣称完美交付）**：
  - 主体缺失、数量错误、核心事实与 Brief 冲突
  - 任意指定文字错字、缺笔、重影、乱码或无中生有乱入乱码字符
  - 关键元素被画边裁断，或约定留白区被杂物侵占
  - 明显结构/解剖畸变、错乱透视、伪水印或多余黑框
  - 改图任务中 `locks` 锁定的主体/构图/配色发生漂移
- **P1（工艺问题，尽量 1 轮增量修补）**：
  - 文字可读但对比度偏弱、与背景层次未拉开
  - 光影方向不一致、接触阴影漂浮、色板偏离约定主色
  - 画面局部略显拥挤、呼吸感不足
- **P2（主观审美微调，不阻断交付）**：
  - 风格达标后仅属于个人口味层面的细微色调或装饰取舍；直接交付并可附 1 句可选微调方向。
