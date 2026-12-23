# Design Spec: 代码快照块前置「功能简介 + 存在必要性」讲解规范与门禁（v2.15.0）

- **日期**：2026-12-23
- **适用范围**：`skills/project-technical-mentor`（时间线路线与功能纵向专项路线双轨共享）
- **目标版本**：`v2.15.0`

---

## 1. 背景与问题诊断

对 `E:\Workspace\Python\ChineseHealthCare\docs\learning\lessons\` 中全部 **215 个 `####` 代码段精读小节** 的实测扫描显示：

1. **缺少前置「功能简介（What）」**：
   - **30.7%（66 / 215）** 的 `####` 小节一上来就直接跳入「涉及的类/模块」「跨文件契约」「关键参数」「框架插槽」等技术细节，未先用 1~2 句话说明“这段代码/这些函数到底做什么用”；
   - 在多函数合并块中普遍存在只挑 1~2 个函数讲细节、遗漏其余函数功能简介的现象（如 `taxonomy_views.py.md` 1.1、`medical_term_ai_drawer.js.md` 2.1）。
2. **缺少前置「存在必要性（Why）」**：
   - 即使给出了功能描述，也常只说“它做了什么”，未交代**为什么必须有这段代码**（解决什么痛点、为什么不能依赖框架默认行为或省掉、为什么需要独立抽成函数/配置段），导致学习者看懂了语法却不理解工程动机。
3. **规范与门禁缺口**：
   - 现有 `references/source-grounding-and-commits.md` 对文件级（`## 模块定位与核心组成`）、模块级（`模块总览`）和复杂函数（`函数总览`）都有强制要求，但对占主体的常规函数、短 helper 合并块与配置段代码围栏，未将「功能简介」与「存在必要性」定为首位必写项，也未纳入 `verify_lesson.py` / `verify_feature.py` 的自动化门禁。

---

## 2. 目标、非目标与约束

### 目标
1. **确立每个非略读代码块上方的双必讲前置项（What + Why）**：
   - **`- **功能简介**：`（What）**：用 1~2 句话先说明即将阅读的代码段/函数做什么、输入是什么、产出或改变了什么状态；多函数合并块须逐个简述每个函数的核心职责（禁止只挑其中 1 个讲而略过其余函数）。
   - **`- **存在必要性**：`（Why）**：用 1 句话说明为什么必须存在这段代码（去掉它会引发什么具体问题 / 为何不能直接用框架默认行为 / 为何要单独抽象出该函数或配置段），拒绝空话套话（如“为了代码清晰”）。
   - **排版顺序**：紧邻代码围栏上方按「`函数归属`（如适用） → `功能简介` → `存在必要性` → 其余技术要点（涉及的类/模块、关键参数、跨文件契约、边界与易错点）」排列，让学习者进入源码前先建立“是什么 + 为什么要有”的心智锚点。
2. **合理豁免边界（反注水）**：
   - **复杂函数分阶段续段围栏（阶段 2、阶段 3…）**：仅在函数定义所在的首个围栏上方（`函数总览` 中）必写「功能简介」与「存在必要性」；后续阶段围栏聚焦该阶段意图与分支，不重复要求再写。
   - **共享文件 `[非本专项上下文 · 略读]` 段落**：继续保持 1~2 句略读，豁免检查。
   - **纯 `import` 依赖导入块**（块内全部为 `import` / `from ... import ...` 语句，无函数/类/业务配置逻辑）：自动豁免「存在必要性」强制检查，避免产生“不导入会 `NameError`”之类的无意义废话。
3. **确定性门禁校验（`missing_block_intros`）**：
   - 在共享模块 `scripts/symbol_provenance.py`（复用已有快照围栏解析器 `_parse_snapshot_blocks()`）新增 `verify_snapshot_block_intros(snap_text, source_rel)`；
   - 接入 `scripts/verify_lesson.py` 与 `scripts/verify_feature.py`，返回 JSON 新增 `missing_block_intros` 并纳入 `has_errors` 判定：任何未豁免的非略读代码块若缺少 `功能简介` 或 `存在必要性`，均精确报告文件路径、围栏行号及缺失项。
4. **版本水位与 `refresh` 审计同步至 `v2.15.0`**：
   - 更新 `SKILL.md`、`references/source-grounding-and-commits.md`、`references/feature-track.md`、`references/manifest-and-incremental.md`、`CHANGELOG.md`、根 `README.md` 及单元测试。

### 非目标与硬约束
- **保持纯 Python 标准库零外部依赖**，不修改 `scripts/export_snapshots.py`。
- **本轮 Spec/Impl 仅升级 `LearnByProject` 仓库内的 Skill 规范、脚本与单元测试**；是否对 `ChineseHealthCare` 等外部已生成课程执行 `refresh --all` 留待后续由用户按需触发。

---

## 3. 详细设计

### 3.1 快照代码块前置讲解范例（`references/source-grounding-and-commits.md`）

```markdown
#### 1.3 `translate_slug_text()` [自定义]（英文 Slug 短语生成）

- **功能简介**：接收中文文章标题，调用站点当前激活的大模型生成简短的小写英文 ASCII URL Slug 短语；标题为空时直接返回空字符串。
- **存在必要性**：中文标题直接做 URL 会产生大量百分比编码且不利于英文/俄语 SEO，单独封装此入口可让前台 Slug 生成接口与后台工具复用同一套结构化校验与长度限制（`<= 60` 字符）。
- **关键参数**：显式传入 `max_tokens=512` 控制生成延迟，并通过 `validate_slug_output()` 强制输出合法连字符格式。
```

### 3.2 `verify_snapshot_block_intros()` 校验规则

在 `scripts/symbol_provenance.py` 中复用 `_parse_snapshot_blocks(snap_text)`（扩展保留每个围栏的 `code_lines`）：
1. 遍历快照中的每个代码围栏 `blk`：
   - 若 `blk["is_skim"]` 为 `True`（所属 `###` 标题含 `略读`）→ 跳过；
   - 若为**复杂函数/代码块续段围栏**：满足以下任一条件即判定为续段并跳过：
     - `blk["preceding_prose"]` 匹配 `第\s*[2-9]\s*阶段|阶段\s*[2-9]`；
     - 或该围栏首条非空代码行以缩进（`>= 4` 空格或 `\t`）开头且 `blk` 非快照第 1 个围栏（典型为函数体中间拆分出来的后续围栏）；
   - 若为**纯 `import` 块**（Python 文件且 `ast.parse` 仅包含 `Import` / `ImportFrom` / 文档字符串，或首尾非空行全部以 `import ` / `from ` 开头）→ 跳过；
2. 对其余每个非略读代码块，检查 `blk["preceding_prose"]`（从最近 `###` / `####` 到该围栏之间的非围栏文本）：
   - `has_intro = bool(re.search(r"功能简介", preceding_prose))`
   - `has_rationale = bool(re.search(r"存在必要性", preceding_prose))`
   - 若任一为 `False`，追加至 `missing_block_intros`：
     `{"source": rel_norm, "line": blk["markdown_line"], "missing_intro": not has_intro, "missing_rationale": not has_rationale}`。

### 3.3 涉及修改文件清单
- **脚本与测试**：
  - `skills/project-technical-mentor/scripts/symbol_provenance.py`
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_symbol_provenance.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
  - `tests/test_skill_structure.py`
- **规范与文档**：
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`

---

## 4. 框架/插件惯用法偏离检查

- **检查范围**：本 Spec 涉及 `skills/project-technical-mentor` 的 Markdown 规范、纯 Python 标准库校验脚本（`symbol_provenance.py`、`verify_lesson.py`、`verify_feature.py`）与 `pytest` 单元测试。
- **审查结论**：**本 Spec 增量设计符合当前项目技术栈（Python 标准库 + `pytest` + 既有共享校验模块模式）的推荐做法，未发现明显偏离或矛盾**：
  - 复用 `symbol_provenance.py` 既有的 `_parse_snapshot_blocks()`，避免在 `verify_lesson.py` 与 `verify_feature.py` 中重复解析代码围栏；
  - 对略读段落、复杂函数后续阶段围栏与纯 `import` 块提供清晰豁免，兼顾门禁刚性与反注水原则；
  - 新增 JSON 字段 `missing_block_intros` 与现有 `oversized_code_blocks`、`untagged_functions`、`mismatched_function_tags` 保持完全一致的返回契约。
