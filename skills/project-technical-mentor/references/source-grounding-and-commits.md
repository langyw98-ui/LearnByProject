# Source Grounding, Code Snapshots & Commit Evolution

## 1. Source Citation & Snapshot Format

Every reference to the target repository's code must be grounded in actual files read from the repository (at the lesson's target commit) and paired with the lesson's read-only snapshot when exported:

- **With lesson snapshot (preferred)**:
  `` [`config/settings.py`](./snapshots/config/settings.py.md)（原路径：`config/settings.py#L8-L32`, commit `a1b2c3d`） ``
  *(Avoid putting `#L8-L32` directly on the `.md` snapshot link, because Markdown headings and in-place explanation blocks shift line numbers relative to the raw source file; link to the snapshot file or its `### 讲解 N｜<主题>` heading instead, and keep original source line numbers inside parentheses for provenance.)*
- **Without snapshot (minor incidental mention)**:
  `` `path/to/file#L12-L45` (commit `a1b2c3d`) `` (or `(无 Git Commit 记录)` in non-Git repositories).
- **Verification rule**: Read the cited file at the target commit before writing the reference. Never guess line numbers, invent helper paths, or fabricate call chains.

## 2. Per-Lesson Read-Only Code Snapshots (`snapshots/`)

Because source files evolve across milestones, citing only live workspace paths causes beginners to get lost when later commits rewrite or expand those files. Each lesson therefore keeps an independent, read-only copy of its core source files:

- **How to export**: Always use `scripts/export_snapshots.py` (which uses `git show <commit>:<path>`) rather than hand-copying code into Markdown. This guarantees exact fidelity and avoids transcription errors.
- **讲解层（快照承担代码精读职责，三层「总-分-总」结构）**：导出源码后，在代码围栏之外按「**总-分-总**」组织讲解，不伪装成原源码注释；生成器只负责抽取源码，不凭源码自动臆造解释。
  - **第一层：文件级「总-分-总」**：
    1. **顶部必含 `## 模块定位与核心组成`（总）**：在 `### 讲解 1` 之前，用 2~4 句话交代：① 本文件在项目链路中的整体职责；② 为什么要拆成这个独立文件/模块（或为何由本文件承载该配置）；③ 本文件定义的核心类/函数/配置段清单及协作关系，让读者进入代码前先建立全局地图。
    2. **中段按职责模块拆 `### 讲解 N｜<主题>`（分）**：将文件按业务或配置职责拆分为若干讲解模块。
    3. **末尾必含 `## 本文件总结`（总）**：在最后一个代码围栏之后，用 2~4 句话回扣本文件核心执行链路、最关键的设计取舍/风险提示以及与上下游文件的契约衔接，禁止在最后一个代码块后戛然而止。
  - **第二层：模块级「总-分-总」与函数级拆分**：
    - 凡是**超过 25 行**或**包含 2 个及以上独立职责块/函数**的文件，**必须**拆成多个代码围栏，**严禁**在 `### 讲解 N` 顶部集中写几行总述后把 3~10 个函数原封不动塞进一个 60~300+ 行的大代码块里（单块代码围栏默认不得超过 **60 行**，共享文件 `[非本专项上下文 · 略读]` 块除外）。
    - 每个多函数/多配置段的 `### 讲解 N｜<主题>` 内部，同样遵循「**模块总览（总）→ 按函数/方法（或独立配置段/模板区块）拆出 `#### N.M` 紧贴代码精读（分）→ 本模块小结（总）**」：
      - **模块总览（总）**：先说明本模块解决什么问题、包含哪些类/函数及它们之间的协作顺序；
      - **贴近代码的「分」讲解（按方案 C 三档复杂度分级，块前必写「功能简介 + 存在必要性」）**：
        - **块前双必讲前置项（What + Why，防跳入细节）**：每个非略读代码围栏紧邻上方（放在 `函数归属` 之后、其余技术细节之前），必须先用简明语言写清两项：① `- **功能简介**：`（What——这段代码/函数做什么、输入是什么、产出或改变了什么状态；多函数合并块须逐个简述每个函数职责，禁止遗漏）；② `- **存在必要性**：`（Why——为什么必须存在这段代码、去掉会引发什么具体问题或为何不能直接依赖框架默认行为，拒绝“为了代码清晰”类空话）。复杂函数跨多个围栏拆分时，仅首个围栏（`函数总览`）必写「功能简介」与「存在必要性」，第 2/3… 阶段续段围栏豁免；纯 `import` 依赖块与共享文件 `[非本专项上下文 · 略读]` 块自动豁免。
        1. **简单辅助函数（≤ 15~20 行、职责直白）**：允许将紧密关联的 1~3 个短 helper 合并为同一 `#### N.M` 小节，但须紧贴代码逐个点明职责，避免机械碎片化；
        2. **常规业务函数（约 20~50 行、单一职责）**：独立 `#### N.M \`<func>()\`` 小节，采用「函数归属 + 功能简介 + 存在必要性 + 必讲要点 → 完整函数代码围栏 → 必要时 1 句收束」；
        3. **复杂业务函数（> 50 行，或含 ≥ 3 个明显业务阶段 / 重试状态机 / 多路降级分支）**：启用**第三层：函数级「总-分-总」**——① **函数总览（总）**：用**纯文字**写清功能简介、存在必要性、输入/输出契约、关键状态变量与编号执行主线（如 `1. 前置校验 → 2. 降级重试 → 3. 解析校验与自纠错`；**不使用 Mermaid 流程图**，以免破坏快照围栏源码保真）；② **按业务阶段分段贴近代码精读（分）**：将函数体按逻辑阶段拆成 2~4 个紧邻代码围栏（每段 ≤ 60 行），每段代码前紧贴讲解该阶段的业务意图、分支决策、异常/降级路径与边界条件（按顺序拼接仍与原文件逐字节一致）；③ **函数小结（总）**：用 1~2 句总结该函数对调用方的承诺（返回值/异常/副作用）及已知风险或改进点。
      - **非函数型文件适配**（如 `settings.py`、`compose.yaml`、`nginx.conf`、HTML 模板、Dockerfile）：以独立配置段、指令块或模板区块作为 `### 讲解 N` / `#### N.M` 的“分”单元，同样落实“总览 → 贴近代码分段精读 → 小结/总结”。
      - **本模块小结（总）**：多 `####` 拆分的 `### 讲解 N` 末尾用 1~2 句收束本模块内各函数/配置段的数据流闭环与核心要点。
    - 25 行以内且职责单一的短文件可保持单段代码，不强拆无意义的 `####`，但仍须保留顶部 `## 模块定位与核心组成`、核心写法说明与末尾 `## 本文件总结`。
  - **四类必讲点**（代码段中出现以下内容时必须拆开讲透）：
    1. **涉及的类/模块、核心语法与框架插槽归属**：
       - **类与模块就地说明（禁止裸报名字）**：凡代码段**首次出现**外部基类、组件、校验器、工具类或标准库模块（如 `TitleColumn`、`BaseButton`、`URLValidator`、`DecimalField`、`BeautifulSoup`、`ClassVar`、`lru_cache`、`httpx` 等），须用「**涉及的类/模块**」条目就地写清 `` `实体`（是什么 + 在本段代码解决什么问题） ``，**严禁**仅用顿号/逗号裸列 `` `A`、`B`、`C` `` 而不作解释，避免读者边看代码边猜测；凡代码段定义了自定义类，必须先点明**该类的职责定位与抽象动机（为什么拆出这个类）**。
       - **非显而易见的语法与函数/方法归属就近标注（防漏标 + 防错标）**：拆解非显而易见的语言特性、框架约定、CLI 或配置语法（例如 Compose 的 `${VAR:?...}` vs `${VAR:-0}`、Nginx 的 `location ^~`、ORM 数据迁移中的历史模型加载机制）。**凡是包含函数/方法定义的源码快照，写讲解前应先运行 `scripts/symbol_provenance.py` 抽取确定性符号事实（Python 标准库 `ast` + 可选 `.venv` 外部基类静态源码追溯，零执行副作用），并按以下 4 类标准标签就近标明每个函数/方法的来源归属**（支持冒号后附简短来源说明，如 `[框架覆写：Wagtail Page]`）：
         - **`[框架覆写]`**：继承基类并覆写框架定义的方法/属性（名称与签名不可随意改动，如 `Page.get_context()`、`Model.clean()`、`IndexView._get_title_column()`、`BaseMachineTranslator.translate()`）；
         - **`[框架约定]`**：非显式覆写，靠命名或特定属性被框架反射/自动发现（如 Django `Form.clean_<field>()`、Python/Django `__str__`、`class Meta`/`Media`、`short_description`、Stimulus `static values`/`connect()`）；
         - **`[框架钩子/入口]`**：函数名可自定义，但通过装饰器、信号、路由表或前端事件绑定接入框架调用链且签名受框架约束（如 `@hooks.register(...)`、`@receiver(pre_delete)`、`@require_POST` 视图函数、Stimulus `data-action` 动作方法）；
         - **`[自定义]`**：项目自行定义并由项目代码显式调用的业务函数或私有辅助方法（命名与签名完全自主，如 `_is_superuser()`、`set_api_key()`）。
         - **分级防注水规则**：
           - **混合文件**（含框架基类继承、装饰器钩子、`super()` 调用或框架约定）：每个非略读代码围栏中定义的函数/方法，必须在**紧邻上方讲解区**（最近 `###`/`####` 到该围栏之间）被显式点名并绑定上述 4 类标签之一；多函数合并块须用一行紧凑清单逐个点名（如 ``- **函数归属**：`_is_superuser()` [自定义]；`user_has_permission()`、`users_with_permission()` [框架覆写：BasePermissionPolicy]。``），**严禁用“其余 N 个方法”模糊省略**；复杂函数跨多个围栏拆分时仅在函数定义所在的首个围栏上方标注即可。同时不得只罗列槽位名字——须用一句话讲清每个新槽位的功能含义与接口契约（填什么值 / 框架传入什么参数 / 期待返回或原地修改什么）。
           - **纯自定义业务文件**（无外部基类继承、无框架装饰器、无 `super()` 调用、无已知框架命名约定）：可在顶部 `## 模块定位与核心组成` 声明「本文件全部为项目 `[自定义]` 业务函数（无框架覆写/钩子）」，免去各 `####` 重复刷 `[自定义]` 标签；若代码实际含框架信号，校验器会拒绝该豁免。
           - **框架固定插槽边界**：仍须清晰点明「框架固定插槽（由 `<框架>` 在 `<时机>` 自动发现/调用）」与「本项目自定义函数（由 `<调用方>` 显式调用）」的边界，彻底消除“看不到调用方也不知槽位用途”的黑盒感。
    2. **关键参数与取值原因**：重要标志位、超时、安全项或默认值为何这样配置，改掉会有什么影响（例如依赖锁定标志、`SECURE_HSTS_SECONDS`、文件权限掩码 `umask`）。
    3. **跨文件契约与上下游联动**：明确指出这几行代码与项目内哪份文件的哪处配置是一对契约（例如反向代理 `nginx.conf` 的 `proxy_set_header` 转发头 ↔ 应用配置 `settings.py` 的 `ALLOWED_HOSTS` 与 `SECURE_PROXY_SSL_HEADER` ↔ 容器编排 `compose.yaml` 的端口与环境变量约定）。
    4. **边界与易错点（含缺陷与反模式警示）**：本仓库特化写法与官方常规写法的差异、容易被初学者误解的机制或尚未完成的边界；若该代码段存在明显 Bug、安全风险或非最佳实践，必须显式标注 `【潜在 Bug/安全风险】` 或 `【非最佳实践/可改进】`，直接说明问题原因与正确写法思路，**严禁**为缺陷强行圆场。
  - **克制边界（不逐行翻译）**：不逐行解释普通 `import`、自解释变量赋值或纯样板代码。
  - **跨课复现 `[M]` 快照的增量标记**：当某文件在前序课次已讲过、本课因 `[M]` 改动重新导出完整快照时，须在顶部模块总览或小节标题中显式标注本课增量与前课沿用边界（如 `### 讲解 2｜[本课新增] ...`、`[本课改动]`、`[沿用第 1 课]`），避免读者重读旧代码而找不到本阶段改动。
  - **正反范例对照**：
    - ❌ **过浅 / 讲解脱离代码（禁止）**：在 200 行 `service.py` 的 `### 讲解 2` 顶部集中写 3 条概括，下面把 5 个函数（180 行）塞进一个大代码块，且文件末尾直接结束无总结。
    - ✅ **合格（三层总-分-总 + 函数级贴近代码精读）**：顶部 `## 模块定位与核心组成` 先建地图 → `### 讲解 2` 先写模块总览 → 拆出 `#### 2.1`（紧密关联的 2 个短 helper）、`#### 2.2`（常规函数）与 `#### 2.3`（复杂核心函数：先纯文字编号主线，再按 3 个业务阶段拆 3 个紧邻围栏逐段精读，末尾写函数小结）→ 写「**本模块小结**」→ 文件末尾写 `## 本文件总结`，且全部源码围栏顺序拼接后与原文件逐字节一致。
- **保真检查**：抽取快照中全部代码围栏的内容，按顺序拼接后必须与目标 commit 文件内容一致；Markdown 标题、导航和讲解不参与比对。完成讲解后用原导出参数加 `--verify` 检查。已存在且源码一致的快照保留讲解；源码不一致时导出器报错，不自动覆盖。没有末尾换行的文本文件不能无损放入标准 Markdown 围栏，导出器会明确跳过，需另行处理并标注限制。
- **What to include (Build / Deploy / Runtime / Ops Scope & Tiered Coverage)**:
  - **In-scope (must be covered at Tier 1 or Tier 2 — zero silent drops)**:
    - *Runtime code & assets*: application source code, templates, static JS/CSS, runtime LLM prompts, localization `.po` catalogs compiled into images, and migrations with custom data logic (`RunPython` / `RunSQL`).
    - *Build inputs & lockfiles*: `Dockerfile`, `.dockerignore`, dependency manifests (`pyproject.toml`, `package.json`), and **dependency lockfiles** (`uv.lock`, `package-lock.json`, `Cargo.lock`, `go.sum`). **Never export full multi-thousand-line lockfiles as snapshots**—classify lockfiles as **Tier 2** and explain their locking mechanism and build contract (e.g., `uv sync --frozen`) in lesson prose.
    - *Deploy & ops assets*: container orchestration (`compose*.yaml`), `.env.example`, deployment/publish/backup/restore/SSH scripts (`deploy/**`, `ecs/**`), Nginx/proxy templates, and operational runbooks used during real deployment or maintenance.
  - **Tier 1 (export read-only snapshot + segmented deep-dive)**: Core business modules, framework extension points, key build/orchestration configs, core deployment & ops scripts, core prompt contracts, and complex frontend JS (or any Tier 2 code file > ~40 lines with non-trivial logic).
  - **Tier 2 (exact-path prose explanation, snapshot optional)**: Build lockfiles, lightweight views/forms/exceptions, small-to-medium templates/CSS/helper scripts, non-core prompts, operational runbooks, and localized `[M]` edits. Must be explicitly named by exact repo-relative path in lesson prose (no wildcard globbing like `*.js`).
  - **Default excluded (do not explain or snapshot unless explicitly requested by user)**: Test/eval/E2E suites (`tests/**`, `e2e/**`, `evals/**`, `pytest.ini`), CI/IDE/Git metadata (`.github/**`, `.vscode/**`, `.gitignore`), development process/planning docs (`docs/superpowers/**`, `docs/original_doc/**`, `docs/baseline/**`, `docs/development/**`, `AGENTS.md`, `README.md`), binary assets, empty `__init__.py`, trivial boilerplate (e.g., 4-line `apps.py`), and pure framework auto-generated schema migrations.
- **Coverage & broken-link gate (`verify_lesson.py`)**: After running `export_snapshots.py --verify`, always run `scripts/verify_lesson.py <lesson_dir> --manifest <manifest> --lesson <lesson_id> --repo <repo_path>` to deterministically verify: (1) every Tier 1 file has an annotated snapshot with `## 模块定位与核心组成`, `### 讲解`, and a closing file summary (`## 本文件总结`), no non-skim code fence exceeding 60 lines (`oversized_code_blocks`), every non-skim non-continuation non-import code fence preceded by both `功能简介` and `存在必要性` (`missing_block_intros`), zero bare unexplained entity mentions in `涉及的类/模块` (`bare_entity_mentions`), every first-appearance entity card in README carrying `在本项目中解决什么问题` (`missing_entity_project_grounding`), zero untagged or AST/MRO-contradicted function provenance labels (`untagged_functions`, `mismatched_function_tags`), and a Section 7 entry with a valid 3-tier reading-depth label; (2) every Tier 2 file is explicitly named in lesson prose; (3) when `--repo` is provided, every Git deploy/build/ops `[A]`/`[M]`/`[R]` change is covered, every `[D]` deleted deploy file and `[R]` old path is explicitly explained in prose, and recurring `[M]` Tier 1 snapshots include incremental markers; and (4) zero relative Markdown links are broken.
- **Why `.md` wrappers (`snapshots/<rel_path>.md`)**:
  - Wrapping each snapshot in one or more fenced Markdown code blocks preserves syntax highlighting and clickable links in editors and GitHub.
  - Non-code `.md` extensions prevent the target repository's linters, typecheckers, and test runners (`ruff`, `pytest`, `mypy`, `eslint`, `tsc`) from accidentally scanning historical lesson snapshots.
- **Immutability**: Once Lesson N is generated, never overwrite Lesson N's snapshots when generating Lesson N+1. If `add` supplements Lesson N later, extract the added snapshot from **Lesson N's `to_commit`** so the lesson remains historically consistent.

## 3. `HEAD`-Only Rule & Dirty Worktree Handling

In Git repositories, teaching docs and snapshots are strictly anchored to committed snapshots so every citation and diff is reproducible:

- Check `git.dirty` (from `scan_repo.py`) or `dirty` (from `diff_manifest.py`) before generating a lesson.
- **If `dirty` is `true`** (staged or unstaged changes exist in `dirty_files`):
  1. **Pause** and list the dirty files.
  2. Ask the user to either:
     - Commit their changes first (`git commit`) and re-run, **or**
     - Explicitly confirm ignoring uncommitted changes and generating strictly based on committed `HEAD` (or the specified `--to <commit>`).
- **Hard Red Line**: Never document or snapshot uncommitted work-in-progress edits from the working tree. When ignoring dirty changes, read files from the committed snapshot via `git show <commit>:<path>`.

## 4. Optimization & Evolution Inclusion Bar

During `lesson`, inspect `commits` and diffs in `from_commit..to_commit` to decide whether any change belongs in「本阶段演进与优化笔记」.

### Must Satisfy BOTH Criteria
1. **Substantive implementation improvement**: Meaningful improvement in at least one of:
   - **Performance**: e.g., eliminating N+1 queries with `select_related`/`prefetch_related`, adding database indexes, caching, batching.
   - **Maintainability / Architecture**: e.g., extracting reusable middleware/services, removing tight coupling, migrating to async or cleaner state management.
   - **Security / Reliability**: e.g., parameterized SQL, proper auth/CSRF checks, atomic transactions, idempotent retries.
   - **Official Idioms**: e.g., replacing hand-rolled boilerplate with the framework's recommended built-in mechanism.
2. **Transferable technical lesson**: Explains *why* the new approach is better in a way the learner can apply to other projects.

### Explicitly Skip (Anti-Changelog Rule)
Do **not** create optimization notes for:
- Business copy, UI text, or static label changes.
- Adding, renaming, or removing ordinary business fields/endpoints without a new technical pattern.
- Formatting, linting, comment-only, or trivial typo/bug fixes that carry no transferable technical lesson.

When an optimization qualifies, document it using `templates/optimization-note.md` inside the lesson's Section 8 and record its metadata (`id`, `title`, `from_commit`, `to_commit`, `source_refs`) in `.manifest.json`.

## 5. Change-Rationale Grounding for `[M]` / `[D]` / `[R]` (Optional Design/Baseline Docs)

When explaining *why* a file was modified (`[M]`), renamed (`[R]`), or deleted (`[D]`) in `from_commit..to_commit`, follow this evidence hierarchy:

1. **Recorded project context at `to_commit` (optional booster, never required)**:
   - Inspect commit messages in `git log <from_commit>..<to_commit>`.
   - If the repository contains baseline, PRD, TDD, ADR, RFC, or milestone docs (e.g., `docs/baseline/`, `docs/adr/`, `PRD.md`, `TDD.md`, `CHANGELOG.md`), read their state **at the lesson's `to_commit`** (`git show <to_commit>:<path>`) to ground `[M]`/`[D]`/`[R]` explanations in recorded product/architectural decisions.
   - **Never read future `HEAD` docs for historical lessons** (prevents time-travel contamination), and **never treat design/baseline docs as mandatory**—they are reliability boosters when present, not prerequisites. Keep them as background evidence rather than exporting them as Tier 1/Tier 2 lesson deliverables.
2. **Code-diff grounding (always available fallback)**:
   - When a repository has no baseline or design documents (or they do not mention the change), infer the rationale strictly from `git diff <from_commit>..<to_commit>` and caller/dependency changes, and clearly label the inferred motivation under `【AI 分析/建议】`.
