# Teaching Style & Scope Guidelines

## 1. Language Convention

- **Default language**: Write explanatory prose in concise **Chinese**, while keeping code identifiers, configuration keys, CLI commands, and standard technical terms in their original **English** (e.g., ORM, Middleware, QuerySet, `select_related`, `docker-compose.yml`).
- **Override**: Switch prose to English if the user explicitly requests English or the target repository's documentation standard requires English.
- **Tone**: Clear, direct, mentor-style technical writing. Prefer short paragraphs, bullet points, and comparison tables over walls of text.

## 2. Learning-Curve Ordering

Order both the overall roadmap (`README.md`) and sections within each manual from **prerequisites to dependents**:

- **Cross-technology order (Roadmap)**:
  - Foundational concepts/data layer before abstractions that wrap them (e.g., PostgreSQL / SQL fundamentals → Django ORM).
  - Core runtime/framework before extensions or deployment tooling (e.g., Django core → DRF / Celery → Docker Compose).
  - Backend API/template contract before frontend consumers.
- **Within each technology manual**:
  1. Role in this project & minimal prerequisite concepts.
  2. Core mechanisms & official idiomatic usage, ordered from basic building blocks to composite patterns.
  3. Concrete walkthrough mapped to this repository's real source code.
  4. Evolution & optimization notes (only when substantive optimizations occur).
  5. User supplements & Q&A archive (protected block).

## 3. Strict Project-Scoped Trimming

- **Only document what the project actually uses**, plus the **minimal prerequisite concepts** strictly necessary to understand those usages.
- Do **not** write encyclopedic framework guides or pad manuals with unused features (e.g., do not explain Django Signals, Channels, or Admin customization if the repository does not use them).
- When a feature is introduced later in the project, add it incrementally via `update` or `add`.

## 4. Explicit Non-Goals (Never Generate)

Do **not** generate any of the following:
- Exercises, quizzes, exams, homework, or grading rubrics (`exercises/`).
- Learning progress trackers (`LEARNING_PROGRESS.md`).
- Standalone runnable example repos (`examples/`), Jupyter Notebooks (`notebooks/`), or site generator configs (`mkdocs.yml`).
- Bloated 10+ section boilerplate templates.

## 5. Conciseness & Progressive File Splitting

- **Default layout**: One compact file per technology at `docs/learning/tech/<slug>.md`.
- **Splitting threshold**: When a single manual exceeds **400 lines** (or grows to cover too many distinct subtopics to scan comfortably), split it on demand into a directory:
  - `docs/learning/tech/<slug>/README.md`: Overview, minimal prerequisites, subtopic reading order, and cross-subtopic protected `USER_SUPPLEMENTS` block.
  - `docs/learning/tech/<slug>/<subtopic>.md`: Focused subtopic files following the same concise style.
- **Migration rules when splitting**:
  - Preserve every entry inside `<!-- USER_SUPPLEMENTS_START -->` ... `<!-- USER_SUPPLEMENTS_END -->` verbatim.
  - Update `technologies.<slug>.doc_path` in `.manifest.json` to `tech/<slug>/README.md` and update links in `docs/learning/README.md`.
