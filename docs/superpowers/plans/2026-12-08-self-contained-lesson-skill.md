# Self-contained lesson skill implementation plan

> **For agentic workers:** Use `superpowers:executing-plans` to implement this plan task by task.

**Goal:** Make generated lessons understandable from local Markdown, with explanatory snapshot layers that preserve committed source exactly.

**Architecture:** Keep the exporter deterministic and source-only. Add a verifier for annotated snapshots, and put the authoring rules in the skill, reference, and lesson template. Do not modify historical lessons in this repository because none exist here.

**Tech Stack:** Python standard library, pytest, Markdown, Git.

**Spec:** `docs/superpowers/specs/2026-12-08-self-contained-m0-lesson-design.md`

## Global constraints

- Source code in snapshot fences must concatenate in original order to the target commit's source.
- Explanations remain outside code fences and do not invent author intent.
- Preserve `USER_SUPPLEMENTS` and prior lesson snapshots.

## Review focus

- Multiple source fences reconstruct in order, including blank lines.
- A changed, missing, or reordered source line fails validation.
- Markdown files containing nested backticks remain parseable.
- Files with no terminal newline receive an explicit unsupported result, rather than a false fidelity claim.
- Running export again must not erase annotations in an existing snapshot.

### Task 1: Snapshot fidelity and validation

**Files:** `scripts/export_snapshots.py`, `tests/test_export_snapshots.py`

- [x] Add failing tests for annotated multi-fence reconstruction, tampering, terminal newlines, and existing snapshot protection.
- [x] Run focused tests and confirm expected failures.
- [x] Implement source-fence verifier and deterministic export behavior.
- [x] Run focused tests and full suite.

### Task 2: Authoring contract

**Files:** `SKILL.md`, `references/teaching-style.md`, `references/source-grounding-and-commits.md`, `references/official-docs-policy.md`, `references/manifest-and-incremental.md`, `templates/lesson-guide.md`, `templates/readme-guide.md`, `templates/resources-index.md`, repository `README.md`, `CHANGELOG.md`, `tests/test_skill_structure.py`

- [x] Add failing structural tests for local self-contained lessons and snapshot explanations.
- [x] Run focused tests and confirm expected failures.
- [x] Update guidance and templates to require the reading route and grounded code explanations.
- [x] Run focused tests and full suite.

### Task 3: Final review

**Files:** changed files from Tasks 1–2

- [x] Inspect diff for scope and source fidelity claims.
- [x] Run the full test suite and skill validator if available.
- [x] Report the absent M0 lesson and sync the installed skill.
