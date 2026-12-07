# Source Grounding, Git Discipline & Commit Evolution

## 1. Source Citation Format

Every reference to the target repository's code must be grounded in actual files read from the repository:

- **Git repositories**: `` `path/to/file#L12-L45` (commit `a1b2c3d`) `` (use `#L12` for a single line; include symbol/function/class name in surrounding prose when helpful).
- **Non-Git repositories**: `` `path/to/file#L12-L45` (无 Git Commit 记录) ``.
- **Verification rule**: Read the cited file before writing the reference. Never guess line numbers, invent helper paths, or fabricate call chains.

## 2. `HEAD`-Only Rule & Dirty Worktree Handling

In Git repositories, teaching docs are strictly anchored to committed `HEAD` snapshots so every citation and diff is reproducible:

- Check `git.dirty` (from `scan_repo.py`) or `dirty` (from `diff_manifest.py`) before generating or updating docs.
- **If `dirty` is `true`** (staged or unstaged changes exist in `dirty_files`):
  1. **Pause** and list the dirty files.
  2. Ask the user to either:
     - Commit their changes first (`git commit`) and re-run, **or**
     - Explicitly confirm ignoring uncommitted changes and generating/updating strictly based on committed `HEAD`.
- **Hard Red Line**: Never document uncommitted or work-in-progress edits from the working tree. When reading files while ignoring dirty changes, inspect the committed `HEAD` version (e.g., via `git show HEAD:<path>`) so line numbers and content match `HEAD`.

## 3. Optimization & Evolution Inclusion Bar

During `update`, inspect `commits` and diffs in `last_commit..HEAD` to decide whether any change belongs in「4. 项目演进与优化笔记」.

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

When an optimization qualifies, document it using `templates/optimization-note.md` and record its metadata (`id`, `title`, `from_commit`, `to_commit`, `source_refs`) in `.manifest.json`.
