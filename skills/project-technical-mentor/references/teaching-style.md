# Teaching Style & Scope Guidelines

## 1. Language Convention

- **Default language**: Write explanatory prose in concise **Chinese**, while keeping code identifiers, configuration keys, CLI commands, and standard technical terms in their original **English** (e.g., ORM, Middleware, QuerySet, `select_related`, `compose.yaml`).
- **Override**: Switch prose to English if the user explicitly requests English or the target repository's documentation standard requires English.
- **Tone**: Clear, direct, mentor-style technical writing. Prefer short paragraphs, bullet points, Mermaid flowcharts, and comparison tables over walls of text.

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

- README 依次回答目标与边界、读代码所需的最少概念、端到端链路、关键设计取舍、各快照的阅读顺序。读者只打开本课 Markdown 也应能说出主要文件的职责及其协作方式；官方链接保留作依据和进阶阅读。
- 讲解本课引用的关键写法时，按“输入或前提 → 代码做什么 → 参数为何这样设置 → 对后续链路的影响”组织。包括项目实际使用的环境变量转换、安全设置、依赖同步、容器健康依赖与卷、服务启动、迁移、CI 或备份命令等；按真实源码选择，不机械列全。
- 明确区分源码事实、官方机制、教学分析。参数选择的作者动机若没有提交记录或文档支持，就标为教学推断或待核实；不要把推测写成作者意图。已知但未完成的验证或部署不能写成既成事实。
- README 与快照明确分工：**README 负责全局主线**（目标与边界、必需概念、端到端链路、关键设计取舍、快照阅读顺序），**快照（`snapshots/*.md`）负责代码精读**（按逻辑块分段就地拆解代码）。不要两边都只写高层摘要而漏掉具体代码讲解；涉及核心设计取舍时，README 可附 3~10 行关键片段并指向对应快照讲解小节。
- 快照按 `references/source-grounding-and-commits.md` 执行分段门槛（超过 25 行或含多个职责块的文件必须分段）与四类必讲点（核心语法/机制、关键参数与取值原因、跨文件契约、边界与易错点），仍不逐行注释普通 `import` 或自解释语法。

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
