# Manifest Contract, Routing Rules & Incremental Evolution

## 1. Script Interfaces

- **Repository scan (`init` / recovery)**:
  `python3 <skill_dir>/scripts/scan_repo.py <repo_path> [--output-dir docs/learning]`
  Outputs JSON with: `repo_root`, `output_dir`, `git` (`enabled`, `head_commit`, `head_short`, `branch`, `dirty`, `dirty_files`), `manifests`, `languages_by_ext`, `framework_hints`, `project_structure` (`source`, `total_files`, `truncated`, `top_level_dirs`, `files`), `file_classification` (`deploy_build_ops`, `excluded`), `file_hashes`.
- **Incremental diff (`lesson`) & historical lesson recomputation (`refresh`)**:
  `python3 <skill_dir>/scripts/diff_manifest.py <repo_path> --manifest <path/to/.manifest.json> [--to <commit>] [--lesson <id_or_number>]`
  Outputs JSON with: `status` (`"ok" | "no_changes" | "commit_not_found" | "lesson_not_found"`), `mode` (`"git" | "fallback_hash"`), `from_commit`, `to_commit`, `dirty`, `dirty_files`, `commits`, `changed_files_status` (`[{"path", "status": "A|M|D|R|C", "old_path"?}]`), `file_classification` (`deploy_build_ops`, `excluded`), `changed_manifests`, `changed_files_by_tech`, `changed_files_by_lesson`, `unmapped_changed_files`, `warning` (plus `lesson_id` and `lesson_number` when `--lesson` is provided).
- **Read-only code snapshot export (`init`, `lesson`, `add`)**:
  `python3 <skill_dir>/scripts/export_snapshots.py <repo_path> --commit <sha_or_HEAD> --out <lesson_dir>/snapshots --files <file1> <file2> ...`
  Outputs JSON with: `mode`, `commit`, `short_commit`, `out_dir`, `exported` (`source`, `snapshot`, `lines`), `skipped` (`source`, `reason`).
  After adding Markdown explanations outside source fences, repeat the command with `--verify`: it reads existing snapshots and compares the ordered concatenation of all code fences with the target commit. An existing matching snapshot is retained without rewriting its explanations; a mismatch or missing snapshot fails. Files without a terminal newline or valid UTF-8 are listed in `skipped` because a standard fenced block cannot preserve their exact bytes; verification exits nonzero when any file is skipped.
- **Pre-explanation symbol provenance extraction (`init`, `lesson`, `add`, `feature`, `refresh`)**:
  `python3 <skill_dir>/scripts/symbol_provenance.py <repo_path> --commit <sha_or_HEAD> --files <file1> <file2> ... [--non-git] [--python-env <path>]`
  Statically parses Python (`ast`) and JS/TS source files—optionally tracing external base classes from `<repo_path>/.venv` via static `ast.parse` with zero code execution—to emit recommended provenance tags (`[框架覆写]`, `[框架约定]`, `[框架钩子/入口]`, `[自定义]`), confidence, and evidence before writing snapshot explanations.
- **Coverage, Git-change, provenance & broken-link verification (`init`, `lesson`, `add`, `refresh`)**:
  `python3 <skill_dir>/scripts/verify_lesson.py <lesson_dir> --manifest <path/to/.manifest.json> --lesson <id_or_number> [--repo <repo_path>]` (or `--tier1 ... --tier2 ...`)
  Verifies that: (1) every Tier 1 file (`snapshots[].source`) has an annotated snapshot (`## 模块定位与核心组成` + `### 讲解` + `## 本文件总结`), no non-skim code fence exceeding 60 lines (`oversized_code_blocks`), every non-skim non-continuation non-import code fence preceded by `功能简介` and `存在必要性` (`missing_block_intros`), zero bare unexplained entity mentions in snapshots (`bare_entity_mentions`), every first-appearance entity card in README carrying `在本项目中解决什么问题` (`missing_entity_project_grounding`), zero untagged or AST/MRO-contradicted function provenance labels (`untagged_functions`, `mismatched_function_tags`), prose mention, and Section 7 entry with a valid 3-tier reading-depth label; (2) every Tier 2 file (`explained_files`) is explicitly named by exact path in lesson prose; (3) when `--repo` is provided, every Git deploy/build/ops `[A]`/`[M]`/`[R]` change in `from_commit..to_commit` is covered (`uncovered_git_changes`), every deleted deploy file (`[D]`) and renamed `old_path` (`[R]`) is explicitly mentioned in prose (`unmentioned_deleted_files`, `unmentioned_renamed_old_paths`), and recurring `[M]` Tier 1 snapshots include incremental markers (`unmarked_modified_snapshots`); and (4) zero relative Markdown links inside `<lesson_dir>` are broken. Exits nonzero on any failure.
- **No-Python fallback**: If `python3` is unavailable, inspect manifests directly and run `git status --porcelain`, `git diff --name-only <last_commit>..<to>`, `git log --oneline <last_commit>..<to>`, and `git show <commit>:<path>`.

## 2. `.manifest.json` Schema v2 (Lesson-Driven)

Stored at `<output_dir>/.manifest.json` (default `docs/learning/.manifest.json`). It is the single source of truth for lesson progression, cross-lesson deduplication, `add`/`supplement` routing, and user-supplement protection:

```json
{
  "schema_version": 2,
  "skill_version": "2.16.0",
  "output_dir": "docs/learning",
  "repo_root": ".",
  "git_enabled": true,
  "last_commit": "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678",
  "last_synced_at": "2026-12-08T12:30:00+08:00",
  "excluded_technologies": [],
  "lessons": [
    {
      "id": "01-project-skeleton-and-deployment",
      "number": 1,
      "title": "第 1 课：项目骨架与容器化部署",
      "template_version": "2.16.0",
      "doc_path": "lessons/01-project-skeleton-and-deployment/README.md",
      "snapshot_dir": "lessons/01-project-skeleton-and-deployment/snapshots",
      "from_commit": null,
      "to_commit": "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678",
      "goal": "搭建可容器化部署、带基础安全配置与 CI 门禁的 Web 应用骨架",
      "new_technologies": ["postgresql", "django", "docker"],
      "covered_topics": [
        {
          "id": "django-env-security-validation",
          "tech": "django",
          "title": "多环境配置校验与基础安全设置",
          "source_refs": ["config/settings.py"]
        }
      ],
      "source_files": ["config/settings.py", "app/models.py", "Dockerfile", "compose.yaml"],
      "snapshots": [
        {
          "source": "config/settings.py",
          "snapshot": "lessons/01-project-skeleton-and-deployment/snapshots/config/settings.py.md"
        }
      ],
      "explained_files": ["uv.lock"],
      "optimizations": [],
      "user_supplements": []
    }
  ],
  "technologies": {
    "django": {
      "display_name": "Django",
      "version": "5.2.x",
      "origin": "detected",
      "introduced_in_lesson": "01-project-skeleton-and-deployment",
      "covered_topics": [
        {
          "id": "django-env-security-validation",
          "title": "多环境配置校验与基础安全设置",
          "lesson_id": "01-project-skeleton-and-deployment",
          "source_refs": ["config/settings.py"],
          "introduced_commit": "a1b2c3d",
          "last_updated_commit": "a1b2c3d"
        }
      ]
    }
  },
  "readme_supplements": []
}
```

### Field Rules
- **`skill_version` & `lessons[].template_version`**: Records the Skill version (e.g., `"2.16.0"`) under which the curriculum and each lesson were generated or last refreshed. Legacy manifests without these fields are automatically audited against the latest Skill rules during `refresh`.
- **`lessons[].explained_files` (Tier 2 coverage ledger)**: Lists repo-relative POSIX paths of Tier 2 build/deploy/runtime/ops files explained in lesson prose without an exported snapshot (e.g., `uv.lock`, lightweight templates/JS/views, operational runbooks). Used alongside `snapshots` by `scripts/verify_lesson.py` to enforce zero silent drops.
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

## 6. Historical Lesson Upgrade & Destructive Refresh (`refresh`)

When the skill's capabilities, lesson template, or explanation standards evolve (e.g., adding Section 2 「项目目录结构与本阶段文件变化」, Section 5 「框架扩展点与触发机制」, anti-rationalization defect callouts, or deeper snapshot explanations), existing generated lessons can be upgraded via `refresh`. **`refresh` prioritizes final teaching quality and explicitly allows destructive restructuring and rewriting of lesson prose and snapshot explanation layers**, rather than limiting itself to minimal patches.

- **Scope & mode selection**:
  - `refresh --lesson <id_or_number>` upgrades a single lesson.
  - `refresh --all` (or `refresh` after confirming scope) upgrades all lessons in `.manifest.json` in ascending lesson order.
  - **Default mode (full quality upgrade)**: Upgrades both `README.md` (plus any split topic subfiles) **and** the explanation layer outside code fences in `snapshots/*.md` (re-segmenting, adding framework-slot attribution, defect callouts, etc., and optionally backfilling missing key snapshots at `to_commit`).
  - **Optional `--readme-only`**: Restricts the upgrade to `README.md` (and topic subfiles) without touching existing `snapshots/*.md`.
- **Capability Gap Audit**:
  - Compare each target lesson's `template_version` (if missing, treat as legacy) and actual file contents against the latest Skill standards (current `skill_version`), listing concrete gaps (e.g., missing directory-structure section, Section 3 missing first-appearance entity introductions covering basic function / usage scenarios / minimal usage, missing Section 5 「框架扩展点与触发机制」, Section 7 missing 3-tier `来源与阅读深度` labels distinguishing boilerplate/auto-generated files from customized/handwritten files, snapshots missing top-level `## 模块定位与核心组成` or per-segment class/module explanations, shallow or unsegmented snapshots, rationalized defects, outdated section numbering, **unexplained or wildcard-hidden build/deploy/runtime/ops files, out-of-scope test/CI/process-doc clutter, or broken relative Markdown links**) in the confirmation Checkpoint.
- **Deterministic historical facts**:
  - Run `diff_manifest.py <repo_path> --manifest <output_dir>/.manifest.json --lesson <lesson_id>` for each target lesson.
  - For Lesson 1 (`from_commit: null`), the script lists all committed files at `to_commit` via `git ls-tree` (`status: "A"`).
  - For Lesson 2+ (`from_commit..to_commit`), the script computes `git diff --name-status -M <from_commit>..<to_commit>`.
- **Three hard invariants (everything else may be destructively restructured for better pedagogy)**:
  1. **Historical commit anchors remain intact**: Strictly read source code and export/verify snapshots from each lesson's recorded `from_commit..to_commit`; never contaminate an old lesson with current `HEAD` code, and never alter `last_commit`, `lessons[].from_commit`, or `lessons[].to_commit` in `.manifest.json`.
  2. **Byte-exact snapshot source fidelity**: You may re-segment code fences and rewrite all explanation prose outside fences in `snapshots/*.md`, or add missing key snapshots at `to_commit`, **but** the ordered concatenation of all code fences in every snapshot must match `to_commit` byte-for-byte. Always run `export_snapshots.py --commit <lesson_to_commit> --verify` after upgrading snapshots.
  3. **Preserve `USER_SUPPLEMENTS`**: Everything between `<!-- USER_SUPPLEMENTS_START -->` and `<!-- USER_SUPPLEMENTS_END -->` must be preserved verbatim and migrated into the upgraded lesson's protected block.
- **Version watermark sync**: Update `skill_version`, each refreshed lesson's `template_version`, `last_synced_at`, and root `README.md` (preserving its `USER_SUPPLEMENTS` block) after verification passes.
