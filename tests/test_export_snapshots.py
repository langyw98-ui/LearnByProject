import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/project-technical-mentor/scripts/export_snapshots.py"


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return res.stdout.strip()


def _init_git_repo(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Tester")


def test_export_snapshots_extracts_exact_commit_and_ignores_dirty_worktree(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "home").mkdir()
    (tmp_path / "home/models.py").write_text("class HomePage:\n    pass\n", encoding="utf-8")
    (tmp_path / "Dockerfile").write_text("FROM python:3.13-slim\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "m0")
    c1 = _git(tmp_path, "rev-parse", "HEAD")

    # Later commit and uncommitted edit must NOT affect snapshot exported at c1
    (tmp_path / "home/models.py").write_text("class HomePage:\n    body = 'v2'\n", encoding="utf-8")
    _git(tmp_path, "add", "home/models.py")
    _git(tmp_path, "commit", "-m", "m1")
    (tmp_path / "home/models.py").write_text("UNCOMMITTED = True\n", encoding="utf-8")

    out_dir = tmp_path / "docs/learning/lessons/01-m0/snapshots"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(tmp_path),
            "--commit",
            c1,
            "--out",
            str(out_dir),
            "--files",
            "home/models.py",
            "Dockerfile",
            "missing.py",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(proc.stdout)

    assert data["mode"] == "git"
    assert data["commit"] == c1
    assert len(data["exported"]) == 2
    assert len(data["skipped"]) == 1
    assert data["skipped"][0]["source"] == "missing.py"

    model_snap = (out_dir / "home/models.py.md").read_text(encoding="utf-8")
    assert "```python\nclass HomePage:\n    pass\n```" in model_snap
    assert "body = 'v2'" not in model_snap
    assert "UNCOMMITTED" not in model_snap

    docker_snap = (out_dir / "Dockerfile.md").read_text(encoding="utf-8")
    assert "```dockerfile\nFROM python:3.13-slim\n```" in docker_snap


def test_export_snapshots_handles_backticks_and_rejects_traversal(tmp_path: Path):
    (tmp_path / "notes.md").write_text("```python\nprint(1)\n```\n", encoding="utf-8")
    out_dir = tmp_path / "snapshots"

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(tmp_path),
            "--non-git",
            "--out",
            str(out_dir),
            "--files",
            "notes.md",
            "../secret.txt",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(proc.stdout)

    assert data["mode"] == "non_git"
    assert len(data["exported"]) == 1
    assert data["skipped"][0]["source"] == "../secret.txt"

    snap_text = (out_dir / "notes.md.md").read_text(encoding="utf-8")
    assert "````markdown\n" in snap_text
    assert "\n````\n" in snap_text


def test_annotated_snapshot_preserves_source_and_rejects_tampering(tmp_path: Path):
    _init_git_repo(tmp_path)
    source = "first = 1\n\nsecond = 2\n"
    (tmp_path / "settings.py").write_text(source, encoding="utf-8")
    _git(tmp_path, "add", "settings.py")
    _git(tmp_path, "commit", "-m", "initial")
    out_dir = tmp_path / "snapshots"
    command = [sys.executable, str(SCRIPT), str(tmp_path), "--out", str(out_dir), "--files", "settings.py"]
    subprocess.run(command, check=True, capture_output=True)
    snapshot = out_dir / "settings.py.md"
    annotated = (
        "# `settings.py`\n\n> **代码快照基准**：commit `" + _git(tmp_path, "rev-parse", "--short", "HEAD") + "`（只读历史快照，防止随项目演进看串）\n\n"
        "```python\nfirst = 1\n\n```\n\n### 讲解 1｜第二段\n\n作用：说明配置。\n\n"
        "```python\nsecond = 2\n```\n"
    )
    snapshot.write_bytes(annotated.encode("utf-8"))
    rerun = subprocess.run(command, capture_output=True, text=True)
    assert rerun.returncode == 0, rerun.stderr
    assert snapshot.read_text(encoding="utf-8") == annotated

    verify = subprocess.run(command + ["--verify"], capture_output=True, text=True)
    assert verify.returncode == 0
    snapshot.write_bytes(annotated.replace("second = 2", "second = 3").encode("utf-8"))
    verify = subprocess.run(command + ["--verify"], capture_output=True, text=True)
    assert verify.returncode != 0


def test_export_skips_source_without_terminal_newline(tmp_path: Path):
    (tmp_path / "no-newline.txt").write_bytes(b"value")
    out_dir = tmp_path / "snapshots"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--non-git", "--out", str(out_dir), "--files", "no-newline.txt"],
        check=True, capture_output=True, text=True,
    )
    data = json.loads(proc.stdout)
    assert data["exported"] == []
    assert "terminal newline" in data["skipped"][0]["reason"]
    assert not (out_dir / "no-newline.txt.md").exists()
    verify = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--non-git", "--out", str(out_dir), "--files", "no-newline.txt", "--verify"],
        capture_output=True, text=True,
    )
    assert verify.returncode != 0
