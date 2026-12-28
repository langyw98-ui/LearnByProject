import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = REPO_ROOT / "skills/project-technical-mentor"


def test_references_templates_scripts_and_changelog_exist():
    expected = [
        "CHANGELOG.md",
        "references/teaching-style.md",
        "references/official-docs-policy.md",
        "references/source-grounding-and-commits.md",
        "references/manifest-and-incremental.md",
        "references/feature-track.md",
        "templates/readme-guide.md",
        "templates/resources-index.md",
        "templates/lesson-guide.md",
        "templates/feature-guide.md",
        "templates/feature-readme-guide.md",
        "templates/optimization-note.md",
        "scripts/scan_repo.py",
        "scripts/diff_manifest.py",
        "scripts/export_snapshots.py",
        "scripts/file_scope.py",
        "scripts/symbol_provenance.py",
        "scripts/verify_lesson.py",
        "scripts/verify_feature.py",
    ]
    for rel in expected:
        p = SKILL_ROOT / rel
        assert p.is_file() and p.stat().st_size > 100, f"Missing or empty: {rel}"
    assert not (SKILL_ROOT / "templates/tech-manual.md").exists()


def test_lesson_guide_template_has_protection_markers_and_required_sections():
    content = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    for marker in [
        "lesson_id:",
        "snapshot_dir:",
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
        "本课目标与代码范围",
        "项目目录结构与本阶段文件变化",
        "首次登场实体与前置概念",
        "端到端链路",
        "框架扩展点与触发机制",
        "关键设计取舍",
        "快照阅读顺序",
        "本阶段演进与优化笔记",
        "本课补充与问答沉淀",
    ]:
        assert marker in content, f"Missing marker/section: {marker}"


def test_readme_guide_template_has_protection_markers_curriculum_and_tech_index():
    content = (SKILL_ROOT / "templates/readme-guide.md").read_text(encoding="utf-8")
    for marker in [
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
        "课程目录",
        "技术维度知识索引",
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
    for cmd in ["init", "lesson", "next", "feature", "add", "supplement", "refresh", "help"]:
        assert f"`{cmd}`" in skill_md, f"Missing command documentation: {cmd}"
    # Every referenced local path in references/, templates/, scripts/ must exist
    refs = re.findall(r"(?:references|templates|scripts)/[A-Za-z0-9_.-]+", skill_md)
    assert len(refs) >= 11
    for rel in set(refs):
        assert (SKILL_ROOT / rel).is_file(), f"Broken reference in SKILL.md: {rel}"


def test_changelog_tracks_v1_and_v2_design_decisions():
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "[v1.0.0]" in changelog
    assert "[v2.0.0]" in changelog
    assert "export_snapshots.py" in changelog


def test_root_readme_covers_codex_and_antigravity():
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Codex" in readme
    assert "Antigravity" in readme
    assert "skills/project-technical-mentor" in readme
    assert "lessons/" in readme


def test_skill_requires_self_contained_lessons_and_annotated_fidelity():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    assert "本地 Markdown 自足" in skill
    assert "快照就地讲解" in skill
    assert "输入或前提" in style
    assert "模块定位与核心组成" in grounding
    assert "涉及的类/模块" in grounding
    assert "--verify" in grounding
    assert "阅读顺序" in guide
    assert "端到端链路" in guide


def test_self_contained_lesson_docs_keep_the_reading_order_and_script_contract():
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    headings = [
        "本课目标与代码范围",
        "项目目录结构与本阶段文件变化",
        "首次登场实体与前置概念",
        "端到端链路",
        "框架扩展点与触发机制",
        "关键设计取舍",
        "快照阅读顺序",
    ]
    positions = [guide.index("## " + str(i + 1) + ". " + title) for i, title in enumerate(headings)]
    assert positions == sorted(positions)

    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    official = (SKILL_ROOT / "references/official-docs-policy.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    readme_guide = (SKILL_ROOT / "templates/readme-guide.md").read_text(encoding="utf-8")
    resources_guide = (SKILL_ROOT / "templates/resources-index.md").read_text(encoding="utf-8")
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    for text in (manifest, readme, skill):
        assert "--verify" in text
    assert "延伸阅读" in official
    assert "本地 Markdown 自足" in readme
    assert "快照就地讲解" in changelog
    assert "首次登场实体与前置概念" in readme_guide
    assert "延伸阅读" in resources_guide
    for workflow in ("Workflow 1", "Workflow 2", "Workflow 3"):
        section = skill.split("## " + workflow, 1)[1].split("## Workflow", 1)[0]
        assert "讲解" in section and "--verify" in section


def test_snapshot_deep_dive_segmentation_and_four_required_points():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for text in (skill, style, grounding, guide):
        assert "25 行" in text
        assert "跨文件契约" in text
    assert "四类必讲点" in grounding
    assert "边界与易错点" in grounding
    assert "正反范例对照" in grounding
    assert "[v2.2.0]" in changelog


def test_project_structure_section_and_refresh_workflow():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert "项目目录结构与本阶段文件变化" in guide
    assert "文件组织方式与最佳实践" in guide
    assert "按需触发" in guide
    assert "按需触发" in style
    assert "changed_files_status" in manifest
    assert "project_structure" in manifest
    assert "--lesson" in manifest
    assert "## Workflow 5: `refresh`" in skill
    assert "`refresh`" in readme
    assert "[v2.3.0]" in changelog


def test_anti_rationalization_and_defect_review_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    official = (SKILL_ROOT / "references/official-docs-policy.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for text in (skill, official, grounding, guide):
        assert "【潜在 Bug/安全风险】" in text
        assert "【非最佳实践/可改进】" in text
    assert "反强行合理化" in skill
    assert "反强行合理化" in style
    assert "反强行合理化" in readme
    assert "[v2.4.0]" in changelog
    for workflow in ("Workflow 1", "Workflow 2"):
        section = skill.split("## " + workflow, 1)[1].split("## Workflow", 1)[0]
        assert "非最佳实践" in section and "Bug" in section


def test_framework_extension_points_and_destructive_refresh_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    readme_guide = (SKILL_ROOT / "templates/readme-guide.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    # Framework extension points / IoC demystification rules
    for text in (skill, style, guide, readme_guide, readme):
        assert "框架扩展点与触发机制" in text
    assert "框架固定契约名" in guide
    assert "官方扩展点查阅入口" in guide
    assert "控制反转" in style
    assert "框架固定插槽" in grounding

    # Capability-driven destructive refresh rules
    refresh_section = skill.split("## Workflow 5: `refresh`", 1)[1]
    assert "能力差距审计" in refresh_section
    assert "破坏式" in refresh_section
    assert "--readme-only" in refresh_section
    assert "--verify" in refresh_section
    assert "skill_version" in manifest
    assert "template_version" in manifest
    assert "Capability Gap Audit" in manifest
    assert "[v2.5.0]" in changelog
    assert "[v2.6.0]" in changelog
    # v2.6.0 per-slot anti-bundling, contract semantics & table-width rules
    assert "反打包" in guide and "槽位含义、功能与接口契约" in guide and "紧凑卡片列表" in guide
    assert "禁止打包堆砌" in style and "接口契约" in style and "表格防超宽规则" in style
    assert "按单个槽位展开" in skill
    assert "不得只罗列槽位名字" in grounding


def test_v2_9_build_deploy_ops_scope_and_verify_lesson_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert "Build-Deploy-Ops Scope" in skill
    assert "verify_lesson.py" in skill
    assert "Tier 1" in skill and "Tier 2" in skill
    assert "uv.lock" in skill
    assert "Tier 2" in style and "通配符折叠" in style
    assert "verify_lesson.py" in grounding and "uv.lock" in grounding
    assert "file_classification" in manifest
    assert "explained_files" in manifest
    assert "verify_lesson.py" in manifest
    assert "支撑代码、构建与运维文件要点" in guide
    assert "verify_lesson.py" in readme
    assert "[v2.9.0]" in changelog


def test_v2_10_snapshot_reading_depth_classification_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for text in (style, guide):
        assert "略读 · 框架样板 / 工具生成" in text
        assert "精读 · 框架骨架 + 项目定制" in text
        assert "精读 · 项目手写" in text
    assert "来源与阅读深度" in skill
    assert "来源与阅读深度" in guide
    assert "来源与阅读深度" in manifest
    assert "[v2.10.0]" in changelog


def test_v2_11_git_change_closure_and_optional_baseline_docs_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert "--repo" in skill
    assert "--repo" in grounding
    assert "--repo" in manifest
    assert "unmentioned_deleted_files" in manifest
    assert "unmarked_modified_snapshots" in manifest
    assert "不将设计文档设为必需" in skill
    assert "不将设计文档设为必需" in style
    assert "never required" in grounding
    assert '"skill_version":' in manifest
    assert "[v2.11.0]" in changelog


def test_feature_guide_and_readme_templates_have_required_sections_and_markers():
    guide = (SKILL_ROOT / "templates/feature-guide.md").read_text(encoding="utf-8")
    for field in [
        "feature_id:",
        "title:",
        "commit:",
        "direction:",
        "snapshot_dir:",
        "last_synced_at:",
    ]:
        assert field in guide, f"Missing frontmatter field in feature-guide.md: {field}"

    headings = [
        "## 1. 本专项目标、范围与代码锚点",
        "## 2. 用户视角端到端全景（定锚）",
        "## 3. 涉及文件清单与分层职责",
        "## 4. 首次登场实体与前置概念",
        "## 5. 自底向上逐层拆解",
        "## 6. 框架扩展点与触发机制",
        "## 7. 快照精读顺序与共享文件焦点索引",
        "## 8. 边界条件、易错点与改进观察",
        "## 9. 本专项补充与问答沉淀",
    ]
    positions = [guide.index(h) for h in headings]
    assert positions == sorted(positions), "Feature guide headings are not in required order"

    for marker in [
        "--direction top-down",
        "略读 · 框架样板 / 工具生成",
        "精读 · 框架骨架 + 项目定制",
        "精读 · 项目手写",
        "【潜在 Bug/安全风险】",
        "【非最佳实践/可改进】",
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
    ]:
        assert marker in guide, f"Missing marker in feature-guide.md: {marker}"

    readme_guide = (SKILL_ROOT / "templates/feature-readme-guide.md").read_text(encoding="utf-8")
    for marker in [
        "RESOURCES.md",
        "专项课程目录",
        "技术与层级检索索引",
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
    ]:
        assert marker in readme_guide, f"Missing marker in feature-readme-guide.md: {marker}"
    assert "lessons/" not in readme_guide


def test_feature_track_reference_covers_schema_routing_and_shared_files():
    feature_track = (SKILL_ROOT / "references/feature-track.md").read_text(encoding="utf-8")
    for marker in [
        "features/.manifest.json",
        '"schema_version": 1',
        '"track": "feature"',
        '"skill_version": "2.16.0"',
        "export_snapshots.py --non-git",
        "[本专项核心]",
        "[非本专项上下文 · 略读]",
        "verify_feature.py",
        "--to <commit>",
        "Anti-Cross-Write",
        "lesson add",
        "feature add",
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
    ]:
        assert marker in feature_track, f"Missing marker in feature-track.md: {marker}"


def test_v2_12_feature_vertical_track_help_and_root_readme():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for marker in [
        "## Workflow 6: `feature`",
        "## Workflow 7: `help`",
        "references/feature-track.md",
        "templates/feature-guide.md",
        "templates/feature-readme-guide.md",
        "scripts/verify_feature.py",
        "--feature",
        "lesson add",
        "feature add",
        "[本专项核心]",
        "[非本专项上下文 · 略读]",
        "严禁盲猜写串",
    ]:
        assert marker in skill, f"Missing marker in SKILL.md: {marker}"

    for marker in [
        "features/",
        "`feature`",
        "`help`",
        "--feature",
        "lesson add",
        "feature add",
        "verify_feature.py",
        "--direction",
        "--commit",
    ]:
        assert marker in readme, f"Missing marker in root README.md: {marker}"

    assert "[v2.12.0]" in changelog
    assert "verify_feature.py" in changelog


def test_v2_13_zong_fen_zong_and_complex_function_explanation_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    style = (SKILL_ROOT / "references/teaching-style.md").read_text(encoding="utf-8")
    feature_track = (SKILL_ROOT / "references/feature-track.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    lesson_guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    feature_guide = (SKILL_ROOT / "templates/feature-guide.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for text in (skill, grounding, style, feature_track, lesson_guide, feature_guide, readme):
        assert "总-分-总" in text
        assert "本文件总结" in text

    for marker in [
        "方案 C",
        "不使用 Mermaid 流程图",
        "60 行",
        "本模块小结",
        "函数小结",
        "oversized_code_blocks",
    ]:
        assert marker in grounding, f"Missing marker in source-grounding-and-commits.md: {marker}"

    assert "2.16.0" in manifest
    assert "oversized_code_blocks" in manifest
    assert "oversized_code_blocks" in feature_track
    assert "本模块小结" in lesson_guide
    assert "本层小结" in feature_guide
    assert "[v2.13.0]" in changelog


def test_v2_14_snapshot_function_provenance_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    feature_track = (SKILL_ROOT / "references/feature-track.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for tag in ("[框架覆写]", "[框架约定]", "[框架钩子/入口]", "[自定义]"):
        assert tag in skill, f"Missing tag {tag} in SKILL.md"
        assert tag in grounding, f"Missing tag {tag} in source-grounding-and-commits.md"
        assert tag in readme, f"Missing tag {tag} in root README.md"

    for text in (skill, grounding, manifest, readme, changelog):
        assert "symbol_provenance.py" in text

    for text in (skill, grounding, feature_track, manifest, changelog):
        assert "untagged_functions" in text
        assert "mismatched_function_tags" in text

    assert "2.16.0" in manifest
    assert "2.16.0" in feature_track
    assert "[v2.14.0]" in changelog


def test_v2_15_snapshot_block_intro_and_rationale_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    feature_track = (SKILL_ROOT / "references/feature-track.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for text in (skill, grounding, feature_track, manifest, readme, changelog):
        assert "功能简介" in text
        assert "存在必要性" in text

    for text in (skill, grounding, feature_track, manifest, changelog):
        assert "missing_block_intros" in text

    assert "2.16.0" in manifest
    assert "2.16.0" in feature_track
    assert "[v2.15.0]" in changelog


def test_v2_16_project_grounded_entity_explanations_rules():
    skill = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    grounding = (SKILL_ROOT / "references/source-grounding-and-commits.md").read_text(encoding="utf-8")
    feature_track = (SKILL_ROOT / "references/feature-track.md").read_text(encoding="utf-8")
    manifest = (SKILL_ROOT / "references/manifest-and-incremental.md").read_text(encoding="utf-8")
    lesson_guide = (SKILL_ROOT / "templates/lesson-guide.md").read_text(encoding="utf-8")
    feature_guide = (SKILL_ROOT / "templates/feature-guide.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    changelog = (SKILL_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    for text in (skill, lesson_guide, feature_guide, feature_track, manifest, readme, changelog):
        assert "在本项目中解决什么问题" in text

    for text in (skill, grounding, feature_track, manifest, changelog):
        assert "missing_entity_project_grounding" in text
        assert "bare_entity_mentions" in text

    assert "禁止裸报名字" in grounding
    assert "2.16.0" in manifest
    assert "2.16.0" in feature_track
    assert "[v2.16.0]" in changelog



