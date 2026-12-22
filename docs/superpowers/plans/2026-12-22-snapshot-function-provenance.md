# Implementation Plan: 快照函数归属就近标注与确定性符号事实/门禁校验（v2.14.0）

- **Spec**：`docs/superpowers/specs/2026-12-22-snapshot-function-provenance-design.md`
- **日期**：2026-12-22
- **目标版本**：`v2.14.0`

---

## Task 1：TDD 实现 `scripts/symbol_provenance.py`

- **新建文件**：
  - `skills/project-technical-mentor/scripts/symbol_provenance.py`
  - `tests/test_symbol_provenance.py`
- **核心能力**：
  1. `extract_source_symbols(source_text, source_rel, *, repo_path=None, python_env=None)`：
     - Python（`.py` / `.pyi`）：标准库 `ast` 抽取顶层函数与类方法（跳过嵌套在函数内部的局部闭包），记录 `qualname`、`name`、`class_name`、`bases`、`decorators`、`calls_super_same_name`、`lineno`、`recommended_tag`、`confidence`、`evidence`；
     - 可选静态外部基类源码追溯（`_resolve_base_methods()`）：按 `repo_path` → `.venv`/`site-packages` 静态定位导入基类的 `.py` 文件并用 `ast.parse` 递归解析基类定义的方法/属性集合（最大深度 8，带缓存，零 `import` 副作用），输出 `mro_complete` 与 `defined_in_base`；
     - JS/TS（`.js` / `.mjs` / `.cjs` / `.ts` / `.tsx`）：轻量词法/正则抽取顶层函数与 `class ... [extends ...]` 类方法，识别 `super.<name>(` 与 Stimulus 生命周期（`connect`/`disconnect`/`initialize`）；
     - 非函数型文件自动返回空列表。
  2. `verify_snapshot_provenance(snap_text, source_rel, *, repo_path=None, python_env=None)`：
     - 解析快照 Markdown 中的非略读代码围栏与紧邻上方讲解区（从最近的 `###`/`####` 标题到该围栏开标签之前），将全部围栏拼接为完整源码并把函数定义行映射到所属围栏（复杂函数多围栏拆分仅校验定义行所在的首个围栏）；
     - 校验纯自定义豁免声明（合法则跳过逐函数标签；若存在继承/框架装饰器/`super()`/已知约定则报 `invalid_pure_custom_exemption`）；
     - 解析紧邻讲解区中的函数名与 4 类标准标签（`[框架覆写]`、`[框架约定]`、`[框架钩子/入口]`、`[自定义]`，允许冒号后附来源说明），输出 `untagged_functions` 与 `mismatched_function_tags`。
  3. CLI 入口：`python3 symbol_provenance.py <repo_path> --commit <ref> --files <f1> ... [--python-env <path>] [--non-git]`，输出 JSON 事实清单供写讲解前消费。
- **验证命令**：
  `pytest tests/test_symbol_provenance.py -v`

---

## Task 2：接入 `verify_lesson.py` 与 `verify_feature.py`

- **修改文件**：
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
- **核心改动**：
  1. 在两脚本中导入 `symbol_provenance.verify_snapshot_provenance`，对每个已存在的 Tier 1 快照执行函数归属防漏标与防错标检查；
  2. 返回 JSON 新增 `untagged_functions` 与 `mismatched_function_tags`，并纳入 `has_errors` 判定；
  3. `verify_feature.py` 新增可选 `--repo` 与 `--python-env` 参数，`verify_lesson.py` 新增可选 `--python-env` 参数（默认从 `--repo` 自动探测 `.venv`）；
  4. 补充单元测试覆盖：混合文件漏标拦截、多函数显式点名通过、纯自定义文件合法豁免、伪纯自定义声明拦截、`super()` / 装饰器 / 命名约定 / MRO 错标拦截、略读段落自动豁免、非函数文件零误报，以及更新现有测试夹具确保已有用例全绿。
- **验证命令**：
  `pytest tests/test_verify_lesson.py tests/test_verify_feature.py -v`

---

## Task 3：更新 Skill 规范、版本水位与结构测试

- **修改文件**：
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`
  - `tests/test_skill_structure.py`
- **核心改动**：
  1. 在 `source-grounding-and-commits.md` 写入 4 类标准归属标签、混合文件就近标注语法、纯自定义文件顶部声明豁免与 `symbol_provenance.py` 事前事实抽取说明；
  2. 在 `SKILL.md` 的 `Core Invariants`、`Script Invocation & Fallback`、各 Workflow 与 `refresh` 差距审计中同步函数归属标注与 `symbol_provenance.py`；
  3. 同步更新 `feature-track.md`、`manifest-and-incremental.md` 版本水位至 `"2.14.0"`，新增 `CHANGELOG.md` `[v2.14.0]` 条目并更新根 `README.md`；
  4. 更新 `tests/test_skill_structure.py` 新增 `test_v2_14_snapshot_function_provenance_rules()` 并对齐版本断言。
- **验证命令**：
  `pytest -v`

---

## Task 4：全量测试、真实仓库抽检、惯用法审查与对账收口

- **验证动作**：
  1. 运行全套 `pytest -v` 确认 100% 通过；
  2. 使用 `symbol_provenance.py` 对 `E:\Workspace\Python\ChineseHealthCare` 真实源码（`llm/admin_views.py`、`articles/models.py`、`articles/admin/taxonomy_views.py`、`articles/llm/translator.py`、`static/llm/js/llm_provider_test.js`）做只读实测抽检，确认能准确识别所有已知框架覆写/约定/钩子/自定义函数；
  3. 落盘 `docs/superpowers/evidence/2026-12-22-snapshot-function-provenance-idiom-review.md` 与 `docs/superpowers/reconciliation/2026-12-22-snapshot-function-provenance.md`（按流程完成增量审查与对账）。
