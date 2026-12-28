#!/usr/bin/env python3
"""Coverage, shared-file focus, reading-depth, protection-marker, and link verifier for features.

Verifies deterministic quality gates for a generated feature folder:
1. Tier 1 / Tier 2 coverage:
   - Every Tier 1 file has an exported snapshot under `<feature_dir>/snapshots/`
     with both `## 模块定位与核心组成` and at least one `### 讲解` section,
     and is referenced across the top-level feature prose (`*.md`).
   - Every Tier 2 file is explicitly named by its exact repo-relative path in
     the top-level feature prose.
2. Shared-file focus check:
   - Every shared Tier 1 file with an existing snapshot must contain the
     `[本专项核心]` marker outside fenced code blocks.
3. Section 7 reading-depth coverage (when `README.md` has `## 7.`):
   - Every Tier 1 snapshot appears in Section 7.
   - Every snapshot row carries one of the 3 standard reading-depth labels.
4. User-supplement protection markers:
   - `README.md` must contain both `<!-- USER_SUPPLEMENTS_START -->` and
     `<!-- USER_SUPPLEMENTS_END -->` (if `README.md` is missing, both are flagged).
5. Relative Markdown link integrity:
   - Scans every `.md` file in `<feature_dir>` (prose and snapshots, excluding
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

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from symbol_provenance import (  # noqa: E402
    verify_entity_project_grounding,
    verify_snapshot_block_intros,
    verify_snapshot_entity_mentions,
    verify_snapshot_provenance,
)

_MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_INLINE_CODE_RE = re.compile(r"`[^`]*`")
_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_FOCUS_MARKER = "[本专项核心]"
_FILE_SUMMARY_RE = re.compile(r"^##\s+.*(总结|小结)", re.MULTILINE)
DEFAULT_MAX_CODE_BLOCK_LINES = 60
_VALID_DEPTH_LABELS = (
    "略读 · 框架样板 / 工具生成",
    "精读 · 框架骨架 + 项目定制",
    "精读 · 项目手写",
)
_PROTECTION_MARKERS = (
    "<!-- USER_SUPPLEMENTS_START -->",
    "<!-- USER_SUPPLEMENTS_END -->",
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


def _find_broken_links(feature_dir: Path) -> list[dict[str, Any]]:
    broken: list[dict[str, Any]] = []
    for md_file in sorted(feature_dir.rglob("*.md")):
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
                            "source_file": md_file.relative_to(feature_dir).as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": str(resolved),
                        }
                    )
    return broken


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
        if re.match(r"^\|[\s:\-|]+\|$", stripped):
            continue
        if "snapshots/" not in stripped and ".md)" not in stripped:
            continue
        data_rows += 1
        if not any(label in stripped for label in _VALID_DEPTH_LABELS):
            missing_depth.append({"line": start_idx + offset + 1, "row": stripped})

    if data_rows == 0:
        missing_depth.append(
            {
                "line": start_idx + 1,
                "row": "<missing Section 7 table with reading-depth column>",
            }
        )

    return missing_snaps, missing_depth


def _check_protection_markers(readme_path: Path) -> list[str]:
    if not readme_path.is_file():
        return list(_PROTECTION_MARKERS)
    content = readme_path.read_text(encoding="utf-8")
    return [marker for marker in _PROTECTION_MARKERS if marker not in content]


def _extract_path_items(raw_items: Any) -> list[str]:
    if not isinstance(raw_items, list):
        return []
    paths: list[str] = []
    for item in raw_items:
        if isinstance(item, str):
            norm = _normalize_rel_path(item)
            if norm:
                paths.append(norm)
        elif isinstance(item, dict):
            candidate = item.get("source") or item.get("path")
            if isinstance(candidate, str):
                norm = _normalize_rel_path(candidate)
                if norm:
                    paths.append(norm)
    return paths


def _select_feature_entry(data: dict[str, Any], feature_slug: str) -> dict[str, Any]:
    features = data.get("features")
    if not isinstance(features, list):
        raise ValueError("Manifest is missing a valid 'features' list")
    sel = feature_slug.strip()
    if not sel:
        raise ValueError("Feature slug must not be empty")
    for item in features:
        if not isinstance(item, dict):
            continue
        slug = item.get("slug")
        fid = item.get("id")
        if (isinstance(slug, str) and slug.strip() == sel) or (
            slug is None and isinstance(fid, str) and fid.strip() == sel
        ):
            return item
    raise ValueError(f"Feature '{feature_slug}' not found in manifest")


def _load_manifest_feature_context(
    manifest_path: Path, feature_slug: str
) -> dict[str, list[str]]:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Manifest root must be a JSON object")
    matched = _select_feature_entry(data, feature_slug)

    tier1: list[str] = []
    shared: list[str] = []
    for snap in matched.get("snapshots") or []:
        if isinstance(snap, dict) and isinstance(snap.get("source"), str):
            norm = _normalize_rel_path(snap["source"])
            if norm:
                tier1.append(norm)
                if snap.get("shared") is True:
                    shared.append(norm)

    tier1_set = set(tier1)
    tier2: list[str] = []
    for rel in matched.get("explained_files") or []:
        if isinstance(rel, str):
            norm = _normalize_rel_path(rel)
            if norm and norm not in tier1_set:
                tier2.append(norm)

    # Merge shared_files from both manifest top-level and feature entry level.
    shared.extend(_extract_path_items(data.get("shared_files")))
    shared.extend(_extract_path_items(matched.get("shared_files")))

    return {
        "tier1": tier1,
        "tier2": tier2,
        "shared": sorted(set(shared)),
    }


def verify_feature(
    feature_dir: Path,
    *,
    tier1_files: list[str] | None = None,
    tier2_files: list[str] | None = None,
    shared_files: list[str] | None = None,
    max_block_lines: int = DEFAULT_MAX_CODE_BLOCK_LINES,
    repo_path: Path | None = None,
    python_env: Path | None = None,
) -> dict[str, Any]:
    """Verify Tier 1/Tier 2 coverage, shared focus markers, Section 7 depth, protection markers, and links."""
    root = feature_dir.resolve()
    snapshots_dir = root / "snapshots"

    tier1 = sorted(
        {_normalize_rel_path(p) for p in (tier1_files or []) if _normalize_rel_path(p)}
    )
    tier1_set = set(tier1)
    tier2 = sorted(
        {
            _normalize_rel_path(p)
            for p in (tier2_files or [])
            if _normalize_rel_path(p) and _normalize_rel_path(p) not in tier1_set
        }
    )
    shared_set = {
        _normalize_rel_path(p) for p in (shared_files or []) if _normalize_rel_path(p)
    }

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

    shared_checked = 0
    unfocused_shared_snapshots: list[str] = []
    for rel in tier1:
        if rel in shared_set and rel in snapshot_non_fenced:
            shared_checked += 1
            if _FOCUS_MARKER not in snapshot_non_fenced[rel]:
                unfocused_shared_snapshots.append(rel)

    unmentioned_tier2: list[str] = []
    for rel in tier2:
        if rel not in prose_corpus:
            unmentioned_tier2.append(rel)

    readme_path = root / "README.md"
    section7_missing_snapshots, section7_missing_depth_labels = _check_section7(
        readme_path, tier1
    )
    missing_entity_project_grounding = (
        verify_entity_project_grounding(readme_path.read_text(encoding="utf-8"))
        if readme_path.is_file()
        else []
    )
    missing_protection_markers = _check_protection_markers(readme_path)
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
            unfocused_shared_snapshots,
            unmentioned_tier2,
            section7_missing_snapshots,
            section7_missing_depth_labels,
            missing_protection_markers,
            broken_links,
        ]
    )

    return {
        "status": "failed" if has_errors else "ok",
        "feature_dir": str(root),
        "prose_files": [p.name for p in prose_files],
        "tier1_checked": len(tier1),
        "tier2_checked": len(tier2),
        "shared_checked": shared_checked,
        "missing_tier1_snapshots": missing_tier1_snapshots,
        "shallow_tier1_snapshots": shallow_tier1_snapshots,
        "oversized_code_blocks": oversized_code_blocks,
        "missing_block_intros": missing_block_intros,
        "bare_entity_mentions": bare_entity_mentions,
        "missing_entity_project_grounding": missing_entity_project_grounding,
        "untagged_functions": untagged_functions,
        "mismatched_function_tags": mismatched_function_tags,
        "unmentioned_tier1": unmentioned_tier1,
        "unfocused_shared_snapshots": unfocused_shared_snapshots,
        "unmentioned_tier2": unmentioned_tier2,
        "section7_missing_snapshots": section7_missing_snapshots,
        "section7_missing_depth_labels": section7_missing_depth_labels,
        "missing_protection_markers": missing_protection_markers,
        "broken_links": broken_links,
    }


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description=(
            "Verify Tier 1/Tier 2 coverage, shared focus markers, Section 7 depth, "
            "protection markers, and links for a feature guide."
        )
    )
    parser.add_argument("feature_dir", type=Path, help="Path to features/<slug>/")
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
        help="Tier 2 repo-relative file paths (must be explicitly named in feature prose)",
    )
    parser.add_argument(
        "--shared",
        nargs="*",
        default=[],
        help="Shared Tier 1 repo-relative file paths (snapshot must mark [本专项核心])",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=None,
        help="Optional features/.manifest.json to load Tier 1, Tier 2, and shared files",
    )
    parser.add_argument(
        "--feature",
        default=None,
        help="Feature slug when using --manifest",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Optional target repo root to enable static base-class provenance checks",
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

    if not args.feature_dir.exists() or not args.feature_dir.is_dir():
        print(
            f"Error: feature directory does not exist: {args.feature_dir}",
            file=sys.stderr,
        )
        return 1

    tier1 = list(args.tier1)
    tier2 = list(args.tier2)
    shared = list(args.shared)

    if args.manifest is not None:
        if not args.feature or not str(args.feature).strip():
            print(
                "Error: --feature is required when --manifest is provided",
                file=sys.stderr,
            )
            return 1
        try:
            ctx = _load_manifest_feature_context(args.manifest, args.feature)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        tier1.extend(ctx["tier1"])
        tier2.extend(ctx["tier2"])
        shared.extend(ctx["shared"])

    result = verify_feature(
        args.feature_dir,
        tier1_files=tier1,
        tier2_files=tier2,
        shared_files=shared,
        max_block_lines=args.max_block_lines,
        repo_path=args.repo,
        python_env=args.python_env,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
