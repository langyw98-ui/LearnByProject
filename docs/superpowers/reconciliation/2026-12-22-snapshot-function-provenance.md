# Spec Reconciliation: 快照函数归属就近标注与确定性符号事实/门禁校验（v2.14.0）

- **日期**：2026-12-22
- **关联 Spec**：`docs/superpowers/specs/2026-12-22-snapshot-function-provenance-design.md`
- **关联 Plan**：`docs/superpowers/plans/2026-12-22-snapshot-function-provenance.md`
- **惯用法审查凭证**：`docs/superpowers/evidence/2026-12-22-snapshot-function-provenance-idiom-review.md`

## 四象限对账摘要

1. **已实现且与 Spec 一致**：
   - 新增纯标准库 `skills/project-technical-mentor/scripts/symbol_provenance.py`（支持 Python AST、JS/TS 轻量抽取、`.venv` 静态外部基类源码追溯含星号重导出、Django CBV HTTP 方法约定、`untagged_functions` 与 `mismatched_function_tags` 校验与 CLI 事前事实抽取）。
   - `verify_lesson.py` 与 `verify_feature.py` 均接入 `verify_snapshot_provenance()`，新增 `untagged_functions` / `mismatched_function_tags` 字段与 `--python-env`（`verify_feature.py` 同步补齐 `--repo`）。
   - `SKILL.md`、`references/source-grounding-and-commits.md`、`references/feature-track.md`、`references/manifest-and-incremental.md`、`CHANGELOG.md`（`[v2.14.0]`）与根 `README.md` 全部同步更新至 `v2.14.0`。
   - 新增 `tests/test_symbol_provenance.py`，扩展 `tests/test_verify_lesson.py`、`tests/test_verify_feature.py` 与 `tests/test_skill_structure.py`。
2. **代码有但 Spec 未列（良性补充）**：
   - 真实仓库（`ChineseHealthCare`）实测抽检中发现两项高价值真实模式并当场补齐：① Wagtail/Django `__init__.py` 的 `from .base import *` 星号重导出追踪；② Django CBV `*View*` 子类的 HTTP 方法约定（`get`/`post`/`put`/`patch`/`delete`/`head`/`options` → `[框架约定]`）。
3. **Spec 有但未实现 / 冲突**：无。
4. **文档版本交叉复核**：`feature-track.md`、`manifest-and-incremental.md`、`CHANGELOG.md` 与 `test_skill_structure.py` 的版本水位均已统一对齐 `"2.14.0"`，零残留旧版本冲突。
