# Teaching Style & Scope Guidelines

## 1. Language Convention

- **Default language**: Write explanatory prose in concise **Chinese**, while keeping code identifiers, configuration keys, CLI commands, and standard technical terms in their original **English** (e.g., ORM, Middleware, QuerySet, `select_related`, `compose.yaml`).
- **Override**: Switch prose to English if the user explicitly requests English or the target repository's documentation standard requires English.
- **Tone**: Clear, direct, mentor-style technical writing. Prefer short paragraphs, bullet points, Mermaid flowcharts, and compact comparison tables over walls of text. **表格防超宽规则**：任何 Markdown 表格控制在 **4 列以内**且单元格保持简短；超过 4 个维度或含长段说明/代码签名的内容，必须改用「分组小节 + 嵌套卡片列表」，避免在 Typora、GitHub 等窄屏阅读器中挤压变形。

## 2. Project-Driven Narrative & "Why" First

Every lesson must read like a cohesive engineering class rather than a disconnected reference sheet:

1. **Start from the stage goal**: State clearly what business capability or engineering milestone this commit range delivers.
2. **Explain "Why" before "How"**: For every newly introduced technology or significant feature in the lesson, explicitly answer:
   - What concrete problem or pain point would this project hit without it?
   - Why was this technology/pattern chosen over common alternatives in this project's context?
   - What minimal prerequisite concepts (1–3 terms) are required to read this lesson's code?
3. **Integrate across files and technologies**: In「本阶段实现脉络（项目整合视角）」, walk through the stage end-to-end (e.g., data/request flow or build/deploy chain) so the learner sees how multiple files and technologies cooperate, instead of splitting one task (such as a migration or container setup) across isolated tech files.
4. **Drill into new code with 3-layer separation**: Present official idioms, the project's actual implementation (linking to the lesson's read-only snapshots), and AI engineering commentary clearly separated.

## 2.1 本地阅读自足

- README 依次回答目标与边界、项目目录结构与本阶段文件变化、首次登场实体（基本功能/场景/用法）与前置概念、端到端链路、框架扩展点与触发机制、关键设计取舍、各快照的阅读顺序。读者只打开本课 Markdown 也应能说出项目目录边界、新引入组件/类/工具是什么及怎么用、主要文件的职责、框架如何自动发现并调用这些代码以及它们之间的协作方式；官方链接保留作依据和进阶阅读。
- 讲解本课引用的关键写法时，按“输入或前提 → 代码做什么 → 参数为何这样设置 → 对后续链路的影响”组织。包括项目实际使用的环境变量转换、安全设置、依赖同步、容器健康依赖与卷、服务启动、迁移、CI 或备份命令等；按真实源码选择，不机械列全。
- 明确区分源码事实、官方机制、教学分析。参数选择的作者动机若没有提交记录或文档支持，就标为教学推断或待核实；不要把推测写成作者意图。已知但未完成的验证或部署不能写成既成事实。
- **反强行合理化**：讲解“为何这样写”仅适用于合理的工程设计或有依据的权衡；当代码存在明显 Bug、安全隐患、逻辑错误或非最佳实践时，**严禁强行编造合理理由**，必须诚实定性（`【潜在 Bug/安全风险】` 或 `【非最佳实践/可改进】`），说明触发条件/影响，并对照官方推荐给出正确写法。
- README 与快照明确分工，且两边核心讲解模块统一采用「**总-分-总**」结构：**README 负责全局主线**（目标与边界、目录结构与文件变化、首次登场实体与前置概念、端到端链路、框架扩展点与触发机制、关键设计取舍、快照阅读顺序；每个核心讲解模块先一句话总览定位与问题，再分项拆解官方机制/实际写法/工程分析，最后收束本模块结论与上下游衔接），**快照（`snapshots/*.md`）负责代码精读**（按「文件级总-分-总 → 模块级总-分-总 → 复杂函数纯文字主线分阶段精读」紧贴代码逐段拆解）。不要两边都只写高层摘要而漏掉具体代码讲解；涉及核心设计取舍时，README 可附 3~10 行关键片段并指向对应快照讲解小节。
- 快照按 `references/source-grounding-and-commits.md` 执行三层「总-分-总」与方案 C 三档函数复杂度分级（超过 25 行或含多个职责块必须分段，非略读单块代码围栏默认 ≤ 60 行，复杂函数用纯文字编号主线 + 阶段拆围栏精读，末尾必含 `## 本文件总结`）以及四类必讲点（核心语法/机制、关键参数与取值原因、跨文件契约、边界与易错点），仍不逐行注释普通 `import` 或自解释语法。

## 2.2 项目目录结构、文件变化与组织实践

每课在独立章节「2. 项目目录结构与本阶段文件变化」提供空间视角，遵循以下分工与防注水规则：

1. **第 1 课全景 vs 第 N 课增量变化**：
   - **第 1 课（`init`）**：展示当前提交下过滤噪声后的精简项目目录树，交代顶层目录边界与核心/关键支撑文件的一句话职责。
   - **第 2 课及以后（`lesson`）**：**禁止重复贴出整棵仓库目录树**，改为仅展示本阶段相比上一课的增量目录与文件变化，并明确标注 `[A]`（新增）、`[M]`（修改）、`[R]`（重命名，注明旧路径）、`[D]`（删除）。
   - **范围聚焦与噪声过滤**：目录树仅聚焦**实机部署、构建与运维会用到的文件**（含应用源码、模板、静态资源、运行时 Prompt、国际化词条、自定义数据迁移、构建配置与依赖锁文件如 `uv.lock`、容器编排、部署/运维脚本与实机运维手册）；测试/评测/E2E（`tests/`、`e2e/`、`evals/`）、CI/IDE 配置（`.github/`、`.vscode/`）、开发过程文档（`docs/superpowers/` 等）、二进制资产、缓存、构建产物及教学文档输出目录自身默认过滤（一句话注明已过滤即可，不占篇幅）。
2. **宏观定位、Tier 2 要点与微观精读的分工（零静默漏讲 + 避免重复）**：
   - **第 2 节（宏观层）**：负责目录边界与本阶段涉及的实机部署/构建/运维文件变化清单；已导快照标明「见快照（Tier 1）」，未导快照的支撑文件与构建锁文件标明「见第 6 节要点（Tier 2）」。
   - **第 6 节支撑要点小节（Tier 2 代码/构建要点层）**：对每一个未导出快照但属于实机部署/构建/运维范围的新增或实质改动文件（如 `uv.lock` 等锁文件、轻量视图/表单/异常、HTML 模板、CSS、辅佐型 JS/脚本、非核心 Prompt、实机运维手册），**必须逐个精确点名**并用 2~5 句讲清核心逻辑/构建契约及与 Tier 1 的上下游关系；**严禁只写文件名或用 `static/articles/js/*.js`、`prompts/**/*.md` 通配符折叠**。
   - **第 7 节（微观层）**：负责 Tier 1 核心快照文件按端到端链路的阅读顺序、**来源与阅读深度标注**与上下游衔接；代码逐段拆解留在 `snapshots/*.md`。必须为每份快照明确标注三档之一——`略读 · 框架样板 / 工具生成`（了解来源与作用即可，无需手写）、`精读 · 框架骨架 + 项目定制`（重点读项目定制部分）、`精读 · 项目手写`（核心实现精读），避免学习者在标准样板上耗费过多精力，也避免把重度定制的骨架文件误标为“自动生成”。不要在第 2 节与第 7 节把同一批文件机械解释两遍。
   - **`[M]` / `[R]` / `[D]` 变更的完整交代与动因溯源**：
     - 对前课已讲过的 `[M]` 文件，本课聚焦本阶段新增或实质改动（旧逻辑指回前课）；若重新导出 Tier 1 快照，须在快照中标明 `[本课新增]` / `[本课改动]` / `[沿用第 X 课]` 增量边界。
     - 对实机部署/构建/运维范围的 `[R]` 重命名文件，须在 2.1 节与正文中同时标明新路径与旧路径（`old_path`）；对 `[D]` 删除文件，须在 2.1 节标 `[D]` 并交代为何删除及由谁替代，严禁静默消失。
     - 解释 `[M]`/`[D]`/`[R]` 动因时，**若仓库在 `to_commit` 存在基线/需求/架构/ADR 文档（如 `docs/baseline/`），优先结合该历史版本的文档与 commit message 提升推断可靠性；若仓库无此类文档，则完全基于代码 diff 推断并在 `【AI 分析/建议】` 中标明，不将设计文档设为必需前置条件**。
3. **文件组织方式与最佳实践（按需触发）**：
   - **第 1 课必讲**：剖析本项目的整体目录组织模式。
   - **第 2 课及以后按需触发**：仅当本阶段出现**结构性目录演进**（如引入新分层/新子模块、`settings/` 多环境拆分、新增 `deploy/` 或 `frontend/`、目录重构迁移）时才展开讲解；若仅沿用前课结构增改常规业务文件，一句话注明「本阶段沿用第 X 课目录约定，无结构性调整」即可，严禁每课硬凑套话。
   - **三层来源隔离**：严格区分【官方文档/框架约定】（如可核验的框架目录约定）、【本项目实际组织】与【AI 分析/建议】；社区惯例不得包装为官方文档规范。

## 2.3 首次登场实体讲解（基本功能 / 使用场景 / 基本用法）

初学者在阅读实战项目时，除了框架控制反转，另一大常见障碍是**陌生实体直接进高阶用法**：课程未先说明某个库、组件、基类、模块或工具本身是什么、何时该用、最基本怎么用，就直接跳进项目里的复杂配置或边界修补。每课第 3 节「首次登场实体与前置概念」专门补齐这一层入门认知：

1. **必须覆盖的实体范围（仅限本课首次出现）**：
   - 本课首次引入的外部框架、库与基础设施/CLI 工具（如 `Wagtail`、`uv`、`Gunicorn`、`Nginx`、`Lego`、`Pydantic`、`Fernet`、`Stimulus`、`DeepEval`、`Playwright`）。
   - 本课首次使用的核心框架基类/组件（如 `StreamField`/`StructBlock`/`ListBlock`、`Snippet` 与 Mixin 组合、`ParentalKey`/`ClusterableModel`、`ModelViewSet`、`BaseSiteSetting`、`BaseMachineTranslator`）。
   - 本课首次用到且对理解架构有门槛的标准库或语言/数据库机制（如 `typing.Protocol`、`pg_advisory_xact_lock`、`GNU gettext`）。
2. **每个首次登场实体的必讲三要素（紧凑卡片排版）**：
   - **基本功能（是什么）**：一句话讲清核心定位与能力，必要时点明与相似实体的区别（如 `Snippet` vs `Page`、`ModelViewSet` vs `SnippetViewSet`、`Pydantic` vs `dataclass`）。
   - **使用场景（何时用）**：什么问题适合用它、什么场景不需要用它，以及本项目在本阶段为何引入它。
   - **基本使用方法（怎么用）**：给出最小入门用法（核心命令、典型工作流或 2~5 行最小代码骨架），并指向本项目落点快照。
3. **颗粒度与反注水边界**：
   - **跨课严格去重**：前课已介绍过的实体不在新课重复科普（仅当新课首次用到该框架下的**全新子组件/新基类**时，只介绍新子组件）。
   - **不展开基础语言语法**：不对编程语言基础语法或极常见内置操作（如 `for`/`dict`/`import`、`os.environ`、`json.loads`）写卡片。
   - **与第 5 节、第 6 节的分工**：第 3 节讲实体本身的“入门三要素（是什么 / 何时用 / 最小怎么用）”；第 5 节讲框架自动发现与回调插槽的“契约与触发时机”；第 6 节讲本项目把多个实体组合落地时的“架构取舍、复杂边界与缺陷复盘”。

## 2.4 框架扩展点与触发机制（破除控制反转黑盒）

初学者阅读基于框架（如 Django/Wagtail、FastAPI、Spring Boot、Next.js、Rails 等）的项目时，最大障碍往往不是语言语法，而是**控制反转（IoC）**：代码里看不到显式调用，却因为设置了某个类属性、覆写了某个方法或放了某个约定文件而自动生效。每课第 5 节「框架扩展点与触发机制」专门消除这种黑盒感：

1. **按 5 类通用插槽归类**：
   - **总控配置**：启动时由框架读取的全局配置键（如 `INSTALLED_APPS`、`MIDDLEWARE`、`next.config`、Spring `application.yml`）。
   - **约定文件/目录自动扫描**：框架启动或构建时按固定文件名/路径自动发现的入口（如 `apps.py`、`wagtail_hooks.py`、`management/commands/`、`app/page.tsx`）。
   - **基类属性与生命周期方法覆写**：继承框架基类后，框架主流程在固定节点读取的类属性或调用的方法（如 `base_form_class`、`clean()`、`get_context()`、`dispatch()`）。
   - **事件钩子与信号（Hooks / Signals / Listeners）**：通过装饰器或注册函数挂接到框架生命周期事件上的回调。
   - **请求管道与模板/资源覆写**：按优先级顺序执行的中间件、路由表、或利用查找顺序覆写上游第三方包的模板与资源。
2. **反打包、防超宽排版与必讲四要素**：
   - **禁止打包堆砌与超宽表格**：严禁把多个不同职责的配置键、类属性或钩子打包塞进同一行只报名字，也禁止使用 5 列以上的超宽表格；必须按插槽类型分 `### 5.x` 小组，以**紧凑卡片列表**按**单个槽位**（或强配对的一对，如 `parent_page_types`/`subpage_types`）逐一展开。
   - **槽位含义与接口契约（核心）**：对每个槽位必须讲清两件事——① 它本身控制框架的哪一块行为/功能；② 框架与开发者之间的接口协议（配置项期待什么类型/结构，方法或钩子被调用时框架传入什么参数、期待返回什么值或是否要求原地修改）。
   - **固定契约 vs 自定名称 + 触发时机**：明确区分框架写死的“插槽名”（改名即失效）与本项目自取的类/函数名，并标明精确生效时机（启动期 / 构建期 / 收到请求时 / 表单校验前 / 落库发布后 / 模板渲染前）。
   - **官方查阅入口**：给出对应版本的官方文档扩展点目录链接，让读者知道“以后想改同类行为，应该去哪查框架还留了哪些口子”。
3. **按需触发与跨课去重**：仅本阶段新增或改动了框架扩展点时展开本表；若本课纯属运维脚本或无应用框架扩展点变动，一句话注明并跳过。前课已讲过的扩展机制不重复科普原理，只登记本课新用到的具体插槽。

## 3. Cross-Lesson Deduplication & Project-Scoped Trimming

- **Only document what the project actually uses in this stage**, plus the **minimal prerequisite concepts** strictly necessary to understand those usages.
- **Never repeat fundamentals already taught in earlier lessons**:
  - Brand-new technology in Lesson N → explain Why + minimal prerequisites + official usage + this lesson's code.
  - Previously introduced technology gaining a *new feature* in Lesson N (e.g., Lesson 1 introduced Django settings/migrations; Lesson 2 adds `select_related` and custom template tags) → skip Django basics, link back to Lesson 1 in one sentence, and focus strictly on **why this stage needs the new feature** + official usage + new code.
- Do **not** pad lessons with encyclopedic framework tours or unused features.

## 4. Explicit Non-Goals (Never Generate)

Do **not** generate any of the following:
- Exercises, quizzes, exams, homework, or grading rubrics (`exercises/`).
- Learning progress trackers (`LEARNING_PROGRESS.md`).
- Standalone runnable example repos (`examples/`), Jupyter Notebooks (`notebooks/`), or site generator configs (`mkdocs.yml`). *(Note: per-lesson `snapshots/` are read-only historical copies of the project's own source files at that lesson's commit, not standalone example projects.)*
- Bloated 10+ section boilerplate templates.

## 5. Lesson Folder Layout & Progressive Splitting

- **Default layout**: One independent folder per lesson at `docs/learning/lessons/<NN-stage-slug>/`:
  - `README.md`: The lesson's teaching prose and protected `USER_SUPPLEMENTS` block.
  - `snapshots/<rel_path>.md`: Read-only Markdown-wrapped snapshots of the core source files covered in this lesson.
- **Splitting threshold**: If a single lesson's `README.md` exceeds **400 lines** (e.g., an unusually large milestone), split detailed deep-dives into subfiles inside **that same lesson folder** (e.g., `lessons/<NN-stage-slug>/01-backend.md`, `02-deployment.md`), keeping `lessons/<NN-stage-slug>/README.md` as the lesson overview, stage narrative, reading order, and protected `USER_SUPPLEMENTS` block.
- **Migration rules when splitting**:
  - Preserve every entry inside `<!-- USER_SUPPLEMENTS_START -->` ... `<!-- USER_SUPPLEMENTS_END -->` verbatim in the lesson's `README.md`.
  - Keep `lessons[].doc_path` in `.manifest.json` pointing to `lessons/<NN-stage-slug>/README.md`.
