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
