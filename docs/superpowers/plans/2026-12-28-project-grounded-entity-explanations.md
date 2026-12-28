# Implementation Plan: 技术实体「本项目问题绑定」与快照防裸报门禁（v2.16.0）

- **Spec**：`docs/superpowers/specs/2026-12-28-project-grounded-entity-explanations-design.md`
- **日期**：2026-12-28
- **目标版本**：`v2.16.0`

---

## Task 1：在 `scripts/symbol_provenance.py` 实现两项共享校验函数并补齐单测

- **修改文件**：
  - `skills/project-technical-mentor/scripts/symbol_provenance.py`
  - `tests/test_symbol_provenance.py`
- **核心实现**：
  1. `verify_entity_project_grounding(readme_text, *, file_name="README.md")`：
     - 扫描 `## 3. 首次登场实体与前置概念` 或 `## 4. 首次登场实体与前置概念`（排除围栏代码块）；
     - 识别每个含 `**基本功能**` 子项的实体卡片，校验其必须包含 `**在本项目中解决什么问题**` 或 `**在本专项中解决什么问题**`，缺失时输出 `{"file", "line", "entity"}`。
  2. `verify_snapshot_entity_mentions(snap_text, source_rel)`：
     - 扫描非围栏行中 `- **涉及的类/模块...**：`（单行形式与多行子列表形式）；
     - 单行形式按括号外分隔符（`、` / `，` / `,`）拆分首句实体项，拦截纯反引号裸名（如 `` `httpx` ``、`` `django.http.JsonResponse` ``）；多行子列表拦截无任何说明文字的纯反引号条目。
- **验证命令**：
  `pytest tests/test_symbol_provenance.py -v`

---

## Task 2：接入 `verify_lesson.py` 与 `verify_feature.py` 并补充测试

- **修改文件**：
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
- **核心改动**：
  1. 两脚本导入 `verify_entity_project_grounding` 与 `verify_snapshot_entity_mentions`，分别校验 `README.md` 与所有 Tier 1 快照；
  2. 返回 JSON 新增 `missing_entity_project_grounding` 与 `bare_entity_mentions`，并纳入 `has_errors` 判定；
  3. 补充端到端单测验证漏写「在本项目中解决什么问题」和快照裸报类名均会被拦截，补齐后通过。
- **验证命令**：
  `pytest tests/test_verify_lesson.py tests/test_verify_feature.py -v`

---

## Task 3：更新模板、Skill 规范、版本水位（`2.16.0`）与结构测试

- **修改文件**：
  - `skills/project-technical-mentor/templates/lesson-guide.md`
  - `skills/project-technical-mentor/templates/feature-guide.md`
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/references/teaching-style.md`
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`
  - `tests/test_skill_structure.py`
- **验证命令**：
  `pytest -v`

---

## Task 4：全量测试、惯用法审查与对账收口

- 运行 `pytest -v` 确认全部通过；
- 落盘 `docs/superpowers/evidence/2026-12-28-project-grounded-entity-explanations-idiom-review.md` 与 `docs/superpowers/reconciliation/2026-12-28-project-grounded-entity-explanations.md`。
