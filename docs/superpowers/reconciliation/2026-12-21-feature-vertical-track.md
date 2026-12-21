# Spec 对账记录：功能纵向专项学习路线（Feature Vertical Track）

- **日期**：2026-12-21
- **分支与提交**：`feat/feature-vertical-track`（最新代码提交 `3c9c862`，含惯用法审查证据 `66a597e`）
- **比对文档清单**：
  - 本轮 Spec：`docs/superpowers/specs/2026-12-21-feature-vertical-track-design.md`
  - 本轮 Plan：`docs/superpowers/plans/2026-12-21-feature-vertical-track.md`
  - 长期文档：`README.md`、`skills/project-technical-mentor/SKILL.md`、`skills/project-technical-mentor/CHANGELOG.md`
  - 说明：本仓库为纯 Python 标准库脚本 + Agent Skill 仓库，无 Django/PRD/TDD/里程碑文件；已基于 `git diff --name-status main..HEAD`、全分支终审与全量测试（`python -m pytest tests/ -v`，47 passed）完成增量与全仓目录/契约结构核查。

## 四象限差异摘要

1. **已满足（Aligned）**
   - 平行双轨与目录/元数据物理隔离：`features/`、`features/README.md`、`features/.manifest.json`（Schema v1）、共享 `RESOURCES.md`，既有 `lessons/` 与 `.manifest.json`（Schema v2）零改动。
   - 专项工作流与叙事规范：`SKILL.md` Workflow 6（`feature`）、`references/feature-track.md`、`templates/feature-guide.md`（9 节：先用户视角全景定锚，再自底向上逐层拆解，可选 `--direction top-down`）、`templates/feature-readme-guide.md`。
   - 共享文件焦点精读：`[本专项核心]` 与 `[非本专项上下文 · 略读]` 标注，与 `export_snapshots.py --verify` 源码逐字节保真兼容。
   - 双轨维护命令与防呆路由：`add` / `supplement` / `refresh` 支持 `--feature` / `--lesson` 及对称别名 `lesson/feature add|supplement|refresh`，`refresh --feature` 支持 `--to <commit>`，双轨歧义强制单句确认。
   - 全局 `help` 命令与完善根 `README.md`：`SKILL.md` Workflow 7（`help`）、`README.md` 双轨对比/目录预览/7 条命令与参数速查、`CHANGELOG.md` `[v2.12.0]`。
   - 确定性校验脚本与测试：`scripts/verify_feature.py`（纯标准库，6 项门禁）与 `tests/test_verify_feature.py`、`tests/test_skill_structure.py`（全量 47 passed）。
2. **未满足 / 偏差（Gaps & Deviations）**
   - 本阶段遗漏：无。
   - 后续阶段规划：无。
3. **超出范围 / 工程增强（Scope Additions）**
   - `verify_feature.py` 新增 `_configure_utf8_stdio()` 兼容 Windows 控制台 UTF-8 输出，无额外副作用。
4. **需求矛盾 / 文档冲突（Contradictions & Conflicts）**
   - 0 项冲突；跨文件命令、参数、Schema 字段、版本号（`2.12.0`）与标记口径完全一致，无需额外回补修改文档。
