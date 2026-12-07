import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = REPO_ROOT / "skills/project-technical-mentor"


def test_references_and_templates_exist():
    expected = [
        "references/teaching-style.md",
        "references/official-docs-policy.md",
        "references/source-grounding-and-commits.md",
        "references/manifest-and-incremental.md",
        "templates/readme-guide.md",
        "templates/resources-index.md",
        "templates/tech-manual.md",
        "templates/optimization-note.md",
    ]
    for rel in expected:
        p = SKILL_ROOT / rel
        assert p.is_file() and p.stat().st_size > 100, f"Missing or empty: {rel}"


def test_tech_manual_template_has_protection_markers_and_required_sections():
    content = (SKILL_ROOT / "templates/tech-manual.md").read_text(encoding="utf-8")
    for marker in [
        "last_synced_commit:",
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
        "定位与最小前置概念",
        "核心机制与官方推荐用法",
        "本项目实战对照",
        "项目演进与优化笔记",
        "补充与问答沉淀",
    ]:
        assert marker in content, f"Missing marker/section: {marker}"


def test_readme_guide_template_has_protection_markers_and_roadmap():
    content = (SKILL_ROOT / "templates/readme-guide.md").read_text(encoding="utf-8")
    for marker in [
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
        "学习路线图",
    ]:
        assert marker in content, f"Missing marker/section in readme-guide.md: {marker}"


def test_optimization_note_template_has_required_fields():
    content = (SKILL_ROOT / "templates/optimization-note.md").read_text(encoding="utf-8")
    for field in [
        "优化主题",
        "变更 Commit",
        "原实现与问题",
        "优化后实现",
        "背后原理与官方建议",
    ]:
        assert field in content, f"Missing field in optimization-note.md: {field}"


def test_resources_index_template_has_version_and_source_columns():
    content = (SKILL_ROOT / "templates/resources-index.md").read_text(encoding="utf-8")
    for marker in [
        "Context7",
        "版本",
        "核验日期",
    ]:
        assert marker in content, f"Missing marker in resources-index.md: {marker}"


def test_skill_md_frontmatter_commands_and_links():
    skill_md = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert skill_md.startswith("---\n")
    assert "name: project-technical-mentor" in skill_md
    assert "description:" in skill_md
    for cmd in ["init", "update", "add", "supplement"]:
        assert f"`{cmd}`" in skill_md, f"Missing command documentation: {cmd}"
    # Every referenced local path in references/, templates/, scripts/ must exist
    refs = re.findall(r"(?:references|templates|scripts)/[A-Za-z0-9_.-]+", skill_md)
    assert len(refs) >= 10
    for rel in set(refs):
        assert (SKILL_ROOT / rel).is_file(), f"Broken reference in SKILL.md: {rel}"


def test_root_readme_covers_codex_and_antigravity():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Codex" in readme
    assert "Antigravity" in readme
    assert "skills/project-technical-mentor" in readme
