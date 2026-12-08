import hashlib
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/project-technical-mentor/scripts/diff_manifest.py"


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return res.stdout.strip()


def _init_git_repo(tmp_path: Path) -> None:
    _git(tmp_path, "init")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Tester")


def test_diff_git_maps_changed_files_and_ignores_dirty_edits(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "apps/blog").mkdir(parents=True)
    (tmp_path / "apps/blog/views.py").write_text("def list_posts(): pass\n")
    (tmp_path / "requirements.txt").write_text("Django==5.1.2\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "initial")
    c1 = _git(tmp_path, "rev-parse", "HEAD")

    manifest = tmp_path / "docs/learning/.manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": True,
        "last_commit": c1,
        "technologies": {
            "django": {
                "covered_topics": [
                    {"id": "orm-basic", "title": "ORM Basic", "source_refs": ["apps/blog/views.py"]}
                ]
            }
        }
    }))

    # Commit a real optimization + new unmapped file + manifest update
    (tmp_path / "apps/blog/views.py").write_text("def list_posts(): return Post.objects.select_related('author')\n")
    (tmp_path / "apps/cache.py").write_text("import redis\n")
    (tmp_path / "requirements.txt").write_text("Django==5.1.2\nredis==5.0.0\n")
    _git(tmp_path, "add", "apps/blog/views.py", "apps/cache.py", "requirements.txt")
    _git(tmp_path, "commit", "-m", "perf: optimize blog query and add redis")
    c2 = _git(tmp_path, "rev-parse", "HEAD")

    # Add an uncommitted edit that MUST NOT leak into changed_files
    (tmp_path / "uncommitted.py").write_text("draft = True\n")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "ok"
    assert data["mode"] == "git"
    assert data["from_commit"] == c1
    assert data["to_commit"] == c2
    assert data["dirty"] is True
    assert "uncommitted.py" in data["dirty_files"]
    assert "uncommitted.py" not in data["unmapped_changed_files"]
    assert "requirements.txt" in data["changed_manifests"]
    assert data["changed_files_by_tech"]["django"]["affected_topics"] == ["orm-basic"]
    assert "apps/cache.py" in data["unmapped_changed_files"]
    assert data["commits"][0]["subject"] == "perf: optimize blog query and add redis"


def test_diff_handles_unreachable_last_commit(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "a.py").write_text("x = 1\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init")

    manifest = tmp_path / ".manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": True,
        "last_commit": "0000000000000000000000000000000000000000",
        "technologies": {}
    }))

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "commit_not_found"
    assert data["warning"]


def test_diff_non_git_fallback_hash_mode(tmp_path: Path):
    f1 = tmp_path / "views.py"
    f1.write_text("v1\n")
    old_hash = hashlib.sha256(b"v1\n").hexdigest()
    f1.write_text("v2\n")
    (tmp_path / "new_file.js").write_text("console.log(1)\n")

    manifest = tmp_path / ".manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": False,
        "last_commit": None,
        "file_hashes": {"views.py": old_hash},
        "technologies": {
            "django": {
                "covered_topics": [
                    {"id": "views", "title": "Views", "source_refs": ["views.py"]}
                ]
            }
        }
    }))

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "ok"
    assert data["mode"] == "fallback_hash"
    assert data["changed_files_by_tech"]["django"]["affected_topics"] == ["views"]
    assert "new_file.js" in data["unmapped_changed_files"]
    assert ".manifest.json" not in data["unmapped_changed_files"]


def test_diff_git_no_changes_when_head_matches_last_commit(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "app.py").write_text("print('ok')\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init")
    c1 = _git(tmp_path, "rev-parse", "HEAD")

    manifest = tmp_path / "docs/learning/.manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": True,
        "last_commit": c1,
        "technologies": {}
    }))

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "no_changes"
    assert data["mode"] == "git"
    assert data["from_commit"] == c1
    assert data["to_commit"] == c1
    assert data["commits"] == []
    assert data["changed_manifests"] == []
    assert data["changed_files_by_tech"] == {}
    assert data["unmapped_changed_files"] == []


def test_diff_git_directory_prefix_matching_and_multiple_commits(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "apps/blog").mkdir(parents=True)
    (tmp_path / "apps/blog_extra").mkdir(parents=True)
    (tmp_path / "apps/blog/models.py").write_text("class Post: pass\n")
    (tmp_path / "apps/blog_extra/views.py").write_text("def extra(): pass\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "init")
    c1 = _git(tmp_path, "rev-parse", "HEAD")

    manifest = tmp_path / "docs/learning/.manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": True,
        "last_commit": c1,
        "technologies": {
            "django": {
                "covered_topics": [
                    {"id": "blog-app", "title": "Blog App", "source_refs": ["apps/blog/"]}
                ]
            }
        }
    }))

    (tmp_path / "apps/blog/models.py").write_text("class Post:\n    title = ''\n")
    _git(tmp_path, "add", "apps/blog/models.py")
    _git(tmp_path, "commit", "-m", "feat: add title to Post")

    (tmp_path / "apps/blog_extra/views.py").write_text("def extra(): return 1\n")
    _git(tmp_path, "add", "apps/blog_extra/views.py")
    _git(tmp_path, "commit", "-m", "feat: update blog_extra")

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "ok"
    assert len(data["commits"]) == 2
    assert data["commits"][0]["subject"] == "feat: update blog_extra"
    assert data["commits"][0]["files"] == ["apps/blog_extra/views.py"]
    assert data["commits"][1]["subject"] == "feat: add title to Post"
    assert data["commits"][1]["files"] == ["apps/blog/models.py"]
    assert data["changed_files_by_tech"]["django"]["files"] == ["apps/blog/models.py"]
    assert data["changed_files_by_tech"]["django"]["affected_topics"] == ["blog-app"]
    # Prefix match must not bleed into sibling directory apps/blog_extra
    assert data["unmapped_changed_files"] == ["apps/blog_extra/views.py"]


def test_diff_fallback_hash_handles_no_changes_and_deletions(tmp_path: Path):
    f1 = tmp_path / "views.py"
    f1.write_bytes(b"v1\n")
    h1 = hashlib.sha256(b"v1\n").hexdigest()
    (tmp_path / "docs/learning").mkdir(parents=True)
    (tmp_path / "docs/learning/index.md").write_text("# Docs\n")

    manifest = tmp_path / "docs/learning/.manifest.json"
    manifest.write_text(json.dumps({
        "schema_version": 1,
        "git_enabled": False,
        "last_commit": None,
        "file_hashes": {"views.py": h1},
        "technologies": {
            "django": {
                "covered_topics": [
                    {"id": "views", "title": "Views", "source_refs": ["views.py"]}
                ]
            }
        }
    }))

    # No changes case
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)
    assert data["status"] == "no_changes"
    assert data["mode"] == "fallback_hash"

    # Deletion case
    f1.unlink()
    proc2 = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest)],
        check=True, capture_output=True, text=True
    )
    data2 = json.loads(proc2.stdout)
    assert data2["status"] == "ok"
    assert data2["changed_files_by_tech"]["django"]["files"] == ["views.py"]
    assert data2["changed_files_by_tech"]["django"]["affected_topics"] == ["views"]


def test_diff_supports_to_commit_and_schema_v2_lessons(tmp_path: Path):
    _init_git_repo(tmp_path)
    (tmp_path / "home").mkdir()
    (tmp_path / "home/models.py").write_text("class HomePage: pass\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "m0: scaffold")
    c1 = _git(tmp_path, "rev-parse", "HEAD")

    (tmp_path / "home/models.py").write_text("class HomePage:\n    intro = ''\n")
    (tmp_path / "home/views.py").write_text("def index(): pass\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "m1: add intro and views")
    c2 = _git(tmp_path, "rev-parse", "HEAD")

    (tmp_path / "home/extra.py").write_text("x = 1\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-m", "m2: add extra")

    manifest = tmp_path / "docs/learning/.manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({
        "schema_version": 2,
        "git_enabled": True,
        "last_commit": c1,
        "lessons": [
            {
                "id": "01-m0-scaffold",
                "number": 1,
                "title": "第 1 课：M0 骨架",
                "from_commit": None,
                "to_commit": c1,
                "source_files": ["home/models.py"],
            }
        ],
        "technologies": {},
    }))

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), str(tmp_path), "--manifest", str(manifest), "--to", c2],
        check=True, capture_output=True, text=True
    )
    data = json.loads(proc.stdout)

    assert data["status"] == "ok"
    assert data["from_commit"] == c1
    assert data["to_commit"] == c2
    assert len(data["commits"]) == 1
    assert data["commits"][0]["subject"] == "m1: add intro and views"
    assert data["changed_files_by_lesson"]["01-m0-scaffold"]["files"] == ["home/models.py"]
    assert data["unmapped_changed_files"] == ["home/views.py"]
    assert "home/extra.py" not in data["unmapped_changed_files"]


