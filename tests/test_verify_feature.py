import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "skills/project-technical-mentor/scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from verify_feature import verify_feature  # noqa: E402


def _write_snapshot(
    feature_dir: Path,
    rel_path: str,
    *,
    body_extra: str = "",
    include_overview: bool = True,
    include_segments: bool = True,
    include_summary: bool = True,
    focus_in_prose: bool = False,
    focus_in_fence: bool = False,
) -> None:
    snap_path = feature_dir / "snapshots" / f"{rel_path}.md"
    snap_path.parent.mkdir(parents=True, exist_ok=True)
    parts = [f"# `{rel_path}`"]
    if include_overview:
        parts.append("## 模块定位与核心组成\n\n- 职责说明")
    if include_segments:
        heading_tag = "[本专项核心] " if focus_in_prose else ""
        parts.append(
            f"### 讲解 1｜{heading_tag}核心逻辑\n\n"
            "- **功能简介**：定义核心常量。\n"
            "- **存在必要性**：为下游模块提供统一配置值。"
        )
    if focus_in_fence:
        parts.append("```python\n# [本专项核心] 仅写在代码围栏内的假标记\nVALUE = 1\n```")
    else:
        parts.append("```python\nVALUE = 1\n```")
    if body_extra:
        parts.append(body_extra)
    if include_summary:
        parts.append("## 本文件总结\n\n- 收束本文件与上下游契约。")
    snap_path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def test_verify_feature_passes_complete_manifest_and_split_prose(tmp_path: Path):
    feature_dir = tmp_path / "docs/learning/features/article-translation"
    _write_snapshot(feature_dir, "config/settings.py", focus_in_prose=True)
    _write_snapshot(feature_dir, "articles/services/translate.py")

    (feature_dir / "README.md").write_text(
        "# 专项：文章翻译\n\n"
        "- [config/settings.py](./snapshots/config/settings.py.md)\n"
        "- 详见子文档 [分层拆解](./01-layer.md)\n"
        "- `uv.lock`：锁定依赖版本。\n"
        "- [官方文档](https://docs.djangoproject.com/)\n\n"
        "## 7. 快照阅读顺序\n\n"
        "| 顺序 | 文件 | 来源与阅读深度 | 联系 |\n"
        "|---|---|---|---|\n"
        "| 1 | [config/settings.py](./snapshots/config/settings.py.md) | `精读 · 框架骨架 + 项目定制` | 翻译配置 |\n"
        "| 2 | [articles/services/translate.py](./snapshots/articles/services/translate.py.md) | `精读 · 项目手写` | 翻译主流程 |\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )
    (feature_dir / "01-layer.md").write_text(
        "# 分层拆解\n\n"
        "- [articles/services/translate.py](./snapshots/articles/services/translate.py.md)\n"
        "- `articles/prompts/translate.txt`：Tier 2 提示词模板。\n",
        encoding="utf-8",
    )

    manifest_path = tmp_path / "docs/learning/features/.manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "shared_files": ["config/settings.py"],
                "features": [
                    {
                        "slug": "article-translation",
                        "snapshots": [
                            {
                                "source": "config/settings.py",
                                "snapshot": "features/article-translation/snapshots/config/settings.py.md",
                                "shared": True,
                            },
                            {
                                "source": "articles/services/translate.py",
                                "snapshot": "features/article-translation/snapshots/articles/services/translate.py.md",
                                "shared": False,
                            },
                        ],
                        "explained_files": [
                            "config/settings.py",
                            "uv.lock",
                            "articles/prompts/translate.txt",
                        ],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "verify_feature.py"),
            str(feature_dir),
            "--manifest",
            str(manifest_path),
            "--feature",
            "article-translation",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["feature_dir"] == str(feature_dir.resolve())
    assert payload["prose_files"] == ["01-layer.md", "README.md"]
    assert payload["tier1_checked"] == 2
    assert payload["tier2_checked"] == 2
    assert payload["shared_checked"] == 1
    assert payload["missing_tier1_snapshots"] == []
    assert payload["shallow_tier1_snapshots"] == []
    assert payload["unmentioned_tier1"] == []
    assert payload["unfocused_shared_snapshots"] == []
    assert payload["unmentioned_tier2"] == []
    assert payload["section7_missing_snapshots"] == []
    assert payload["section7_missing_depth_labels"] == []
    assert payload["missing_protection_markers"] == []
    assert payload["oversized_code_blocks"] == []
    assert payload["broken_links"] == []


def test_verify_feature_flags_unfocused_shared_snapshot_even_if_marker_in_code_fence(
    tmp_path: Path,
):
    feature_dir = tmp_path / "features/auth-flow"
    _write_snapshot(
        feature_dir,
        "config/settings.py",
        focus_in_prose=False,
        focus_in_fence=True,
    )
    (feature_dir / "README.md").write_text(
        "# Auth Flow\n\n"
        "- [config/settings.py](./snapshots/config/settings.py.md)\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )

    result = verify_feature(
        feature_dir,
        tier1_files=["config/settings.py"],
        shared_files=["config/settings.py"],
    )
    assert result["status"] == "failed"
    assert result["shared_checked"] == 1
    assert result["unfocused_shared_snapshots"] == ["config/settings.py"]

    # Adding the marker outside code fences should resolve the failure
    _write_snapshot(
        feature_dir,
        "config/settings.py",
        focus_in_prose=True,
        focus_in_fence=False,
    )
    fixed = verify_feature(
        feature_dir,
        tier1_files=["config/settings.py"],
        shared_files=["config/settings.py"],
    )
    assert fixed["status"] == "ok", fixed
    assert fixed["unfocused_shared_snapshots"] == []


def test_verify_feature_flags_missing_tier1_shallow_snapshot_and_unmentioned_tier2(
    tmp_path: Path,
):
    feature_dir = tmp_path / "features/llm-pipeline"
    _write_snapshot(
        feature_dir,
        "llm/client.py",
        include_overview=False,
        include_segments=False,
        include_summary=False,
    )
    (feature_dir / "README.md").write_text(
        "# LLM Pipeline\n\n"
        "- [llm/client.py](./snapshots/llm/client.py.md)\n"
        "- `static/articles/js/*.js` 通配符隐藏路径\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )

    result = verify_feature(
        feature_dir,
        tier1_files=["llm/client.py", "llm/crypto.py"],
        tier2_files=["static/articles/js/article_slug_tools.js"],
    )
    assert result["status"] == "failed"
    assert result["missing_tier1_snapshots"] == ["llm/crypto.py"]
    assert result["shallow_tier1_snapshots"] == [
        {
            "source": "llm/client.py",
            "has_module_overview": False,
            "has_segment_explanations": False,
            "has_file_summary": False,
        }
    ]
    assert result["unmentioned_tier1"] == ["llm/crypto.py"]
    assert result["unmentioned_tier2"] == ["static/articles/js/article_slug_tools.js"]


def test_verify_feature_flags_section7_depth_broken_links_and_missing_protection_markers(
    tmp_path: Path,
):
    feature_dir = tmp_path / "features/search"
    _write_snapshot(feature_dir, "search/indexer.py")
    _write_snapshot(feature_dir, "search/query.py")

    (feature_dir / "README.md").write_text(
        "# Search\n\n"
        "- [search/indexer.py](./snapshots/search/indexer.py.md)\n"
        "- [search/query.py](./snapshots/search/query.py.md)\n"
        "- [坏链接](./snapshots/does-not-exist.md)\n"
        "- `行内代码里的链接 [ignored](./nope.md)`\n"
        "```markdown\n[围栏里的链接](./also-ignored.md)\n```\n\n"
        "## 7. 快照阅读顺序\n\n"
        "| 顺序 | 文件 | 来源与阅读深度 | 联系 |\n"
        "|---|---|---|---|\n"
        "| 1 | [search/indexer.py](./snapshots/search/indexer.py.md) | 精读（非标准标签） | 索引 |\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n",
        encoding="utf-8",
    )

    result = verify_feature(
        feature_dir,
        tier1_files=["search/indexer.py", "search/query.py"],
    )
    assert result["status"] == "failed"
    assert result["section7_missing_snapshots"] == ["search/query.py"]
    assert len(result["section7_missing_depth_labels"]) == 1
    assert result["missing_protection_markers"] == ["<!-- USER_SUPPLEMENTS_END -->"]
    assert len(result["broken_links"]) == 1
    assert result["broken_links"][0]["target"] == "./snapshots/does-not-exist.md"

    # When README.md is missing entirely, both protection markers are reported missing
    (feature_dir / "README.md").unlink()
    no_readme = verify_feature(
        feature_dir,
        tier1_files=["search/indexer.py", "search/query.py"],
    )
    assert no_readme["status"] == "failed"
    assert no_readme["missing_protection_markers"] == [
        "<!-- USER_SUPPLEMENTS_START -->",
        "<!-- USER_SUPPLEMENTS_END -->",
    ]


def test_verify_feature_normalizes_windows_paths_and_handles_invalid_manifest_cli(
    tmp_path: Path,
):
    feature_dir = tmp_path / "features/win-norm"
    _write_snapshot(feature_dir, "config/settings.py", focus_in_prose=True)
    (feature_dir / "README.md").write_text(
        "# Win Norm\n\n"
        "- [config/settings.py](./snapshots/config/settings.py.md)\n"
        "- `uv.lock`\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )

    result = verify_feature(
        feature_dir,
        tier1_files=[".\\config\\settings.py/"],
        tier2_files=[".\\uv.lock"],
        shared_files=["config\\settings.py"],
    )
    assert result["status"] == "ok", result
    assert result["shared_checked"] == 1

    script = str(SCRIPTS_DIR / "verify_feature.py")

    # 1) --manifest without --feature
    dummy_manifest = tmp_path / ".manifest.json"
    dummy_manifest.write_text('{"features": []}', encoding="utf-8")
    p1 = subprocess.run(
        [sys.executable, script, str(feature_dir), "--manifest", str(dummy_manifest)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p1.returncode == 1
    assert p1.stderr.strip() != ""
    assert "Traceback" not in p1.stderr

    # 2) --manifest missing file
    p2 = subprocess.run(
        [
            sys.executable,
            script,
            str(feature_dir),
            "--manifest",
            str(tmp_path / "missing.json"),
            "--feature",
            "win-norm",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p2.returncode == 1
    assert p2.stderr.strip() != ""
    assert "Traceback" not in p2.stderr

    # 3) --manifest malformed JSON
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not valid json", encoding="utf-8")
    p3 = subprocess.run(
        [
            sys.executable,
            script,
            str(feature_dir),
            "--manifest",
            str(bad_json),
            "--feature",
            "win-norm",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p3.returncode == 1
    assert p3.stderr.strip() != ""
    assert "Traceback" not in p3.stderr

    # 4) --feature not found in features[]
    p4 = subprocess.run(
        [
            sys.executable,
            script,
            str(feature_dir),
            "--manifest",
            str(dummy_manifest),
            "--feature",
            "non-existent",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p4.returncode == 1
    assert p4.stderr.strip() != ""
    assert "Traceback" not in p4.stderr

    # 5) Non-existent feature_dir
    p5 = subprocess.run(
        [sys.executable, script, str(tmp_path / "missing-dir")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p5.returncode == 1
    assert p5.stderr.strip() != ""
    assert "Traceback" not in p5.stderr

    # 6) Valid feature_dir with failing verification exits 1 with JSON stdout
    p6 = subprocess.run(
        [sys.executable, script, str(feature_dir), "--tier1", "missing/file.py"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert p6.returncode == 1
    fail_payload = json.loads(p6.stdout)
    assert fail_payload["status"] == "failed"
    assert fail_payload["missing_tier1_snapshots"] == ["missing/file.py"]


def test_verify_feature_enforces_file_summary_and_exempts_skim_oversized_blocks(
    tmp_path: Path,
):
    feature_dir = tmp_path / "features/zong-fen-zong"
    snap_path = feature_dir / "snapshots/articles/service.py.md"
    snap_path.parent.mkdir(parents=True, exist_ok=True)
    long_block = "\n".join(f"line_{i} = {i}" for i in range(70))

    # Core section has oversized block AND missing file summary -> fails
    snap_path.write_text(
        "# `articles/service.py`\n\n"
        "## 模块定位与核心组成\n\n- 共享业务服务\n\n"
        "### 讲解 1｜[本专项核心] 翻译编排\n\n"
        f"```python\n{long_block}\n```\n\n"
        "### 讲解 2｜[非本专项上下文 · 略读] 其他功能\n\n"
        f"```python\n{long_block}\n```\n",
        encoding="utf-8",
    )
    (feature_dir / "README.md").write_text(
        "# Feature\n\n"
        "- [articles/service.py](./snapshots/articles/service.py.md)\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )

    failed = verify_feature(
        feature_dir,
        tier1_files=["articles/service.py"],
        shared_files=["articles/service.py"],
    )
    assert failed["status"] == "failed"
    assert failed["shallow_tier1_snapshots"] == [
        {
            "source": "articles/service.py",
            "has_module_overview": True,
            "has_segment_explanations": True,
            "has_file_summary": False,
        }
    ]
    # Only the core block is flagged; the `[非本专项上下文 · 略读]` block is exempted
    assert len(failed["oversized_code_blocks"]) == 1
    assert failed["oversized_code_blocks"][0]["source"] == "articles/service.py"
    assert failed["oversized_code_blocks"][0]["line_count"] == 70

    # Split core block and add file summary -> passes even though skim block stays >60 lines
    part1 = "\n".join(f"line_{i} = {i}" for i in range(35))
    part2 = "\n".join(f"line_{i} = {i}" for i in range(35, 70))
    snap_path.write_text(
        "# `articles/service.py`\n\n"
        "## 模块定位与核心组成\n\n- 共享业务服务\n\n"
        "### 讲解 1｜[本专项核心] 翻译编排\n\n"
        "#### 1.1 阶段 1\n\n"
        "- **功能简介**：初始化前半段编排变量。\n"
        "- **存在必要性**：拆分过长代码块以便贴近代码精读。\n\n"
        f"```python\n{part1}\n```\n\n"
        "#### 1.2 阶段 2\n\n"
        f"```python\n{part2}\n```\n\n"
        "### 讲解 2｜[非本专项上下文 · 略读] 其他功能\n\n"
        f"```python\n{long_block}\n```\n\n"
        "## 本文件总结\n\n- 总结本专项依赖的核心段落。\n",
        encoding="utf-8",
    )
    passed = verify_feature(
        feature_dir,
        tier1_files=["articles/service.py"],
        shared_files=["articles/service.py"],
    )
    assert passed["status"] == "ok", passed
    assert passed["oversized_code_blocks"] == []


def test_verify_feature_checks_function_provenance_and_exempts_skim_blocks(
    tmp_path: Path,
):
    feature_dir = tmp_path / "docs/learning/features/translation"
    snap_path = feature_dir / "snapshots/articles/wagtail_hooks.py.md"
    snap_path.parent.mkdir(parents=True, exist_ok=True)
    snap_path.write_text(
        "# `articles/wagtail_hooks.py`\n\n"
        "## 模块定位与核心组成\n\n- 后台钩子。\n\n"
        "### 讲解 1｜[本专项核心] 路由注册\n\n"
        "#### 1.1 `register_urls()`\n\n"
        "- 仅注册路由，未标注归属。\n\n"
        "```python\n"
        "from wagtail import hooks\n\n"
        "@hooks.register('register_admin_urls')\n"
        "def register_urls():\n"
        "    return []\n"
        "```\n\n"
        "### 讲解 2｜[非本专项上下文 · 略读] 其他钩子\n\n"
        "```python\n"
        "def unrelated_helper():\n"
        "    return None\n"
        "```\n\n"
        "## 本文件总结\n\n- 总结。\n",
        encoding="utf-8",
    )
    (feature_dir / "README.md").write_text(
        "# 专项\n\n"
        "- [articles/wagtail_hooks.py](./snapshots/articles/wagtail_hooks.py.md)\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )

    failed = verify_feature(
        feature_dir,
        tier1_files=["articles/wagtail_hooks.py"],
        shared_files=["articles/wagtail_hooks.py"],
    )
    assert failed["status"] == "failed"
    # Core function flagged; skim-section function exempted
    assert [u["symbol"] for u in failed["untagged_functions"]] == ["register_urls"]
    assert len(failed["missing_block_intros"]) == 1

    snap_path.write_text(
        "# `articles/wagtail_hooks.py`\n\n"
        "## 模块定位与核心组成\n\n- 后台钩子。\n\n"
        "### 讲解 1｜[本专项核心] 路由注册\n\n"
        "#### 1.1 `register_urls()` [框架钩子/入口：Wagtail hooks.register]\n\n"
        "- **功能简介**：向 Wagtail 后台注册自定义翻译路由表。\n"
        "- **存在必要性**：通过框架钩子挂载后台视图，避免侵入修改 Wagtail 源码。\n\n"
        "```python\n"
        "from wagtail import hooks\n\n"
        "@hooks.register('register_admin_urls')\n"
        "def register_urls():\n"
        "    return []\n"
        "```\n\n"
        "### 讲解 2｜[非本专项上下文 · 略读] 其他钩子\n\n"
        "```python\n"
        "def unrelated_helper():\n"
        "    return None\n"
        "```\n\n"
        "## 本文件总结\n\n- 总结。\n",
        encoding="utf-8",
    )
    passed = verify_feature(
        feature_dir,
        tier1_files=["articles/wagtail_hooks.py"],
        shared_files=["articles/wagtail_hooks.py"],
    )
    assert passed["status"] == "ok", passed
    assert passed["missing_block_intros"] == []
    assert passed["untagged_functions"] == []
    assert passed["mismatched_function_tags"] == []


def test_verify_feature_flags_missing_entity_project_grounding_and_bare_mentions(
    tmp_path: Path,
):
    feature_dir = tmp_path / "docs/learning/features/llm-demo"
    snap_path = feature_dir / "snapshots/llm/client.py.md"
    snap_path.parent.mkdir(parents=True, exist_ok=True)
    snap_path.write_text(
        "# `llm/client.py`\n\n"
        "## 模块定位与核心组成\n\n- 本文件全部为项目 `[自定义]` 业务函数。\n\n"
        "### 讲解 1｜[本专项核心] 客户端\n\n"
        "- **功能简介**：初始化超时常量。\n"
        "- **存在必要性**：对齐网关超时上限。\n"
        "- **涉及的类/模块**：`httpx`。\n\n"
        "```python\nTIMEOUT = 30\n```\n\n"
        "## 本文件总结\n\n- 总结。\n",
        encoding="utf-8",
    )
    (feature_dir / "README.md").write_text(
        "# 专项\n\n"
        "## 4. 首次登场实体与前置概念\n\n"
        "### 4.1 核心组件、基类与工具\n\n"
        "- **Fernet**（加密工具）\n"
        "  - **基本功能**：对称认证加密。\n"
        "  - **使用场景**：数据库敏感字段加密。\n"
        "  - **基本使用方法**：`Fernet(key).encrypt(...)`；见 [llm/client.py](./snapshots/llm/client.py.md)。\n\n"
        "<!-- USER_SUPPLEMENTS_START -->\n"
        "<!-- USER_SUPPLEMENTS_END -->\n",
        encoding="utf-8",
    )

    failed = verify_feature(feature_dir, tier1_files=["llm/client.py"])
    assert failed["status"] == "failed"
    assert len(failed["missing_entity_project_grounding"]) == 1
    assert failed["missing_entity_project_grounding"][0]["entity"] == "Fernet"
    assert len(failed["bare_entity_mentions"]) == 1
    assert failed["bare_entity_mentions"][0]["bare_entities"] == ["`httpx`"]


