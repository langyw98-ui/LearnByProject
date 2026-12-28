# Changelog — `project-technical-mentor`

本日志记录 `project-technical-mentor` Skill 每个版本的核心设计思路、暴露出的实际问题以及对应的架构演进决策，便于后续回溯与迭代。

---

## [v2.16.0] - 2026-12-28 — 技术实体「本项目问题绑定」与快照防裸报门禁

### 设计动机
- 实证审计 `ChineseHealthCare` 全部 4 门课与 71 份源码快照发现两类脱离项目场景的高频问题：① 课程正文第 3.1 节「首次登场实体与前置概念」卡片仅有「基本功能 / 使用场景 / 基本使用方法」三栏，模型常把「使用场景」写成通用百科话术（如 Nginx、uv、OpenAI SDK、Pydantic、Fernet 等），未讲清该技术在本项目中具体解决了什么痛点；② 71 份快照共 122 处 `- **涉及的类/模块**：` 中有 12 处直接裸报类名/库名（如 `httpx`、`JsonResponse`、`ListingButton`、`ObjectList`），缺少就地用途与问题绑定说明。

### 核心变更
- **首次登场实体卡片升级为四要素（`templates/lesson-guide.md`、`templates/feature-guide.md`、`SKILL.md`）**：
  - 保留「基本功能」「使用场景」「基本使用方法」，强制新增独立子项 **`- **在本项目中解决什么问题**：`**（专项线亦支持 `在本专项中解决什么问题`），要求紧扣本项目真实痛点与不可替代原因，禁止泛化百科话术。
- **快照「涉及的类/模块」禁止裸报名字（`references/source-grounding-and-commits.md`）**：
  - 要求每项必须写清「是什么 + 在本段代码解决什么问题」，严禁仅用顿号/逗号罗列裸类名。
- **新增两项确定性门禁（`scripts/symbol_provenance.py`、`scripts/verify_lesson.py`、`scripts/verify_feature.py`）**：
  - 新增 `verify_entity_project_grounding()`（输出 `missing_entity_project_grounding`）与 `verify_snapshot_entity_mentions()`（输出 `bare_entity_mentions`）并接入双轨校验脚本；版本水位升级至 `"2.16.0"` 并纳入双轨 `refresh` 审计项。

---

## [v2.15.0] - 2026-12-23 — 代码快照块前置「功能简介 + 存在必要性」讲解规范与门禁

### 设计动机
- 对 `ChineseHealthCare` 全部 215 个 `####` 代码段精读小节的量化审计发现：**30.7%（66/215）** 的小节直接跳入「涉及的类/模块」「跨文件契约」「关键参数」等技术细节，未先用 1~2 句话说明代码段/函数做什么用（功能简介），也普遍缺少“为什么必须有这段代码（存在必要性）”的工程动机铺垫，且多函数合并块常漏掉部分函数简介。

### 核心变更
- **确立代码块双必讲前置项（`references/source-grounding-and-commits.md`、`SKILL.md`、`references/feature-track.md`）**：
  - 每个非略读、非续段、非纯 `import` 代码围栏上方必须先写 `- **功能简介**：`（What，多函数合并块逐个简述不遗漏）与 `- **存在必要性**：`（Why，说明解决什么具体问题或为何不能依赖默认行为），再展开其余技术要点；
  - 复杂函数分阶段拆围栏仅首个围栏必写（第 2/3… 阶段续段豁免），共享文件 `[非本专项上下文 · 略读]` 块与纯 `import` 块自动豁免。
- **双轨确定性门禁升级（`scripts/symbol_provenance.py`、`scripts/verify_lesson.py`、`scripts/verify_feature.py`）**：
  - 新增 `verify_snapshot_block_intros()` 并接入 `verify_lesson.py` 与 `verify_feature.py`，输出 JSON 新增 `missing_block_intros` 纳入失败判定；版本水位升级至 `"2.15.0"` 并纳入双轨 `refresh` 审计项。

---

## [v2.14.0] - 2026-12-22 — 快照函数归属就近标注与确定性符号事实/门禁校验

### 设计动机
- 实测复盘 `ChineseHealthCare`（`v2.13.0`）已生成的源码快照发现：尽管规范已要求区分「框架固定插槽」与「自定义函数」，但由于缺乏统一的可扫读标签和程序化门禁，同一类/同一代码块中仍普遍存在框架覆写与自定义方法混杂未划界（如 `SuperuserOnlyPermissionPolicy._is_superuser()` 与 6 个 `BasePermissionPolicy` 覆写方法混写）、框架隐式命名约定漏标（如 Django `Form.clean_api_key()` 与 Wagtail `IndexView._get_title_column()`），导致初学者难以直观建立框架能力边界认知。

### 核心变更
- **确立 4 类函数/方法归属就近标注规范与分级防注水策略（`references/source-grounding-and-commits.md`、`SKILL.md`、`references/feature-track.md`）**：
  - 统一 4 类标准标签（支持冒号后附来源说明）：`[框架覆写]`、`[框架约定]`、`[框架钩子/入口]`、`[自定义]`；
  - 混合文件须在每个非略读代码块紧邻上方显式点名并标注每个函数/方法（禁止用“其余 N 个方法”模糊省略；复杂函数跨围栏拆段仅校验定义所在首个围栏）；
  - 纯自定义业务文件（无外部基类继承、无框架装饰器、无 `super()` 与已知约定）允许在顶部 `## 模块定位与核心组成` 统一声明豁免，避免机械刷标签。
- **新增事前符号事实抽取与共享核验引擎（`scripts/symbol_provenance.py`，纯 Python 标准库零依赖）**：
  - 静态解析 Python（`ast`）与 JS/TS 函数/方法，支持可选 `.venv` / `site-packages` 外部基类源码静态 `ast.parse` 追溯（含 `from .base import *` 星号重导出，绝不 `import` 执行目标代码），在写讲解前输出确定性推荐标签与证据。
- **双轨门禁升级（`scripts/verify_lesson.py`、`scripts/verify_feature.py`）**：
  - 新增 `untagged_functions`（防漏标）与 `mismatched_function_tags`（防错标：拦截 `super()` 标自定义、无基类标覆写、框架装饰器/命名约定标自定义、伪纯自定义豁免及静态 MRO 冲突）；`verify_feature.py` 新增可选 `--repo` 与 `--python-env` 参数；版本水位升级至 `"2.14.0"` 并纳入双轨 `refresh` 审计项。

---

## [v2.13.0] - 2026-12-21 — 三层「总-分-总」精读结构、方案 C 函数分级拆分与快照门禁升级

### 设计动机
- 实测复盘 `ChineseHealthCare` 仓库已生成的 71 份源码快照发现两个普遍痛点：① 第一个“总”（顶部 `## 模块定位与核心组成`）效果较好，但“分”未落到函数/方法粒度——26 份快照存在 `>=45` 行的单代码块（最高达 348 行），0 份使用 `####` 函数级拆分，导致知识点远离对应代码；② 全部 71 份快照均缺少模块小结与文件级收束总结（“总-分-总”的第二个“总”缺失）；③ 80~180 行的复杂业务函数缺乏分阶段贴近代码的精读方法。

### 核心变更
- **快照精读升级为三层「总-分-总」+ 方案 C 三档函数分级（双轨共享，`references/source-grounding-and-commits.md`、`SKILL.md`、`references/feature-track.md`）**：
  - **文件级**：`## 模块定位与核心组成`（总）→ `### 讲解 N`（分）→ `## 本文件总结`（总）。
  - **模块级**：多函数/多配置段模块内采用「模块总览 → 以函数/方法（非函数文件按配置段/模板区块）拆出 `#### N.M` 紧贴代码精读 → 本模块小结」。
  - **复杂函数级（方案 C，纯文字流程，不用 Mermaid）**：简单短 helper（≤ 15~20 行）可合理合并并逐个点名；常规函数（20~50 行）独立 `####` 小节；复杂业务函数（> 50 行或含 ≥ 3 个业务阶段/重试状态机/多路降级分支）先用纯文字写清输入/输出契约与编号执行主线，再按业务阶段拆成 2~4 个紧邻代码围栏逐段精读（天然兼容 `export_snapshots.py --verify` 逐字节拼接保真），最后写函数小结。
  - **共享文件适配（专项线）**：`[本专项核心]` 段落完整执行总-分-总与函数级拆解，`[非本专项上下文 · 略读]` 维持 1~2 句略读并豁免 60 行拆分阈值，文件末尾同样写 `## 本文件总结`。
- **课程正文同步「总-分-总」叙事（`references/teaching-style.md`、`templates/lesson-guide.md`、`templates/feature-guide.md`）**：
  - 时间线第 6 节与专项线第 5 节的核心讲解模块统一落实「模块/本层总览 → 分项精读 → 本模块/本层小结」。
- **确定性校验门禁升级（`scripts/verify_lesson.py`、`scripts/verify_feature.py`）**：
  - `shallow_tier1_snapshots` 新增 `has_file_summary` 校验（要求包含 `## 本文件总结` 等二级总结标题）；
  - 新增 `oversized_code_blocks` 校验：默认拦截超过 60 行的非略读代码围栏（`--max-block-lines` 可配），自动豁免 `略读` 段落；版本水位同步至 `"2.13.0"` 并纳入双轨 `refresh` 审计项。

---

## [v2.12.0] - 2026-12-21 — 平行功能纵向专项路线（`feature`）、共享文件焦点精读与 `help` 速查

### 设计动机
- 时间线课程路线（`lessons/`）擅长按 Git 提交阶段从 0 到 1 演进，但一个完整业务功能（如跨多阶段引入的文章多语言与大模型自动翻译）往往分散在 M0、M1、M1.5 等多课中。读者希望随时基于最新 `HEAD`（或指定 Commit），无需先跑 `init`，就能纵向搞懂单个功能从底层基础设施到前端交互的完整实现。
- 真实代码库中大量关键文件（如 `settings.py`、`urls.py`、共享 `models.py`/`service.py`、`wagtail_hooks.py`）同时承载多个功能，需要既保留源码逐字节保真、又在讲解层突出本专项焦点的机制，同时防止双轨维护命令（`add`/`supplement`/`refresh`）互相写串。

### 核心变更
- **新增平行功能纵向专项路线（`SKILL.md` Workflow 6、`references/feature-track.md`、`templates/feature-guide.md`、`templates/feature-readme-guide.md`）**：
  - 独立目录与元数据：`features/<feature-slug>/`、`features/README.md` 与 `features/.manifest.json`（Feature Manifest Schema v1，`"track": "feature"`），与时间线 `lessons/` + `.manifest.json` 物理与元数据双隔离、互不引用，仅共享 `RESOURCES.md`。
  - 锚定 `HEAD` 或 `--commit <sha>`（非 Git 支持 `export_snapshots.py --non-git`），采用「**第 2 节用户视角全景定锚 + 第 5 节默认 `--direction bottom-up` 自底向上逐层拆解**（可选 `--direction top-down`）」的 9 节结构。
- **共享文件“源码保真 + 焦点精读”规范**：
  - Tier 1 共享文件仍导出完整源文件并通过 `export_snapshots.py --verify` 逐字节校验；顶部 `## 模块定位与核心组成` 声明本专项聚焦段落，围栏外分段标题用 `### 讲解 N｜[本专项核心] <主题>` 展开四类必讲点，其余段落用 `### 讲解 N｜[非本专项上下文 · 略读] <主题>` 仅 1~2 句交代背景。
- **双轨对称别名与防呆路由（Anti-Cross-Write Gate）**：
  - 确立 `lesson add|supplement|refresh` 与 `feature add|supplement|refresh`（及 `--lesson` / `--feature` / `--feature-global` / `--all-features`）对称别名，支持 `refresh --feature <slug> [--to <commit>]` 升级专项代码锚点；确立「显式作用域优先 → 单轨存在自动路由 → 双轨并存歧义单句确认、严禁盲猜写串」路由门禁。
- **确定性校验门禁 `scripts/verify_feature.py`**：
  - 新增纯标准库脚本 `scripts/verify_feature.py`，校验 Tier 1 快照完整性与引用、共享文件 `[本专项核心]` 标注、Tier 2 精确点名、第 7 节三档阅读深度、`USER_SUPPLEMENTS` 受保护区与相对路径零断链。
- **内置 `help` 命令与仓库根 `README.md` 全面完善（`SKILL.md` Workflow 7、`README.md`）**：
  - 新增只读零副作用 `help`（支持 `help feature` / `help timeline` / `help <command>`），并更新根 `README.md` 补充双轨对比、7 条命令与参数速查、双轨结构预览及防呆路由说明。

---

## [v2.11.0] - 2026-12-20 — `[M]/[R]/[D]` 变更全自动校验门禁与可选基线/设计文档动因溯源

### 设计动机
- 实测复盘已有 4 门课暴露出三类自动化盲区：① `verify_lesson.py` 仅核对 `.manifest.json` 自己登记的清单，未反向对照 Git 真实 `from_commit..to_commit` 变更，无法自动拦截被遗漏的 `[D]` 删除文件（如第 3 课迁移/删除的 `docs/deployment.md`）或被误标为 `[A]` 的 `[R]` 重命名旧路径（如 `docs/staging-certificate-renewal.md`）；② 跨课复现的 `[M]` 全量快照（如多课均出现的 `config/settings.py`）缺少强制的本课增量标记；③ 解释 `[M]`/`[D]`/`[R]` 动因时，若仓库存在基线/设计/ADR 文档（如 `docs/baseline/`），将其作为可选历史证据源可显著提升推断可靠性，但又不能设为必需前置条件或越界读取未来 `HEAD` 文档。

### 核心变更
- **`scripts/verify_lesson.py` 升级为 Git 闭环校验门禁（新增 `--repo` 参数）**：
  - 反向拉取 `from_commit..to_commit` 经 `file_scope.py` 过滤的真实部署/构建/运维变更，硬校验：`uncovered_git_changes`（`[A]`/`[M]`/`[R]` 零遗漏）、`unmentioned_deleted_files`（`[D]` 必点名并交代）、`unmentioned_renamed_old_paths`（`[R]` 必提旧路径）、`unmarked_modified_snapshots`（跨课复现 `[M]` 快照必含本课增量标记）、`section7_missing_snapshots` / `section7_missing_depth_labels`（第 7 节三档阅读深度硬校验）。
- **确立可选基线/设计文档动因溯源规则（`SKILL.md`、`references/source-grounding-and-commits.md`、`references/teaching-style.md`）**：
  - 解释 `[M]`/`[D]`/`[R]` 动因时，若仓库在 `to_commit` 存在基线/需求/架构/ADR 文档，优先通过 `git show <to_commit>:<path>` 结合 commit message 提升推断可靠性；若仓库无此类文档，则仅基于代码 diff 推断，不将设计文档设为必需资料。
- **版本水位升级（`references/manifest-and-incremental.md`）**：`skill_version` 与 `template_version` 升级至 `"2.11.0"`。

---

## [v2.10.0] - 2026-12-20 — 第 7 节「快照阅读顺序」新增三档「来源与阅读深度」标注

### 设计动机
- `v2.9.0` 通过 Tier 1 / Tier 2 分级已经过滤了非部署文件与低信号样板，但进入 Tier 1 快照的文件内部仍存在阅读深度差异（例如 `manage.py`、`config/wsgi.py`、`0001_initial.py` 这类框架样板/工具生成文件，与 `config/settings.py`、`models.py`、`compose.yaml` 等核心手写/定制文件在阅读顺序表中权重相同），容易让初学者在框架样板上过度深挖，而简单二分为“自动生成 vs 手写”又容易把重度定制的框架骨架文件误标为“自动生成”或违背 Git 事实溯源边界。

### 核心变更
- **第 7 节「快照阅读顺序」新增三档「来源与阅读深度」列（`templates/lesson-guide.md`、`references/teaching-style.md`）**：
  - 统一使用 4 列紧凑表（`顺序 | 文件与关注点 | 来源与阅读深度 | 与下一步的联系`），为每份快照标注三档之一：
    - `略读 · 框架样板 / 工具生成`（了解来源与职责即可，无需手写或逐行深究）；
    - `精读 · 框架骨架 + 项目定制`（路径遵循框架约定，重点读本项目定制的配置、路由与字段）；
    - `精读 · 项目手写`（本项目独立编写的业务、架构或运维代码，重点理解设计动机与关键参数）。
- **版本水位与 `refresh` 审计同步（`SKILL.md`、`references/manifest-and-incremental.md`）**：
  - `skill_version` / `template_version` 升级至 `"2.10.0"`，将第 7 节是否具备三档「来源与阅读深度」标注纳入 `refresh` 能力差距审计项。

---

## [v2.9.0] - 2026-12-20 — 实机部署/构建/运维范围收束、Tier 1/Tier 2 全覆盖与自动校验门禁

### 设计动机
- `v2.8.0` 在已导出的单文件快照精读上表现扎实，但在大型里程碑实测复盘中暴露出三个结构性缺口：① “哪些文件需要讲解”缺少确定性准入边界，导致课程既可能混入测试/CI/过程文档等非部署内容，又会在新增文件较多时主观抽样、静默漏掉前端 JS、HTML 模板、运行时 Prompt、轻量视图/表单/异常与本地运维脚本，或用 `static/articles/js/*.js` 等通配符一带而过；② `uv.lock` 等构建锁文件被一刀切忽略，缺少对其依赖锁定与构建契约的必要说明；③ 缺少生成后的自动覆盖度与相对路径断链校验，人工编写时容易遗留断链。

### 核心变更
- **确立「实机部署/构建/运维」准入红线与 Tier 1 / Tier 2 两级全覆盖（`SKILL.md`、`references/teaching-style.md`、`references/source-grounding-and-commits.md`、`templates/lesson-guide.md`）**：
  - 准入范围限定为实机部署、镜像/依赖构建与线上运维会用到的文件（应用源码、模板、静态 JS/CSS、运行时 Prompt、国际化 `.po`、自定义数据迁移、构建配置与依赖锁文件如 `uv.lock`、容器编排与部署/运维脚本及实机运维手册）；测试/评测/E2E、CI/IDE、开发过程文档、二进制与纯自动生成常规迁移默认排除。
  - 准入文件按重要性分为 **Tier 1（导快照分段精读）** 与 **Tier 2（在模板第 6 节专设「支撑代码、构建与运维文件要点」逐个精确点名做 2~5 句实质讲解，严禁通配符折叠；锁文件不导全量快照，归入 Tier 2 讲清锁定与构建契约）**。
- **脚本层新增确定性预分类与覆盖度/断链校验门禁（`scripts/file_scope.py`、`scripts/scan_repo.py`、`scripts/diff_manifest.py`、`scripts/verify_lesson.py`）**：
  - `scan_repo.py` 与 `diff_manifest.py` 新增 `file_classification`（`deploy_build_ops` / `excluded`）预分类输出，辅助 Checkpoint 零遗漏分级。
  - 新增 `scripts/verify_lesson.py`：在 `export_snapshots.py --verify` 之外自动校验 Tier 1 快照存在性与精读结构、Tier 2 文件在正文中的精确路径覆盖度，以及全课 `.md` 相对路径零断链。
- **Manifest 与 `refresh` 升级（`references/manifest-and-incremental.md`）**：
  - `skill_version` / `template_version` 升级至 `"2.9.0"`；`lessons[]` 新增可选 `explained_files` 字段登记 Tier 2 覆盖台账；`refresh` 差距审计纳入实机部署/构建/运维文件漏讲、非部署内容清理与断链检查。

---

## [v2.8.0] - 2026-12-18 — 快照顶部模块总览与段内类/模块就地讲解

### 设计动机
- `v2.7.0` 虽在 `README.md` 第 3 节补齐了顶层首次登场实体的三要素讲解，但实测抽查 `snapshots/*.md` 发现三个阅读痛点：① 快照顶部直接进入 `### 讲解 1`，缺少模块整体定位与类/函数清单；② 代码段中具体出现的细分外部基类、组件、校验器与工具类（如 `TitleColumn`、`BaseButton`、`URLValidator`、`DecimalField`、`ClassVar`、`Orderable` 等）仍缺少就地说明；③ 自定义类的职责定位与抽象动机（为什么拆出这个类）不够突出。

### 核心变更
- **快照顶部新增 `## 模块定位与核心组成`（`references/source-grounding-and-commits.md`、`SKILL.md`）**：
  - 要求每份源码快照在 `### 讲解 1` 前用 2~4 句话交代本文件在项目中的整体职责、独立成模块的原因以及核心类/函数/配置段清单。
- **快照段内新增「涉及的类/模块」就地讲解（`references/source-grounding-and-commits.md`、`SKILL.md`）**：
  - 严禁篡改代码块内源码（保持 `--verify` 逐字节保真），在围栏外每段 `### 讲解 N` 就地说明该段首次出现的外部基类/组件/工具类是什么、基本功能及为何在此使用，并点明自定义类的职责与抽象动机。
- **版本水位升级（`references/manifest-and-incremental.md`）**：`skill_version` 与 `template_version` 升级至 `"2.8.0"`，并将快照模块总览与类/模块就地讲解纳入 `refresh` 审计项。

---

## [v2.7.0] - 2026-12-18 — 首次登场实体三要素讲解（基本功能 / 使用场景 / 基本用法）

### 设计动机
- `v2.6.0` 实测复盘发现：课程虽然在框架扩展点（第 5 节）与项目设计取舍（第 6 节）上非常扎实，但对**第一次登场的外部库、核心基类、组件、模块或 CLI 工具**（如 `Wagtail`、`Gunicorn`、`StreamField`/`StructBlock`、`Snippet`、`Pydantic`、`Stimulus`、`DeepEval`、`Playwright` 等），往往默认读者已经认识它们而直接跳进项目的高级配置或边界修补，缺少“它是什么 → 何时用 → 最基本怎么用”的入门铺垫。

### 核心变更
- **升级第 3 节为「首次登场实体与前置概念」（`templates/lesson-guide.md`、`references/teaching-style.md`、`SKILL.md`、`templates/readme-guide.md`）**：
  - 确立「首次登场必讲规则」：凡本课**首次实际使用**的外部框架/库、核心组件/基类、关键模块或基础设施/CLI 工具，必须以紧凑卡片列表逐一讲清三要素——**基本功能（是什么）**、**使用场景（何时用、为何引入）**、**基本使用方法（最小入门用法/工作流 + 项目落点）**。
  - 明确颗粒度与反注水边界：前课已讲实体严格去重（仅当新课首次用到新子组件/新基类时补充）；不展开基础语言语法；明确第 3 节（入门扫盲）↔ 第 5 节（框架 IoC 插槽）↔ 第 6 节（项目架构取舍）的三层分工。
- **快照精读层同步补齐首次登场辅助实体说明（`references/source-grounding-and-commits.md`）**：
  - 要求对代码段中首次出现、未在第 3 节展开的辅助类/库函数（如 `BeautifulSoup`、`lru_cache`、`PasswordInput(render_value=False)`）用 1–2 句话就地交代其基本功能与用法。
- **版本水位与 `refresh` 审计项升级（`references/manifest-and-incremental.md`、`SKILL.md`）**：`skill_version` 与 `template_version` 升级至 `"2.7.0"`，`refresh` 能力差距审计新增第 3 节首次登场实体覆盖度检查。

---

## [v2.6.0] - 2026-12-16 — 框架槽位逐个拆解（反打包规则）与接口契约解释强化

### 设计动机
- `v2.5.0` 实测复盘发现：第 5 节表格按 5 大类把十几个不同职责的框架槽位（配置键、类属性、生命周期方法、钩子）打包塞进同一行，且快照「框架插槽归属」仅列举了槽位名字和大致时机，导致初学者虽然知道了“哪些是框架槽位”，却依然不理解**每个槽位本身的功能含义**以及**框架对它的输入/输出/原地修改契约**。

### 核心变更
- **新增「反打包规则」、防超宽卡片排版与接口契约解释（`templates/lesson-guide.md`、`references/teaching-style.md`、`SKILL.md`）**：
  - 严禁把多个不同职责的框架槽位打包塞进同一行只报名字；要求按插槽类型分 `### 5.x` 小组、以**紧凑卡片列表**按**单个槽位**（或强配对的一对）展开，逐个讲清「槽位含义、功能与接口契约（填什么 / 传什么 / 返回或原地修改什么）」「触发时机」「本项目落点与用法」与「官方查阅入口」。
  - 新增通用「表格防超宽规则」：任何 Markdown 表格控制在 4 列以内且单元格保持简短，超过 4 个维度或含长段说明时改用分组卡片列表，兼顾 Typora 与 GitHub 的阅读体验。
- **快照讲解层同步补齐槽位含义与接口契约（`references/source-grounding-and-commits.md`）**：
  - 禁止在快照「框架插槽归属」中只罗列槽位名字，要求对代码段中出现的每个新槽位用一句话讲清其功能含义与输入/输出契约。
- **版本水位升级（`references/manifest-and-incremental.md`）**：`skill_version` 与 `template_version` 升级至 `"2.6.0"`。

---

## [v2.5.0] - 2026-12-16 — 框架扩展点与触发机制独立章节、快照插槽归属标注与破坏式 `refresh` 升级

### 设计动机
- 初学者阅读基于框架（如 Django/Wagtail、FastAPI、Spring Boot、Next.js 等）的项目代码时，核心痛点往往是控制反转（IoC）带来的“黑盒感”：不清楚为什么在特定函数、类属性或约定文件中做配置就会生效，也不知道框架留出了哪些扩展插槽、何时触发、去哪查阅同类扩展点。
- `v2.3.0` 引入的 `refresh` 限制为非破坏式补丁且禁止改动已有快照讲解层，当 Skill 模板或讲解规范发生较大演进时，无法把旧课彻底重塑到最新教学质量标准，也缺少版本水位与能力差距审计机制。

### 核心变更
- **新增独立第 5 节「框架扩展点与触发机制」（`templates/lesson-guide.md`、`references/teaching-style.md`、`SKILL.md`）**：
  - 按需触发（纯运维/无框架扩展点变动时一句话略过），通过 5 列结构表按 5 类通用插槽（总控配置、约定文件扫描、基类属性/生命周期方法覆写、钩子与信号、请求管道/模板覆写）系统拆解「框架固定契约名 vs 本项目自定义名」「谁在何时调用/生效」「本项目落点与作用」与「官方扩展点查阅入口」。
  - 原第 5–8 节顺延为第 6–9 节，同步更新 `templates/readme-guide.md` 与 `README.md`。
- **快照精读层强化插槽归属标注（`references/source-grounding-and-commits.md`）**：
  - 升级四类必讲点第 1 项，要求凡涉及框架覆写方法、约定类属性、钩子/信号或中间件的代码段，必须显式标明「框架固定插槽（由 `<框架>` 在 `<时机>` 自动触发）」与「本项目自定义函数（由 `<调用方>` 显式调用）」。
- **升级 Workflow 5：`refresh` 为能力驱动的破坏式重塑机制（`SKILL.md`、`references/manifest-and-incremental.md`）**：
  - 在 `.manifest.json` 中引入 `skill_version` 与各课 `template_version`；`refresh` 执行前先做**能力差距审计（Capability Gap Audit）**，对照最新 Skill 规范逐课列出缺失能力。
  - 以最终课程教学效果为唯一目标，允许破坏式章节重组、正文重写与默认同步升级 `snapshots/*.md` 围栏外讲解层（可选 `--readme-only` 跳过快照）；严格守住三条底线：① 历史 `from_commit..to_commit` 锚点不变；② 快照源码围栏经 `export_snapshots.py --verify` 逐字节保真；③ `USER_SUPPLEMENTS` 受保护区原样保留并迁移。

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

### 发现的问题（来自真实项目第 1 课实测复盘）
- README 与 `snapshots/*.md` 均停留在高层概括：多职责长文件（如配置汇总 `settings.py`、容器编排 `compose.yaml`、数据迁移脚本等）顶部仅挂 2~4 行摘要，下方直接倾倒整份未分段代码，缺少对非显而易见语法、关键参数和跨文件契约的拆解。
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

### 发现的问题（来自真实项目实战检验）
1. **缺少「为什么用这项技术（Why）」的解释**：v1 的单项技术手册模板只要求用 2~3 句话说明「在本项目中的角色」，生成结果偏重“它是什么、在干什么”，缺少面向初学者的选型动机（解决什么痛点、为什么不用其他方案、不用它会遇到什么问题）。
2. **按技术横切导致文档零散、缺乏项目整体视角**：同一工程目标（如初始化阶段搭建可部署、可备份的 Web 应用骨架）和同一个源码文件（如数据迁移脚本、`compose.yaml`）被切碎分散在多个独立 `tech/*.md` 文件中，读起来像零散的参考卡片，而不是一门“为了完成阶段目标 → 选型 → 协同落地”的实战课程。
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
