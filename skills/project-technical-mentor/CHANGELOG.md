# Changelog — `project-technical-mentor`

本日志记录 `project-technical-mentor` Skill 每个版本的核心设计思路、暴露出的实际问题以及对应的架构演进决策，便于后续回溯与迭代。

---

## [v2.4.0] - 2026-12-11 — 反强行合理化、代码缺陷定性标注与 Checkpoint 风险前置提示

### 设计动机
- 原规范虽规定了三层来源隔离并禁止把反模式包装成官方最佳实践，但“讲清选型与实现 Why”的默认叙事仍容易导致 Agent 在面对明显 Bug 或低质量实现时过度善意解读、强行圆场。
- 两步确认 Checkpoint 未提前暴露扫描到的疑似 Bug 或严重非最佳实践，缺少“先修代码再出课”还是“保留为反面教材如实讲解”的决策入口。

### 核心变更
- **新增反强行合理化硬规则（`SKILL.md`、`references/official-docs-policy.md`、`references/teaching-style.md`）**：明确区分「合理工程取舍」「`【非最佳实践/可改进】`」与「`【潜在 Bug/安全风险】`」，严禁为明确缺陷、安全漏洞或反模式编造“设计取舍”理由。
- **强化课程模板与快照讲解检视（`templates/lesson-guide.md`、`references/source-grounding-and-commits.md`）**：要求在 `【AI 分析/建议】` 与快照「边界与易错点」中对发现的缺陷/反模式显式定性标注，并给出影响与正确做法对照。
- **Checkpoint 前置代码风险提示（`SKILL.md`）**：在 `init` 与 `lesson` 的两步确认阶段按需单列发现的明显 Bug、安全隐患或严重非最佳实践，交由用户决定先修代码还是作为反面教材/待修警示写入课程。

---

## [v2.3.0] - 2026-12-10 — 目录结构与文件变化独立章节、按需组织实践与 `refresh` 历史回填

### 设计动机
- 原课程结构聚焦端到端链路与单文件快照精读，缺少对项目目录全景、每阶段文件增删改重命名（`A/M/D/R`）以及文件组织方式的空间视角讲解。
- 当 Skill 模板演进后，已有课程无法通过重跑 `init` 或 `lesson` 安全升级结构。

### 核心变更
- **新增独立第 2 节「项目目录结构与本阶段文件变化」**：
  - `2.1 目录与文件职责`：第 1 课展示项目目录结构全景与关键文件定位（含未进快照的支撑文件）；第 2 课及以后仅展示本阶段增量变化树（`[A]`/`[M]`/`[R]`/`[D]`），避免每课重复贴整棵仓库树，并与第 6 节「快照阅读顺序」形成宏观定位 → 微观精读的分工。
  - `2.2 文件组织方式与最佳实践`：第 1 课必讲；第 2 课及以后**按需触发**（仅在出现新目录、新分层或目录重构时展开），严格遵循三层来源隔离，区分官方框架约定与社区惯例。
- **脚本层同步增强**：
  - `scripts/scan_repo.py` 新增 `project_structure` 字段（Git 仓库严格取 `HEAD` 已提交文件树，过滤噪声与输出目录）。
  - `scripts/diff_manifest.py` 新增 `changed_files_status`（基于 `git diff --name-status -M` 或非 Git 哈希对比输出 `A/M/D/R/C`），并新增 `--lesson <id_or_number>` 参数用于按 `.manifest.json` 历史 `from_commit..to_commit` 复算单课文件变化。
- **新增 Workflow 5：`refresh`**：支持 `refresh --lesson <编号/id>` 与 `refresh --all`，按历史 commit 锚点安全升级已有课程 `README.md` 结构，严格保留既有 `snapshots/` 精读讲解、`USER_SUPPLEMENTS` 受保护区与 `.manifest.json` 推进状态。

---

## [v2.2.0] - 2026-12-09 — 快照分段精读与代码讲解深度强化

### 发现的问题（来自 `ChineseHealthCare` 第 1 课实测复盘）
- README 与 `snapshots/*.md` 均停留在高层概括：多职责长文件（如 68 行 `settings.py`、50 行 `compose.yaml`、41 行 `0002_seed_home.py`）顶部仅挂 2~4 行摘要，下方直接倾倒整份未分段代码，缺少对非显而易见语法、关键参数和跨文件契约的拆解。
- README 中直接将 `#L...` 附在 `.md` 快照链接上，因快照内存在标题与讲解块导致行号偏移。

### 核心变更
- **明确 README 与快照分工**：README 聚焦全局主线与设计取舍，`snapshots/*.md` 承担代码精读层。
- **硬性分段门槛与四类必讲点**：在 `SKILL.md`、`references/source-grounding-and-commits.md`、`references/teaching-style.md` 与 `templates/lesson-guide.md` 中规定：超过 25 行或含 2 个及以上独立职责块的快照**必须**拆成多段代码围栏，逐段配 `### 讲解 N｜<主题>`，覆盖「核心语句与语法/框架机制、关键参数与取值原因、跨文件契约、边界与易错点」，并补充正反范例与生成后深度自检。
- **修正快照引用格式**：快照链接不再直接携带源码 `#L...` 片段，原文件路径与行号统一保留在括号内的溯源标注中。

---

## [v2.1.0] - 2026-12-08 — 本地自足课程与快照讲解

- 课程 README 改为“目标与边界 → 必需概念 → 端到端链路 → 关键设计取舍 → 快照阅读顺序”，让首次接触技术栈的读者只读本课 Markdown 就能理解项目写法；官方链接保留作依据与延伸阅读。
- 快照就地讲解采用代码围栏外的 Markdown 段落，讲清作用、关键写法、为何这样用及关联文件。讲解与源码事实分离，不推断未经证实的作者意图。
- `export_snapshots.py --verify` 对比全部源码围栏按顺序拼接的内容与目标 commit。重复导出保留已有讲解；不匹配时报错；无法无损封装的无末尾换行或非 UTF-8 文件明确跳过。
- 更新教学风格、源码规范、脚本契约、课程模板、官方资料政策与仓库使用说明；旧课快照和 `USER_SUPPLEMENTS` 继续受保护。

---

## [v2.0.0] - 2026-12-08 — 课程驱动重构（Lesson-Driven Architecture）

### 发现的问题（来自真实项目 `ChineseHealthCare` 实战检验）
1. **缺少「为什么用这项技术（Why）」的解释**：v1 的单项技术手册模板只要求用 2~3 句话说明「在本项目中的角色」，生成结果偏重“它是什么、在干什么”，缺少面向初学者的选型动机（解决什么痛点、为什么不用其他方案、不用它会遇到什么问题）。
2. **按技术横切导致文档零散、缺乏项目整体视角**：同一工程目标（如 M0 阶段搭建可部署、可备份的 Wagtail 骨架）和同一个源码文件（如 `0002_seed_home.py`、`compose.yaml`）被切碎分散在 6 个独立 `tech/*.md` 文件中，读起来像零散的参考卡片，而不是一门“为了完成阶段目标 → 选型 → 协同落地”的实战课程。
3. **代码随提交演进后容易看串**：只引用 `path/to/file#L12-L45 (commit sha)` 时，当后续提交扩写或重构该文件，初学者打开当前工作区文件看到的是完全不同的代码，而手动敲 `git show` 对照的门槛过高。

### 核心设计思路与变更
1. **文档组织模式升级（方案 A：课程为主 + 轻量技术索引）**
   - 取消平行的 `tech/<slug>.md` 分册维护，避免两套文档重复与内容漂移。
   - 改为 `lessons/<NN-stage-slug>/` 独立课程文件夹，每次调用围绕一个提交阶段生成一课；同时在根 `README.md` 提供「课程目录（按项目阶段）」与「技术维度知识索引（按技术栈跳转）」双重视角。
2. **强化「Why 优先」与「项目整合视角」**
   - 新增 `templates/lesson-guide.md` 替代 `templates/tech-manual.md`，强制每课按「本课目标与代码范围 → 技术选型与为什么（Why） → 本阶段实现脉络（跨技术串联） → 新技术与新代码详解（三层来源隔离） → 演进优化笔记 → 问答沉淀」组织。
   - 强化跨课去重：前序课程已讲过的技术基础不在新课重复科普，仅一句话回顾并链接前课，新课只聚焦新目标、新技术/新特性与新代码。
3. **每课自带只读 `.md` 源码快照（`scripts/export_snapshots.py`）**
   - 每课在 `lessons/<NN-stage-slug>/snapshots/<rel_path>.md` 保存本课核心源码在对应 commit 时的完整只读快照。
   - 使用 Python 脚本通过 `git show <commit>:<path>` 自动提取，避免大模型手抄出错与 token 浪费。
   - 采用 `.md` 代码块封装（而非直接保留 `.py`/`.ts` 原后缀），既保留语法高亮和点击跳转，又**彻底避免目标仓库的 `pytest`、`ruff`、`mypy`、`eslint`、`tsc` 等工具误扫历史快照**。
4. **命令语义升级与课程自动定位规则**
   - 命令由 `init` / `update` / `add` / `supplement` 演进为更贴合课程语义的 `init`（生成第 1 课）/ `lesson`（别名 `next`，默认基于 `last_commit..HEAD` 生成下一课，可选 `--to <commit>`）/ `add` / `supplement`。
   - 升级 `.manifest.json` 至 **Schema v2**（新增 `lessons[]` 记录课次、commit 区间、核心源码、快照列表与课内沉淀；保留 `technologies` 支持跨课去重与索引）。
   - `diff_manifest.py` 新增 `--to <commit>` 支持及 `changed_files_by_lesson` 归类，兼容 Schema v1/v2。
   - 为 `add` 与 `supplement` 建立「显式 `--lesson` 指定 → `.manifest.json` 文件/commit 区间自动匹配 → 歧义确认 / 最新课兜底」三层定位规则；`add` 补录旧课时使用该课 `to_commit` 提取快照以保证时间线自洽。

### 保留的核心不变量
- `HEAD`-Only Dirty Worktree Gate（绝不把未提交代码写入教学文档或快照）。
- 官方文档版本对齐（Context7 优先 + 官方 Web 降级 + `【未通过官方文档核验】` 显式标注）与三层来源严格隔离。
- `<!-- USER_SUPPLEMENTS_START --> ... <!-- USER_SUPPLEMENTS_END -->` 受保护区零破坏。
- 反注水原则（不写未用特性，不生成练习题/进度表/独立可运行示例工程）。

---

## [v1.0.0] - 2026-12-07 — 初始版本（Tech-Manual Architecture）

### 设计目标与思路
- 建立以真实多语言项目源码和 Git Commit 为入口的通用教学文档 Skill，兼容 Codex 与 Antigravity (agy)。
- 采用「全局导读 `README.md` + 官方版本索引 `RESOURCES.md` + 单项技术精简手册 `tech/<slug>.md`」混合结构，按前置依赖规划学习路线图。
- 构建零第三方强依赖的确定性脚本底座：`scripts/scan_repo.py`（多语言依赖与框架扫描 + Git 状态检测）与 `scripts/diff_manifest.py`（Commit 区间增量差异与非 Git 哈希降级）。
- 确立四条核心工作流（`init` / `update` / `add` / `supplement`）、两步确认 Checkpoint、三层来源隔离、Commit 实质性优化判定门槛与 `USER_SUPPLEMENTS` 受保护区机制。
