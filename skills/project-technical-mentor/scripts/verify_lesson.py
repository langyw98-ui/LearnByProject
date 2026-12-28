#!/usr/bin/env python3
"""Coverage, Git-change, reading-depth, and broken-link verifier for lessons.

Verifies deterministic quality gates for a generated lesson folder:
1. Tier 1 / Tier 2 coverage:
   - Every Tier 1 file has an exported snapshot under `<lesson_dir>/snapshots/`
     with both `## 模块定位与核心组成` and at least one `### 讲解` section,
     and is referenced in the lesson prose.
   - Every Tier 2 file is explicitly named by its exact repo-relative path in
     the lesson prose (preventing silent drops or wildcard hiding like `*.js`).
2. Section 7 reading-depth coverage (when `README.md` has `## 7.`):
   - Every Tier 1 snapshot appears in Section 7.
   - Every snapshot row carries one of the 3 standard reading-depth labels.
3. Git deploy/build/ops change closure (when `--repo` is provided):
   - Every deploy/build/ops `[A]`/`[M]`/`[R]` change in `from_commit..to_commit`
     is covered by Tier 1 or Tier 2 (`uncovered_git_changes`).
   - Every deploy/build/ops `[D]` deleted file is explicitly named in prose
     with `[D]` (`unmentioned_deleted_files`).
   - Every deploy/build/ops `[R]` renamed file mentions its `old_path` in prose
     with `[R]` (`unmentioned_renamed_old_paths`).
   - Every recurring `[M]` Tier 1 snapshot marks what changed in this lesson
     (`unmarked_modified_snapshots`).
4. Relative Markdown link integrity:
   - Scans every `.md` file in `<lesson_dir>` (prose and snapshots, excluding
     fenced code blocks and inline code spans) and reports any broken relative
     file or directory link.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from file_scope import classify_repo_file  # noqa: E402
from symbol_provenance import (  # noqa: E402
    verify_entity_project_grounding,
    verify_snapshot_block_intros,
    verify_snapshot_entity_mentions,
    verify_snapshot_provenance,
)

_MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_INCREMENTAL_MARKER_RE = re.compile(
    r"本课新增|本课改动|本课增量|本阶段新增|本阶段改动|沿用第|前课沿用"
)
_FILE_SUMMARY_RE = re.compile(r"^##\s+.*(总结|小结)", re.MULTILINE)
DEFAULT_MAX_CODE_BLOCK_LINES = 60
_VALID_DEPTH_LABELS = (
    "略读 · 框架样板 / 工具生成",
    "精读 · 框架骨架 + 项目定制",
    "精读 · 项目手写",
)


def _normalize_rel_path(path_str: str) -> str:
    cleaned = path_str.strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.strip("/")


def _iter_non_fenced_lines(text: str) -> list[tuple[int, str]]:
    """Return (1-based line_no, line) pairs outside fenced code blocks."""
    result: list[tuple[int, str]] = []
    fence_char: str | None = None
    fence_len = 0
    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if fence_char is None:
            match = re.match(r"^(`{3,}|~{3,})", stripped)
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                continue
            result.append((idx, line))
        else:
            if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                fence_char = None
                fence_len = 0
    return result


def _find_oversized_code_blocks(
    text: str, *, source: str, max_lines: int = DEFAULT_MAX_CODE_BLOCK_LINES
) -> list[dict[str, Any]]:
    """Find fenced code blocks exceeding `max_lines`, exempting skim (`略读`) sections."""
    oversized: list[dict[str, Any]] = []
    fence_char: str | None = None
    fence_len = 0
    block_start = 0
    block_lines = 0
    current_section_is_skim = False

    for idx, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if fence_char is None:
            if stripped.startswith("## ") and not stripped.startswith("### "):
                current_section_is_skim = False
            elif stripped.startswith("### "):
                current_section_is_skim = "略读" in stripped
            match = re.match(r"^(`{3,}|~{3,})", stripped)
            if match:
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                block_start = idx
                block_lines = 0
        else:
            if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                if not current_section_is_skim and block_lines > max_lines:
                    oversized.append(
                        {
                            "source": source,
                            "line": block_start,
                            "line_count": block_lines,
                            "max_lines": max_lines,
                        }
                    )
                fence_char = None
                fence_len = 0
            else:
                block_lines += 1
    return oversized


def _find_broken_links(lesson_dir: Path) -> list[dict[str, Any]]:
    broken: list[dict[str, Any]] = []
    for md_file in sorted(lesson_dir.rglob("*.md")):
        if not md_file.is_file():
            continue
        content = md_file.read_text(encoding="utf-8")
        for line_no, raw_line in _iter_non_fenced_lines(content):
            cleaned_line = _INLINE_CODE_RE.sub("", raw_line)
            for match in _MD_LINK_RE.finditer(cleaned_line):
                target = match.group(1).strip()
                if not target or target.startswith("#"):
                    continue
                if target.startswith("<") and target.endswith(">"):
                    target = target[1:-1].strip()
                if _SCHEME_RE.match(target):
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part:
                    continue
                decoded = unquote(path_part)
                resolved = (md_file.parent / decoded).resolve()
                if not resolved.exists():
                    broken.append(
                        {
                            "source_file": md_file.relative_to(lesson_dir).as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": str(resolved),
                        }
                    )
    return broken


def _select_lesson_entry(
    data: dict[str, Any], lesson_selector: str
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    lessons = data.get("lessons") or []
    matched: dict[str, Any] | None = None
    sel = lesson_selector.strip()
    for item in lessons:
        if not isinstance(item, dict):
            continue
        lid = str(item.get("id", ""))
        lnum = str(item.get("number", ""))
        if sel == lid or sel == lnum or (sel.isdigit() and int(sel) == item.get("number")):
            matched = item
            break
    if matched is None:
        raise ValueError(f"Lesson '{lesson_selector}' not found in manifest")
    return matched, [x for x in lessons if isinstance(x, dict)]


def _load_manifest_lesson_context(
    manifest_path: Path, lesson_selector: str
) -> dict[str, Any]:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    matched, all_lessons = _select_lesson_entry(data, lesson_selector)

    tier1: list[str] = []
    for snap in matched.get("snapshots") or []:
        if isinstance(snap, dict) and isinstance(snap.get("source"), str):
            norm = _normalize_rel_path(snap["source"])
            if norm:
                tier1.append(norm)

    tier2: list[str] = []
    for rel in matched.get("explained_files") or []:
        if isinstance(rel, str):
            norm = _normalize_rel_path(rel)
            if norm and norm not in tier1:
                tier2.append(norm)

    target_num = matched.get("number")
    prior_files: set[str] = set()
    for item in all_lessons:
        num = item.get("number")
        if isinstance(target_num, int) and isinstance(num, int) and num < target_num:
            for snap in item.get("snapshots") or []:
                if isinstance(snap, dict) and isinstance(snap.get("source"), str):
                    prior_files.add(_normalize_rel_path(snap["source"]))
            for key in ("explained_files", "source_files"):
                for rel in item.get(key) or []:
                    if isinstance(rel, str):
                        prior_files.add(_normalize_rel_path(rel))

    return {
        "tier1": tier1,
        "tier2": tier2,
        "prior_files": prior_files,
        "from_commit": matched.get("from_commit"),
        "to_commit": matched.get("to_commit"),
        "output_dir": _normalize_rel_path(str(data.get("output_dir") or "docs/learning")),
    }


def _load_git_changes(
    repo_path: Path,
    *,
    from_commit: str | None,
    to_commit: str | None,
    output_dir: str,
) -> list[dict[str, str]]:
    if not to_commit:
        return []
    root = repo_path.resolve()
    changes: list[dict[str, str]] = []

    def _is_output(p: str) -> bool:
        return bool(output_dir and (p == output_dir or p.startswith(output_dir + "/")))

    if from_commit:
        proc = subprocess.run(
            ["git", "-c", "core.quotepath=false", "diff", "--name-status", "-M", f"{from_commit}..{to_commit}"],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0:
            raise ValueError(f"git diff failed for {from_commit}..{to_commit}: {proc.stderr.strip()}")
        for raw_line in proc.stdout.splitlines():
            parts = raw_line.split("\t")
            if len(parts) < 2:
                continue
            code = parts[0].strip()
            status = code[0]
            if status in {"R", "C"} and len(parts) >= 3:
                old_p = _normalize_rel_path(parts[1])
                new_p = _normalize_rel_path(parts[2])
                if not new_p or _is_output(new_p):
                    continue
                changes.append({"status": status, "old_path": old_p, "path": new_p})
            else:
                p = _normalize_rel_path(parts[1])
                if not p or _is_output(p):
                    continue
                changes.append({"status": status, "path": p})
    else:
        proc = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", to_commit],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0:
            raise ValueError(f"git ls-tree failed for {to_commit}: {proc.stderr.strip()}")
        for raw_line in proc.stdout.splitlines():
            p = _normalize_rel_path(raw_line)
            if not p or _is_output(p):
                continue
            changes.append({"status": "A", "path": p})

    for item in changes:
        p = item.get("path", "")
        if item.get("status") in {"A", "M", "R", "C"} and "/migrations/" in p.lower():
            cls = classify_repo_file(p)
            if cls["category"] == "migration":
                show = subprocess.run(
                    ["git", "show", f"{to_commit}:{p}"],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                )
                if show.returncode == 0 and "RunPython" not in show.stdout and "RunSQL" not in show.stdout:
                    item["auto_schema_only"] = True

    return changes


def _check_section7(readme_path: Path, tier1: list[str]) -> tuple[list[str], list[dict[str, Any]]]:
    if not readme_path.is_file() or not tier1:
        return [], []
    lines = readme_path.read_text(encoding="utf-8").splitlines()
    start_idx: int | None = None
    end_idx = len(lines)
    for idx, line in enumerate(lines):
        if re.match(r"^##\s+7\.\s+", line):
            start_idx = idx + 1
            continue
        if start_idx is not None and re.match(r"^##\s+", line):
            end_idx = idx
            break
    if start_idx is None:
        return [], []

    sec7_lines = lines[start_idx:end_idx]
    sec7_text = "\n".join(sec7_lines)

    missing_snaps: list[str] = []
    for rel in tier1:
        if f"snapshots/{rel}.md" not in sec7_text and rel not in sec7_text:
            missing_snaps.append(rel)

    missing_depth: list[dict[str, Any]] = []
    data_rows = 0
    for offset, line in enumerate(sec7_lines):
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        # Skip header separator rows and header row
        if re.match(r"^\|[\s:\-|]+\|$", stripped):
            continue
        if "snapshots/" not in stripped and ".md)" not in stripped:
            continue
        data_rows += 1
        if not any(label in stripped for label in _VALID_DEPTH_LABELS):
            missing_depth.append({"line": start_idx + offset + 1, "row": stripped})

    if data_rows == 0:
        missing_depth.append({"line": start_idx + 1, "row": "<missing Section 7 table with reading-depth column>"})

    return missing_snaps, missing_depth


def verify_lesson(
    lesson_dir: Path,
    *,
    tier1_files: list[str] | None = None,
    tier2_files: list[str] | None = None,
    git_changes: list[dict[str, str]] | None = None,
    prior_lesson_files: set[str] | None = None,
    max_block_lines: int = DEFAULT_MAX_CODE_BLOCK_LINES,
    repo_path: Path | None = None,
    python_env: Path | None = None,
) -> dict[str, Any]:
    """Verify Tier 1/Tier 2 coverage, Git change closure, Section 7 depth, and links."""
    root = lesson_dir.resolve()
    snapshots_dir = root / "snapshots"

    tier1 = sorted({_normalize_rel_path(p) for p in (tier1_files or []) if _normalize_rel_path(p)})
    tier2 = sorted(
        {
            _normalize_rel_path(p)
            for p in (tier2_files or [])
            if _normalize_rel_path(p) and _normalize_rel_path(p) not in tier1
        }
    )
    covered_all = set(tier1) | set(tier2)

    prose_files = [p for p in sorted(root.glob("*.md")) if p.is_file()]
    prose_corpus = "\n\n".join(p.read_text(encoding="utf-8") for p in prose_files)

    missing_tier1_snapshots: list[str] = []
    shallow_tier1_snapshots: list[dict[str, Any]] = []
    oversized_code_blocks: list[dict[str, Any]] = []
    missing_block_intros: list[dict[str, Any]] = []
    bare_entity_mentions: list[dict[str, Any]] = []
    untagged_functions: list[dict[str, Any]] = []
    mismatched_function_tags: list[dict[str, Any]] = []
    unmentioned_tier1: list[str] = []
    snapshot_non_fenced: dict[str, str] = {}

    for rel in tier1:
        snap_path = snapshots_dir / f"{rel}.md"
        if not snap_path.is_file():
            missing_tier1_snapshots.append(rel)
        else:
            snap_text = snap_path.read_text(encoding="utf-8")
            non_fenced = "\n".join(line for _, line in _iter_non_fenced_lines(snap_text))
            snapshot_non_fenced[rel] = non_fenced
            has_overview = "## 模块定位与核心组成" in non_fenced
            has_segments = bool(re.search(r"^### 讲解", non_fenced, re.MULTILINE))
            has_summary = bool(_FILE_SUMMARY_RE.search(non_fenced))
            if not has_overview or not has_segments or not has_summary:
                shallow_tier1_snapshots.append(
                    {
                        "source": rel,
                        "has_module_overview": has_overview,
                        "has_segment_explanations": has_segments,
                        "has_file_summary": has_summary,
                    }
                )
            oversized_code_blocks.extend(
                _find_oversized_code_blocks(
                    snap_text, source=rel, max_lines=max_block_lines
                )
            )
            missing_block_intros.extend(
                verify_snapshot_block_intros(snap_text, rel)
            )
            bare_entity_mentions.extend(
                verify_snapshot_entity_mentions(snap_text, rel)
            )
            prov = verify_snapshot_provenance(
                snap_text,
                rel,
                repo_path=repo_path,
                python_env=python_env,
            )
            untagged_functions.extend(prov["untagged_functions"])
            mismatched_function_tags.extend(prov["mismatched_function_tags"])
        if rel not in prose_corpus and f"snapshots/{rel}.md" not in prose_corpus:
            unmentioned_tier1.append(rel)

    unmentioned_tier2: list[str] = []
    for rel in tier2:
        if rel not in prose_corpus:
            unmentioned_tier2.append(rel)

    # Section 7 reading-depth check (applies whenever README.md contains `## 7.`)
    readme_path = root / "README.md"
    section7_missing_snapshots, section7_missing_depth_labels = _check_section7(
        readme_path, tier1
    )
    missing_entity_project_grounding = (
        verify_entity_project_grounding(readme_path.read_text(encoding="utf-8"))
        if readme_path.is_file()
        else []
    )

    # Git change closure checks (when git_changes provided via --repo)
    uncovered_git_changes: list[dict[str, str]] = []
    unmentioned_deleted_files: list[str] = []
    unmentioned_renamed_old_paths: list[dict[str, str]] = []
    unmarked_modified_snapshots: list[str] = []

    if git_changes is not None:
        for entry in git_changes:
            status = str(entry.get("status", "")).strip()
            path = _normalize_rel_path(str(entry.get("path", "")))
            old_path = _normalize_rel_path(str(entry.get("old_path", "")))
            if not path:
                continue
            cls = classify_repo_file(path)
            if cls["scope"] != "deploy_build_ops":
                continue

            if status in {"A", "M", "R", "C"}:
                if path not in covered_all:
                    if cls["category"] == "migration" and entry.get("auto_schema_only"):
                        continue
                    uncovered_git_changes.append({"status": status, "path": path})
            if status == "D":
                if path not in prose_corpus or "[D]" not in prose_corpus:
                    unmentioned_deleted_files.append(path)
            if status == "R" and old_path:
                if old_path not in prose_corpus or "[R]" not in prose_corpus:
                    unmentioned_renamed_old_paths.append({"old_path": old_path, "path": path})
            if status == "M" and path in snapshot_non_fenced:
                is_recurring = prior_lesson_files is None or path in prior_lesson_files
                if is_recurring and not _INCREMENTAL_MARKER_RE.search(snapshot_non_fenced[path]):
                    unmarked_modified_snapshots.append(path)

    broken_links = _find_broken_links(root)

    has_errors = any(
        [
            missing_tier1_snapshots,
            shallow_tier1_snapshots,
            oversized_code_blocks,
            missing_block_intros,
            bare_entity_mentions,
            missing_entity_project_grounding,
            untagged_functions,
            mismatched_function_tags,
            unmentioned_tier1,
            unmentioned_tier2,
            section7_missing_snapshots,
            section7_missing_depth_labels,
            uncovered_git_changes,
            unmentioned_deleted_files,
            unmentioned_renamed_old_paths,
            unmarked_modified_snapshots,
            broken_links,
        ]
    )

    return {
        "status": "failed" if has_errors else "ok",
        "lesson_dir": str(root),
        "prose_files": [p.name for p in prose_files],
        "tier1_checked": len(tier1),
        "tier2_checked": len(tier2),
        "git_checked": git_changes is not None,
        "missing_tier1_snapshots": missing_tier1_snapshots,
        "shallow_tier1_snapshots": shallow_tier1_snapshots,
        "oversized_code_blocks": oversized_code_blocks,
        "missing_block_intros": missing_block_intros,
        "bare_entity_mentions": bare_entity_mentions,
        "missing_entity_project_grounding": missing_entity_project_grounding,
        "untagged_functions": untagged_functions,
        "mismatched_function_tags": mismatched_function_tags,
        "unmentioned_tier1": unmentioned_tier1,
        "unmentioned_tier2": unmentioned_tier2,
        "section7_missing_snapshots": section7_missing_snapshots,
        "section7_missing_depth_labels": section7_missing_depth_labels,
        "uncovered_git_changes": uncovered_git_changes,
        "unmentioned_deleted_files": unmentioned_deleted_files,
        "unmentioned_renamed_old_paths": unmentioned_renamed_old_paths,
        "unmarked_modified_snapshots": unmarked_modified_snapshots,
        "broken_links": broken_links,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Tier 1/Tier 2 coverage, Git change closure, Section 7 depth, and links."
    )
    parser.add_argument("lesson_dir", type=Path, help="Path to lessons/<NN-slug>/")
    parser.add_argument(
        "--tier1",
        nargs="*",
        default=[],
        help="Tier 1 repo-relative file paths (must have annotated snapshots + prose mention)",
    )
    parser.add_argument(
        "--tier2",
        nargs="*",
        default=[],
        help="Tier 2 repo-relative file paths (must be explicitly named in lesson prose)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Optional .manifest.json to load Tier 1 (snapshots) and Tier 2 (explained_files)",
    )
    parser.add_argument(
        "--lesson",
        default=None,
        help="Lesson id or number when using --manifest",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Optional Git repo root to cross-check real [A]/[M]/[R]/[D] deploy changes",
    )
    parser.add_argument(
        "--python-env",
        type=Path,
        default=None,
        help="Optional virtualenv or site-packages path for static base-class provenance checks",
    )
    parser.add_argument(
        "--max-block-lines",
        type=int,
        default=DEFAULT_MAX_CODE_BLOCK_LINES,
        help="Max allowed lines per non-skim code fence in Tier 1 snapshots (default: 60)",
    )
    args = parser.parse_args(argv)

    if not args.lesson_dir.exists() or not args.lesson_dir.is_dir():
        print(
            f"Error: lesson directory does not exist: {args.lesson_dir}",
            file=sys.stderr,
        )
        return 1

    tier1 = list(args.tier1)
    tier2 = list(args.tier2)
    git_changes: list[dict[str, str]] | None = None
    prior_files: set[str] | None = None

    if args.manifest is not None:
        if not args.lesson:
            print("Error: --lesson is required when --manifest is provided", file=sys.stderr)
            return 1
        try:
            ctx = _load_manifest_lesson_context(args.manifest, args.lesson)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        tier1.extend(ctx["tier1"])
        tier2.extend(ctx["tier2"])
        prior_files = ctx["prior_files"]
        if args.repo is not None:
            try:
                git_changes = _load_git_changes(
                    args.repo,
                    from_commit=ctx["from_commit"],
                    to_commit=ctx["to_commit"],
                    output_dir=ctx["output_dir"],
                )
            except ValueError as exc:
                print(f"Error: {exc}", file=sys.stderr)
                return 1

    result = verify_lesson(
        args.lesson_dir,
        tier1_files=tier1,
        tier2_files=tier2,
        git_changes=git_changes,
        prior_lesson_files=prior_files,
        max_block_lines=args.max_block_lines,
        repo_path=args.repo,
        python_env=args.python_env,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
