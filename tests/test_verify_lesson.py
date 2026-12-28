import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "skills/project-technical-mentor/scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from file_scope import classify_file_list, classify_repo_file  # noqa: E402
from verify_lesson import verify_lesson  # noqa: E402


def test_file_scope_classifies_build_deploy_ops_and_excluded_files():
    # Runtime code, build lock, build config, deploy/ops scripts & runbooks -> deploy_build_ops
    assert classify_repo_file("articles/models.py")["scope"] == "deploy_build_ops"
    assert classify_repo_file("static/articles/js/drawer.js")["suggested_tier"] == "tier1"

    lock = classify_repo_file("uv.lock")
    assert lock["scope"] == "deploy_build_ops"
    assert lock["category"] == "build_lock"
    assert lock["suggested_tier"] == "tier2"

    assert classify_repo_file("Dockerfile")["category"] == "build_config"
    assert classify_repo_file("deploy/bootstrap-local.sh")["category"] == "deploy_ops"
    assert classify_repo_file("ecs/connect.sh")["category"] == "deploy_ops"
    assert classify_repo_file("docs/staging-certificate-renewal.md")["category"] == "deploy_ops_doc"
    assert classify_repo_file("llm/prompts/articles/translate_system.md")["category"] == "runtime_prompt"

    # Tests, E2E, evals, CI, IDE, process docs, binaries -> excluded
    for excluded_path in [
        "tests/test_models.py",
        "e2e/run.py",
        "evals/llm/judge.py",
        "pytest.ini",
        ".github/workflows/ci.yml",
        ".vscode/settings.json",
        ".gitignore",
        "docs/superpowers/plans/2026-12-07-plan.md",
        "AGENTS.md",
        "README.md",
        "e2e/fixtures/sample_image.png",
        "articles/__init__.py",
    ]:
        res = classify_repo_file(excluded_path)
        assert res["scope"] == "excluded", f"Expected excluded: {excluded_path} -> {res}"

    partitioned = classify_file_list(
        ["config/settings.py", "uv.lock", "tests/test_a.py", ".github/workflows/ci.yml"]
    )
    assert [item["path"] for item in partitioned["deploy_build_ops"]] == [
        "config/settings.py",
        "uv.lock",
    ]
    assert [item["path"] for item in partitioned["excluded"]] == [
        "tests/test_a.py",
        ".github/workflows/ci.yml",
    ]


def _write_valid_lesson(lesson_dir: Path) -> None:
    snap_dir = lesson_dir / "snapshots/config"
    snap_dir.mkdir(parents=True, exist_ok=True)
    (snap_dir / "settings.py.md").write_text(
        "# `config/settings.py`\n\n"
        "## 模块定位与核心组成\n\n- 职责说明\n\n"
        "### 讲解 1｜配置读取\n\n"
        "- **功能简介**：关闭调试模式并初始化基础运行开关。\n"
        "- **存在必要性**：防止线上环境意外暴露调试堆栈。\n\n"
        "```python\nDEBUG = False\n```\n\n"
        "## 本文件总结\n\n- 总结配置入口与安全边界。\n",
        encoding="utf-8",
    )
    (lesson_dir / "README.md").write_text(
        "# Lesson 1\n\n"
        "- [config/settings.py](./snapshots/config/settings.py.md)\n"
        "- `uv.lock`：锁定依赖版本，配合 `uv sync --frozen` 实现可复现构建。\n"
        "- [官方文档](https://docs.djangoproject.com/)\n",
        encoding="utf-8",
    )


def test_verify_lesson_passes_when_coverage_and_links_are_valid(tmp_path: Path):
    lesson_dir = tmp_path / "lessons/01-skeleton"
    _write_valid_lesson(lesson_dir)

    result = verify_lesson(
        lesson_dir,
        tier1_files=["config/settings.py"],
        tier2_files=["uv.lock"],
    )
    assert result["status"] == "ok"
    assert result["missing_tier1_snapshots"] == []
    assert result["shallow_tier1_snapshots"] == []
    assert result["unmentioned_tier1"] == []
    assert result["unmentioned_tier2"] == []
    assert result["oversized_code_blocks"] == []
    assert result["broken_links"] == []


def test_verify_lesson_catches_wildcard_hiding_shallow_snapshot_and_broken_links(
    tmp_path: Path,
):
    lesson_dir = tmp_path / "lessons/04-demo"
    snap_dir = lesson_dir / "snapshots/llm"
    snap_dir.mkdir(parents=True, exist_ok=True)
    # Shallow snapshot missing `## 模块定位与核心组成` and `### 讲解`
    (snap_dir / "client.py.md").write_text(
        "# `llm/client.py`\n\n```python\npass\n```\n",
        encoding="utf-8",
    )
    # Prose uses wildcard `static/articles/js/*.js` instead of exact path and has a broken link
    (lesson_dir / "README.md").write_text(
        "# Lesson 4\n\n"
        "- [llm/client.py](./snapshots/llm/client.py.md)\n"
        "- `static/articles/js/*.js` 前端脚本\n"
        "- [缺失文档](../../../docs/does-not-exist.md)\n"
        "```markdown\n[ignored inside code fence](./missing-in-fence.md)\n```\n",
        encoding="utf-8",
    )

    result = verify_lesson(
        lesson_dir,
        tier1_files=["llm/client.py", "llm/crypto.py"],
        tier2_files=["static/articles/js/article_slug_tools.js"],
    )
    assert result["status"] == "failed"
    assert result["missing_tier1_snapshots"] == ["llm/crypto.py"]
    assert len(result["shallow_tier1_snapshots"]) == 1
    assert result["shallow_tier1_snapshots"][0]["source"] == "llm/client.py"
    assert result["unmentioned_tier1"] == ["llm/crypto.py"]
    assert result["unmentioned_tier2"] == ["static/articles/js/article_slug_tools.js"]
    assert len(result["broken_links"]) == 1
    assert result["broken_links"][0]["target"] == "../../../docs/does-not-exist.md"


def test_verify_lesson_cli_loads_tiers_from_manifest(tmp_path: Path):
    lesson_dir = tmp_path / "docs/learning/lessons/01-skeleton"
    _write_valid_lesson(lesson_dir)

    manifest_path = tmp_path / "docs/learning/.manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": 2,
                "skill_version": "2.9.0",
                "lessons": [
                    {
                        "id": "01-skeleton",
                        "number": 1,
                        "snapshots": [
                            {
                                "source": "config/settings.py",
                                "snapshot": "lessons/01-skeleton/snapshots/config/settings.py.md",
                            }
                        ],
                        "explained_files": ["uv.lock"],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "verify_lesson.py"),
            str(lesson_dir),
            "--manifest",
            str(manifest_path),
            "--lesson",
            "01-skeleton",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["tier1_checked"] == 1
    assert payload["tier2_checked"] == 1


def test_verify_lesson_enforces_git_changes_deleted_renamed_modified_and_section7(
    tmp_path: Path,
):
    lesson_dir = tmp_path / "lessons/03-demo"
    snap_dir = lesson_dir / "snapshots/config"
    snap_dir.mkdir(parents=True, exist_ok=True)
    # Recurring [M] snapshot missing incremental marker
    (snap_dir / "settings.py.md").write_text(
        "# `config/settings.py`\n\n"
        "## 模块定位与核心组成\n\n- 配置说明\n\n"
        "### 讲解 1｜基础配置\n\n"
        "```python\nDEBUG = False\n```\n",
        encoding="utf-8",
    )
    # README has Section 7 without valid depth label and misses [D] + [R] old_path
    (lesson_dir / "README.md").write_text(
        "# Lesson 3\n\n"
        "- [config/settings.py](./snapshots/config/settings.py.md)\n"
        "- `deploy/nginx-local/default.conf`\n\n"
        "## 7. 快照阅读顺序\n\n"
        "| 顺序 | 文件 | 联系 |\n|---|---|---|\n"
        "| 1 | [settings.py](./snapshots/config/settings.py.md) | 配置 |\n",
        encoding="utf-8",
    )

    git_changes = [
        {"status": "M", "path": "config/settings.py"},
        {"status": "R", "old_path": "deploy/nginx.conf", "path": "deploy/nginx-local/default.conf"},
        {"status": "D", "path": "docs/deployment.md"},
        {"status": "A", "path": "articles/models.py"},
        {"status": "D", "path": "tests/test_old.py"},  # excluded -> ignored
    ]

    result = verify_lesson(
        lesson_dir,
        tier1_files=["config/settings.py"],
        tier2_files=["deploy/nginx-local/default.conf"],
        git_changes=git_changes,
        prior_lesson_files={"config/settings.py", "deploy/nginx.conf", "docs/deployment.md"},
    )
    assert result["status"] == "failed"
    assert result["uncovered_git_changes"] == [{"status": "A", "path": "articles/models.py"}]
    assert result["unmentioned_deleted_files"] == ["docs/deployment.md"]
    assert result["unmentioned_renamed_old_paths"] == [
        {"old_path": "deploy/nginx.conf", "path": "deploy/nginx-local/default.conf"}
    ]
    assert result["unmarked_modified_snapshots"] == ["config/settings.py"]
    assert len(result["section7_missing_depth_labels"]) == 1

    # Fix every issue -> should pass
    (snap_dir / "settings.py.md").write_text(
        "# `config/settings.py`\n\n"
        "## 模块定位与核心组成\n\n- 本课新增多语言配置（沿用第 1 课基础校验）\n\n"
        "### 讲解 1｜[本课改动] 配置\n\n"
        "- **功能简介**：关闭调试开关并启用多语言配置。\n"
        "- **存在必要性**：守住非本地环境安全基线。\n\n"
        "```python\nDEBUG = False\n```\n\n"
        "## 本文件总结\n\n- 总结本课新增配置项。\n",
        encoding="utf-8",
    )
    (lesson_dir / "README.md").write_text(
        "# Lesson 3\n\n"
        "- [config/settings.py](./snapshots/config/settings.py.md)\n"
        "- [R] `deploy/nginx-local/default.conf`（原 `deploy/nginx.conf`）\n"
        "- [D] `docs/deployment.md`（迁移至新目录）\n"
        "- [A] `articles/models.py`\n\n"
        "## 7. 快照阅读顺序\n\n"
        "| 顺序 | 文件 | 来源与阅读深度 | 联系 |\n|---|---|---|---|\n"
        "| 1 | [settings.py](./snapshots/config/settings.py.md) | `精读 · 框架骨架 + 项目定制` | 配置 |\n",
        encoding="utf-8",
    )

    fixed = verify_lesson(
        lesson_dir,
        tier1_files=["config/settings.py"],
        tier2_files=["deploy/nginx-local/default.conf", "articles/models.py"],
        git_changes=git_changes,
        prior_lesson_files={"config/settings.py", "deploy/nginx.conf", "docs/deployment.md"},
    )
    assert fixed["status"] == "ok", fixed


def test_verify_lesson_enforces_file_summary_and_oversized_code_blocks(tmp_path: Path):
    lesson_dir = tmp_path / "lessons/04-zong-fen-zong"
    snap_dir = lesson_dir / "snapshots/llm"
    snap_dir.mkdir(parents=True, exist_ok=True)
    long_block = "\n".join(f"x_{i} = {i}" for i in range(65))
    # Missing file summary AND contains an oversized (>60 lines) code block
    (snap_dir / "client.py.md").write_text(
        "# `llm/client.py`\n\n"
        "## 模块定位与核心组成\n\n- 客户端模块\n\n"
        "### 讲解 1｜核心调用\n\n"
        f"```python\n{long_block}\n```\n",
        encoding="utf-8",
    )
    (lesson_dir / "README.md").write_text(
        "# Lesson 4\n\n- [llm/client.py](./snapshots/llm/client.py.md)\n",
        encoding="utf-8",
    )

    failed = verify_lesson(lesson_dir, tier1_files=["llm/client.py"])
    assert failed["status"] == "failed"
    assert failed["shallow_tier1_snapshots"] == [
        {
            "source": "llm/client.py",
            "has_module_overview": True,
            "has_segment_explanations": True,
            "has_file_summary": False,
        }
    ]
    assert len(failed["oversized_code_blocks"]) == 1
    assert failed["oversized_code_blocks"][0]["source"] == "llm/client.py"
    assert failed["oversized_code_blocks"][0]["line_count"] == 65
    assert failed["oversized_code_blocks"][0]["max_lines"] == 60

    # Split into two <=60-line blocks + add file summary -> passes
    part1 = "\n".join(f"x_{i} = {i}" for i in range(35))
    part2 = "\n".join(f"x_{i} = {i}" for i in range(35, 65))
    (snap_dir / "client.py.md").write_text(
        "# `llm/client.py`\n\n"
        "## 模块定位与核心组成\n\n- 客户端模块\n\n"
        "### 讲解 1｜核心调用\n\n"
        "#### 1.1 `part_a()`\n\n"
        "- **功能简介**：初始化前半段常量。\n"
        "- **存在必要性**：按职责拆分过长配置段。\n\n"
        f"```python\n{part1}\n```\n\n"
        "#### 1.2 `part_b()`\n\n"
        "- **功能简介**：初始化后半段常量。\n"
        "- **存在必要性**：保持单代码块不超过 60 行。\n\n"
        f"```python\n{part2}\n```\n\n"
        "## 本文件总结\n\n- 收束调用闭环。\n",
        encoding="utf-8",
    )
    passed = verify_lesson(lesson_dir, tier1_files=["llm/client.py"])
    assert passed["status"] == "ok", passed
    assert passed["oversized_code_blocks"] == []


def test_verify_lesson_enforces_function_provenance_tags_and_catches_mismatches(
    tmp_path: Path,
):
    lesson_dir = tmp_path / "lessons/03-models"
    snap_dir = lesson_dir / "snapshots/articles"
    snap_dir.mkdir(parents=True, exist_ok=True)
    snap_path = snap_dir / "models.py.md"
    snap_path.write_text(
        "# `articles/models.py`\n\n"
        "## 模块定位与核心组成\n\n- 文章模型。\n\n"
        "### 讲解 1｜模型方法\n\n"
        "#### 1.1 `ArticlePage`\n\n"
        "- **函数归属**：`clean()` [自定义]。\n\n"
        "```python\n"
        "from wagtail.models import Page\n\n"
        "class ArticlePage(Page):\n"
        "    def clean(self):\n"
        "        super().clean()\n\n"
        "    def helper(self):\n"
        "        return 1\n"
        "```\n\n"
        "## 本文件总结\n\n- 总结。\n",
        encoding="utf-8",
    )
    (lesson_dir / "README.md").write_text(
        "# Lesson 3\n\n- [articles/models.py](./snapshots/articles/models.py.md)\n",
        encoding="utf-8",
    )

    failed = verify_lesson(lesson_dir, tier1_files=["articles/models.py"])
    assert failed["status"] == "failed"
    assert [u["symbol"] for u in failed["untagged_functions"]] == ["ArticlePage.helper"]
    assert failed["mismatched_function_tags"][0]["reason"] == "super_call_marked_custom"
    assert len(failed["missing_block_intros"]) == 1

    # Fix tags + intro/rationale -> passes
    snap_path.write_text(
        "# `articles/models.py`\n\n"
        "## 模块定位与核心组成\n\n- 文章模型。\n\n"
        "### 讲解 1｜模型方法\n\n"
        "#### 1.1 `ArticlePage`\n\n"
        "- **函数归属**：`clean()` [框架覆写：Django Model]；`helper()` [自定义]。\n"
        "- **功能简介**：`clean()` 校验文章字段不变量，`helper()` 返回辅助常量。\n"
        "- **存在必要性**：在模型层守住数据约束并复用通用辅助逻辑。\n\n"
        "```python\n"
        "from wagtail.models import Page\n\n"
        "class ArticlePage(Page):\n"
        "    def clean(self):\n"
        "        super().clean()\n\n"
        "    def helper(self):\n"
        "        return 1\n"
        "```\n\n"
        "## 本文件总结\n\n- 总结。\n",
        encoding="utf-8",
    )
    passed = verify_lesson(lesson_dir, tier1_files=["articles/models.py"])
    assert passed["status"] == "ok", passed
    assert passed["missing_block_intros"] == []
    assert passed["untagged_functions"] == []
    assert passed["mismatched_function_tags"] == []


def test_verify_lesson_flags_missing_entity_project_grounding_and_bare_snapshot_mentions(
    tmp_path: Path,
):
    lesson_dir = tmp_path / "lessons/04-demo"
    snap_dir = lesson_dir / "snapshots/llm"
    snap_dir.mkdir(parents=True, exist_ok=True)
    snap_path = snap_dir / "client.py.md"
    snap_path.write_text(
        "# `llm/client.py`\n\n"
        "## 模块定位与核心组成\n\n- 本文件全部为项目 `[自定义]` 业务函数。\n\n"
        "### 讲解 1｜依赖与调用\n\n"
        "- **功能简介**：构造客户端并发送请求。\n"
        "- **存在必要性**：统一重试与异常映射。\n"
        "- **涉及的类/模块**：`openai`（发大模型请求）、`httpx`。\n\n"
        "```python\nTIMEOUT = 30\n```\n\n"
        "## 本文件总结\n\n- 总结。\n",
        encoding="utf-8",
    )
    readme_path = lesson_dir / "README.md"
    readme_path.write_text(
        "# Lesson 4\n\n"
        "## 3. 首次登场实体与前置概念\n\n"
        "### 3.1 首次登场组件、类、模块与工具\n\n"
        "- **Pydantic**（校验库）\n"
        "  - **基本功能**：运行期类型校验。\n"
        "  - **使用场景**：解析外部输入。\n"
        "  - **基本使用方法**：`model_validate()`；见 [llm/client.py](./snapshots/llm/client.py.md)。\n",
        encoding="utf-8",
    )

    failed = verify_lesson(lesson_dir, tier1_files=["llm/client.py"])
    assert failed["status"] == "failed"
    assert len(failed["missing_entity_project_grounding"]) == 1
    assert failed["missing_entity_project_grounding"][0]["entity"] == "Pydantic"
    assert len(failed["bare_entity_mentions"]) == 1
    assert failed["bare_entity_mentions"][0]["bare_entities"] == ["`httpx`"]


