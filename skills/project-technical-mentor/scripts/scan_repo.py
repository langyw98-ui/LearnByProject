#!/usr/bin/env python3
"""Multi-language repository scanner for project-technical-mentor.

Inspects a target repository's Git state, dependency manifests, file extensions,
framework hints, and (for non-Git repositories) SHA-256 file hashes.
Outputs a JSON summary to stdout.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from file_scope import classify_file_list  # noqa: E402

try:
    import yaml  # type: ignore[import-untyped]
except ImportError:
    yaml = None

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

FRONTEND_EXTS = frozenset({".html", ".css", ".js", ".ts", ".vue", ".jsx", ".tsx"})
MAX_SAMPLES_PER_EXT = 5
MAX_STRUCTURE_FILES = 300

_PEP508_RE = re.compile(
    r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?\s*(.*)$"
)
_DOCKER_FROM_RE = re.compile(
    r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?",
    re.IGNORECASE,
)


def _parse_pep508_requirement(raw: str) -> tuple[str, str] | None:
    """Parse a PEP 508 requirement string into (package_name, version_spec)."""
    # Strip environment markers
    line = raw.split(";", 1)[0].strip()
    if not line:
        return None
    match = _PEP508_RE.match(line)
    if not match:
        return None
    name = match.group(1).strip()
    spec = match.group(2).strip()
    return name, spec


def _parse_pyproject_toml(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    data = tomllib.loads(path.read_text(encoding="utf-8"))

    project = data.get("project")
    if isinstance(project, dict):
        proj_deps = project.get("dependencies")
        if isinstance(proj_deps, list):
            for item in proj_deps:
                if isinstance(item, str):
                    parsed = _parse_pep508_requirement(item)
                    if parsed:
                        deps[parsed[0]] = parsed[1]

        opt_deps = project.get("optional-dependencies")
        if isinstance(opt_deps, dict):
            for group_items in opt_deps.values():
                if isinstance(group_items, list):
                    for item in group_items:
                        if isinstance(item, str):
                            parsed = _parse_pep508_requirement(item)
                            if parsed and parsed[0] not in deps:
                                deps[parsed[0]] = parsed[1]

    tool = data.get("tool")
    poetry = tool.get("poetry") if isinstance(tool, dict) else None
    poetry_deps = poetry.get("dependencies") if isinstance(poetry, dict) else None
    if isinstance(poetry_deps, dict):
        for pkg, spec in poetry_deps.items():
            if pkg.lower() == "python":
                continue
            if isinstance(spec, str):
                deps.setdefault(pkg, spec)
            elif isinstance(spec, dict):
                version = spec.get("version", "")
                deps.setdefault(pkg, str(version) if version else "")

    return deps, warnings


def _parse_requirements_txt(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("-"):
            continue
        parsed = _parse_pep508_requirement(line)
        if parsed:
            deps[parsed[0]] = parsed[1]
    return deps, warnings


def _parse_package_json(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        warnings.append("package.json root is not a JSON object")
        return deps, warnings

    for section in ("dependencies", "devDependencies"):
        block = data.get(section)
        if isinstance(block, dict):
            for name, ver in block.items():
                if isinstance(name, str) and name not in deps:
                    deps[name] = str(ver)
    return deps, warnings


def _parse_compose_fallback(text: str) -> dict[str, str]:
    """Line-based regex fallback for docker-compose services/image extraction."""
    deps: dict[str, str] = {}
    in_services = False
    service_indent: int | None = None
    current_service: str | None = None

    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        indent = len(raw_line) - len(raw_line.lstrip(" "))

        if indent == 0:
            if re.match(r"^services\s*:", stripped):
                in_services = True
                service_indent = None
                current_service = None
            else:
                in_services = False
                current_service = None
            continue

        if not in_services:
            continue

        if service_indent is None:
            service_indent = indent

        if indent == service_indent:
            svc_match = re.match(r"^([A-Za-z0-9._-]+)\s*:", stripped)
            current_service = svc_match.group(1) if svc_match else None
            continue

        if current_service and indent > service_indent:
            img_match = re.match(r"^image\s*:\s*(.+)$", stripped)
            if img_match:
                image_val = img_match.group(1).split("#", 1)[0].strip().strip("\"'")
                if image_val:
                    deps[current_service] = image_val

    return deps


def _parse_docker_compose(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    text = path.read_text(encoding="utf-8")

    if yaml is not None:
        data = yaml.safe_load(text)
        if isinstance(data, dict):
            services = data.get("services")
            if isinstance(services, dict):
                for svc_name, svc_cfg in services.items():
                    if isinstance(svc_cfg, dict) and svc_cfg.get("image"):
                        deps[str(svc_name)] = str(svc_cfg["image"])
    else:
        deps = _parse_compose_fallback(text)

    return deps, warnings


def _parse_dockerfile(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    stage_idx = 0
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        match = _DOCKER_FROM_RE.match(raw_line)
        if match:
            image = match.group(1)
            stage = match.group(2)
            stage_idx += 1
            key = stage if stage else f"stage_{stage_idx}"
            deps[key] = image
    return deps, warnings


def _parse_go_mod(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    in_require_block = False

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("//", 1)[0].strip()
        if not line:
            continue
        if in_require_block:
            if line == ")":
                in_require_block = False
                continue
            parts = line.split()
            if len(parts) >= 2:
                deps[parts[0]] = parts[1]
            continue

        if re.match(r"^require\s*\($", line):
            in_require_block = True
            continue

        if line.startswith("require "):
            parts = line[len("require ") :].strip().split()
            if len(parts) >= 2:
                deps[parts[0]] = parts[1]

    return deps, warnings


def _parse_cargo_toml(path: Path) -> tuple[dict[str, str], list[str]]:
    deps: dict[str, str] = {}
    warnings: list[str] = []
    data = tomllib.loads(path.read_text(encoding="utf-8"))

    for section in ("dependencies", "dev-dependencies", "build-dependencies"):
        block = data.get(section)
        if not isinstance(block, dict):
            continue
        for name, spec in block.items():
            if name in deps:
                continue
            if isinstance(spec, str):
                deps[name] = spec
            elif isinstance(spec, dict):
                if "version" in spec:
                    deps[name] = str(spec["version"])
                elif "path" in spec:
                    deps[name] = f"path:{spec['path']}"
                elif "git" in spec:
                    deps[name] = f"git:{spec['git']}"
                else:
                    deps[name] = ""
    return deps, warnings


def _classify_manifest(filename: str) -> tuple[str, Any] | None:
    if filename == "pyproject.toml":
        return "python", _parse_pyproject_toml
    if fnmatch.fnmatch(filename, "requirements*.txt"):
        return "python", _parse_requirements_txt
    if filename == "package.json":
        return "node", _parse_package_json
    if filename in COMPOSE_FILENAMES:
        return "docker", _parse_docker_compose
    if filename == "Dockerfile" or filename.startswith("Dockerfile."):
        return "docker", _parse_dockerfile
    if filename == "go.mod":
        return "go", _parse_go_mod
    if filename == "Cargo.toml":
        return "rust", _parse_cargo_toml
    return None


def _run_git(repo_path: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None


def _detect_git_state(repo_path: Path) -> dict[str, Any]:
    disabled = {
        "enabled": False,
        "head_commit": None,
        "head_short": None,
        "branch": None,
        "dirty": False,
        "dirty_files": [],
    }

    check = _run_git(repo_path, "rev-parse", "--is-inside-work-tree")
    if check is None or check.returncode != 0 or check.stdout.strip() != "true":
        return disabled

    head_proc = _run_git(repo_path, "rev-parse", "HEAD")
    head_commit = (
        head_proc.stdout.strip()
        if head_proc is not None and head_proc.returncode == 0
        else None
    )

    short_proc = _run_git(repo_path, "rev-parse", "--short", "HEAD")
    head_short = (
        short_proc.stdout.strip()
        if short_proc is not None and short_proc.returncode == 0
        else None
    )

    branch_proc = _run_git(repo_path, "rev-parse", "--abbrev-ref", "HEAD")
    branch = (
        branch_proc.stdout.strip()
        if branch_proc is not None and branch_proc.returncode == 0
        else None
    )

    dirty_files: list[str] = []
    status_proc = _run_git(repo_path, "status", "--porcelain")
    if status_proc is not None and status_proc.returncode == 0:
        for line in status_proc.stdout.splitlines():
            if len(line) < 4:
                continue
            path_part = line[3:]
            if " -> " in path_part:
                path_part = path_part.split(" -> ", 1)[1]
            path_part = path_part.strip().strip('"')
            if path_part:
                dirty_files.append(path_part)

    return {
        "enabled": True,
        "head_commit": head_commit,
        "head_short": head_short,
        "branch": branch,
        "dirty": bool(dirty_files),
        "dirty_files": dirty_files,
    }


def _is_ignored_rel_path(rel_posix: str, norm_output_dir: str) -> bool:
    parts = [p for p in rel_posix.split("/") if p]
    if any(part in IGNORED_DIRS for part in parts[:-1]):
        return True
    if norm_output_dir and (
        rel_posix == norm_output_dir or rel_posix.startswith(norm_output_dir + "/")
    ):
        return True
    return False


def _collect_project_structure(
    root: Path,
    git_info: dict[str, Any],
    scanned_files: list[str],
    norm_output_dir: str,
) -> dict[str, Any]:
    source = "worktree"
    files: list[str] = []

    if git_info.get("enabled") and git_info.get("head_commit"):
        proc = _run_git(root, "ls-tree", "-r", "--name-only", str(git_info["head_commit"]))
        if proc is not None and proc.returncode == 0:
            source = "git_head"
            for line in proc.stdout.splitlines():
                rel = line.strip().strip('"').replace("\\", "/")
                if not rel or _is_ignored_rel_path(rel, norm_output_dir):
                    continue
                files.append(rel)
            files.sort()

    if source == "worktree":
        files = sorted(
            f for f in scanned_files if not _is_ignored_rel_path(f, norm_output_dir)
        )

    top_level_dirs = sorted(
        {f.split("/", 1)[0] for f in files if "/" in f}
    )
    truncated = len(files) > MAX_STRUCTURE_FILES
    return {
        "source": source,
        "total_files": len(files),
        "truncated": truncated,
        "top_level_dirs": top_level_dirs,
        "files": files[:MAX_STRUCTURE_FILES],
    }


def _sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _detect_framework_hints(
    scanned_files: list[str],
    scanned_dirs: set[str],
    manifests: list[dict[str, Any]],
    languages_by_ext: dict[str, dict[str, Any]],
) -> list[str]:
    hints: set[str] = set()
    basenames = {Path(p).name for p in scanned_files}

    if "manage.py" in basenames:
        hints.add("django:manage.py")
    if "settings.py" in basenames:
        hints.add("django:settings.py")

    if "templates" in scanned_dirs:
        hints.add("frontend:templates")
    if "static" in scanned_dirs:
        hints.add("frontend:static")
    if any(ext in languages_by_ext for ext in FRONTEND_EXTS):
        hints.add("frontend:assets")

    if ".sql" in languages_by_ext:
        hints.add("sql:files")

    for manifest in manifests:
        m_path = manifest["path"]
        m_name = Path(m_path).name
        ecosystem = manifest["ecosystem"]
        deps = manifest["dependencies"]

        if ecosystem == "docker":
            if m_name in COMPOSE_FILENAMES:
                hints.add("docker:docker-compose")
                for image in deps.values():
                    if "postgres" in image.lower():
                        hints.add("postgresql:docker-compose")
            else:
                hints.add("docker:dockerfile")
                for image in deps.values():
                    if "postgres" in image.lower():
                        hints.add("postgresql:dockerfile")

        elif ecosystem == "python":
            lower_deps = {k.lower() for k in deps}
            if "django" in lower_deps:
                hints.add("django:dependency")
            if "fastapi" in lower_deps:
                hints.add("fastapi:dependency")
            if "flask" in lower_deps:
                hints.add("flask:dependency")
            if any(
                k in lower_deps
                for k in ("psycopg", "psycopg2", "psycopg2-binary", "asyncpg")
            ):
                hints.add("postgresql:dependency")

        elif ecosystem == "node":
            hints.add("node:package.json")
            lower_deps = {k.lower() for k in deps}
            if "pg" in lower_deps or "postgres" in lower_deps:
                hints.add("postgresql:dependency")

        elif ecosystem == "go":
            hints.add("go:go.mod")

        elif ecosystem == "rust":
            hints.add("rust:Cargo.toml")

    return sorted(hints)


def scan_repository(repo_path: Path, output_dir: str = "docs/learning") -> dict[str, Any]:
    """Scan a repository and return a structured JSON-serializable dict."""
    root = Path(repo_path).resolve()
    norm_output_dir = Path(output_dir).as_posix().strip("/")
    if norm_output_dir == ".":
        norm_output_dir = ""

    git_info = _detect_git_state(root)

    manifests: list[dict[str, Any]] = []
    languages_by_ext: dict[str, dict[str, Any]] = {}
    file_hashes: dict[str, str] = {}
    scanned_files: list[str] = []
    scanned_dirs: set[str] = set()

    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        rel_dir_posix = "" if rel_dir == Path(".") else rel_dir.as_posix()

        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d in IGNORED_DIRS:
                continue
            child_posix = f"{rel_dir_posix}/{d}" if rel_dir_posix else d
            if norm_output_dir and (
                child_posix == norm_output_dir
                or child_posix.startswith(norm_output_dir + "/")
            ):
                continue
            kept_dirs.append(d)
            scanned_dirs.add(d)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            full_path = Path(dirpath) / fname
            if not full_path.is_file():
                continue
            rel_posix = f"{rel_dir_posix}/{fname}" if rel_dir_posix else fname
            scanned_files.append(rel_posix)

            ext = full_path.suffix.lower()
            if ext:
                entry = languages_by_ext.setdefault(ext, {"count": 0, "samples": []})
                entry["count"] += 1
                if len(entry["samples"]) < MAX_SAMPLES_PER_EXT:
                    entry["samples"].append(rel_posix)

            if not git_info["enabled"]:
                try:
                    file_hashes[rel_posix] = _sha256_file(full_path)
                except OSError:
                    pass

            classified = _classify_manifest(fname)
            if classified is not None:
                ecosystem, parser_fn = classified
                try:
                    deps, warnings = parser_fn(full_path)
                except Exception as exc:  # noqa: BLE001
                    deps = {}
                    warnings = [f"Failed to parse {rel_posix}: {exc}"]
                manifests.append(
                    {
                        "path": rel_posix,
                        "ecosystem": ecosystem,
                        "dependencies": deps,
                        "warnings": warnings,
                    }
                )

    framework_hints = _detect_framework_hints(
        scanned_files, scanned_dirs, manifests, languages_by_ext
    )
    project_structure = _collect_project_structure(
        root, git_info, scanned_files, norm_output_dir
    )
    file_classification = classify_file_list(project_structure["files"])

    return {
        "repo_root": str(root),
        "output_dir": output_dir,
        "git": git_info,
        "manifests": manifests,
        "languages_by_ext": languages_by_ext,
        "framework_hints": framework_hints,
        "project_structure": project_structure,
        "file_classification": file_classification,
        "file_hashes": file_hashes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan a multi-language repository and output JSON metadata."
    )
    parser.add_argument("repo_path", type=Path, help="Path to the target repository")
    parser.add_argument(
        "--output-dir",
        default="docs/learning",
        help="Learning docs output directory to exclude from scanning (default: docs/learning)",
    )
    args = parser.parse_args(argv)

    if not args.repo_path.exists() or not args.repo_path.is_dir():
        print(
            f"Error: repository path does not exist or is not a directory: {args.repo_path}",
            file=sys.stderr,
        )
        return 1

    result = scan_repository(args.repo_path, output_dir=args.output_dir)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
