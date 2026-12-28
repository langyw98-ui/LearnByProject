import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "skills/project-technical-mentor/scripts"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from symbol_provenance import (  # noqa: E402
    TAG_CONVENTION,
    TAG_CUSTOM,
    TAG_HOOK,
    TAG_OVERRIDE,
    extract_source_symbols,
    verify_entity_project_grounding,
    verify_snapshot_block_intros,
    verify_snapshot_entity_mentions,
    verify_snapshot_provenance,
)


def test_extract_python_symbols_detects_super_decorators_and_conventions():
    src = """
from django import forms
from wagtail import hooks

class MyForm(forms.ModelForm):
    def clean_api_key(self):
        return self.cleaned_data.get("api_key")

    def clean(self):
        return super().clean()

    def _helper(self):
        return True

@hooks.register("register_admin_urls")
def register_urls():
    return []

def plain_helper(x):
    def inner():
        return x
    return inner()
"""
    res = extract_source_symbols(src, "app/forms.py")
    assert res["supported"] is True
    assert res["pure_custom_eligible"] is False
    by_name = {s["qualname"]: s for s in res["symbols"]}

    # Inner closures must not clutter the symbol list
    assert "inner" not in by_name
    assert by_name["MyForm.clean_api_key"]["recommended_tag"] == TAG_CONVENTION
    assert by_name["MyForm.clean"]["recommended_tag"] == TAG_OVERRIDE
    assert by_name["MyForm.clean"]["calls_super_same_name"] is True
    assert by_name["MyForm._helper"]["recommended_tag"] == TAG_CUSTOM
    assert by_name["register_urls"]["recommended_tag"] == TAG_HOOK
    assert by_name["plain_helper"]["recommended_tag"] == TAG_CUSTOM


def test_static_base_class_resolution_from_fake_site_packages(tmp_path: Path):
    sp = tmp_path / ".venv/Lib/site-packages/fakeframework"
    sp.mkdir(parents=True)
    # Test star re-export (`from .base import *`) as used by Django/Wagtail packages
    (sp / "__init__.py").write_text("from .base import *\n", encoding="utf-8")
    (sp / "base.py").write_text(
        "class BasePolicy:\n"
        "    def user_has_permission(self, user, action):\n"
        "        return False\n",
        encoding="utf-8",
    )

    src = """
from fakeframework import BasePolicy

class SuperuserPolicy(BasePolicy):
    def _is_superuser(self, user):
        return bool(user)

    def user_has_permission(self, user, action):
        return self._is_superuser(user)
"""
    res = extract_source_symbols(src, "llm/admin_views.py", repo_path=tmp_path)
    by_name = {s["qualname"]: s for s in res["symbols"]}

    # No super() call, yet statically resolved from fake site-packages!
    assert by_name["SuperuserPolicy.user_has_permission"]["defined_in_base"] == "BasePolicy"
    assert by_name["SuperuserPolicy.user_has_permission"]["recommended_tag"] == TAG_OVERRIDE
    assert by_name["SuperuserPolicy._is_superuser"]["defined_in_base"] is None
    assert by_name["SuperuserPolicy._is_superuser"]["mro_complete"] is True
    assert by_name["SuperuserPolicy._is_superuser"]["recommended_tag"] == TAG_CUSTOM


def test_verify_snapshot_catches_untagged_and_mismatched_tags(tmp_path: Path):
    sp = tmp_path / ".venv/Lib/site-packages/fakeframework"
    sp.mkdir(parents=True)
    (sp / "__init__.py").write_text(
        "class BasePolicy:\n"
        "    def user_has_permission(self, user, action):\n"
        "        return False\n",
        encoding="utf-8",
    )

    bad_snap = """# `llm/admin_views.py`

## 模块定位与核心组成

- 后台权限策略。

### 讲解 1｜权限策略

#### 1.1 `SuperuserPolicy`

- **函数归属**：`user_has_permission()` [自定义]；`_is_superuser()` [框架覆写]。

```python
from fakeframework import BasePolicy

class SuperuserPolicy(BasePolicy):
    def _is_superuser(self, user):
        return bool(user)

    def user_has_permission(self, user, action):
        return self._is_superuser(user)

    def forgot_me(self):
        return 1
```

## 本文件总结

- 总结。
"""
    res = verify_snapshot_provenance(bad_snap, "llm/admin_views.py", repo_path=tmp_path)
    assert [u["symbol"] for u in res["untagged_functions"]] == ["SuperuserPolicy.forgot_me"]

    reasons = {m["symbol"]: m["reason"] for m in res["mismatched_function_tags"]}
    assert reasons["SuperuserPolicy.user_has_permission"] == "base_method_marked_custom"
    assert reasons["SuperuserPolicy._is_superuser"] == "non_base_method_marked_override"


def test_verify_snapshot_passes_with_proper_inline_and_heading_tags(tmp_path: Path):
    good_snap = """# `articles/models.py`

## 模块定位与核心组成

- 文章模型与表单。

### 讲解 1｜表单校验

#### 1.1 `ArticleForm`

- **函数归属**：`clean_api_key()` [框架约定：Django Form clean_<field>]；`clean()` [框架覆写：ModelForm]；`_helper()` [自定义]。

```python
from django import forms

class ArticleForm(forms.ModelForm):
    def clean_api_key(self):
        return "ok"

    def clean(self):
        return super().clean()

    def _helper(self):
        return True
```

#### 1.2 `complex_flow()` [自定义]

- 阶段 1：前置检查。

```python
def complex_flow(x):
    if not x:
        return None
```

- 阶段 2：后续处理（函数体续段不应要求重复标注）。

```python
    return x + 1
```

## 本文件总结

- 总结。
"""
    res = verify_snapshot_provenance(good_snap, "articles/models.py", repo_path=tmp_path)
    assert res["untagged_functions"] == []
    assert res["mismatched_function_tags"] == []


def test_pure_custom_exemption_allowed_only_without_framework_signals():
    pure_snap = """# `articles/slugs.py`

## 模块定位与核心组成

- 本文件全部为项目 `[自定义]` 业务函数（无框架覆写/钩子）。

### 讲解 1｜Slug 工具

#### 1.1 `_normalize_slug()`

```python
def _normalize_slug(text: str) -> str:
    return text.strip().lower()
```

## 本文件总结

- 总结。
"""
    res_ok = verify_snapshot_provenance(pure_snap, "articles/slugs.py")
    assert res_ok["untagged_functions"] == []
    assert res_ok["mismatched_function_tags"] == []

    fake_pure_snap = """# `articles/wagtail_hooks.py`

## 模块定位与核心组成

- 本文件全部为项目 `[自定义]` 业务函数。

### 讲解 1｜钩子

```python
from wagtail import hooks

@hooks.register("register_admin_urls")
def register_urls():
    return []
```

## 本文件总结

- 总结。
"""
    res_bad = verify_snapshot_provenance(fake_pure_snap, "articles/wagtail_hooks.py")
    assert any(
        m["reason"] == "invalid_pure_custom_exemption"
        for m in res_bad["mismatched_function_tags"]
    )


def test_js_stimulus_extraction_and_skim_exemption():
    js_snap = """# `static/llm/js/test.js`

## 模块定位与核心组成

- Stimulus 控制器。

### 讲解 1｜[非本专项上下文 · 略读] 工具函数

```javascript
function skippedHelper() {
    return 1;
}
```

### 讲解 2｜[本专项核心] 控制器

#### 2.1 `TestController`

- **函数归属**：`connect()` [框架约定：Stimulus 生命周期]；`test()` [框架钩子/入口：data-action]。

```javascript
class TestController extends window.StimulusModule.Controller {
    static values = { url: String };

    connect() {
        return;
    }

    async test(event) {
        event.preventDefault();
    }
}
```

## 本文件总结

- 总结。
"""
    res = verify_snapshot_provenance(js_snap, "static/llm/js/test.js")
    assert res["untagged_functions"] == []
    assert res["mismatched_function_tags"] == []


def test_symbol_provenance_cli_non_git_mode(tmp_path: Path):
    src_file = tmp_path / "app.py"
    src_file.write_text(
        "def helper():\n    return 1\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "symbol_provenance.py"),
            str(tmp_path),
            "--non-git",
            "--files",
            "app.py",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["files"][0]["pure_custom_eligible"] is True
    assert payload["files"][0]["symbols"][0]["name"] == "helper"


def test_verify_snapshot_block_intros_enforces_intro_and_rationale_with_exemptions():
    snap = """# `articles/service.py`

## 模块定位与核心组成

- 本文件全部为项目 `[自定义]` 业务函数。

### 讲解 1｜依赖导入与核心编排

#### 1.1 依赖导入

- 聚合依赖。

```python
import json
from pathlib import Path
```

#### 1.2 `run_pipeline()`（复杂函数分阶段精读）

- **功能简介**：读取输入并执行校验。
- **存在必要性**：将多步编排收口，避免视图层重复写重试逻辑。

```python
def run_pipeline(x):
    if not x:
        return None
```

- **第 2 阶段**：返回最终结果（续段围栏豁免）。

```python
    return x + 1
```

#### 1.3 `missing_rationale_fn()`

- **功能简介**：只写了功能简介，漏了存在必要性。

```python
def missing_rationale_fn():
    return 42
```

### 讲解 2｜[非本专项上下文 · 略读] 其他逻辑

```python
def skim_helper():
    return 0
```

## 本文件总结

- 总结。
"""
    missing = verify_snapshot_block_intros(snap, "articles/service.py")
    assert len(missing) == 1
    assert missing[0]["source"] == "articles/service.py"
    assert missing[0]["missing_intro"] is False
    assert missing[0]["missing_rationale"] is True


def test_verify_snapshot_block_intros_does_not_exempt_indented_class_methods():
    snap = """# `articles/models.py`

## 模块定位与核心组成

- 文章模型。

### 讲解 1｜模型定义

#### 1.1 `ArticlePage` 字段

- **功能简介**：定义文章基础字段。
- **存在必要性**：作为数据库持久化契约。

```python
class ArticlePage:
    title = "demo"
```

#### 1.2 `ArticlePage.get_context()` [框架覆写]

- 只有技术细节，漏写功能简介与存在必要性。

```python
    def get_context(self, request):
        return {}
```

## 本文件总结

- 总结。
"""
    missing = verify_snapshot_block_intros(snap, "articles/models.py")
    assert len(missing) == 1
    assert missing[0]["missing_intro"] is True
    assert missing[0]["missing_rationale"] is True


def test_verify_entity_project_grounding_checks_cards_in_section_3_and_4():
    readme = """# Lesson 1

## 3. 首次登场实体与前置概念

### 3.1 首次登场组件、类、模块与工具

- **Nginx**（反向代理）
  - **基本功能**：高性能反向代理与静态文件服务器。
  - **使用场景**：公网 Web 服务统一入口。
  - **基本使用方法**：配置 `location /static/`。
- **Pydantic**（强类型校验库）
  - **基本功能**：运行期字段类型与约束校验。
  - **使用场景**：解析外部不可信 JSON。
  - **在本项目中解决什么问题**：拦截大模型翻译漏段与编造 URL。
  - **基本使用方法**：`MyModel.model_validate(data)`。

## 4. 端到端链路
"""
    missing = verify_entity_project_grounding(readme)
    assert len(missing) == 1
    assert missing[0]["entity"] == "Nginx"


def test_verify_snapshot_entity_mentions_flags_bare_names_and_allows_explained():
    snap = """# `llm/client.py`

## 模块定位与核心组成

- 客户端。

### 讲解 1｜核心调用

- **涉及的类/模块**：`openai`（OpenAI 兼容客户端，用于发请求）、`httpx`、`pydantic.BaseModel`（结构化校验）。

```python
pass
```

### 讲解 2｜子列表形式

- **涉及的类/模块**：
  - `django.http.JsonResponse`
  - `django.urls.reverse`（按路由名生成测试接口 URL，避免硬编码路径）

```python
pass
```
"""
    hits = verify_snapshot_entity_mentions(snap, "llm/client.py")
    assert len(hits) == 2
    assert hits[0]["bare_entities"] == ["`httpx`"]
    assert hits[1]["bare_entities"] == ["`django.http.JsonResponse`"]



