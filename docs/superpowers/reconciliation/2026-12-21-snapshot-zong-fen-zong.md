# Spec 对账记录：代码快照与课程模块「总-分-总」结构化精读升级（v2.13.0）

- **日期**：2026-12-21
- **比对文档清单**：
  - 本轮 Spec：`docs/superpowers/specs/2026-12-21-snapshot-zong-fen-zong-design.md`
  - 本轮 Plan：`docs/superpowers/plans/2026-12-21-snapshot-zong-fen-zong.md`
  - 惯用法审查证据：`docs/superpowers/evidence/2026-12-21-snapshot-zong-fen-zong-idiom-review.md`
  - 长期文档：`README.md`、`skills/project-technical-mentor/SKILL.md`、`skills/project-technical-mentor/CHANGELOG.md`、`references/*.md`、`templates/*.md`
  - 说明：本仓库为纯 Python 标准库脚本 + Agent Skill 仓库，无 Django/PRD/TDD/里程碑文件；已完成双轨规范、模板、脚本与单元测试的逐项交叉核查。

## 四象限差异摘要

1. **已满足（Aligned）**
   - **三层「总-分-总」+ 方案 C 三档函数分级（双轨共享生效）**：`references/source-grounding-and-commits.md`、`SKILL.md` 与 `references/feature-track.md` 均完整落地文件级（`## 模块定位与核心组成` → `### 讲解 N` → `## 本文件总结`）、模块级（模块总览 → 函数/配置段级 `#### N.M` → 本模块小结）与复杂函数级（纯文字契约与编号主线、不使用 Mermaid 流程图 → 按业务阶段拆 2~4 个紧邻围栏 → 函数小结）规范。
   - **课程正文模块同步「总-分-总」**：`references/teaching-style.md`、`templates/lesson-guide.md`（第 6、7 节）与 `templates/feature-guide.md`（第 5、7 节）同步确立模块级总-分-总节奏。
   - **确定性校验门禁升级**：`scripts/verify_lesson.py` 与 `scripts/verify_feature.py` 均新增 `has_file_summary` 校验与 `oversized_code_blocks`（默认 60 行阈值、支持 `--max-block-lines`、自动豁免含 `略读` 标记段落），`export_snapshots.py` 保持零改动。
   - **版本水位与 `refresh` 审计同步**：`manifest-and-incremental.md`、`feature-track.md`、`SKILL.md`、`CHANGELOG.md`（`[v2.13.0]`）与根 `README.md` 口径完全一致。
   - **单元测试覆盖**：`tests/test_verify_lesson.py`、`tests/test_verify_feature.py` 与 `tests/test_skill_structure.py` 均已补齐回归用例。
2. **未满足 / 偏差（Gaps & Deviations）**
   - 本阶段遗漏：无。
   - 后续阶段规划：外部目标仓库（如 `ChineseHealthCare`）可通过 `refresh` 按本版规范重塑历史课程。
3. **超出范围 / 工程增强（Scope Additions）**
   - 无。
4. **需求矛盾 / 文档冲突（Contradictions & Conflicts）**
   - 0 项冲突；跨文件版本号（`2.13.0`）、60 行阈值、纯文字流程约定与共享文件略读豁免规则完全一致。
