#!/usr/bin/env python3
"""Read-only Markdown code snapshot exporter for project-technical-mentor.

Extracts exact source files at a specified Git commit (default HEAD) — or from
the working directory in non-Git repositories — and wraps each file in a
Markdown fenced code block under `<out_dir>/<rel_path>.md`.

Using `.md` wrappers preserves syntax highlighting and direct relative links
from lesson docs while preventing target-repo linters, typecheckers, and test
runners (ruff, pytest, mypy, eslint, tsc, etc.) from scanning historical code.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

EXT_TO_LANG: dict[str, str] = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".json": "json",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".ps1": "powershell",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sql": "sql",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".rb": "ruby",
    ".php": "php",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".xml": "xml",
    ".md": "markdown",
    ".conf": "nginx",
    ".env": "dotenv",
    ".txt": "text",
}


def _normalize_rel_path(path_str: str) -> str:
    cleaned = path_str.strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    cleaned = cleaned.strip("/")
    if not cleaned:
        raise ValueError("Empty file path")
    parts = cleaned.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise ValueError(f"Invalid relative path: {path_str}")
    if ":" in parts[0]:
        raise ValueError(f"Absolute or drive-prefixed path is not allowed: {path_str}")
    return cleaned


def _detect_language(rel_posix: str) -> str:
    name = Path(rel_posix).name
    lower_name = name.lower()
    if lower_name == "dockerfile" or lower_name.startswith("dockerfile."):
        return "dockerfile"
    if lower_name == "makefile":
        return "makefile"
    if lower_name == "nginx.conf" or lower_name.endswith(".nginx.conf"):
        return "nginx"
    ext = Path(rel_posix).suffix.lower()
    return EXT_TO_LANG.get(ext, "")


def _choose_fence(content: str) -> str:
    max_run = 0
    for match in re.finditer(r"`+", content):
        run = len(match.group(0))
        if run > max_run:
            max_run = run
    return "`" * max(3, max_run + 1)


def _run_git(repo_path: Path, *args: str) -> subprocess.CompletedProcess[bytes] | None:
    try:
        return subprocess.run(
            ["git", "-c", "core.quotepath=false", *args],
            cwd=repo_path,
            capture_output=True,
            check=False,
        )
    except OSError:
        return None


def _is_git_repo(repo_path: Path) -> bool:
    proc = _run_git(repo_path, "rev-parse", "--is-inside-work-tree")
    return proc is not None and proc.returncode == 0 and proc.stdout.strip() == b"true"


def _resolve_commit(repo_path: Path, commit_ref: str) -> tuple[str, str] | None:
    full_proc = _run_git(repo_path, "rev-parse", f"{commit_ref}^{{commit}}")
    if full_proc is None or full_proc.returncode != 0:
        return None
    full_sha = full_proc.stdout.decode("utf-8", errors="replace").strip()
    short_proc = _run_git(repo_path, "rev-parse", "--short", full_sha)
    short_sha = (
        short_proc.stdout.decode("utf-8", errors="replace").strip()
        if short_proc is not None and short_proc.returncode == 0
        else full_sha[:7]
    )
    return full_sha, short_sha


def _render_snapshot_markdown(
    rel_posix: str, content: str, commit_label: str
) -> str:
    lang = _detect_language(rel_posix)
    fence = _choose_fence(content)
    body = content if content.endswith("\n") else content + "\n"
    return (
        f"# `{rel_posix}`\n\n"
        f"> **代码快照基准**：{commit_label}（只读历史快照，防止随项目演进看串）\n\n"
        f"{fence}{lang}\n"
        f"{body}"
        f"{fence}\n"
    )


def _extract_snapshot_source(markdown: str) -> str:
    """Concatenate every fenced source block, preserving original line endings."""
    result: list[str] = []
    fence: str | None = None
    for line in markdown.splitlines(keepends=True):
        marker = line.rstrip("\r\n")
        if fence is None:
            opening = re.fullmatch(r"(`{3,})[A-Za-z0-9_-]*", marker)
            if opening:
                fence = opening.group(1)
        elif marker == fence:
            fence = None
        else:
            result.append(line)
    if fence is not None:
        raise ValueError("Unclosed source fence")
    if not result:
        raise ValueError("No source fences found")
    return "".join(result)


def _snapshot_matches(snapshot_file: Path, source: bytes) -> bool:
    try:
        markdown = snapshot_file.read_bytes().decode("utf-8")
        extracted = _extract_snapshot_source(markdown)
    except (UnicodeError, ValueError):
        return False
    return extracted.encode("utf-8") == source


def export_snapshots(
    repo_path: Path,
    out_dir: Path,
    files: list[str],
    commit_ref: str = "HEAD",
    non_git: bool = False,
    verify: bool = False,
) -> dict[str, Any]:
    """Export Markdown code snapshots for `files` into `out_dir`."""
    root = Path(repo_path).resolve()
    dest_root = Path(out_dir).resolve()
    use_git = (not non_git) and _is_git_repo(root)

    full_sha: str | None = None
    short_sha: str | None = None
    if use_git:
        resolved = _resolve_commit(root, commit_ref)
        if resolved is None:
            raise ValueError(f"Commit not found in repository: {commit_ref}")
        full_sha, short_sha = resolved
        commit_label = f"commit `{short_sha}`"
    else:
        commit_label = "无 Git Commit 记录（工作区快照）"

    exported: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    seen: set[str] = set()
    for raw_path in files:
        try:
            rel_posix = _normalize_rel_path(raw_path)
        except ValueError as exc:
            skipped.append({"source": raw_path, "reason": str(exc)})
            continue

        if rel_posix in seen:
            continue
        seen.add(rel_posix)

        raw_bytes: bytes | None = None
        if use_git and full_sha is not None:
            proc = _run_git(root, "show", f"{full_sha}:{rel_posix}")
            if proc is None or proc.returncode != 0:
                skipped.append(
                    {
                        "source": rel_posix,
                        "reason": f"Not found at commit {short_sha}",
                    }
                )
                continue
            raw_bytes = proc.stdout
        else:
            src_path = (root / rel_posix).resolve()
            try:
                src_path.relative_to(root)
            except ValueError:
                skipped.append({"source": rel_posix, "reason": "Escapes repository root"})
                continue
            if not src_path.is_file():
                skipped.append({"source": rel_posix, "reason": "File not found"})
                continue
            raw_bytes = src_path.read_bytes()

        if b"\x00" in raw_bytes:
            skipped.append({"source": rel_posix, "reason": "Binary file skipped"})
            continue

        if not raw_bytes.endswith(b"\n"):
            skipped.append({"source": rel_posix, "reason": "Source has no terminal newline; exact fenced export unsupported"})
            continue
        try:
            content = raw_bytes.decode("utf-8")
        except UnicodeError:
            skipped.append({"source": rel_posix, "reason": "Source is not UTF-8"})
            continue
        md_text = _render_snapshot_markdown(rel_posix, content, commit_label)

        snapshot_file = dest_root / f"{rel_posix}.md"
        if snapshot_file.exists():
            if not _snapshot_matches(snapshot_file, raw_bytes):
                raise ValueError(f"Snapshot source mismatch: {snapshot_file}")
        elif verify:
            raise ValueError(f"Snapshot missing: {snapshot_file}")
        else:
            snapshot_file.parent.mkdir(parents=True, exist_ok=True)
            snapshot_file.write_bytes(md_text.encode("utf-8"))

        try:
            snap_rel = snapshot_file.relative_to(root).as_posix()
        except ValueError:
            snap_rel = snapshot_file.as_posix()

        exported.append(
            {
                "source": rel_posix,
                "snapshot": snap_rel,
                "lines": len(content.splitlines()),
            }
        )

    return {
        "mode": "git" if use_git else "non_git",
        "commit": full_sha,
        "short_commit": short_sha,
        "out_dir": dest_root.as_posix(),
        "exported": exported,
        "skipped": skipped,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export read-only Markdown code snapshots for a lesson."
    )
    parser.add_argument("repo_path", type=Path, help="Path to the target repository")
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Destination snapshots directory (e.g., docs/learning/lessons/01-intro/snapshots)",
    )
    parser.add_argument(
        "--commit",
        default="HEAD",
        help="Git commit SHA/ref to extract snapshots from (default: HEAD)",
    )
    parser.add_argument(
        "--non-git",
        action="store_true",
        help="Force reading from working tree instead of git show",
    )
    parser.add_argument("--verify", action="store_true", help="Compare existing snapshot source fences with source; never write")
    parser.add_argument(
        "--files",
        nargs="+",
        required=True,
        help="Repo-relative source file paths to snapshot",
    )
    args = parser.parse_args(argv)

    if not args.repo_path.exists() or not args.repo_path.is_dir():
        print(
            f"Error: repository path does not exist or is not a directory: {args.repo_path}",
            file=sys.stderr,
        )
        return 1

    try:
        result = export_snapshots(
            repo_path=args.repo_path,
            out_dir=args.out,
            files=args.files,
            commit_ref=args.commit,
            non_git=args.non_git,
            verify=args.verify,
        )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.verify and result["skipped"]:
        print("Error: verification incomplete; one or more source files were skipped", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
