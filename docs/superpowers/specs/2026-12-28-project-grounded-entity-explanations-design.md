# Design Spec: 技术实体「本项目问题绑定」与快照防裸报门禁（v2.16.0）

- **日期**：2026-12-28
- **适用范围**：`skills/project-technical-mentor`（时间线路线与功能纵向专项路线双轨共享）
- **目标版本**：`v2.16.0`

---

## 1. 背景与问题诊断

对 `E:\Workspace\Python\ChineseHealthCare\docs\learning\lessons\` 已生成的 4 门课程（含 71 份源码快照）做实证审计，发现介绍外部工具、库、基类与函数时存在两类高频脱离项目场景的问题：

1. **课程正文「首次登场实体与前置概念」（时间线第 3.1 节 / 专项线第 4.1 节）偏通用百科**：
   - 现有三要素卡片（`基本功能` / `使用场景` / `基本使用方法`）缺乏强制的「本项目具体解决什么问题」独立栏位，导致模型经常把「使用场景」写成通用教科书话术（如第 1 课 Nginx/uv/Gunicorn/Docker、第 2 课 `git archive`/OpenSSH/Lego、第 4 课 OpenAI SDK/Pydantic/Fernet），只在末尾附一个快照链接，未讲清“如果不用它，本项目具体会卡在哪个问题上”。
2. **源码快照内「涉及的类/模块」存在裸报名字与纯词典定义**：
   - 扫描 71 份快照共 122 处 `- **涉及的类/模块**：`，发现 **12 处直接裸报类名/库名**（如 `articles/admin/slug_views.py.md` 仅列 `` `JsonResponse`、`require_POST`、`page_permission_policy` ``；`llm/client.py.md` 仅列 `` `openai` SDK、`httpx`、`pydantic.BaseModel` ``），读者既不知道它们是什么，更不知道它们在当前代码段解决了什么问题。

---

## 2. 目标、非目标与约束

### 目标
1. **首次登场实体卡片升级为四要素（双轨同步）**：
   - 在 `templates/lesson-guide.md`（第 3.1 节）与 `templates/feature-guide.md`（第 4.1 节）中，每个首次登场实体卡片固定包含 4 个显式子项：
     - **`- **基本功能**：`**（是什么、核心能力）
     - **`- **使用场景**：`**（通用适用与不适用边界）
     - **`- **在本项目中解决什么问题**：`**（专项线亦允许 **`在本专项中解决什么问题`**——紧扣本项目具体业务/架构/运维痛点，说明不用它本项目会遇到什么具体问题，严禁泛化百科话术）
     - **`- **基本使用方法**：`**（最小入门用法 + 本项目落点链接）
2. **快照「涉及的类/模块」禁止裸报名字，强制结合当前代码段说明用途**：
   - 在 `references/source-grounding-and-commits.md` 中明确规定：`- **涉及的类/模块**：` 中的每个实体必须写成 `` `实体名`（是什么 + 在本段代码解决什么问题） `` 或分条子列表展开，**严禁**只用顿号/逗号裸列 `` `A`、`B`、`C` `` 而不作说明。
3. **新增两项确定性门禁（共享模块 `scripts/symbol_provenance.py` + 接入 `verify_lesson.py` & `verify_feature.py`）**：
   - **`missing_entity_project_grounding`**：当 `README.md` 存在「首次登场实体与前置概念」章节且包含带 `- **基本功能**` 的实体卡片时，强制核验每张卡片均包含 `- **在本项目中解决什么问题**`（或 `- **在本专项中解决什么问题**`），缺失即报错；
   - **`bare_entity_mentions`**：扫描每份 Tier 1 快照非围栏区中的 `- **涉及的类/模块...**：` 条目（单行或子列表），拦截无括号/冒号说明的纯反引号裸名（如 `` `httpx` ``、`` `ListingButton` ``），防止退化为名字清单。
4. **版本水位与 `refresh` 审计同步至 `v2.16.0`**：
   - 更新 `SKILL.md`、`references/teaching-style.md`、`references/source-grounding-and-commits.md`、`references/feature-track.md`、`references/manifest-and-incremental.md`、`templates/lesson-guide.md`、`templates/feature-guide.md`、`CHANGELOG.md`、根 `README.md` 及单元测试。

### 非目标与硬约束
- **保持纯 Python 标准库零外部依赖**，不修改 `scripts/export_snapshots.py`。
- **对不含第 3/4 节首次登场卡片的极简测试夹具或纯运维课保持零误报**：仅对实际出现了 `- **基本功能**` 子项的实体卡片校验是否配齐 `- **在本项目中解决什么问题**`。
- **本轮 Spec/Impl 仅升级 `LearnByProject` 仓库内的 Skill 规范、模板、脚本与单元测试**；是否对 `ChineseHealthCare` 执行 `refresh --all` 留待后续由用户确认。

---

## 3. 详细设计

### 3.1 `verify_entity_project_grounding(readme_text, *, file_name="README.md")`
- 定位 `README.md` 中 `## 3. 首次登场实体与前置概念` 或 `## 4. 首次登场实体与前置概念` 到下一个 `## ` 之间的文本（跳过围栏代码块）；
- 识别每张顶层实体卡片（匹配 `^- \*\*[^*]+\*\*`）及其缩进子项（`  - **`）：
  - 若该卡片包含 `**基本功能**` 子项，则强制要求其同时包含 `**在本项目中解决什么问题**` 或 `**在本专项中解决什么问题**`；
  - 缺失时记入 `missing_entity_project_grounding`：`{"file": file_name, "line": card_line, "entity": card_title}`。

### 3.2 `verify_snapshot_entity_mentions(snap_text, source_rel)`
- 遍历快照非围栏文本，匹配 `- **涉及的类/模块...**：`（含 `涉及的类/模块与框架插槽`）：
  - **多行子列表形式**（冒号后为空，下方跟缩进 `  - ` 子项）：检查每个子项，若去掉前导 `- ` 与末尾标点后仅为 1 个或多个由 `/` / `、` 连接的纯反引号标识符（无任何说明文字），记入 `bare_entity_mentions`；
  - **单行形式**（冒号后直接跟内容）：取首句（按中文句号 `。` 截断前部实体清单；若整行无句号则取全文），按括号外的 `、` / `，` / `,` 拆分条目；若某条目本身仅为纯反引号标识符（如 `` `httpx` ``、`` `django.http.JsonResponse` ``）且括号/冒号后无任何说明，记入 `bare_entity_mentions`：`{"source": rel_norm, "line": line_no, "bare_entities": [...]}`。

### 3.3 涉及修改文件清单
- **脚本与测试**：
  - `skills/project-technical-mentor/scripts/symbol_provenance.py`
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_symbol_provenance.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
  - `tests/test_skill_structure.py`
- **规范与模板**：
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/templates/lesson-guide.md`
  - `skills/project-technical-mentor/templates/feature-guide.md`
  - `skills/project-technical-mentor/references/teaching-style.md`
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`

---

## 4. 框架/插件惯用法偏离检查

- **检查范围**：本 Spec 涉及 `skills/project-technical-mentor` 的模板、规范文档、纯 Python 标准库校验脚本及 `pytest` 单元测试。
- **审查结论**：**本 Spec 增量设计符合当前项目技术栈（Python 标准库 + `pytest` + 既有 `symbol_provenance.py` 共享校验模块模式）的推荐做法，未发现明显偏离或矛盾**：
  - 保留原有 `基本功能` / `使用场景` / `基本使用方法` 命名并追加 `在本项目中解决什么问题`，向后兼容既有术语；
  - 新增两个确定性校验函数统一收口在 `symbol_provenance.py`，由 `verify_lesson.py` 与 `verify_feature.py` 共享调用，零代码重复、零外部依赖。
