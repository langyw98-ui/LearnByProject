#!/usr/bin/env python3
"""Manifest and Git commit incremental diff engine for project-technical-mentor.

Compares a repository's current state against a recorded `.manifest.json` using
either Git commit history (`git diff` / `git log` between `last_commit` and
`HEAD`) or a SHA-256 file-hash fallback for non-Git repositories.
Outputs a JSON summary to stdout.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

IGNORED_DIRS = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        "dist",
        "build",
    }
)

COMPOSE_FILENAMES = frozenset(
    {
        "docker-compose.yml",
        "docker-compose.yaml",
        "compose.yml",
        "compose.yaml",
    }
)


def _is_manifest_file(rel_posix: str) -> bool:
    filename = Path(rel_posix).name
    if filename in ("pyproject.toml", "package.json", "go.mod", "Cargo.toml"):
        return True
    if fnmatch.fnmatch(filename, "requirements*.txt"):
        return True
    if filename in COMPOSE_FILENAMES:
        return True
    if filename == "Dockerfile" or filename.startswith("Dockerfile."):
        return True
    return False


def _normalize_posix(path_str: str) -> str:
    cleaned = path_str.strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.strip("/")


def _normalize_ref(ref: str) -> str:
    cleaned = ref.strip().replace("\\", "/")
    if "#" in cleaned:
        cleaned = cleaned.split("#", 1)[0]
    if ":" in cleaned:
        head, tail = cleaned.rsplit(":", 1)
        if tail and (tail[0].isdigit() or tail[0] in ("L", "l")):
            cleaned = head
    return _normalize_posix(cleaned)


def _matches_source_ref(rel_posix: str, source_ref: str) -> bool:
    norm_file = _normalize_posix(rel_posix)
    norm_ref = _normalize_ref(source_ref)
    if not norm_ref:
        return False
    return norm_file == norm_ref or norm_file.startswith(norm_ref + "/")


def _is_doc_or_manifest_output(
    rel_posix: str, output_dir: str, manifest_rel: str | None
) -> bool:
    norm_file = _normalize_posix(rel_posix)
    if manifest_rel and norm_file == manifest_rel:
        return True
    if output_dir and (
        norm_file == output_dir or norm_file.startswith(output_dir + "/")
    ):
        return True
    return False


def _run_git(repo_path: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None


def _is_git_repo(repo_path: Path) -> bool:
    proc = _run_git(repo_path, "rev-parse", "--is-inside-work-tree")
    return proc is not None and proc.returncode == 0 and proc.stdout.strip() == "true"


def _get_dirty_files(repo_path: Path) -> list[str]:
    dirty_files: list[str] = []
    status_proc = _run_git(repo_path, "status", "--porcelain")
    if status_proc is None or status_proc.returncode != 0:
        return dirty_files
    for line in status_proc.stdout.splitlines():
        if len(line) < 4:
            continue
        path_part = line[3:]
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1]
        path_part = path_part.strip().strip('"')
        if path_part:
            dirty_files.append(_normalize_posix(path_part))
    return dirty_files


def _get_commits(
    repo_path: Path, from_commit: str, to_commit: str = "HEAD"
) -> list[dict[str, Any]]:
    proc = _run_git(
        repo_path,
        "log",
        "--format=%H%x1f%h%x1f%s",
        "--name-only",
        f"{from_commit}..{to_commit}",
    )
    if proc is None or proc.returncode != 0:
        return []

    commits: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for raw_line in proc.stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "\x1f" in line:
            parts = line.split("\x1f", 2)
            sha = parts[0]
            short_sha = parts[1] if len(parts) > 1 else sha[:7]
            subject = parts[2] if len(parts) > 2 else ""
            current = {
                "sha": sha,
                "short_sha": short_sha,
                "subject": subject,
                "files": [],
            }
            commits.append(current)
        elif current is not None:
            norm_path = _normalize_posix(line.strip('"'))
            if norm_path and norm_path not in current["files"]:
                current["files"].append(norm_path)

    return commits


def _sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _compute_file_hashes(
    root: Path, output_dir: str, manifest_abs: Path
) -> dict[str, str]:
    file_hashes: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        rel_dir_posix = "" if rel_dir == Path(".") else rel_dir.as_posix()

        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d in IGNORED_DIRS:
                continue
            child_posix = f"{rel_dir_posix}/{d}" if rel_dir_posix else d
            if output_dir and (
                child_posix == output_dir
                or child_posix.startswith(output_dir + "/")
            ):
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            full_path = Path(dirpath) / fname
            if not full_path.is_file():
                continue
            if full_path.resolve() == manifest_abs:
                continue
            rel_posix = f"{rel_dir_posix}/{fname}" if rel_dir_posix else fname
            try:
                file_hashes[rel_posix] = _sha256_file(full_path)
            except OSError:
                pass
    return file_hashes


def _classify_changed_files(
    changed_files: list[str],
    manifest: dict[str, Any],
    output_dir: str,
    manifest_rel: str | None,
) -> tuple[
    list[str],
    dict[str, dict[str, list[str]]],
    dict[str, dict[str, Any]],
    list[str],
]:
    relevant_files = sorted(
        {
            _normalize_posix(f)
            for f in changed_files
            if f
            and not _is_doc_or_manifest_output(f, output_dir, manifest_rel)
        }
    )

    changed_manifests = [f for f in relevant_files if _is_manifest_file(f)]
    manifest_file_set = set(changed_manifests)

    changed_files_by_tech: dict[str, dict[str, list[str]]] = {}
    changed_files_by_lesson: dict[str, dict[str, Any]] = {}
    mapped_files: set[str] = set()

    technologies = manifest.get("technologies")
    if isinstance(technologies, dict):
        for tech_slug, tech_info in technologies.items():
            if not isinstance(tech_info, dict):
                continue
            covered_topics = tech_info.get("covered_topics")
            if not isinstance(covered_topics, list):
                continue

            tech_matched_files: set[str] = set()
            affected_topics: list[str] = []
            seen_topics: set[str] = set()

            for topic in covered_topics:
                if not isinstance(topic, dict):
                    continue
                topic_id = topic.get("id")
                source_refs = topic.get("source_refs")
                if not isinstance(source_refs, list):
                    continue

                topic_hit = False
                for rel_file in relevant_files:
                    if any(
                        isinstance(ref, str) and _matches_source_ref(rel_file, ref)
                        for ref in source_refs
                    ):
                        tech_matched_files.add(rel_file)
                        mapped_files.add(rel_file)
                        topic_hit = True

                if (
                    topic_hit
                    and isinstance(topic_id, str)
                    and topic_id not in seen_topics
                ):
                    seen_topics.add(topic_id)
                    affected_topics.append(topic_id)

            if tech_matched_files:
                changed_files_by_tech[str(tech_slug)] = {
                    "files": sorted(tech_matched_files),
                    "affected_topics": affected_topics,
                }

    lessons = manifest.get("lessons")
    if isinstance(lessons, list):
        for lesson in lessons:
            if not isinstance(lesson, dict):
                continue
            lesson_id = lesson.get("id")
            if not isinstance(lesson_id, str) or not lesson_id:
                continue
            lesson_refs: list[str] = []
            source_files = lesson.get("source_files")
            if isinstance(source_files, list):
                lesson_refs.extend(r for r in source_files if isinstance(r, str))
            lesson_topics = lesson.get("covered_topics")
            if isinstance(lesson_topics, list):
                for topic in lesson_topics:
                    if isinstance(topic, dict) and isinstance(topic.get("source_refs"), list):
                        lesson_refs.extend(
                            r for r in topic["source_refs"] if isinstance(r, str)
                        )
            matched: set[str] = set()
            for rel_file in relevant_files:
                if any(_matches_source_ref(rel_file, ref) for ref in lesson_refs):
                    matched.add(rel_file)
                    mapped_files.add(rel_file)
            if matched:
                changed_files_by_lesson[lesson_id] = {
                    "title": lesson.get("title", lesson_id),
                    "files": sorted(matched),
                }

    unmapped_changed_files = [
        f
        for f in relevant_files
        if f not in mapped_files and f not in manifest_file_set
    ]

    return (
        changed_manifests,
        changed_files_by_tech,
        changed_files_by_lesson,
        unmapped_changed_files,
    )


def diff_manifest(
    repo_path: Path, manifest_path: Path, to_commit: str = "HEAD"
) -> dict[str, Any]:
    """Compute incremental changes between a repository and `.manifest.json`."""
    root = Path(repo_path).resolve()
    manifest_abs = Path(manifest_path).resolve()
    manifest = json.loads(manifest_abs.read_text(encoding="utf-8"))

    raw_output_dir = manifest.get("output_dir", "docs/learning")
    output_dir = _normalize_posix(str(raw_output_dir)) if raw_output_dir else ""
    if output_dir == ".":
        output_dir = ""

    manifest_rel: str | None = None
    try:
        manifest_rel = _normalize_posix(manifest_abs.relative_to(root).as_posix())
    except ValueError:
        manifest_rel = None

    manifest_git_enabled = bool(manifest.get("git_enabled", False))
    repo_is_git = _is_git_repo(root)

    if manifest_git_enabled and repo_is_git:
        target_proc = _run_git(root, "rev-parse", f"{to_commit}^{{commit}}")
        target_commit = (
            target_proc.stdout.strip()
            if target_proc is not None and target_proc.returncode == 0
            else None
        )
        dirty_files = _get_dirty_files(root)
        last_commit = manifest.get("last_commit")

        if target_commit is None:
            return {
                "status": "commit_not_found",
                "mode": "git",
                "from_commit": last_commit,
                "to_commit": to_commit,
                "dirty": bool(dirty_files),
                "dirty_files": dirty_files,
                "commits": [],
                "changed_manifests": [],
                "changed_files_by_tech": {},
                "changed_files_by_lesson": {},
                "unmapped_changed_files": [],
                "warning": (
                    f"Target commit '{to_commit}' was not found in git history."
                ),
            }

        commit_exists = False
        if isinstance(last_commit, str) and last_commit.strip():
            check_proc = _run_git(root, "cat-file", "-e", f"{last_commit}^{{commit}}")
            commit_exists = check_proc is not None and check_proc.returncode == 0

        if not commit_exists:
            return {
                "status": "commit_not_found",
                "mode": "git",
                "from_commit": last_commit,
                "to_commit": target_commit,
                "dirty": bool(dirty_files),
                "dirty_files": dirty_files,
                "commits": [],
                "changed_manifests": [],
                "changed_files_by_tech": {},
                "changed_files_by_lesson": {},
                "unmapped_changed_files": [],
                "warning": (
                    f"Recorded last_commit '{last_commit}' was not found in git history "
                    "(the repository may have been rebased, squashed, or shallow-cloned). "
                    "Re-scan the repository or update .manifest.json to recover."
                ),
            }

        diff_proc = _run_git(root, "diff", "--name-only", f"{last_commit}..{target_commit}")
        raw_changed_files = (
            [line.strip().strip('"') for line in diff_proc.stdout.splitlines() if line.strip()]
            if diff_proc is not None and diff_proc.returncode == 0
            else []
        )
        commits = _get_commits(root, last_commit, target_commit)

        (
            changed_manifests,
            changed_files_by_tech,
            changed_files_by_lesson,
            unmapped_changed_files,
        ) = _classify_changed_files(raw_changed_files, manifest, output_dir, manifest_rel)

        status = (
            "no_changes"
            if last_commit == target_commit and not raw_changed_files
            else ("no_changes" if not raw_changed_files and not commits else "ok")
        )

        return {
            "status": status,
            "mode": "git",
            "from_commit": last_commit,
            "to_commit": target_commit,
            "dirty": bool(dirty_files),
            "dirty_files": dirty_files,
            "commits": commits,
            "changed_manifests": changed_manifests,
            "changed_files_by_tech": changed_files_by_tech,
            "changed_files_by_lesson": changed_files_by_lesson,
            "unmapped_changed_files": unmapped_changed_files,
            "warning": None,
        }

    # Fallback hash mode
    warning: str | None = None
    if manifest_git_enabled and not repo_is_git:
        warning = (
            "Manifest has git_enabled=true, but repository is not a Git working tree; "
            "falling back to SHA-256 file hash comparison."
        )

    old_hashes_raw = manifest.get("file_hashes")
    old_hashes: dict[str, str] = (
        {
            _normalize_posix(str(k)): str(v)
            for k, v in old_hashes_raw.items()
        }
        if isinstance(old_hashes_raw, dict)
        else {}
    )
    current_hashes = _compute_file_hashes(root, output_dir, manifest_abs)

    all_paths = set(old_hashes.keys()) | set(current_hashes.keys())
    raw_changed_files = sorted(
        p for p in all_paths if old_hashes.get(p) != current_hashes.get(p)
    )

    (
        changed_manifests,
        changed_files_by_tech,
        changed_files_by_lesson,
        unmapped_changed_files,
    ) = _classify_changed_files(raw_changed_files, manifest, output_dir, manifest_rel)

    status = "no_changes" if not raw_changed_files else "ok"

    return {
        "status": status,
        "mode": "fallback_hash",
        "from_commit": None,
        "to_commit": None,
        "dirty": False,
        "dirty_files": [],
        "commits": [],
        "changed_manifests": changed_manifests,
        "changed_files_by_tech": changed_files_by_tech,
        "changed_files_by_lesson": changed_files_by_lesson,
        "unmapped_changed_files": unmapped_changed_files,
        "warning": warning,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compute incremental repository changes against .manifest.json."
    )
    parser.add_argument("repo_path", type=Path, help="Path to the target repository")
    parser.add_argument(
        "--manifest",
        type=Path,
        required=True,
        help="Path to the .manifest.json file",
    )
    parser.add_argument(
        "--to",
        dest="to_commit",
        default="HEAD",
        help="Target Git commit SHA/ref to diff up to (default: HEAD)",
    )
    args = parser.parse_args(argv)

    if not args.repo_path.exists() or not args.repo_path.is_dir():
        print(
            f"Error: repository path does not exist or is not a directory: {args.repo_path}",
            file=sys.stderr,
        )
        return 1

    if not args.manifest.exists() or not args.manifest.is_file():
        print(
            f"Error: manifest file does not exist: {args.manifest}",
            file=sys.stderr,
        )
        return 1

    result = diff_manifest(args.repo_path, args.manifest, to_commit=args.to_commit)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
