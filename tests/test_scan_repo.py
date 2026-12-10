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


def test_scan_docker_go_rust_poetry_and_ignored_dirs(tmp_path: Path):
    (tmp_path / "Dockerfile").write_text("FROM python:3.12-slim AS builder\nFROM alpine:3.20\n")
    (tmp_path / "go.mod").write_text(
        "module example.com/app\n\ngo 1.22\n\nrequire (\n\tgithub.com/gin-gonic/gin v1.10.0\n)\n"
        "require golang.org/x/sync v0.8.0\n"
    )
    (tmp_path / "Cargo.toml").write_text(
        '[package]\nname = "demo"\nversion = "0.1.0"\n\n'
        '[dependencies]\nserde = { version = "1.0", features = ["derive"] }\ntokio = "1.40"\n'
    )
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\n'
        '[project.optional-dependencies]\ndev = ["pytest>=8.0"]\n'
        '[tool.poetry.dependencies]\npython = "^3.12"\nhttpx = "^0.27"\n'
    )
    # Ignored directories should not be scanned
    (tmp_path / "node_modules" / "pkg").mkdir(parents=True)
    (tmp_path / "node_modules" / "pkg" / "package.json").write_text('{"dependencies": {"evil": "1.0.0"}}')
    (tmp_path / "docs" / "learning").mkdir(parents=True)
    (tmp_path / "docs" / "learning" / "guide.md").write_text("# Learning\n")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--output-dir", "docs/learning"],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(proc.stdout)

    assert data["output_dir"] == "docs/learning"
    by_path = {m["path"]: m for m in data["manifests"]}
    assert "node_modules/pkg/package.json" not in by_path
    assert "docs/learning/guide.md" not in data["file_hashes"]

    assert by_path["Dockerfile"]["ecosystem"] == "docker"
    assert "python:3.12-slim" in by_path["Dockerfile"]["dependencies"].values()
    assert "alpine:3.20" in by_path["Dockerfile"]["dependencies"].values()

    assert by_path["go.mod"]["ecosystem"] == "go"
    assert by_path["go.mod"]["dependencies"]["github.com/gin-gonic/gin"] == "v1.10.0"
    assert by_path["go.mod"]["dependencies"]["golang.org/x/sync"] == "v0.8.0"

    assert by_path["Cargo.toml"]["ecosystem"] == "rust"
    assert by_path["Cargo.toml"]["dependencies"]["serde"] == "1.0"
    assert by_path["Cargo.toml"]["dependencies"]["tokio"] == "1.40"

    assert by_path["pyproject.toml"]["ecosystem"] == "python"
    assert by_path["pyproject.toml"]["dependencies"]["pytest"] == ">=8.0"
    assert by_path["pyproject.toml"]["dependencies"]["httpx"] == "^0.27"
    assert any("docker" in h for h in data["framework_hints"])


def test_scan_outputs_project_structure_from_git_head_without_dirty_untracked(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config/settings.py").write_text("DEBUG = False\n")
    (tmp_path / "deploy").mkdir()
    (tmp_path / "deploy/nginx.conf").write_text("server {}\n")
    (tmp_path / "manage.py").write_text("#!/usr/bin/env python\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init layout")

    # Dirty untracked file must not appear in git_head project_structure
    (tmp_path / "scratch.py").write_text("tmp = 1\n")

    proc = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], check=True, capture_output=True, text=True)
    data = json.loads(proc.stdout)

    ps = data["project_structure"]
    assert ps["source"] == "git_head"
    assert ps["truncated"] is False
    assert ps["top_level_dirs"] == ["config", "deploy"]
    assert ps["files"] == ["config/settings.py", "deploy/nginx.conf", "manage.py"]
    assert "scratch.py" not in ps["files"]
