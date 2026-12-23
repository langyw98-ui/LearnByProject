# Implementation Plan: 代码快照块前置「功能简介 + 存在必要性」讲解规范与门禁（v2.15.0）

- **Spec**：`docs/superpowers/specs/2026-12-23-snapshot-code-intro-and-rationale-design.md`
- **日期**：2026-12-23
- **目标版本**：`v2.15.0`

---

## Task 1：在 `scripts/symbol_provenance.py` 实现 `verify_snapshot_block_intros()` 并补齐单测

- **修改文件**：
  - `skills/project-technical-mentor/scripts/symbol_provenance.py`
  - `tests/test_symbol_provenance.py`
- **核心实现**：
  1. 扩展 `_parse_snapshot_blocks()`，在每个 block 字典中保留 `code_lines`；
  2. 新增 `_is_pure_import_block(code_lines, ext)` 与 `_is_continuation_phase_block(blk, b_idx)`：
     - 跳过略读块（`is_skim == True`）；
     - 跳过续段围栏（`preceding_prose` 匹配 `第\s*[2-9]\s*阶段|阶段\s*[2-9]`，或非首块且首条非空代码行以 `>= 4` 空格或 `\t` 缩进）；
     - 跳过纯 `import` 块（Python 块 `ast.parse` 仅含 `Import`/`ImportFrom`/文档字符串）；
  3. 其余非略读代码块检查 `preceding_prose` 是否同时包含 `功能简介` 与 `存在必要性`，缺失任一项即记录 `{source, line, missing_intro, missing_rationale}`。
- **验证命令**：
  `pytest tests/test_symbol_provenance.py -v`

---

## Task 2：接入 `verify_lesson.py` 与 `verify_feature.py` 并更新测试夹具

- **修改文件**：
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
- **核心改动**：
  1. 两脚本导入 `verify_snapshot_block_intros`，对每个 Tier 1 快照校验并汇总 `missing_block_intros` 纳入 `has_errors` 与返回 JSON；
  2. 更新既有单测夹具补齐 `功能简介` 与 `存在必要性`，并新增端到端用例验证漏写拦截与豁免行为。
- **验证命令**：
  `pytest tests/test_verify_lesson.py tests/test_verify_feature.py -v`

---

## Task 3：更新 Skill 规范、版本水位（`2.15.0`）与结构测试

- **修改文件**：
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`
  - `tests/test_skill_structure.py`
- **验证命令**：
  `pytest -v`

---

## Task 4：全量验证、惯用法审查与对账收口

- 运行全量 `pytest -v` 确认全部通过；
- 落盘 `docs/superpowers/evidence/2026-12-23-snapshot-code-intro-and-rationale-idiom-review.md` 与 `docs/superpowers/reconciliation/2026-12-23-snapshot-code-intro-and-rationale.md`。
