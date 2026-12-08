# gemini-image-director

面向 **Antigravity（`agy` CLI / 桌面 App）**、**Google Gemini App（Custom Gem）** 及兼容 `SKILL.md` 的 AI Agent（Codex / Claude Code / Pi 等）的 **零外接 API Key** Gemini / Nano Banana 作图纠偏与视觉验收 Skill。

直击直接用 Gemini 生图反复返工、中文错字、风格漂移与「改一处崩全图」四大痛点，不依赖任何 OpenAI / Codex / 第三方生图 API Key。

---

## 核心闭环（5 步防返工）

1. **Step 0 · 载体与宿主分流**：高密度多行中文流程图/复杂架构框图优先建议走 SVG / Mermaid / HTML 确定性渲染，不拿像素模型硬磕小字；在 Antigravity 下自动调用 `image-generator` 或 `generate_image`，无原生生图工具的 CLI 下自动退化为结构化 Prompt 编译器。
2. **Step 1 · 冻结 Visual Brief**：明确 `goal / subject / layout / style_stack / exact_text / locks / palette / avoid`；单图轻量化内联，复杂海报或系列图落盘 JSON 并用 `scripts/brief_tool.py validate` 预检。
3. **Step 2 · Gemini 专属 Prompt 编译**：彻底去词汤（禁用 `masterpiece / 8k / photorealistic`），改写物理镜头/光源/留白/≤4 色板；双引号精确锁定文案（中文标题 ≤12 字）；正向描述替代正文否定词；改图严守 **`Preserve first, Change second`** 增量 Delta，配合 `scripts/brief_tool.py diff-freeze` 机械防漂移。
4. **Step 3 · 原生引擎执行**：改图与系列图必传上一张参考图路径，多参考图按序号逐一绑定角色。
5. **Step 4 · 强制像素级自检 + 2 轮熔断**：出图落盘后强制用 `read_file` 实查像素，按 6 项 `P0` 清单判 `PASS / Targeted Fix / Regenerate`，最多自动自修 2 轮，避免无限返工。

---

## 仓库结构

```text
gemini-image-director/
├── SKILL.md                                   # 核心 Agent Skill 工作流（兼容多端 CLI）
├── references/
│   ├── prompt-rules-and-templates.md          # 纠偏对照表、7 大中文实战模板、JSON Schema 与 P0/P1/P2 自审标准
│   └── gemini-app-gem-instructions.md         # Google Gemini 手机/网页 App Custom Gem 云端配置指南
├── scripts/
│   └── brief_tool.py                          # 零依赖 Python 标准库：Brief Schema 预检 + 改图字段冻结度校验
├── tests/
│   └── test_brief_tool.py                     # 自动化单元测试与包完整性门禁
└── LICENSE                                    # MIT
```

---

## 快速安装

### 1. CLI / Agent 端安装（Antigravity / Codex / Claude Code / Pi）

```bash
git clone https://github.com/codebyelvis/gemini-image-director.git
REPO_DIR="$(pwd)/gemini-image-director"

# 按你使用的宿主按需软链接（创建父目录防报错）：
mkdir -p ~/.gemini/antigravity-cli/skills ~/.gemini/config/skills ~/.codex/skills ~/.claude/skills ~/.pi/agent/skills
ln -sfn "$REPO_DIR" ~/.gemini/antigravity-cli/skills/gemini-image-director
ln -sfn "$REPO_DIR" ~/.gemini/config/skills/gemini-image-director
ln -sfn "$REPO_DIR" ~/.codex/skills/gemini-image-director
ln -sfn "$REPO_DIR" ~/.claude/skills/gemini-image-director
ln -sfn "$REPO_DIR" ~/.pi/agent/skills/gemini-image-director
```

重启或新开会话后，直接说「画图 / 海报 / 封面图 / 改图」或显式提及 `gemini-image-director` 即可触发。

### 2. Google Gemini 手机 App / 网页版（云端同步）

打开 [references/gemini-app-gem-instructions.md](references/gemini-app-gem-instructions.md)，30 秒创建官方 **Custom Gem** 并挂载 [references/prompt-rules-and-templates.md](references/prompt-rules-and-templates.md)（支持关联 Google Drive 实时同步），手机端登录同一 Google 账号即可直接使用。

---

## 本地校验脚本与测试

`scripts/brief_tool.py` 仅使用 Python 3 标准库，零外部依赖、零网络请求：

```bash
# 校验 Visual Brief JSON（可选 --strict 将反模式警告视为失败）
python3 scripts/brief_tool.py validate brief.json
python3 scripts/brief_tool.py validate brief.json --strict

# 改图前校验冻结度：仅允许修改 --allow 白名单内的字段
python3 scripts/brief_tool.py diff-freeze old_brief.json new_brief.json --allow palette,exact_text

# 运行全量单元测试
python3 -m unittest discover -s tests -v
```

---

## License

[MIT](LICENSE) © elvis
