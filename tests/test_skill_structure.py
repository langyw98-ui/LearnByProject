from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1] / "skills/project-technical-mentor"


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
