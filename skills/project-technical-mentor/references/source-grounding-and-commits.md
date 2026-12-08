# Source Grounding, Code Snapshots & Commit Evolution

## 1. Source Citation & Snapshot Format

Every reference to the target repository's code must be grounded in actual files read from the repository (at the lesson's target commit) and paired with the lesson's read-only snapshot when exported:

- **With lesson snapshot (preferred)**:
  `` [`config/settings.py#L8-L32`](./snapshots/config/settings.py.md)（原路径：`config/settings.py#L8-L32`, commit `42bfaf4`） ``
- **Without snapshot (minor incidental mention)**:
  `` `path/to/file#L12-L45` (commit `a1b2c3d`) `` (or `(无 Git Commit 记录)` in non-Git repositories).
- **Verification rule**: Read the cited file at the target commit before writing the reference. Never guess line numbers, invent helper paths, or fabricate call chains.

## 2. Per-Lesson Read-Only Code Snapshots (`snapshots/`)

Because source files evolve across milestones, citing only live workspace paths causes beginners to get lost when later commits rewrite or expand those files. Each lesson therefore keeps an independent, read-only copy of its core source files:

- **How to export**: Always use `scripts/export_snapshots.py` (which uses `git show <commit>:<path>`) rather than hand-copying code into Markdown. This guarantees exact fidelity and avoids transcription errors.
- **讲解层**：导出后可在相关代码段之前或之后写 `### 讲解 1｜<主题>`，按“作用、关键写法、为何这样用、关联文件”说明。讲解必须位于围栏之外，不伪装成原源码注释；较长文件可分段代码，较短文件可用单段代码。生成器只负责抽取源码，不凭源码自动臆造解释。
- **保真检查**：抽取快照中全部代码围栏的内容，按顺序拼接后必须与目标 commit 文件内容一致；Markdown 标题、导航和讲解不参与比对。完成讲解后用原导出参数加 `--verify` 检查。已存在且源码一致的快照保留讲解；源码不一致时导出器报错，不自动覆盖。没有末尾换行的文本文件不能无损放入标准 Markdown 围栏，导出器会明确跳过，需另行处理并标注限制。
- **What to include**: Only the core source, config, migration, and deployment files actually explained in this lesson. Exclude lockfiles (`uv.lock`, `package-lock.json`), binary assets, generated build artifacts, and unrelated files.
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

When an optimization qualifies, document it using `templates/optimization-note.md` inside the lesson's Section 5 and record its metadata (`id`, `title`, `from_commit`, `to_commit`, `source_refs`) in `.manifest.json`.
