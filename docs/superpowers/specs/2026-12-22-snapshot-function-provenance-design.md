# Design Spec: 快照函数归属就近标注与确定性符号事实/门禁校验（v2.14.0）

- **日期**：2026-12-22
- **适用范围**：`skills/project-technical-mentor`（时间线路线与功能纵向专项路线双轨共享）
- **目标版本**：`v2.14.0`

---

## 1. 背景与问题诊断

基于 `E:\Workspace\Python\ChineseHealthCare\docs\learning\`（`skill_version: 2.13.0`）已生成的源码快照实测复盘，当前快照讲解在「区分框架能力与自定义实现」上存在三类结构性缺口：

1. **同一类/代码块内，框架覆写与自定义方法混杂，未就近划界**：
   - `llm/admin_views.py.md` 中 `SuperuserOnlyPermissionPolicy._is_superuser()`（自定义私有方法）与 6 个继承覆写自 `BasePermissionPolicy` 的接口方法同处一块，正文未区分；
   - `llm/models.py.md` 中 `LLMProviderConfig` 的自定义业务方法（`set_api_key`、`get_web_search_api_key` 等）与 Django `Model` 覆写钩子（`clean`、`save`）混排，未就近标注；
   - `articles/models.py.md` 中 `ArticleCategory` 同块混杂 `__str__`、`is_system_default`、`unpublish`、`delete` 及 `@receiver(pre_delete)` 信号回调，读者无法一眼分清谁改名会失效、谁可自由命名。
2. **最易踩坑的「框架隐式约定」经常漏标**：
   - `llm/admin_views.py.md` 讲解 `clean_api_key()` 时未点明其属于 Django `Form` 的 `clean_<field>()` 命名约定；
   - `articles/admin/taxonomy_views.py.md` 中 `_get_title_column()` 以下划线开头，初学者极易误以为是自定义私有辅助函数，实为覆写 Wagtail `IndexView` 内部保护方法；
   - `static/llm/js/llm_provider_test.js.md` 未区分 Stimulus `static values`（框架约定）与 `async test(event)`（通过 `data-action` 绑定的动作入口）。
3. **缺少程序级防漏标与防错标机制**：
   - 现有 `references/source-grounding-and-commits.md` 仅以自然语言要求区分“框架固定插槽”与“自定义函数”，缺乏可机器解析的标准标签格式，也缺乏事前事实抽取脚本与事后门禁校验，导致模型发挥不稳定、容易漏标或凭记忆猜错。

---

## 2. 目标、非目标与约束

### 目标
1. **确立 4 类统一的函数/方法归属标签（就近可扫读）**：
   - `[框架覆写]`：继承基类并覆写框架定义的方法/属性（名称与签名不可随意改动，如 `Page.get_context()`、`Model.clean()`、`IndexView._get_title_column()`、`BaseMachineTranslator.translate()`）。
   - `[框架约定]`：非显式覆写，靠命名或特定属性被框架反射/自动发现（如 Django `Form.clean_<field>()`、Python/Django `__str__`、`class Meta`/`Media`、`short_description`、Stimulus `static values`）。
   - `[框架钩子/入口]`：函数名可自定义，但通过装饰器、信号、路由表或前端事件绑定接入框架调用链，签名/返回值受框架约束（如 `@hooks.register(...)`、`@receiver(pre_delete)`、`@require_POST` 视图函数、路由注册视图、Stimulus `data-action` 动作方法）。
   - `[自定义]`：项目自行定义并由项目代码显式调用的业务函数或私有辅助方法（命名与签名完全自主，如 `_is_superuser()`、`set_api_key()`、`_user_can_sync_english_translation()`）。
   - 支持在方括号内追加简短来源说明（如 `[框架覆写：Wagtail Page]`、`[框架约定：Django Form clean_<field>]`），增强可读性同时保持前缀可机器解析。
2. **分级防注水策略（混合文件强制就近标注 + 纯业务文件顶部声明豁免）**：
   - **混合文件**（含框架基类继承、装饰器钩子、`super()` 调用或框架约定）：每个非略读代码围栏中定义的函数/方法，必须在**紧邻上方的讲解区**（最近 `###`/`####` 到该围栏之间）被显式点名并标注 4 类标签之一；多函数合并块须用一行紧凑清单逐个点名，**禁止**用“其余 N 个方法”模糊省略。
   - **纯自定义业务文件**（无外部基类继承、无框架装饰器、无 `super()` 调用、无已知框架命名约定）：允许在顶部 `## 模块定位与核心组成` 声明「纯自定义模块」（例如“本文件全部为项目 `[自定义]` 业务函数，无框架覆写/钩子”），免去各 `####` 重复刷 `[自定义]` 标签；若程序检测到该文件实际存在继承/装饰器/`super()`，则强制拒绝豁免。
3. **事前符号事实抽取（`scripts/symbol_provenance.py`，纯 Python 标准库）**：
   - 在导出快照后、编写讲解前，可运行 `symbol_provenance.py` 对目标代码文件做静态分析，输出每个函数/方法的推荐归属标签、置信度与证据（AST 特征 + 可选目标仓库 `.venv` 外部基类源码静态 AST 追溯，**绝不 `import` 执行目标项目代码，零副作用**），让 AI 基于确定性事实撰写讲解而非凭记忆猜测。
4. **事后双门禁校验（接入 `verify_lesson.py` 与 `verify_feature.py`）**：
   - **`untagged_functions`（防漏标）**：解析非略读代码围栏还原源码，校验其中定义的每个函数/方法均已在紧邻上方讲解区被点名并绑定合法标签（合法纯自定义文件豁免；复杂函数跨多个围栏拆分时仅校验函数定义所在的首个围栏，不重复要求后续阶段围栏再标）。
   - **`mismatched_function_tags`（防错标）**：基于 AST 铁证（`super().<same_name>()`、无父类却标 `[框架覆写]`、框架注册装饰器标 `[自定义]`、已知命名约定标 `[自定义]`、伪纯自定义声明、以及可选 `.venv` 外部基类方法集合对照）拦截明显错标。
5. **版本水位与 `refresh` 审计同步**：
   - `skill_version` 与 `template_version` 升级至 `"2.14.0"`；
   - `SKILL.md`、`references/source-grounding-and-commits.md`、`references/feature-track.md`、`references/manifest-and-incremental.md`、`CHANGELOG.md` 与根 `README.md` 同步更新，并将函数归属就近标注纳入双轨 `refresh` 差距审计项。

### 非目标与硬约束
- **保持纯 Python 标准库零外部依赖**：`symbol_provenance.py`、`verify_lesson.py`、`verify_feature.py` 不引入 `tree-sitter`、`jedi` 等第三方依赖。
- **不执行目标项目代码**：对 `.venv` 外部基类的追溯严格通过静态路径定位 + `ast.parse()` 完成，绝不 `import` 目标应用或触发 Django/数据库连接初始化。
- **聚焦 Python 深度支持 + JS/TS 轻量支持**：Python 通过标准库 `ast` 实现完整解析与可选 `.venv` 父类源码静态追溯；JS/TS 通过轻量词法/正则解析顶层函数与类方法（识别 `extends`、`super.<name>(`、Stimulus 约定）；非函数型文件（`.yaml`、`.toml`、`.conf`、`.html`、`.css`、`.sh`、`Dockerfile`）及无函数定义的纯配置 `.py` 文件自动跳过，零误报。
- **不修改 `ChineseHealthCare` 等外部项目已生成文档**：本轮仅升级 Skill 规范、脚本与本仓库单元测试。

---

## 3. 详细设计

### 3.1 快照内函数归属标注规范（`references/source-grounding-and-commits.md`）

1. **单函数 `####` 写法**（二选一）：
   - 直接写在标题：`#### 1.2 \`ArticleIndexPage.get_context()\` [框架覆写：Wagtail Page]`
   - 或紧邻代码块前的首条：`- **函数归属**：\`get_context()\` [框架覆写：Wagtail Page]`
2. **多函数合并 `####` 写法**（必须逐个显式点名，禁止模糊省略）：
   - 例如：
     ```markdown
     - **函数归属**：`_is_superuser()` [自定义]；`user_has_permission()`、`user_has_any_permission()`、`user_has_permission_for_instance()`、`user_has_any_permission_for_instance()`、`users_with_any_permission()`、`users_with_permission()` [框架覆写：Wagtail BasePermissionPolicy]。
     ```
   - 或分成简洁子列表，每行清晰列出函数名与 `[标签]`。
3. **纯自定义文件豁免写法**：
   - 在顶部 `## 模块定位与核心组成` 写明「本文件全部为项目 `[自定义]` 业务函数（无框架覆写/钩子）」。

### 3.2 `scripts/symbol_provenance.py` 核心设计

#### A. 函数/方法抽取（支持快照多围栏拼接 + 行号映射）
- 解析快照 Markdown，将每个非略读（`###` 标题不含 `略读`）的代码围栏记录为 `(block_index, start_line_in_source, end_line_in_source, preceding_prose)`，其中 `preceding_prose` 为**从最近的 `###` / `####` 标题行开始到该代码围栏开标签之前**的非围栏文本。
- 将全部代码围栏按顺序拼接得到完整源码 `full_source`：
  - **Python（`.py` / `.pyi`）**：用 `ast.parse(full_source)` 遍历顶层 `FunctionDef` / `AsyncFunctionDef` 及类内方法（排除嵌套在函数内部的局部闭包/辅助函数，避免对 2 行内部闭包过度碎片化），记录：
    - `qualname`（`func` 或 `Class.method`）、`name`、`class_name`、`bases`（类的基类名称列表）、`decorators`、`calls_super_same_name`（函数体内是否出现 `super().<name>(...)`）、`lineno`（映射到所属的 `block_index`；若该围栏属于略读段落则跳过）。
  - **JavaScript / TypeScript（`.js` / `.mjs` / `.cjs` / `.ts` / `.tsx`）**：清理注释与字符串字面量后，用轻量状态机/正则抽取顶层 `function foo(...)` 及 `class Foo [extends Bar]` 内的类方法（`async foo(...)` / `foo(...)` / `get foo()` / `set foo()`，排除控制流关键字 `if`/`for`/`while`/`switch`/`catch`），记录 `calls_super_same_name` 与 `bases`。

#### B. 外部基类静态源码追溯（可选，仅 Python，零副作用）
- 触发条件：显式传 `--python-env <path>`，或传入 `--repo <repo_path>` 且自动发现 `<repo_path>/.venv` / `<repo_path>/venv` 下的 `site-packages` 目录（同时把 `<repo_path>` 自身作为同仓内部基类搜索路径）。
- 解析逻辑：
  1. 根据当前文件的 `import` / `from ... import ...` 语句，将类定义的基类名映射到 `(module_path, symbol_name)`；
  2. 按 `repo_path` → `site-packages` 顺序定位对应的 `.py` 或 `<pkg>/__init__.py` 文件，使用 `ast.parse`（带内存缓存）解析目标类定义的方法与 `@property` 集合，并沿其基类链递归展开（限制最大深度如 8 层，防止循环引用）；
  3. 仅当整条基类链均可静态解析时，标记 `mro_complete = True`；只要有任何一个基类源码未找到，标记 `mro_complete = False`（避免因环境缺失导致误报）。

#### C. 矛盾判定规则（`mismatched_function_tags`）
按以下规则对已标注的标签做确定性核对：
1. **伪纯自定义声明**：顶部声明了纯自定义豁免，但 AST 检测到存在非空父类列表（除 `object`/`Protocol`/`TypedDict`/`Enum`/`NamedTuple` 等纯类型基类外）、框架注册装饰器、或 `super().<same_name>()` 调用 → 报 `invalid_pure_custom_exemption`。
2. **`super()` 铁证冲突**：`calls_super_same_name == True`，但被标为 `[自定义]` → 报 `super_call_marked_custom`。
3. **无基类却标覆写**：方法不在任何继承自父类的类中（顶层函数或无父类普通类，且类名不含 `Mixin`），但被标为 `[框架覆写]` → 报 `override_without_base_class`。
4. **明确框架装饰器冲突**：函数带有明确框架注册装饰器（如 `hooks.register`、`receiver`、`require_POST`、`require_GET`、`require_http_methods`、`login_required`、`permission_required`、`user_passes_test`、`csrf_exempt`、`app.route`、`router.get/post/put/delete/patch`、`register_setting` 等），但被标为 `[自定义]` → 报 `framework_decorator_marked_custom`。
5. **明确框架命名约定冲突**：
   - Python：类继承自 `*Form*` 且方法名匹配 `clean_<field>`（非 `clean` 本身），或魔术方法 `__str__`/`__repr__`，却被标为 `[自定义]` → 报 `framework_convention_marked_custom`。
   - JS/TS：继承自 `*Controller`（Stimulus）且方法名为 `connect` / `disconnect` / `initialize`，却被标为 `[自定义]` → 报 `framework_convention_marked_custom`。
6. **外部基类 MRO 铁证冲突（当启用父类源码静态追溯时）**：
   - 父类链中明确定义了同名方法/属性，却被标为 `[自定义]` → 报 `base_method_marked_custom`；
   - `mro_complete == True` 且父类链中完全不存在该方法（且非 `super()` 调用），却被标为 `[框架覆写]` → 报 `non_base_method_marked_override`。

#### D. 标签提取与“就近性”解析算法
- 在紧邻代码块上方的 `preceding_prose` 中，支持识别三种常见合法书写形式，避免对自然排版的过度苛刻：
  1. **标题级单标签**：若 `####` 标题或紧跟首行仅含单个标准标签，且该代码块仅定义 1 个函数（或标题中明确包含该函数名），直接关联；
  2. **行内/列表显式点名**：在同一行或同一分号/句号分句中，出现函数名（如 `` `foo` `` / `` `foo()` `` / `` `Cls.foo()` ``）并紧跟（或同句共享）标准标签 `[框架覆写...]` / `[框架约定...]` / `[框架钩子/入口...]` / `[自定义...]`，支持批量并列写法（如 `` `a()`、`b()`、`c()` [框架覆写：...] ``）；
  3. **多函数块逐个核对**：确保该围栏中抽取出的**每一个函数名**都被解析出合法标签；未解析到的全部记入 `untagged_functions`。

### 3.3 校验脚本与工作流集成

- **`scripts/verify_lesson.py` & `scripts/verify_feature.py`**：
  - 引入 `symbol_provenance.verify_snapshot_provenance()`；
  - 输出 JSON 新增 `untagged_functions` 与 `mismatched_function_tags`，并纳入 `has_errors` 判定；
  - `verify_feature.py` 新增可选 `--repo <repo_path>` 参数，与 `verify_lesson.py` 对齐；两脚本均支持可选 `--python-env <path>`（默认从 `--repo` 自动探测 `.venv`）。
- **`SKILL.md` & 文档体系**：
  - 在 `Script Invocation & Fallback` 增加 `symbol_provenance.py` 事前事实抽取调用说明；
  - 在 `references/source-grounding-and-commits.md` 写入 4 类标签定义、混合文件/纯自定义文件分级规则与正反范例；
  - 同步更新 `references/feature-track.md`、`references/manifest-and-incremental.md`（版本水位 `"2.14.0"`）、`SKILL.md`（Core Invariants + `refresh` 差距审计）、`CHANGELOG.md`（`[v2.14.0]`）与根 `README.md`。

---

## 4. 涉及修改文件清单

- **新增脚本与测试**：
  - `skills/project-technical-mentor/scripts/symbol_provenance.py`
  - `tests/test_symbol_provenance.py`
- **更新现有脚本与测试**：
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
  - `tests/test_skill_structure.py`
- **更新规范与文档**：
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`

---

## 5. 框架/插件惯用法偏离检查

- **检查范围**：本 Spec 涉及 `skills/project-technical-mentor` 的 Markdown 规范、新增纯 Python 标准库脚本 `symbol_provenance.py`、对 `verify_lesson.py` / `verify_feature.py` 的增量扩展以及 `pytest` 单元测试。
- **审查结论**：**本 Spec 增量设计符合当前项目技术栈（Python 标准库 `ast` + `pytest` + AGY Skill 渐进披露与纯标准库零依赖脚本架构）的推荐做法，未发现明显偏离或矛盾**：
  - 采用 Python 标准库 `ast` 进行源码与外部基类的静态解析，不引入第三方解析器依赖，且绝不动态 `import` 执行目标仓库代码，保持零副作用与跨环境可移植性；
  - `symbol_provenance.py` 既可独立 CLI 运行（事前事实抽取），又可被 `verify_lesson.py` / `verify_feature.py` 共享复用（事后双门禁），遵循项目 `file_scope.py` 的既有共享模块惯用法；
  - 对纯自定义文件提供基于 AST 验证的豁免机制，对非函数型文件与共享文件 `[非本专项上下文 · 略读]` 段落自动豁免，避免机械注水与误报。
