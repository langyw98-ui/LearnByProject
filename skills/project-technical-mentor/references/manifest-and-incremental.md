# Manifest Contract, Routing Rules & Incremental Evolution

## 1. Script Interfaces

- **Repository scan (`init` / recovery)**:
  `python3 <skill_dir>/scripts/scan_repo.py <repo_path> [--output-dir docs/learning]`
  Outputs JSON with: `repo_root`, `output_dir`, `git` (`enabled`, `head_commit`, `head_short`, `branch`, `dirty`, `dirty_files`), `manifests`, `languages_by_ext`, `framework_hints`, `project_structure` (`source`, `total_files`, `truncated`, `top_level_dirs`, `files`), `file_hashes`.
- **Incremental diff (`lesson`) & historical lesson recomputation (`refresh`)**:
  `python3 <skill_dir>/scripts/diff_manifest.py <repo_path> --manifest <path/to/.manifest.json> [--to <commit>] [--lesson <id_or_number>]`
  Outputs JSON with: `status` (`"ok" | "no_changes" | "commit_not_found" | "lesson_not_found"`), `mode` (`"git" | "fallback_hash"`), `from_commit`, `to_commit`, `dirty`, `dirty_files`, `commits`, `changed_files_status` (`[{"path", "status": "A|M|D|R|C", "old_path"?}]`), `changed_manifests`, `changed_files_by_tech`, `changed_files_by_lesson`, `unmapped_changed_files`, `warning` (plus `lesson_id` and `lesson_number` when `--lesson` is provided).
- **Read-only code snapshot export (`init`, `lesson`, `add`)**:
  `python3 <skill_dir>/scripts/export_snapshots.py <repo_path> --commit <sha_or_HEAD> --out <lesson_dir>/snapshots --files <file1> <file2> ...`
  Outputs JSON with: `mode`, `commit`, `short_commit`, `out_dir`, `exported` (`source`, `snapshot`, `lines`), `skipped` (`source`, `reason`).
  After adding Markdown explanations outside source fences, repeat the command with `--verify`: it reads existing snapshots and compares the ordered concatenation of all code fences with the target commit. An existing matching snapshot is retained without rewriting its explanations; a mismatch or missing snapshot fails. Files without a terminal newline or valid UTF-8 are listed in `skipped` because a standard fenced block cannot preserve their exact bytes; verification exits nonzero when any file is skipped.
- **No-Python fallback**: If `python3` is unavailable, inspect manifests directly and run `git status --porcelain`, `git diff --name-only <last_commit>..<to>`, `git log --oneline <last_commit>..<to>`, and `git show <commit>:<path>`.

## 2. `.manifest.json` Schema v2 (Lesson-Driven)

Stored at `<output_dir>/.manifest.json` (default `docs/learning/.manifest.json`). It is the single source of truth for lesson progression, cross-lesson deduplication, `add`/`supplement` routing, and user-supplement protection:

```json
{
  "schema_version": 2,
  "output_dir": "docs/learning",
  "repo_root": ".",
  "git_enabled": true,
  "last_commit": "42bfaf444a19258341e8148b6052220ada8cd3f6",
  "last_synced_at": "2026-12-08T12:30:00+08:00",
  "excluded_technologies": [],
  "lessons": [
    {
      "id": "01-m0-skeleton-and-deployment",
      "number": 1,
      "title": "第 1 课：M0 项目骨架与容器化部署",
      "doc_path": "lessons/01-m0-skeleton-and-deployment/README.md",
      "snapshot_dir": "lessons/01-m0-skeleton-and-deployment/snapshots",
      "from_commit": null,
      "to_commit": "42bfaf444a19258341e8148b6052220ada8cd3f6",
      "goal": "搭建可容器化部署、可安全备份恢复、带 CI 门禁的 Wagtail 中文医疗网站骨架",
      "new_technologies": ["postgresql-psycopg", "django", "wagtail"],
      "covered_topics": [
        {
          "id": "django-env-security-validation",
          "tech": "django",
          "title": "多环境 Fail-Fast 安全校验与 HTTPS/HSTS 配置",
          "source_refs": ["config/settings.py"]
        }
      ],
      "source_files": ["config/settings.py", "home/models.py", "Dockerfile", "compose.yaml"],
      "snapshots": [
        {
          "source": "config/settings.py",
          "snapshot": "lessons/01-m0-skeleton-and-deployment/snapshots/config/settings.py.md"
        }
      ],
      "optimizations": [],
      "user_supplements": []
    }
  ],
  "technologies": {
    "django": {
      "display_name": "Django",
      "version": "5.2.20",
      "origin": "detected",
      "introduced_in_lesson": "01-m0-skeleton-and-deployment",
      "covered_topics": [
        {
          "id": "django-env-security-validation",
          "title": "多环境 Fail-Fast 安全校验与 HTTPS/HSTS 配置",
          "lesson_id": "01-m0-skeleton-and-deployment",
          "source_refs": ["config/settings.py"],
          "introduced_commit": "42bfaf4",
          "last_updated_commit": "42bfaf4"
        }
      ]
    }
  },
  "readme_supplements": []
}
```

### Field Rules
- **`excluded_technologies`**: Technologies the user crossed out during a checkpoint. Future `lesson` runs **must respect** this list and never re-propose excluded technologies unless the user explicitly runs `add`.
- **`origin`**: `"detected"` for auto-discovered technologies; `"user_added"` when added via `add`. If a user adds a previously excluded technology, remove its slug from `excluded_technologies`.
- **`source_files` & `source_refs`**: Use repo-relative POSIX paths (e.g., `config/settings.py`). `diff_manifest.py` matches both `technologies[].covered_topics[].source_refs` and `lessons[].source_files`.
- **`file_hashes` (non-Git only)**: When `git_enabled` is `false`, persist `file_hashes` from `scan_repo.py` into `.manifest.json` and set `last_commit: null`.
- **Legacy v1 manifest detection**: If an existing `.manifest.json` has `"schema_version": 1` (the old `tech/<slug>.md` layout), inform the user before migrating or generating new lessons, and preserve all existing `USER_SUPPLEMENTS` entries.

## 3. Target-Lesson Routing Rules (`add` & `supplement`)

### `supplement` Routing (Priority Order)
1. **Explicit target**: `--lesson <number_or_id>` (or natural language like "补到第 1 课") → that lesson's `README.md`; `--global` (or "写到总导读") → root `<output_dir>/README.md`.
2. **Automatic match via `.manifest.json`**:
   - Match referenced files/topics against `lessons[].source_files` and `lessons[].covered_topics`.
   - Single lesson matched → write to that lesson's `README.md`.
   - Cross-lesson / global architecture topic → write to root `<output_dir>/README.md`.
   - Multiple lessons matched → prefer the lesson whose specific changes match the question; if genuinely ambiguous, ask a brief one-line confirmation.
3. **Default fallback**: If no clear file/topic anchor exists, write to the **latest lesson** (`lessons[-1]`) and clearly state which lesson was updated.

### `add` Routing (Priority Order)
1. **Explicit target**: `--lesson <number_or_id>` → supplement that lesson directly and export any new snapshots using **that lesson's `to_commit`**.
2. **Automatic commit-range matching**:
   - Check when the target file/dependency was introduced (`git log --diff-filter=A` or commit history) and match against each lesson's `from_commit..to_commit`:
   - Falls within an existing lesson's commit range → supplement that lesson and export snapshots at **that lesson's `to_commit`** (preserving historical consistency).
   - Introduced *after* `last_commit` (i.e., in `last_commit..HEAD`) → inform the user this belongs to new commits and recommend running `lesson` to create the next lesson (or confirm appending to the latest lesson).
   - Large cross-lesson topic → offer the user a choice between adding to a specific lesson or creating a standalone supplementary lesson folder.

## 4. Protected User-Supplement Region

Every lesson `README.md` and root `<output_dir>/README.md` reserves an immutable user-supplement block delimited by exact markers:

```markdown
<!-- USER_SUPPLEMENTS_START -->
...
<!-- USER_SUPPLEMENTS_END -->
```

- **During `lesson` or `add`**: Strictly preserve everything between `<!-- USER_SUPPLEMENTS_START -->` and `<!-- USER_SUPPLEMENTS_END -->` verbatim. Never overwrite, summarize away, or delete entries in this block.
- **During `supplement`**: Append the new structured Q&A or knowledge entry inside this block and register it under the target lesson's `user_supplements` (or `readme_supplements` for root `README.md`).

## 5. `commit_not_found` Recovery & Non-Git Mode

- **`commit_not_found`** (after `git rebase`, squash-merge, force-push, or shallow clone):
  1. Surface the script's `warning` clearly to the user.
  2. Never delete existing lessons, snapshots, `.manifest.json` history, or user supplements.
  3. Offer recovery: re-run `scan_repo.py` at current `HEAD`, compare against existing `lessons` / `technologies`, propose a reconciliation checkpoint, preserve all protected blocks, and update `last_commit` to `HEAD`.
- **Non-Git `fallback_hash` mode**:
  - `scan_repo.py` computes SHA-256 `file_hashes`; save them to `.manifest.json`.
  - `diff_manifest.py` runs in `"mode": "fallback_hash"`, returns `changed_files_status` (`A`/`M`/`D`) and `commits: []`.
  - `export_snapshots.py --non-git` extracts snapshots from the working tree with `(无 Git Commit 记录（工作区快照）)`.
  - Refresh `file_hashes` in `.manifest.json` after generating a lesson.

## 6. Historical Lesson Upgrade & Backfill (`refresh`)

When the skill's lesson template or teaching structure evolves (e.g., adding Section 2 「项目目录结构与本阶段文件变化」), existing generated lessons can be safely upgraded via `refresh` without breaking historical anchors:

- **Scope selection**:
  - `refresh --lesson <id_or_number>` upgrades a single lesson.
  - `refresh --all` (or `refresh` after confirming scope) upgrades all lessons in `.manifest.json` in ascending lesson order.
- **Deterministic historical facts**:
  - Run `diff_manifest.py <repo_path> --manifest <output_dir>/.manifest.json --lesson <lesson_id>` for each target lesson.
  - For Lesson 1 (`from_commit: null`), the script lists all committed files at `to_commit` via `git ls-tree` (`status: "A"`).
  - For Lesson 2+ (`from_commit..to_commit`), the script computes `git diff --name-status -M <from_commit>..<to_commit>`.
- **Immutability & zero-destruction guarantees**:
  - **Preserve `USER_SUPPLEMENTS`**: Everything between `<!-- USER_SUPPLEMENTS_START -->` and `<!-- USER_SUPPLEMENTS_END -->` must remain verbatim.
  - **Preserve existing snapshots**: Do **not** overwrite existing `snapshots/*.md` or their in-place explanations. Only run `export_snapshots.py --commit <lesson_to_commit> --verify` if verifying integrity or backfilling a missing snapshot.
  - **Preserve progression state**: Do **not** alter `last_commit`, `lessons[].from_commit`, or `lessons[].to_commit` in `.manifest.json`; only update `last_synced_at` (and root `README.md` if its overview wording needs syncing, strictly preserving its `USER_SUPPLEMENTS` block).
