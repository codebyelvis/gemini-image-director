---
name: gemini-image-director
description: >-
  面向 Antigravity（agy）内置 Gemini / Nano Banana 图像模型的零外接 Key 作图纠偏与视觉验收工作流。
  通过「载体分流 → 冻结 Visual Brief → Gemini 专属 Prompt 编译 → 增量 Delta 改图 → read_file 像素级自检（最多 2 轮自修）」
  解决直接用 Gemini 作图反复返工、文字错乱、风格漂移与改局部崩全图的问题。
  触发词：画图、生图、配图、改图、重绘、海报、封面图、头图、信息图、产品图、概念架构图、优化绘图提示词、Gemini 作图纠偏、Nano Banana。
  不适用于纯代码数据可视化图表（应直接用 matplotlib/echarts）或无需视觉生成的普通图片描述问答。
license: MIT
metadata:
  author: elvis
  version: "1.1.0"
---

# Gemini Image Director（agy 原生作图纠偏闭环）

本 Skill 专治直用 Gemini（Nano Banana Pro / 2）出图时的反复返工，不依赖任何外部 OpenAI / Codex / 第三方生图 API Key，直接驱动宿主生图能力并完成像素级验收。

核心理念：**Visual Brief 是唯一真源，Prompt 只是面向 Gemini 的编译产物，文件落盘不等于交付完成。**

> 路径说明：下文 `scripts/...` 与 `references/...` 均相对于本 `SKILL.md` 所在目录（记为 `<skill-dir>`）解析。

---

## Step 0：载体与宿主分流（开工前 5 秒判断）

1. **密集排版分流（防拿像素模型硬磕小字）**：
   - 若用户要求**多行密集中文流程图、复杂系统架构框图、精确数据表格/柱状折线图或需后期改字的文档配图**，优先明确建议采用确定性矢量/代码渲染（SVG、HTML 截图、Mermaid、Matplotlib），并在征得同意后直接走代码生成。
   - 仅当需要插画质感、视觉封面、产品摄影、海报光影，或用户明确要求 AI 像素生图时，进入 Step 1。
2. **宿主运行模式**：
   - **Antigravity（`agy` CLI / 桌面 App）模式**：优先调用当前会话实际暴露的原生生图入口（`image-generator` 子代理或内置 `generate_image` 工具）生成/编辑图片，再用 `read_file` 直接看图验收。
   - **无原生生图工具的 CLI（Codex / Claude Code / Pi 等）**：自动退化为结构化 Brief + Gemini 专用 Prompt 编译器，输出可直接复制执行的高精度 Prompt（按需落盘 `.json` / `.md`），绝不伪造已出图；**本模式在 Step 2 输出 Prompt 后结束，跳过 Step 3/4**。
   - **Google Gemini 手机 App / 网页版**：可使用配套云端指令 [gemini-app-gem-instructions.md](references/gemini-app-gem-instructions.md) 与 [prompt-rules-and-templates.md](references/prompt-rules-and-templates.md) 创建 Custom Gem 云端同步使用。

---

## Step 1：冻结视觉契约（Visual Brief）

出图前先确定以下核心要素；需求已明确时**直接冻结并开画，不繁琐追问**。仅在核心用途、画幅比例或关键图内文案缺失且会影响成败时，集中提问 **1 轮（≤2 个关键问题）**。

- `goal`：用途、目标画幅比例（如 `16:9`、`3:4`、`1:1`）与交付场景
- `subject`：核心主体、精确数量、动作与关键视觉特征
- `layout`：画面分区、视觉重心与必须预留的留白/文案安全区
- `style_stack`：按「媒介 → 构图/镜头 → 光源方向 → 材质肌理」逐层定义，不用空洞形容词
- `exact_text`：画面中必须逐字出现的文本列表（无文字留空）
- `locks`：绝对不可漂移的冻结约束（主体身份、核心配色、留白区、Logo/产品结构等）
- `palette`（可选）：主辅色板，严格控制在 **≤4 种颜色**
- `avoid`（可选）：明确需要避开的视觉雷区

**轻重分层（反膨胀）**：
- 单张简单探索图：直接在工作流中列出极简 4~6 行 Brief 即可，**不在用户目录乱建临时文件**。
- 商业海报、系列多图或反复精修任务：将 Brief 落盘为 JSON，执行预检后再编译出图：
  ```bash
  python3 <skill-dir>/scripts/brief_tool.py validate <brief.json>
  ```

---

## Step 2：按 Gemini / Nano Banana 特性编译 Prompt

需要场景骨架或不确定写法时，按需读取 [prompt-rules-and-templates.md](references/prompt-rules-and-templates.md)。编译 Prompt 必须严守以下 5 条纠偏铁律：

1. **彻底去“词汤”，改写具体物理与版面指令**：
   - 禁用 `masterpiece`、`best quality`、`8k`、`ultra detailed`、`hyperrealistic`、`photorealistic`、`trending on artstation` 等高噪词。
   - 改为可执行的物理与视觉语法（例如：`35mm medium shot, soft morning side light from upper-left window, matte off-white ceramic texture, shallow depth of field`）。
2. **精确文字排版硬约束**：
   - 图内文字一律用引号逐字包裹（如 `"端到端智能检索架构"`），并写明位置、字重层级与高对比度背景。
   - 单张图中文主标题尽量 **≤12 字**、副标题精短；避免把大段正文塞进像素图。若用户文案过长，建议拆分为「无字高清视觉底图 + SVG/HTML 精准叠字」。
3. **用正向描述替代正文否定词**：
   - Gemini 对正文中的 `no xxx` / `without xxx` / `不要 xxx` 容易反向激活。
   - 将“不要杂乱背景”改写为 `clean solid warm-gray studio backdrop with generous negative space`；硬禁令仅简短收敛在末尾约束区。
4. **改图 / 二次微调走「Preserve first, Change second」增量 Delta（严禁 Re-roll 重抽）**：
   - 只要上一版构图/主体基本对路，**禁止抛弃原图重头抽卡**。
   - 必须把上一版图片路径作为参考图传给原生生图工具，Prompt 开头先锁定保持项（`Keep the subject, pose, composition, lighting, and layout from the reference image identical`），随后单轮仅描述 **1~2 个精确改动点**。
   - 若维护了 Brief JSON，改图前先运行冻结校验，防止改局部时误伤无关字段：
     ```bash
     python3 <skill-dir>/scripts/brief_tool.py diff-freeze <old_brief.json> <new_brief.json> --allow <field1,field2>
     ```
5. **多参考图角色映射**：
   - 传入多张参考图时，按序号逐一绑定职责（例如：`Use the product geometry from image 1, apply the studio lighting mood from image 2, place in the desk scene from image 3`），禁止笼统写“参考这些图片”。

---

## Step 3：执行生图 / 改图

- 在 `agy` 中调用当前会话可用的原生生图入口（`image-generator` 子代理或内置 `generate_image` 工具）：
  - 将编译后的清晰 Prompt、目标保存路径（遵循用户指定目录；未指定时落在当前工作区合适路径）及参考图路径（改图/仿风格时必传）完整传入。
  - 若任务本身为中文内容，核心画面与版面结构可用英文精准描述（控制力更稳），而 `exact_text` 引号内的中文标题/标签必须**原样保留简体中文**。

---

## Step 4：强制像素级视觉自检与自动纠偏闭环

> **不可妥协边界**：生图工具返回文件路径只代表传输成功，**绝不等于作图达标**。交付给用户前，必须先用 `read_file` 打开生成的图片亲自检查实际像素。

对照当前 Brief 执行 **6 项 P0 必过清单**（详见 [prompt-rules-and-templates.md](references/prompt-rules-and-templates.md)）：

1. **主体与数量**：核心对象齐全、数量准确、无错位或多余肢体/部件。
2. **文字零缺陷**：所有引号指定文字（尤其汉字）拼写完全正确、清晰可读、无乱码/叠字/莫名英文乱入。
3. **构图与留白**：画幅比例符合需求，预设文案/留白安全区干净，关键主体未被边缘裁切。
4. **物理与光影**：光影方向连贯、材质合理、透视与比例无明显畸变。
5. **冻结项保真**：改图或带参考图任务中，所有 `locks` 项与原图一致未发生漂移。
6. **画质洁净度**：无伪水印、多余黑边/相框或莫名漂浮装饰物。

### 自检判定与 2 轮熔断机制

- **`PASS`**：6 项 P0 全部通过 → 直接交付成图路径（Markdown `file://` 链接）与 2 行内核验摘要。
- **`Targeted Fix`（默认优先）**：整体构图合格、仅局部瑕疵（错字、某区域过杂、色偏）→ 输出 1 行具体缺陷诊断，立即带当前成图调用原生生图工具执行 `Preserve first, Change second` 局部增量修复。
- **`Regenerate`**：仅当整体构图、视角或风格彻底偏离 Brief 时，修正 Brief 冲突项后重新编译生成。
- **2 轮自动返修熔断**：单次请求最多自动自修 **2 轮**。若第 2 轮像素审查后仍存在顽固文字/复杂结构问题，立即停止继续出图，向用户交付目前最佳成图、如实指出残余瑕疵，并给出确定性替代建议（如生成无字底图 + SVG/HTML 叠字）。
