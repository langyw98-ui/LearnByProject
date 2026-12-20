#!/usr/bin/env python3
"""Coverage and broken-link verifier for project-technical-mentor lessons.

Verifies two deterministic quality gates for a generated lesson folder:
1. Tier 1 / Tier 2 coverage:
   - Every Tier 1 file has an exported snapshot under `<lesson_dir>/snapshots/`
     with both `## 模块定位与核心组成` and at least one `### 讲解` section,
     and is referenced in the lesson prose.
   - Every Tier 2 file is explicitly named by its exact repo-relative path in
     the lesson prose (preventing silent drops or wildcard hiding like `*.js`).
2. Relative Markdown link integrity:
   - Scans every `.md` file in `<lesson_dir>` (prose and snapshots, excluding
     fenced code blocks and inline code spans) and reports any broken relative
     file or directory link.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import unquote

_MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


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


def _load_tiers_from_manifest(
    manifest_path: Path, lesson_selector: str
) -> tuple[list[str], list[str]]:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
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
        raise ValueError(f"Lesson '{lesson_selector}' not found in {manifest_path}")

    tier1: list[str] = []
    for snap in matched.get("snapshots") or []:
        if isinstance(snap, dict) and isinstance(snap.get("source"), str):
            tier1.append(_normalize_rel_path(snap["source"]))

    tier2: list[str] = []
    for rel in matched.get("explained_files") or []:
        if isinstance(rel, str):
            norm = _normalize_rel_path(rel)
            if norm and norm not in tier1:
                tier2.append(norm)

    return tier1, tier2


def verify_lesson(
    lesson_dir: Path,
    *,
    tier1_files: list[str] | None = None,
    tier2_files: list[str] | None = None,
) -> dict[str, Any]:
    """Verify Tier 1/Tier 2 coverage and relative Markdown links for a lesson."""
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

    prose_files = [
        p for p in sorted(root.glob("*.md")) if p.is_file()
    ]
    prose_corpus = "\n\n".join(
        p.read_text(encoding="utf-8") for p in prose_files
    )

    missing_tier1_snapshots: list[str] = []
    shallow_tier1_snapshots: list[dict[str, Any]] = []
    unmentioned_tier1: list[str] = []

    for rel in tier1:
        snap_path = snapshots_dir / f"{rel}.md"
        if not snap_path.is_file():
            missing_tier1_snapshots.append(rel)
        else:
            snap_text = snap_path.read_text(encoding="utf-8")
            has_overview = "## 模块定位与核心组成" in snap_text
            has_segments = bool(re.search(r"^### 讲解", snap_text, re.MULTILINE))
            if not has_overview or not has_segments:
                shallow_tier1_snapshots.append(
                    {
                        "source": rel,
                        "has_module_overview": has_overview,
                        "has_segment_explanations": has_segments,
                    }
                )
        if rel not in prose_corpus and f"snapshots/{rel}.md" not in prose_corpus:
            unmentioned_tier1.append(rel)

    unmentioned_tier2: list[str] = []
    for rel in tier2:
        if rel not in prose_corpus:
            unmentioned_tier2.append(rel)

    broken_links = _find_broken_links(root)

    has_errors = any(
        [
            missing_tier1_snapshots,
            shallow_tier1_snapshots,
            unmentioned_tier1,
            unmentioned_tier2,
            broken_links,
        ]
    )

    return {
        "status": "failed" if has_errors else "ok",
        "lesson_dir": str(root),
        "prose_files": [p.name for p in prose_files],
        "tier1_checked": len(tier1),
        "tier2_checked": len(tier2),
        "missing_tier1_snapshots": missing_tier1_snapshots,
        "shallow_tier1_snapshots": shallow_tier1_snapshots,
        "unmentioned_tier1": unmentioned_tier1,
        "unmentioned_tier2": unmentioned_tier2,
        "broken_links": broken_links,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Tier 1/Tier 2 file coverage and relative Markdown links for a lesson."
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
    args = parser.parse_args(argv)

    if not args.lesson_dir.exists() or not args.lesson_dir.is_dir():
        print(
            f"Error: lesson directory does not exist: {args.lesson_dir}",
            file=sys.stderr,
        )
        return 1

    tier1 = list(args.tier1)
    tier2 = list(args.tier2)

    if args.manifest is not None:
        if not args.lesson:
            print("Error: --lesson is required when --manifest is provided", file=sys.stderr)
            return 1
        try:
            m_tier1, m_tier2 = _load_tiers_from_manifest(args.manifest, args.lesson)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        tier1.extend(m_tier1)
        tier2.extend(m_tier2)

    result = verify_lesson(args.lesson_dir, tier1_files=tier1, tier2_files=tier2)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
