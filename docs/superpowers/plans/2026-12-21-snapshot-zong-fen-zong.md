# Implementation Plan: 代码快照与课程模块「总-分-总」结构化精读升级（v2.13.0）

- **对应 Spec**：`docs/superpowers/specs/2026-12-21-snapshot-zong-fen-zong-design.md`
- **日期**：2026-12-21
- **验证命令**：`pytest -q`

---

## Task 1：TDD 升级 `scripts/verify_lesson.py` 与 `scripts/verify_feature.py`

1. **先写/更新单元测试（红灯）**：
   - 更新 `tests/test_verify_lesson.py`：
     - 为既有有效快照 fixture 补上 `## 本文件总结`；
     - 新增用例：缺失文件级总结（`has_file_summary == False`）时判定 `status == "failed"` 并记录到 `shallow_tier1_snapshots`；
     - 新增用例：快照中出现超过 `60` 行的未拆分代码围栏时记录到 `oversized_code_blocks` 并失败；拆分为多个 `<= 60` 行围栏后通过；
     - 新增用例：含 `[非本专项上下文 · 略读]` / `略读` 标记的 `### 讲解` 段落豁免超大块检查。
   - 更新 `tests/test_verify_feature.py`：
     - 为 `_write_snapshot` 辅助函数默认追加 `## 本文件总结`（支持 `include_summary: bool = True` 参数）；
     - 新增用例：缺失 `## 本文件总结` 触发 `shallow_tier1_snapshots`（`has_file_summary: False`）；
     - 新增用例：核心段落中出现 `> 60` 行代码围栏触发 `oversized_code_blocks` 并失败；而位于 `### 讲解 N｜[非本专项上下文 · 略读]` 下的 `> 60` 行代码围栏被正确豁免。
2. **实现脚本门禁（绿灯）**：
   - 修改 `skills/project-technical-mentor/scripts/verify_lesson.py`：
     - 增加 `_FILE_SUMMARY_RE = re.compile(r"^##\s+.*(总结|小结)", re.MULTILINE)` 与 `DEFAULT_MAX_CODE_BLOCK_LINES = 60`；
     - 新增 `_find_oversized_code_blocks(text, max_lines=...)`（统计每个 fenced block 行数，自动识别上方最近 `### 讲解` 标题是否含 `略读` 标记予以豁免）；
     - 在 `shallow_tier1_snapshots` 中纳入 `has_file_summary`，在返回字典与 `has_errors` 中纳入 `oversized_code_blocks`（可选支持 `--max-block-lines` CLI 参数，默认 `60`）。
   - 修改 `skills/project-technical-mentor/scripts/verify_feature.py`：
     - 同步加入 `has_file_summary` 检查与 `oversized_code_blocks` 检测（豁免 `[非本专项上下文 · 略读]` / 略读段落），返回一致的 JSON 字段。
3. **验证**：运行 `pytest tests/test_verify_lesson.py tests/test_verify_feature.py -q` 全通过。

---

## Task 2：升级核心规范文档与模板（双轨生效）

1. **`skills/project-technical-mentor/references/source-grounding-and-commits.md`**：
   - 将第 2 节快照讲解层升级为**三层「总-分-总」+ 方案 C 三档函数分级**（简单 helper 合理合并、常规函数独立 `####` 小节、复杂业务函数纯文字主线 + 阶段拆围栏精读 + 函数小结，明确不用 Mermaid 流程图）；
   - 补充非函数型文件适配规则、共享文件略读豁免规则、更新正反范例与 `verify_lesson.py` 门禁说明。
2. **`skills/project-technical-mentor/references/teaching-style.md`**：
   - 在 2.1 节补充课程正文核心讲解模块与快照一致的「总-分-总」叙事要求，同步更新快照精读分工说明。
3. **`skills/project-technical-mentor/references/feature-track.md`**：
   - 更新第 5 节共享文件焦点精读规范：`[本专项核心]` 段落执行模块级+函数级总-分-总、`[非本专项上下文 · 略读]` 维持 1~2 句略读并豁免 60 行检查、文件末尾必含 `## 本文件总结`；
   - 更新第 7 节 `verify_feature.py` 校验清单，版本水位同步至 `2.13.0`。
4. **`skills/project-technical-mentor/templates/lesson-guide.md` 与 `templates/feature-guide.md`**：
   - 在 `lesson-guide.md` 第 6 节（关键设计取舍）与第 7 节（快照阅读顺序）补充「总-分-总」与函数级/复杂函数阶段精读规范；
   - 在 `feature-guide.md` 第 5 节（自底向上逐层拆解）与第 7 节（快照精读顺序）补充「总-分-总」与共享文件适配规范。
5. **`skills/project-technical-mentor/SKILL.md`、`references/manifest-and-incremental.md`、`CHANGELOG.md`、`README.md`**：
   - 更新 `SKILL.md` Core Invariants 第 4 条、`refresh`（时间线 + 专项线）能力差距审计项与脚本校验说明；
   - 更新 `references/manifest-and-incremental.md` 中 `skill_version` / `template_version` 示例至 `"2.13.0"` 及 `verify_lesson.py` 说明；
   - 在 `CHANGELOG.md` 顶部新增 `[v2.13.0]` 演进记录，并同步更新仓库根 `README.md` 的版本特性描述。

---

## Task 3：补齐结构回归测试、全量测试与增量惯用法审查

1. 更新 `tests/test_skill_structure.py`，新增断言覆盖「总-分-总」、「本文件总结」、三档函数分级、复杂函数分阶段纯文字精读以及 `v2.13.0` 版本同步。
2. 运行全量测试：`pytest -q`。
3. 执行第二阶段 `framework-idiom-review`（运行 `ast_idiom_scan.py --mode incremental` 并落盘 `docs/superpowers/evidence/2026-12-21-snapshot-zong-fen-zong-idiom-review.md`）。
4. 按 `spec-reconciliation` 核对本仓库文档一致性并呈报收尾结果。
