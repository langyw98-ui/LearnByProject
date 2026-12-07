# `project-technical-mentor` Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the `project-technical-mentor` Agent Skill (for Codex and Antigravity) that generates concise, learning-curve-ordered, commit-grounded Markdown teaching docs from multi-language projects with incremental evolution and explicit user-supplement commands.

**Architecture:** Lightweight helper scripts (`scan_repo.py`, `diff_manifest.py`) handle deterministic multi-language manifest scanning, Git `HEAD`/dirty detection, and `.manifest.json` incremental diffing, while `SKILL.md`, `references/`, and `templates/` orchestrate semantic analysis, Context7-first official doc verification, two-step confirmation, commit-level optimization teaching, and protected user supplements.

**Tech Stack:** Python 3.13 (stdlib + optional `PyYAML` via `uv` with regex fallback), `pytest` (via `uv run --with pytest pytest`), Agent Skills Markdown specification (Codex & Antigravity).

**Spec:** [2026-12-07-project-teaching-docs-skill-design.md](file:///home/kgcda/data/projects/Agent/LearnByProject/docs/superpowers/specs/2026-12-07-project-teaching-docs-skill-design.md)

## Global Constraints

- Target agents: **Codex** and **Antigravity (agy)** only; layout is `skills/project-technical-mentor/` + root `README.md` (no Claude Code plugin manifests).
- Pure Markdown output (default `docs/learning/`); no exercises, quizzes, progress trackers, standalone `examples/`, `notebooks/`, or `mkdocs.yml`.
- Multi-language full-stack support (e.g., Django + PostgreSQL + HTML/CSS/JS/Frontend + Docker).
- Git dirty-worktree rule: strictly `HEAD`-only in Git repos; warn and pause on uncommitted edits, never write uncommitted code into docs.
- Explicit 4-command interface: `init`, `update`, `add`, `supplement`.
- Script dependency policy: lightweight by default; third-party libraries (e.g., `PyYAML`) allowed when they measurably improve quality, with declared invocation and graceful fallback when absent.
- Three-layer source isolation (Official Docs vs Project Actual Usage vs AI Analysis) and `<!-- USER_SUPPLEMENTS_START -->` / `<!-- USER_SUPPLEMENTS_END -->` protection.

## Review Focus

1. **Dirty Git worktree during `init` or `update`**: Target repo has staged or unstaged edits; scripts must report `dirty: true` + `dirty_files` while strictly anchoring commits and diffs to `HEAD` (never leaking uncommitted edits into diffed tech changes).
2. **Unreachable / rebased `last_commit` in `.manifest.json`**: When `last_commit` no longer exists in Git history, `diff_manifest.py` must return structured JSON (`status: "commit_not_found"`) instead of crashing with a subprocess error.
3. **Non-Git target directory**: Running `scan_repo.py` or `diff_manifest.py` outside a Git repo must succeed cleanly (`git.enabled: false` / `mode: "fallback_hash"`) and detect file additions/modifications/deletions via SHA-256 hashes.
4. **Malformed manifests & missing optional `PyYAML`**: One broken `package.json`, `requirements.txt` with `-r`/comments/extras, or `docker-compose.yml` parsed without `PyYAML` must produce a per-file warning or fallback parse without aborting the scan.
5. **Broken Skill cross-references or missing protection markers**: Every `references/`, `templates/`, and `scripts/` path referenced in `SKILL.md` must exist on disk, and `tech-manual.md` must include `USER_SUPPLEMENTS_START` / `USER_SUPPLEMENTS_END` markers.

---

## File Structure

- `README.md` — Repo overview and installation/usage guide for Codex and Antigravity.
- `.gitignore` — Ignore Python cache, pytest cache, and local temp artifacts.
- `skills/project-technical-mentor/SKILL.md` — Concise Skill entry: YAML frontmatter, 4 explicit commands (`init`, `update`, `add`, `supplement`), dirty-tree gate, two-step confirmation, quality red lines, script invocation + fallback rules.
- `skills/project-technical-mentor/references/teaching-style.md` — Concise teaching style, learning-curve ordering, project-scoped trimming, single-file vs subdirectory split threshold (>400 lines).
- `skills/project-technical-mentor/references/official-docs-policy.md` — Context7-first lookup, version alignment, 3-layer source labeling, fallback to web search & explicit unverified markers.
- `skills/project-technical-mentor/references/source-grounding-and-commits.md` — Source citation format (`path#Lstart-Lend` + commit short SHA), `HEAD`-only policy, optimization evolution filter criteria.
- `skills/project-technical-mentor/references/manifest-and-incremental.md` — `.manifest.json` schema v1, incremental update rules, `USER_SUPPLEMENTS_START/END` protection, non-Git hash fallback.
- `skills/project-technical-mentor/templates/readme-guide.md` — Template for `docs/learning/README.md`.
- `skills/project-technical-mentor/templates/resources-index.md` — Template for `docs/learning/RESOURCES.md` (verified official docs & version baseline index).
- `skills/project-technical-mentor/templates/tech-manual.md` — Template for `docs/learning/tech/<slug>.md`.
- `skills/project-technical-mentor/templates/optimization-note.md` — Template for commit-level optimization notes.
- `skills/project-technical-mentor/scripts/scan_repo.py` — Multi-language repo snapshot & manifest scanner CLI.
- `skills/project-technical-mentor/scripts/diff_manifest.py` — `.manifest.json` vs `HEAD` (or SHA-256 fallback) incremental diff CLI.
- `tests/test_scan_repo.py` — Tests for `scan_repo.py`.
- `tests/test_diff_manifest.py` — Tests for `diff_manifest.py`.
- `tests/test_skill_structure.py` — Structural validation tests for `SKILL.md`, `references/`, `templates/`, and `README.md`.

---

### Task 1: Multi-Language Repo Scanner (`scan_repo.py`)

**Files:**
- Create: `.gitignore`
- Create: `skills/project-technical-mentor/scripts/scan_repo.py`
- Test: `tests/test_scan_repo.py`

**Interfaces:**
- Consumes: Target repository directory path (`Path`).
- Produces:
  - CLI: `python3 skills/project-technical-mentor/scripts/scan_repo.py <repo_path> [--output-dir docs/learning]` -> stdout JSON.
  - Python API: `scan_repository(repo_path: Path, output_dir: str = "docs/learning") -> dict` returning:
    ```python
    {
      "repo_root": str,
      "output_dir": str,
      "git": {
        "enabled": bool,
        "head_commit": str | None,
        "head_short": str | None,
        "branch": str | None,
        "dirty": bool,
        "dirty_files": list[str],
      },
      "manifests": [
        {
          "path": str,           # relative posix path
          "ecosystem": str,      # "python" | "node" | "docker" | "go" | "rust"
          "dependencies": dict[str, str],  # name -> version spec or image tag
          "warnings": list[str],
        }
      ],
      "languages_by_ext": dict[str, {"count": int, "samples": list[str]}],
      "framework_hints": list[str],   # e.g. ["django:manage.py", "postgresql:docker-compose", "frontend:templates"]
      "file_hashes": dict[str, str],  # relative posix path -> sha256 (for non-git fallback)
    }
    ```

- [ ] **Step 1: Initialize Git repository and `.gitignore` (if `.git` does not exist)**

Create `.gitignore` ignoring `__pycache__/`, `.pytest_cache/`, `*.pyc`, `.venv/`, `.DS_Store`. Run `git init` if `.git` is absent so subsequent task commits work cleanly.

- [ ] **Step 2: Write failing tests in `tests/test_scan_repo.py`**

```python
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/project-technical-mentor/scripts/scan_repo.py"


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return res.stdout.strip()


def _init_git_repo(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Tester")


def test_scan_multilang_django_postgres_frontend_repo(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "manage.py").write_text("#!/usr/bin/env python\nimport django\n")
    (tmp_path / "requirements.txt").write_text(
        "# core deps\nDjango==5.1.2\npsycopg[binary]>=3.2.0\n-r dev.txt\n"
    )
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"htmx.org": "^2.0.0"}, "devDependencies": {"tailwindcss": "^3.4.0"}})
    )
    (tmp_path / "docker-compose.yml").write_text(
        "services:\n  db:\n    image: postgres:16-alpine\n"
    )
    (tmp_path / "templates").mkdir()
    (tmp_path / "templates/index.html").write_text("<h1>Hello</h1>\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "initial django app")

    proc = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], check=True, capture_output=True, text=True)
    data = json.loads(proc.stdout)

    assert data["git"]["enabled"] is True
    assert data["git"]["dirty"] is False
    assert len(data["git"]["head_short"]) >= 7
    by_path = {m["path"]: m for m in data["manifests"]}
    assert by_path["requirements.txt"]["dependencies"]["Django"] == "==5.1.2"
    assert by_path["requirements.txt"]["dependencies"]["psycopg"] == ">=3.2.0"
    assert by_path["package.json"]["dependencies"]["htmx.org"] == "^2.0.0"
    assert by_path["docker-compose.yml"]["dependencies"]["db"] == "postgres:16-alpine"
    assert any("django" in h for h in data["framework_hints"])
    assert any("postgres" in h for h in data["framework_hints"])
    assert ".html" in data["languages_by_ext"]


def test_scan_detects_dirty_worktree(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "app.py").write_text("x = 1\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init")
    (tmp_path / "app.py").write_text("x = 2\n")

    proc = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], check=True, capture_output=True, text=True)
    data = json.loads(proc.stdout)

    assert data["git"]["dirty"] is True
    assert "app.py" in data["git"]["dirty_files"]


def test_scan_non_git_repo_and_malformed_manifest(tmp_path: Path):
    (tmp_path / "package.json").write_text("{broken json")
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\ndependencies = ["fastapi>=0.115"]\n')

    proc = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], check=True, capture_output=True, text=True)
    data = json.loads(proc.stdout)

    assert data["git"]["enabled"] is False
    assert data["git"]["head_commit"] is None
    by_path = {m["path"]: m for m in data["manifests"]}
    assert by_path["package.json"]["warnings"]
    assert by_path["pyproject.toml"]["dependencies"]["fastapi"] == ">=0.115"
    assert "pyproject.toml" in data["file_hashes"]
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run --with pytest pytest tests/test_scan_repo.py -v`
Expected: FAIL because `scan_repo.py` does not exist yet.

- [ ] **Step 4: Implement `scan_repo.py` in `skills/project-technical-mentor/scripts/scan_repo.py`**

Implement `scan_repository(repo_path: Path, output_dir: str = "docs/learning") -> dict` and CLI `main()`:
- Skip ignored directories (`.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build`, `output_dir`).
- Parse manifests:
  - `pyproject.toml` via stdlib `tomllib` (extract `[project].dependencies`, optional-dependencies, and `[tool.poetry.dependencies]`).
  - `requirements*.txt` (ignore comments, blank lines, `-r`/`-c`/`--` flags, strip extras like `psycopg[binary]` -> `psycopg`).
  - `package.json` via `json.loads` (`dependencies` + `devDependencies`).
  - `docker-compose.yml` / `docker-compose.yaml` / `compose.yml`: use `yaml.safe_load` when `PyYAML` is installed, with a clean line-based `services`/`image:` regex fallback when `PyYAML` is unavailable.
  - `Dockerfile` (`FROM <image>`), `go.mod`, `Cargo.toml` (via `tomllib`).
  - Catch per-file parse exceptions and record them in `warnings` without aborting the scan.
- Detect Git state via `git rev-parse HEAD`, `git rev-parse --short HEAD`, `git rev-parse --abbrev-ref HEAD`, `git status --porcelain`; if not a Git repo, set `git.enabled = False` and compute SHA-256 `file_hashes` for scanned project files.
- Detect `framework_hints` from files/dirs/deps (e.g., `manage.py`/`settings.py` -> `django`, `postgres` in compose/deps/sql -> `postgresql`, `templates/`/`static/`/`.html`/`.css`/`.js`/`.ts`/`.vue`/`.jsx`/`.tsx` -> `frontend`, `Dockerfile`/`docker-compose` -> `docker`).

- [ ] **Step 5: Run tests (both with and without `pyyaml`) to verify pass**

Run: `uv run --with pytest pytest tests/test_scan_repo.py -v`
Run: `uv run --with pytest --with pyyaml pytest tests/test_scan_repo.py -v`
Expected: All tests PASS in both runs.

- [ ] **Step 6: Commit**

```bash
git add .gitignore skills/project-technical-mentor/scripts/scan_repo.py tests/test_scan_repo.py
git commit -m "feat: add multi-language repo scanner script with tests"
```

---

### Task 2: Manifest & Commit Incremental Diff Engine (`diff_manifest.py`)

**Files:**
- Create: `skills/project-technical-mentor/scripts/diff_manifest.py`
- Test: `tests/test_diff_manifest.py`

**Interfaces:**
- Consumes: `.manifest.json` following Spec Section 5.4 (`schema_version`, `git_enabled`, `last_commit`, `technologies.<slug>.covered_topics[].source_refs`, optional `file_hashes` for non-Git fallback).
- Produces:
  - CLI: `python3 skills/project-technical-mentor/scripts/diff_manifest.py <repo_path> --manifest <path/to/.manifest.json>` -> stdout JSON.
  - Python API: `diff_manifest(repo_path: Path, manifest_path: Path) -> dict` returning:
    ```python
    {
      "status": "ok" | "no_changes" | "commit_not_found",
      "mode": "git" | "fallback_hash",
      "from_commit": str | None,
      "to_commit": str | None,
      "dirty": bool,
      "dirty_files": list[str],
      "commits": [{"sha": str, "short_sha": str, "subject": str, "files": list[str]}],
      "changed_manifests": list[str],
      "changed_files_by_tech": dict[str, {"files": list[str], "affected_topics": list[str]}],
      "unmapped_changed_files": list[str],
      "warning": str | None,
    }
    ```

- [ ] **Step 1: Write failing tests in `tests/test_diff_manifest.py`**

```python
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/project-technical-mentor/scripts/diff_manifest.py"


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return res.stdout.strip()


def _init_git_repo(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Tester")


def test_diff_git_maps_changed_files_and_ignores_dirty_edits(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "apps/blog").mkdir(parents=True)
    (tmp_path / "apps/blog/views.py").write_text("def list_posts(): pass\n")
    (tmp_path / "requirements.txt").write_text("Django==5.1.2\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "initial")
    c1 = _git(tmp_path, "rev-parse", "HEAD")

    manifest = tmp_path / "docs/learning/.manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": True,
        "last_commit": c1,
        "technologies": {
            "django": {
                "covered_topics": [
                    {"id": "orm-basic", "title": "ORM Basic", "source_refs": ["apps/blog/views.py"]}
                ]
            }
        }
    }))

    # Commit a real optimization + new unmapped file + manifest update
    (tmp_path / "apps/blog/views.py").write_text("def list_posts(): return Post.objects.select_related('author')\n")
    (tmp_path / "apps/cache.py").write_text("import redis\n")
    (tmp_path / "requirements.txt").write_text("Django==5.1.2\nredis==5.0.0\n")
    _git(tmp_path, "add", "apps/blog/views.py", "apps/cache.py", "requirements.txt")
    _git(tmp_path, "commit", "-m", "perf: optimize blog query and add redis")
    c2 = _git(tmp_path, "rev-parse", "HEAD")

    # Add an uncommitted edit that MUST NOT leak into changed_files
    (tmp_path / "uncommitted.py").write_text("draft = True\n")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "ok"
    assert data["mode"] == "git"
    assert data["from_commit"] == c1
    assert data["to_commit"] == c2
    assert data["dirty"] is True
    assert "uncommitted.py" in data["dirty_files"]
    assert "uncommitted.py" not in data["unmapped_changed_files"]
    assert "requirements.txt" in data["changed_manifests"]
    assert data["changed_files_by_tech"]["django"]["affected_topics"] == ["orm-basic"]
    assert "apps/cache.py" in data["unmapped_changed_files"]
    assert data["commits"][0]["subject"] == "perf: optimize blog query and add redis"


def test_diff_handles_unreachable_last_commit(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "a.py").write_text("x = 1\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init")

    manifest = tmp_path / ".manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": True,
        "last_commit": "0000000000000000000000000000000000000000",
        "technologies": {}
    }))

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "commit_not_found"
    assert data["warning"]


def test_diff_non_git_fallback_hash_mode(tmp_path: Path):
    import hashlib
    f1 = tmp_path / "views.py"
    f1.write_text("v1\n")
    old_hash = hashlib.sha256(b"v1\n").hexdigest()
    f1.write_text("v2\n")
    (tmp_path / "new_file.js").write_text("console.log(1)\n")

    manifest = tmp_path / ".manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": False,
        "last_commit": None,
        "file_hashes": {"views.py": old_hash},
        "technologies": {
            "django": {
                "covered_topics": [
                    {"id": "views", "title": "Views", "source_refs": ["views.py"]}
                ]
            }
        }
    }))

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "ok"
    assert data["mode"] == "fallback_hash"
    assert data["changed_files_by_tech"]["django"]["affected_topics"] == ["views"]
    assert "new_file.js" in data["unmapped_changed_files"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run --with pytest pytest tests/test_diff_manifest.py -v`
Expected: FAIL because `diff_manifest.py` does not exist yet.

- [ ] **Step 3: Implement `diff_manifest.py` in `skills/project-technical-mentor/scripts/diff_manifest.py`**

Implement `diff_manifest(repo_path: Path, manifest_path: Path) -> dict` and CLI `main()`:
- In Git mode:
  - Check `git cat-file -e <last_commit>^{commit}`; if missing, return `status: "commit_not_found"` with a clear recovery warning instead of raising.
  - Detect `dirty` and `dirty_files` via `git status --porcelain` (excluding `.manifest.json` / `output_dir`? Keep raw dirty files excluding nothing inside tracked code; `changed_files` comes strictly from `git diff --name-only <last_commit>..HEAD`).
  - Collect `commits` from `git log --format=%H%x1f%h%x1f%s --name-only <last_commit>..HEAD`.
  - Match changed files against known manifest filenames (`changed_manifests`) and against each technology's `covered_topics[].source_refs` (exact match or directory prefix match). Unmatched non-doc files go into `unmapped_changed_files`.
  - If `last_commit == head_commit` and no diffed files, return `status: "no_changes"`.
- In `fallback_hash` mode (when `git_enabled` is false or repo is not Git):
  - Compute current SHA-256 hashes of project files (skipping ignored dirs and `output_dir`), diff against `manifest["file_hashes"]`, and map changed/added/deleted files identically into `changed_manifests`, `changed_files_by_tech`, and `unmapped_changed_files`.

- [ ] **Step 4: Run tests to verify pass**

Run: `uv run --with pytest pytest tests/test_diff_manifest.py -v`
Expected: All 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add skills/project-technical-mentor/scripts/diff_manifest.py tests/test_diff_manifest.py
git commit -m "feat: add manifest and git commit incremental diff script"
```

---

### Task 3: Skill References & Markdown Templates

**Files:**
- Create: `skills/project-technical-mentor/references/teaching-style.md`
- Create: `skills/project-technical-mentor/references/official-docs-policy.md`
- Create: `skills/project-technical-mentor/references/source-grounding-and-commits.md`
- Create: `skills/project-technical-mentor/references/manifest-and-incremental.md`
- Create: `skills/project-technical-mentor/templates/readme-guide.md`
- Create: `skills/project-technical-mentor/templates/resources-index.md`
- Create: `skills/project-technical-mentor/templates/tech-manual.md`
- Create: `skills/project-technical-mentor/templates/optimization-note.md`
- Test: `tests/test_skill_structure.py`

**Interfaces:**
- Consumes: `.manifest.json` schema and script JSON outputs from Tasks 1–2.
- Produces: Reference guides and Markdown templates consumed by `SKILL.md` in Task 4, including exact protection markers `<!-- USER_SUPPLEMENTS_START -->` and `<!-- USER_SUPPLEMENTS_END -->`.

- [ ] **Step 1: Write failing structural tests in `tests/test_skill_structure.py` for references & templates**

```python
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1] / "skills/project-technical-mentor"


def test_references_and_templates_exist():
    expected = [
        "references/teaching-style.md",
        "references/official-docs-policy.md",
        "references/source-grounding-and-commits.md",
        "references/manifest-and-incremental.md",
        "templates/readme-guide.md",
        "templates/resources-index.md",
        "templates/tech-manual.md",
        "templates/optimization-note.md",
    ]
    for rel in expected:
        p = SKILL_ROOT / rel
        assert p.is_file() and p.stat().st_size > 100, f"Missing or empty: {rel}"


def test_tech_manual_template_has_protection_markers_and_required_sections():
    content = (SKILL_ROOT / "templates/tech-manual.md").read_text(encoding="utf-8")
    for marker in [
        "last_synced_commit:",
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
        "定位与最小前置概念",
        "核心机制与官方推荐用法",
        "本项目实战对照",
        "项目演进与优化笔记",
        "补充与问答沉淀",
    ]:
        assert marker in content, f"Missing marker/section: {marker}"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run --with pytest pytest tests/test_skill_structure.py -v`
Expected: FAIL because reference and template files do not exist yet.

- [ ] **Step 3: Create the 4 reference files in `skills/project-technical-mentor/references/`**

Each file stays concise, actionable, and strictly aligned with the spec:
- `teaching-style.md`: Chinese prose + English symbols/terms; learning-curve ordering (prerequisites before dependents); strict project-scoped trimming (only used features + minimal prerequisites); no exercises/quizzes; single-file `tech/<slug>.md` splitting into `tech/<slug>/README.md` + subtopics when >400 lines.
- `official-docs-policy.md`: Context7 MCP first (pinned to project dependency version); fallback to web search for official docs; explicit "未通过官方文档核验" badge when unverifiable; strict 3-layer separation (【官方文档/推荐】 vs 【本项目实际写法】 vs 【AI 分析/建议】).
- `source-grounding-and-commits.md`: Citation format `` `path/to/file#L12-L45` (commit `a1b2c3d`) ``; `HEAD`-only dirty-worktree rule; optimization evolution inclusion bar (must be a substantive performance/maintainability/security/idiomatic improvement with transferable lessons — skip business copy/field edits and trivial bugfixes).
- `manifest-and-incremental.md`: Exact `.manifest.json` schema v1 (matching Spec Section 5.4), `excluded_technologies` respect, `origin` (`detected` vs `user_added`), `USER_SUPPLEMENTS_START/END` immutability rule, `commit_not_found` recovery, and non-Git `fallback_hash` behavior.

- [ ] **Step 4: Create the 4 template files in `skills/project-technical-mentor/templates/`**

- `readme-guide.md`: Project overview, architecture collaboration walkthrough, dependency-ordered learning roadmap table, synced commit metadata, and cross-tech `USER_SUPPLEMENTS_START/END` block.
- `resources-index.md`: Verified official documentation index (`docs/learning/RESOURCES.md`) grouped by technology with exact version, Context7 library ID / official URL, and verification date so `update` and `supplement` stay version-consistent.
- `tech-manual.md`: YAML frontmatter (`tech`, `version`, `last_synced_commit`, `status`) + 3 required sections + 2 on-demand sections with `USER_SUPPLEMENTS_START/END`.
- `optimization-note.md`: Concise structured block (`优化主题`, `变更 Commit`, `原实现与问题`, `优化后实现`, `背后原理与官方建议`).

- [ ] **Step 5: Run tests to verify pass**

Run: `uv run --with pytest pytest tests/test_skill_structure.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add skills/project-technical-mentor/references skills/project-technical-mentor/templates tests/test_skill_structure.py
git commit -m "feat: add teaching references and markdown templates"
```

---

### Task 4: `SKILL.md` Orchestration & Root `README.md` (Codex + Antigravity)

**Files:**
- Create: `skills/project-technical-mentor/SKILL.md`
- Create: `README.md`
- Modify: `tests/test_skill_structure.py`

**Interfaces:**
- Consumes: `scripts/scan_repo.py`, `scripts/diff_manifest.py`, `references/*.md`, `templates/*.md`.
- Produces: Installable Agent Skill entry (`SKILL.md`) for Codex and Antigravity, plus root `README.md` installation & command guide.

- [ ] **Step 1: Add failing tests to `tests/test_skill_structure.py` for `SKILL.md` and `README.md`**

Append tests to `tests/test_skill_structure.py`:
```python
import re

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_skill_md_frontmatter_commands_and_links():
    skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert skill_md.startswith("---\n")
    assert "name: project-technical-mentor" in skill_md
    assert "description:" in skill_md
    for cmd in ["init", "update", "add", "supplement"]:
        assert f"`{cmd}`" in skill_md, f"Missing command documentation: {cmd}"
    # Every referenced local path in references/, templates/, scripts/ must exist
    refs = re.findall(r"(?:references|templates|scripts)/[A-Za-z0-9_.-]+", skill_md)
    assert len(refs) >= 10
    for rel in set(refs):
        assert (SKILL_ROOT / rel).is_file(), f"Broken reference in SKILL.md: {rel}"


def test_root_readme_covers_codex_and_antigravity():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Codex" in readme
    assert "Antigravity" in readme
    assert "skills/project-technical-mentor" in readme
```

- [ ] **Step 2: Run tests to verify new tests fail**

Run: `uv run --with pytest pytest tests/test_skill_structure.py -v`
Expected: FAIL because `SKILL.md` and `README.md` do not exist yet.

- [ ] **Step 3: Write `skills/project-technical-mentor/SKILL.md`**

Write a focused, progressive-disclosure `SKILL.md` containing:
- Valid YAML frontmatter (`name: project-technical-mentor`, clear trigger `description` in Chinese/English).
- Explicit 4-command dispatch table (`init`, `update`, `add`, `supplement`) with both direct and conversational triggers.
- Exact step-by-step execution rules for each command:
  - Script invocation (`uv run --with pyyaml python3 scripts/scan_repo.py ...` or `python3 scripts/scan_repo.py ...`, plus manual fallback if `python3` is unavailable).
  - Dirty worktree gate (`HEAD`-only policy).
  - Two-step confirmation checkpoint for `init` and `update`.
  - Direct write + `USER_SUPPLEMENTS_START/END` protection + `.manifest.json` registration for `add` and `supplement`.
- Concise pointers telling the agent when to read each `references/*.md` and `templates/*.md` file (keeping `SKILL.md` lean).

- [ ] **Step 4: Write root `README.md`**

Include:
- Project summary and generated doc structure preview (`docs/learning/`).
- Installation & invocation instructions for **Codex** (`~/.codex/skills/` or repo `.codex/skills/`) and **Antigravity (agy)** (`~/.gemini/antigravity/skills/` or workspace `.agent/skills/`).
- Usage examples for all 4 commands (`init`, `update`, `add`, `supplement`) and optional Context7 MCP setup.

- [ ] **Step 5: Run full test suite**

Run: `uv run --with pytest --with pyyaml pytest tests/ -v`
Expected: All tests across `test_scan_repo.py`, `test_diff_manifest.py`, and `test_skill_structure.py` PASS.

- [ ] **Step 6: Commit**

```bash
git add skills/project-technical-mentor/SKILL.md README.md tests/test_skill_structure.py
git commit -m "feat: add SKILL.md orchestration and Codex/Antigravity README"
```
