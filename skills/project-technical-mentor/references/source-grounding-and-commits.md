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
- **What to include**: Only the core source, config, migration, and deployment files actually explained in this lesson. Exclude lockfiles (`uv.lock`, `package-lock.json`), binary assets, generated build artifacts, and unrelated files.
- **Why `.md` wrappers (`snapshots/<rel_path>.md`)**:
  - Wrapping each snapshot in a fenced Markdown code block preserves syntax highlighting and clickable links in editors and GitHub.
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
