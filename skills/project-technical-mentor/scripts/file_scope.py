#!/usr/bin/env python3
"""Deterministic Build/Deploy/Runtime/Ops file scope classifier.

Categorizes repository files into:
- ``deploy_build_ops``: files used during build, deployment, runtime, or
  production operations (with a suggested ``tier1`` or ``tier2`` depth).
- ``excluded``: test/eval/E2E suites, CI workflows, IDE/repo metadata,
  process/planning docs, binary assets, and trivial boilerplate.
"""

from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any

LOCK_FILENAMES = frozenset(
    {
        "uv.lock",
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "poetry.lock",
        "cargo.lock",
        "go.sum",
        "pipfile.lock",
        "composer.lock",
        "gemfile.lock",
        "bun.lock",
        "bun.lockb",
    }
)

BUILD_CONFIG_FILENAMES = frozenset(
    {
        "dockerfile",
        ".dockerignore",
        "pyproject.toml",
        "package.json",
        "go.mod",
        "cargo.toml",
        "makefile",
        "cmakelists.txt",
        "tsconfig.json",
        "setup.py",
        "setup.cfg",
        "pipfile",
        "composer.json",
        "gemfile",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
    }
)

DEPLOY_OPS_DIR_PREFIXES = (
    "deploy/",
    "ecs/",
    "infra/",
    "k8s/",
    "kubernetes/",
    "helm/",
    "terraform/",
    "ansible/",
    "nginx/",
    "ops/",
)

DEPLOY_DOC_KEYWORDS = (
    "deploy",
    "staging",
    "production",
    "cert",
    "certificate",
    "renewal",
    "runbook",
    "ops",
    "backup",
    "restore",
)

TEST_DIR_PREFIXES = (
    "tests/",
    "test/",
    "__tests__/",
    "e2e/",
    "evals/",
    "spec/",
    "specs/",
    "cypress/",
    "playwright/",
)

TEST_FILENAMES = frozenset(
    {
        "pytest.ini",
        "conftest.py",
        "jest.config.js",
        "jest.config.ts",
        "vitest.config.js",
        "vitest.config.ts",
        "playwright.config.js",
        "playwright.config.ts",
        "cypress.config.js",
        "cypress.config.ts",
        ".coveragerc",
        "tox.ini",
    }
)

CI_IDE_DIR_PREFIXES = (
    ".github/",
    ".gitlab/",
    ".circleci/",
    ".vscode/",
    ".idea/",
    ".husky/",
    ".devcontainer/",
)

CI_IDE_FILENAMES = frozenset(
    {
        ".gitignore",
        ".gitattributes",
        ".gitmodules",
        ".editorconfig",
        ".gitlab-ci.yml",
        ".travis.yml",
        ".pre-commit-config.yaml",
        ".flake8",
        ".pylintrc",
        "ruff.toml",
        ".ruff.toml",
        ".prettierrc",
        ".prettierrc.json",
        ".eslintrc",
        ".eslintrc.json",
        ".eslintrc.js",
        "eslint.config.js",
        "eslint.config.mjs",
    }
)

PROCESS_DOC_DIR_PREFIXES = (
    "docs/superpowers/",
    "docs/original_doc/",
    "docs/baseline/",
    "docs/development/",
    "docs/adr/",
    "docs/rfcs/",
)

PROCESS_DOC_FILENAMES = frozenset(
    {
        "agents.md",
        "claude.md",
        "readme.md",
        "changelog.md",
        "contributing.md",
        "code_of_conduct.md",
        "security.md",
        "license",
        "license.md",
        "license.txt",
    }
)

BINARY_EXTS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".bmp",
        ".svgz",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".otf",
        ".pdf",
        ".zip",
        ".tar",
        ".gz",
        ".bz2",
        ".xz",
        ".7z",
        ".pyc",
        ".pyo",
        ".so",
        ".dll",
        ".exe",
        ".mo",
        ".sqlite3",
        ".db",
    }
)

RUNTIME_ASSET_EXTS = frozenset(
    {
        ".html",
        ".htm",
        ".css",
        ".scss",
        ".sass",
        ".less",
        ".js",
        ".mjs",
        ".cjs",
        ".jsx",
        ".ts",
        ".tsx",
        ".vue",
        ".svelte",
        ".po",
        ".sql",
    }
)


def _normalize_posix(path_str: str) -> str:
    cleaned = path_str.strip().replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned.strip("/")


def classify_repo_file(rel_posix: str) -> dict[str, Any]:
    """Classify a repo-relative POSIX path for Build/Deploy/Runtime/Ops scope."""
    norm = _normalize_posix(rel_posix)
    lower = norm.lower()
    name = Path(norm).name
    lower_name = name.lower()
    ext = Path(norm).suffix.lower()

    # 1. Binary assets -> excluded
    if ext in BINARY_EXTS:
        return {
            "path": norm,
            "scope": "excluded",
            "category": "binary_asset",
            "suggested_tier": "excluded",
            "reason": "binary or compiled asset",
        }

    # 2. Test / E2E / Eval suites -> excluded
    if any(lower.startswith(prefix) for prefix in TEST_DIR_PREFIXES) or (
        lower_name in TEST_FILENAMES
        or lower_name.startswith("test_")
        or lower_name.endswith("_test.py")
        or lower_name.endswith("_test.go")
        or ".test." in lower_name
        or ".spec." in lower_name
    ):
        return {
            "path": norm,
            "scope": "excluded",
            "category": "test_or_eval",
            "suggested_tier": "excluded",
            "reason": "test, eval, or E2E verification file",
        }

    # 3. CI / IDE / repo metadata -> excluded
    if any(lower.startswith(prefix) for prefix in CI_IDE_DIR_PREFIXES) or (
        lower_name in CI_IDE_FILENAMES
    ):
        return {
            "path": norm,
            "scope": "excluded",
            "category": "ci_or_ide",
            "suggested_tier": "excluded",
            "reason": "CI workflow, linter, IDE, or Git metadata",
        }

    # 4. Build lockfiles -> deploy_build_ops (tier2: explain locking & build contract, no snapshot)
    if lower_name in LOCK_FILENAMES:
        return {
            "path": norm,
            "scope": "deploy_build_ops",
            "category": "build_lock",
            "suggested_tier": "tier2",
            "reason": "build dependency lockfile (explain locking & build contract in prose; do not export full snapshot)",
        }

    # 5. Build configs -> deploy_build_ops (tier1)
    if (
        lower_name in BUILD_CONFIG_FILENAMES
        or lower_name.startswith("dockerfile.")
        or fnmatch.fnmatch(lower_name, "requirements*.txt")
        or fnmatch.fnmatch(lower_name, "vite.config.*")
        or fnmatch.fnmatch(lower_name, "next.config.*")
        or fnmatch.fnmatch(lower_name, "webpack.config.*")
    ):
        return {
            "path": norm,
            "scope": "deploy_build_ops",
            "category": "build_config",
            "suggested_tier": "tier1",
            "reason": "build or dependency manifest used to assemble the runtime artifact",
        }

    # 6. Deploy & ops scripts/configs -> deploy_build_ops
    if (
        any(lower.startswith(prefix) for prefix in DEPLOY_OPS_DIR_PREFIXES)
        or fnmatch.fnmatch(lower_name, "compose*.yml")
        or fnmatch.fnmatch(lower_name, "compose*.yaml")
        or fnmatch.fnmatch(lower_name, "docker-compose*.yml")
        or fnmatch.fnmatch(lower_name, "docker-compose*.yaml")
        or lower_name in (".env.example", ".env.sample", ".env.template")
        or lower_name.endswith(".conf")
        or lower_name.endswith(".template")
    ):
        return {
            "path": norm,
            "scope": "deploy_build_ops",
            "category": "deploy_ops",
            "suggested_tier": "tier1",
            "reason": "deployment, container orchestration, or operations script/config",
        }

    # 7. Process / planning docs vs operational runbooks
    if any(lower.startswith(prefix) for prefix in PROCESS_DOC_DIR_PREFIXES) or (
        lower_name in PROCESS_DOC_FILENAMES and "/" not in norm
    ):
        return {
            "path": norm,
            "scope": "excluded",
            "category": "process_doc",
            "suggested_tier": "excluded",
            "reason": "development process, planning, or repository overview doc",
        }
    if lower.startswith("docs/") or ext == ".md":
        if "prompts/" in lower or "/prompts/" in lower:
            return {
                "path": norm,
                "scope": "deploy_build_ops",
                "category": "runtime_prompt",
                "suggested_tier": "tier2",
                "reason": "runtime LLM prompt template loaded by application code",
            }
        if lower.startswith("docs/") and any(
            kw in lower_name for kw in DEPLOY_DOC_KEYWORDS
        ):
            return {
                "path": norm,
                "scope": "deploy_build_ops",
                "category": "deploy_ops_doc",
                "suggested_tier": "tier2",
                "reason": "operational runbook used during real deployment or maintenance",
            }
        return {
            "path": norm,
            "scope": "excluded",
            "category": "process_doc",
            "suggested_tier": "excluded",
            "reason": "non-runtime documentation file",
        }

    # 8. Package markers & migrations
    if lower_name == "__init__.py":
        return {
            "path": norm,
            "scope": "excluded",
            "category": "boilerplate",
            "suggested_tier": "excluded",
            "reason": "Python package marker (include only if non-empty with runtime exports)",
        }
    if "/migrations/" in lower or lower.startswith("migrations/"):
        if any(kw in lower_name for kw in ("seed", "data", "backfill", "initial")):
            return {
                "path": norm,
                "scope": "deploy_build_ops",
                "category": "migration",
                "suggested_tier": "tier2",
                "reason": "database migration (promote to tier1 if custom RunPython/RunSQL logic; exclude if pure auto-generated schema)",
            }
        return {
            "path": norm,
            "scope": "excluded",
            "category": "auto_migration",
            "suggested_tier": "excluded",
            "reason": "auto-generated schema migration (promote if contains custom RunPython/RunSQL data logic)",
        }

    # 9. Runtime templates / static / locale / frontend assets
    if (
        ext in RUNTIME_ASSET_EXTS
        or "/templates/" in lower
        or lower.startswith("templates/")
        or "/static/" in lower
        or lower.startswith("static/")
        or "/locale/" in lower
        or lower.startswith("locale/")
    ):
        suggested = "tier1" if ext in (".js", ".ts", ".tsx", ".jsx", ".vue") else "tier2"
        return {
            "path": norm,
            "scope": "deploy_build_ops",
            "category": "runtime_asset",
            "suggested_tier": suggested,
            "reason": "runtime template, frontend script/style, or localization catalog",
        }

    # 10. Default: runtime application code
    return {
        "path": norm,
        "scope": "deploy_build_ops",
        "category": "runtime_code",
        "suggested_tier": "tier1",
        "reason": "runtime application source code",
    }


def classify_file_list(paths: list[str]) -> dict[str, list[dict[str, Any]]]:
    """Partition a list of repo-relative paths into deploy_build_ops and excluded."""
    deploy_build_ops: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in paths:
        norm = _normalize_posix(raw)
        if not norm or norm in seen:
            continue
        seen.add(norm)
        item = classify_repo_file(norm)
        if item["scope"] == "deploy_build_ops":
            deploy_build_ops.append(item)
        else:
            excluded.append(item)
    return {
        "deploy_build_ops": deploy_build_ops,
        "excluded": excluded,
    }
