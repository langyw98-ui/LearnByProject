# Manifest Contract & Incremental Update Rules

## 1. Script Interfaces

- **Repository scan (`init` / recovery)**:
  `python3 <skill_dir>/scripts/scan_repo.py <repo_path> [--output-dir docs/learning]`
  Outputs JSON with: `repo_root`, `output_dir`, `git` (`enabled`, `head_commit`, `head_short`, `branch`, `dirty`, `dirty_files`), `manifests`, `languages_by_ext`, `framework_hints`, `file_hashes`.
- **Incremental diff (`update`)**:
  `python3 <skill_dir>/scripts/diff_manifest.py <repo_path> --manifest <path/to/.manifest.json>`
  Outputs JSON with: `status` (`"ok" | "no_changes" | "commit_not_found"`), `mode` (`"git" | "fallback_hash"`), `from_commit`, `to_commit`, `dirty`, `dirty_files`, `commits`, `changed_manifests`, `changed_files_by_tech`, `unmapped_changed_files`, `warning`.
- **No-Python fallback**: If `python3` is unavailable, inspect manifests directly and run `git status --porcelain`, `git diff --name-only <last_commit>..HEAD`, and `git log --oneline <last_commit>..HEAD` to achieve the equivalent analysis.

## 2. `.manifest.json` Schema v1

Stored at `<output_dir>/.manifest.json` (default `docs/learning/.manifest.json`). It is the single source of truth for incremental updates and user-supplement protection:

```json
{
  "schema_version": 1,
  "output_dir": "docs/learning",
  "repo_root": ".",
  "git_enabled": true,
  "last_commit": "a1b2c3d4e5f6...",
  "last_synced_at": "2026-12-07T19:40:00+08:00",
  "learning_order": ["postgresql", "django", "frontend"],
  "excluded_technologies": ["html-basics"],
  "technologies": {
    "django": {
      "display_name": "Django",
      "version": "5.1.2",
      "doc_path": "tech/django.md",
      "origin": "detected",
      "covered_topics": [
        {
          "id": "orm-models-basic",
          "title": "Model 定义与基础查询",
          "source_refs": ["apps/blog/models.py", "apps/blog/views.py"],
          "introduced_commit": "9f8e7d6",
          "last_updated_commit": "a1b2c3d"
        }
      ],
      "optimizations": [
        {
          "id": "opt-n-plus-1",
          "title": "用 select_related 消除文章列表 N+1 查询",
          "from_commit": "9f8e7d6",
          "to_commit": "a1b2c3d",
          "source_refs": ["apps/blog/views.py"]
        }
      ],
      "user_supplements": [
        {
          "id": "qa-select-vs-prefetch",
          "type": "qa",
          "title": "select_related 与 prefetch_related 的区别与选型",
          "added_at": "2026-12-07T20:10:00+08:00"
        }
      ]
    }
  }
}
```

### Field Rules
- **`excluded_technologies`**: Technologies the user crossed out during a checkpoint. Future `update` runs **must respect** this list and never re-propose excluded technologies unless the user explicitly runs `add`.
- **`origin`**: `"detected"` for auto-discovered technologies; `"user_added"` when added via `add`. If a user adds a previously excluded technology, remove its slug from `excluded_technologies`.
- **`source_refs`**: Use repo-relative POSIX file paths (or directory prefixes, e.g., `apps/blog/models.py`). `diff_manifest.py` normalizes `#L...` / `:123` suffixes if present, but storing clean paths keeps matching predictable.
- **`file_hashes` (non-Git only)**: When `git_enabled` is `false`, persist the `file_hashes` object returned by `scan_repo.py` into `.manifest.json` (and set `last_commit: null`).

## 3. Protected User-Supplement Region

Every tech manual and `README.md` reserves an immutable user-supplement block delimited by exact markers:

```markdown
<!-- USER_SUPPLEMENTS_START -->
...
<!-- USER_SUPPLEMENTS_END -->
```

- **During `update`**: Strictly preserve everything between `<!-- USER_SUPPLEMENTS_START -->` and `<!-- USER_SUPPLEMENTS_END -->` verbatim. Never overwrite, summarize away, or delete entries in this block.
- **During `supplement`**: Append the new structured Q&A or knowledge entry inside this block and register it under `technologies.<slug>.user_supplements` (or `readme_supplements` if cross-tech in `README.md`).
- **During file splitting**: When splitting `tech/<slug>.md` into `tech/<slug>/README.md` + subtopics, copy the entire protected block verbatim into `tech/<slug>/README.md`.

## 4. `commit_not_found` Recovery

When `diff_manifest.py` returns `"status": "commit_not_found"` (common after `git rebase`, squash-merge, force-push, or shallow clone):

1. Surface the script's `warning` clearly to the user.
2. Do **not** silently delete existing docs, `.manifest.json` history, or user supplements.
3. Offer recovery: re-run `scan_repo.py` at current `HEAD`, compare against existing `technologies` and `covered_topics`, propose a reconciliation update via the standard two-step checkpoint, preserve all `excluded_technologies`, `user_supplements`, and `USER_SUPPLEMENTS_START/END` blocks, and update `last_commit` to current `HEAD`.

## 5. Non-Git `fallback_hash` Mode

When the target project is not a Git repository (`git_enabled: false`, or `.git` was removed):

- `scan_repo.py` computes SHA-256 hashes in `file_hashes`; save them to `.manifest.json`.
- `diff_manifest.py` runs in `"mode": "fallback_hash"`, compares current hashes against `.manifest.json`'s `file_hashes`, populates `changed_manifests`, `changed_files_by_tech`, and `unmapped_changed_files`, and returns `commits: []`.
- Skip Commit-level before/after optimization diffs and note `(无 Git Commit 记录)` in docs.
- After updating docs, re-run `scan_repo.py` (or recompute hashes) to refresh `file_hashes` in `.manifest.json`.
