# Feature Vertical Track Specification & Manifest Contract

本规范定义「功能纵向专项学习路线（Feature Vertical Track）」的目录结构、独立元数据 Schema、双轨防呆路由、纵向分层叙事范式、共享文件焦点精读规范、`refresh` 升级语义及确定性校验门禁，供 `SKILL.md` 按需加载。

---

## 1. 目录隔离与独立运行原则

专项路线与时间线课程（`lessons/` + `.manifest.json`）保持**完全平行、互不引用、物理与元数据双隔离**：

```text
docs/learning/
├── RESOURCES.md                               # 双轨共享的官方文档版本与链接索引（只增不删）
└── features/                                  # 专项线独立根目录（不依赖 init，可随时创建）
    ├── README.md                              # 专项路线总导读（由 templates/feature-readme-guide.md 生成）
    ├── .manifest.json                         # 专项线独立状态清单（Feature Manifest Schema v1）
    └── <feature-slug>/                        # 按功能命名的专项课程目录（如 article-llm-translation/）
        ├── README.md                          # 专项主文档（由 templates/feature-guide.md 生成）
        └── snapshots/                         # 目标 commit 的完整只读源码快照（焦点精读）
            └── <rel_path>.md
```

- **零前提独立运行**：目标项目即便从未执行过时间线 `init`，首次运行 `feature` 也只创建 `docs/learning/features/`、`features/README.md`、`features/.manifest.json` 与共享的 `docs/learning/RESOURCES.md`，**严禁**私自创建或修改时间线的 `lessons/` 与 `.manifest.json`（Schema v2）。
- **自足与互不引用**：专项课正文中不得引用时间线课次（如「见第 2 课」）；本专项内首次登场的概念、组件、框架扩展点均须在专项内完整自足介绍。
- **超长拆分阈值**：若单个专项 `README.md` 超过 **400 行**，可按层拆分为同目录 `<feature-slug>/01-<layer>.md` 等子文件；`features/<feature-slug>/README.md` 仍保持为导读入口、阅读顺序与 `USER_SUPPLEMENTS` 受保护区载体，且 `features/.manifest.json` 中的 `doc_path` 保持指向 `features/<feature-slug>/README.md`。
- **范围边界**：专项路线不强求覆盖整仓所有部署/运维文件（那是时间线课程的职责），只要求覆盖**本功能纵向切片所涉及的完整文件集合**（含实现本功能所需的配置、模型、服务、适配、视图、钩子、模板、前端脚本与运行时 Prompt）。

---

## 2. Feature Manifest Schema v1（`features/.manifest.json`）

专项线元数据独立存储在 `<output_dir>/features/.manifest.json`（默认 `docs/learning/features/.manifest.json`）：

```json
{
  "schema_version": 1,
  "track": "feature",
  "skill_version": "2.16.0",
  "output_dir": "docs/learning",
  "repo_root": ".",
  "git_enabled": true,
  "last_synced_at": "2026-12-21T18:00:00+08:00",
  "features": [
    {
      "id": "article-llm-translation",
      "title": "文章多语言与大模型自动翻译全链路",
      "feature_goal": "从底层 LLM 基础设施到前端翻译工作台，纵向掌握文章多语言翻译与术语校验的完整实现",
      "direction": "bottom-up",
      "commit": "2f876ca04668cc64be956e66b4fa09697e4270ca",
      "template_version": "2.16.0",
      "doc_path": "features/article-llm-translation/README.md",
      "snapshot_dir": "features/article-llm-translation/snapshots",
      "layers": [
        {
          "id": "L1-infra-config",
          "name": "L1 基础设施与配置层",
          "files": [
            "config/settings.py",
            "llm/crypto.py",
            "llm/models.py",
            "llm/client.py",
            "llm/prompts.py",
            "llm/service.py"
          ]
        }
      ],
      "shared_files": [
        "config/settings.py",
        "articles/models.py",
        "articles/llm/schemas.py",
        "articles/llm/service.py",
        "articles/wagtail_hooks.py"
      ],
      "source_files": [
        "config/settings.py",
        "llm/crypto.py",
        "articles/llm/service.py",
        "llm/exceptions.py"
      ],
      "snapshots": [
        {
          "source": "llm/client.py",
          "snapshot": "features/article-llm-translation/snapshots/llm/client.py.md",
          "shared": false
        },
        {
          "source": "articles/llm/service.py",
          "snapshot": "features/article-llm-translation/snapshots/articles/llm/service.py.md",
          "shared": true
        }
      ],
      "explained_files": [
        "llm/exceptions.py",
        "llm/prompts/articles/translate_system.md"
      ],
      "covered_topics": [
        {
          "id": "openai-machine-translator",
          "tech": "wagtail-localize",
          "title": "自定义 BaseMachineTranslator 接入大模型批量翻译",
          "source_refs": ["articles/llm/translator.py"]
        }
      ],
      "user_supplements": []
    }
  ],
  "readme_supplements": []
}
```

### 字段规则与非 Git 模式

- **路径格式**：`doc_path`、`snapshot_dir`、`layers[].files[]`、`shared_files[]`、`source_files[]`、`snapshots[].source`、`explained_files[]` 均使用 POSIX 相对路径；`snapshots[].snapshot` 为相对于 `<output_dir>` 的路径。
- **`snapshots[].shared` 与 `shared_files[]`**：两者共同决定共享文件身份；标记为 `shared: true` 或列入 `shared_files[]` 的 Tier 1 快照，在 `verify_feature.py` 中会强制校验 `[本专项核心]` 焦点标记。
- **`explained_files[]`（Tier 2 台账）**：记录未导出快照但属本专项纵向切片的支撑文件精确路径（如轻量异常、Prompt 文件、路由挂载片段、小模板），供 `verify_feature.py` 验证正文逐个点名覆盖。
- **`direction`**：默认 `"bottom-up"`；用户显式传 `--direction top-down` 时记为 `"top-down"`。
- **非 Git 模式**：若目标目录非 Git 仓库，设置 `"git_enabled": false`、`"commit": null`，并在对应条目（或根对象）保存 `scan_repo.py` 返回的 `file_hashes`；导出与校验快照时使用 `python3 <skill_dir>/scripts/export_snapshots.py --non-git <repo_path> --out <feature_dir>/snapshots --files ...`，文内锚点标注 `(无 Git Commit 记录（工作区快照）)`。

---

## 3. 双轨防呆路由规则（Anti-Cross-Write Gate）

当用户调用 `add`、`supplement` 或 `refresh` 时，按以下严格优先级确定写入路线，彻底杜绝时间线与专项线互相写串：

### 优先级 1：显式作用域（零歧义直接路由）
- **专项线标志**：携带 `--feature <slug>`、`--feature-global`、`--all-features`，或使用 `feature add` / `feature supplement` / `feature refresh` 前缀（如 `feature add article-llm-translation ...`、`feature supplement ...`、`feature refresh ...`）→ **专项线**（写入 `features/` 与 `features/.manifest.json`）。
- **时间线标志**：携带 `--lesson <id>`、`--global`、`--all`，或使用 `lesson add` / `lesson supplement` / `lesson refresh` 前缀（如 `lesson add 01 ...`、`lesson supplement ...`、`lesson refresh ...`）→ **时间线**（写入 `lessons/` 与 `.manifest.json`）。

### 优先级 2：单轨存在自动路由
- 若未传显式作用域参数，检查 `<output_dir>/.manifest.json`（时间线）与 `<output_dir>/features/.manifest.json`（专项线）：
  - 仅存在其中一个 manifest → 自动路由到唯一存在的那条路线，并在回复中明确告知实际写入的文件与 manifest 路径。

### 优先级 3：双轨并存歧义拦截（Anti-Cross-Write Gate）
- 当两条线的 manifest **同时存在**且用户未指定显式作用域时：
  1. 先核查当前对话上下文与用户提及的文件/主题是否单义指向某一具体课次或某一具体专项；
  2. **只要存在任何跨线歧义**（例如：同一共享文件同时出现在时间线某课与专项线某专项中，或用户新开对话直接输入 `supplement <问题>` / `add <主题>` / `refresh`），**必须暂停并用一句话向用户确认目标路线**：
     > 检测到项目同时存在「时间线课程」与「功能专项课程」，请问这条操作要应用到哪边？
     > 1. 时间线课程（如：第 XX 课 / 全局导读）
     > 2. 功能专项课程（如：`<feature-slug>` / 专项总导读）
  3. **严禁在双轨歧义状态下盲猜写入**。

### 专项线内部操作语义
- **`feature add` / `add --feature <slug>`**：向指定专项补漏遗漏技术、文件或层级，必须基于该专项既有的 `commit`（而非当前 `HEAD`）导出补采快照并同步更新 `layers`、`source_files`、`snapshots` 或 `explained_files`。
- **`feature supplement` / `supplement --feature <slug>` / `--feature-global`**：将问答或补充提炼写入对应专项 `README.md`（或 `features/README.md`）的 `<!-- USER_SUPPLEMENTS_START -->` ... `<!-- USER_SUPPLEMENTS_END -->` 受保护区内，并登记到 `features/.manifest.json` 的 `user_supplements`（或 `readme_supplements`）。

---

## 4. 叙事节奏、纵向分层范式与质量硬门禁

### 4.1 先全景定锚，再自底向上拆解
1. **全景定锚（第 2 节，自顶向下）**：先站在用户或外部请求入口视角，自顶向下画出端到端 Mermaid 调用链并给出各层职责速览表，让读者 2 分钟看清功能从哪触发、数据经由哪些层、最终落到哪里。
2. **逐层拆解（第 5 节，默认 `--direction bottom-up`）**：建立心智地图后，默认从最底层的配置与基础设施开始，沿 `L1 → L2 → ... → LN` 自底向上逐层精读源码，让每一层都建立在上一层已经看懂的基座上。
3. **逆向模式（`--direction top-down`）**：当用户以排查线上问题或接口逆向跟踪为目的显式指定 `--direction top-down` 时，第 5 节按 `LN → ... → L1` 从入口层向下拆解，同时保持第 2 节用户视角全景定锚不变。

### 4.2 典型 5 层纵向分层参考（3~6 层按项目实际裁剪）

| 层级 | 典型名称 | 典型承载内容 |
|---|---|---|
| **L1** | 基础设施与配置层 | 环境变量/框架配置开关、加解密工具、通用底层 Client/Model/Prompt 引擎、底层异常 |
| **L2** | 数据/领域模型与契约层 | 业务领域模型、跨模块 DTO/Schema 校验、术语表/状态机与运行时 Prompt 契约 |
| **L3** | 核心服务与框架适配层 | 核心业务服务编排、第三方适配器/Translator 实现、框架扩展基类适配 |
| **L4** | 视图/路由/权限/钩子层 | 管理后台或 API 视图、URL 路由入口、权限校验、框架 Hooks/Signals 挂载 |
| **L5** | 模板与前端交互层 | 模板覆写、静态 JS/CSS 交互增强、公开页面或状态展示组件 |

### 4.3 `HEAD`-Only 锚点与三层隔离
- **Commit 锚点与 Dirty Gate**：`feature` 默认锚定 `HEAD`（支持 `--commit <sha>`，通过 `git rev-parse --verify <sha>` 校验）。若 `git.dirty == true`（目标为 `HEAD` 或未明确豁免），必须触发 Dirty Worktree Gate 暂停确认；忽略未提交改动时严格通过 `git show <commit>:<path>` 读取已提交代码，严禁混入工作区未提交修改。
- **Tier 1 vs Tier 2 划分**：
  - **Tier 1**：本功能核心模块、框架扩展点、核心契约与复杂前端脚本 → 导出完整快照 + 焦点精读。
  - **Tier 2**：轻量辅助模块、异常定义、独立 Prompt 文本、中小型模板或仅承载路由落点的共享文件 → 记入 `explained_files`，在正文按精确路径点名讲解 2~5 句，严禁通配符折叠。
- **三层隔离与反强行合理化**：严格区分【官方文档/推荐】【本项目实际写法】【AI 分析/建议】；发现明显 Bug、安全隐患或违背官方推荐的写法时，必须显式标注 `【潜在 Bug/安全风险】` 或 `【非最佳实践/可改进】`，严禁强行合理化。

---

## 5. 共享文件“源码保真 + 焦点精读”快照规范

当一个源文件同时承载本专项与其他不相关功能（如全局 `settings.py`、`urls.py`、共享 `models.py`、`service.py`、`wagtail_hooks.py`）时，必须遵守“**源码逐字节保真，讲解焦点分明**”原则：

1. **完整导出与逐字节校验**：依然通过 `scripts/export_snapshots.py --commit <target_commit> --out <feature_dir>/snapshots --files ...` 导出**完整源文件**，并在编写完围栏外讲解后运行 `--verify`，保证快照中全部代码围栏按顺序拼接与目标 commit 原文件逐字节一致（禁止人工删减源码片段）。
2. **顶部声明焦点范围**：`## 模块定位与核心组成` 中必须明确写清：
   - 本文件在项目中的整体职责定位（属于共享文件，承载 X/Y/Z 等多条业务能力）；
   - **本专项仅聚焦其中与 `<功能名>` 相关的 A/B 段落，其余非本专项段落标注略读**。
3. **围栏外两类分段标题（落实「总-分-总」与函数级精读）**：
   - **`### 讲解 N｜[本专项核心] <主题>`**：严格按 `references/source-grounding-and-commits.md` 的「模块级总-分-总 + 方案 C 三档函数分级」深讲——先写模块总览，再按函数/方法（或独立配置段）拆出 `#### N.M` 紧贴代码精读（复杂函数用纯文字编号主线 + 阶段拆围栏精读，单块 ≤ 60 行），最后以「**本模块小结**」收束，重点写透所在层级、上下游契约、关键参数与边界。
   - **`### 讲解 N｜[非本专项上下文 · 略读] <主题>`**：仅用 **1~2 句话**交代该代码段服务于哪个其他功能、为什么留在同一文件，并提示读者可跳过略读；不强拆 `####`，且在 `verify_feature.py` 中自动豁免 60 行代码块阈值检查；**严禁**对非本专项逻辑展开长篇大论而喧宾夺主。
4. **文件级收束总结与专属文件**：
   - 无论是共享文件还是专属文件，末尾均须包含 `## 本文件总结`（共享文件聚焦总结本专项依赖的核心段落、契约与边界）；
   - 专属文件按标准 `references/source-grounding-and-commits.md` 三层「总-分-总」与三档函数分级精读（超过 25 行或 2+ 职责块必须分段，单块 ≤ 60 行）。

---

## 6. 专项 `refresh` 的两种升级模式

与时间线 `refresh` 严格锁定历史区间不同，专项路线支持按同 commit 重塑规范，也支持随项目演进升级锚定 commit：

1. **模式 A：原 commit 重塑（默认，不带 `--to`）**
   - 保持 `features/.manifest.json` 中记录的 `commit` 不变，严格基于该 `commit` 的源码重塑内容；
   - 对照最新 `skill_version`（如 `"2.16.0"`）审计差距（是否缺少 9 节结构、第 4 节首次登场实体的「在本项目中解决什么问题」、第 6 节反打包卡片、第 7 节三档阅读深度、快照三层总-分-总与函数级/复杂函数阶段拆解、`## 本文件总结`、代码块前置「功能简介 + 存在必要性」、快照防裸报类名、函数归属就近标注、共享文件 `[本专项核心]` 焦点标记、Tier 2 精确点名或存在断链）；
   - 在 Checkpoint 呈报审计差距并获确认后，升级专项 `README.md` 与 `snapshots/*.md` 围栏外讲解层（传 `--readme-only` 时仅重塑正文，不改快照文件）；
   - 严格保留 `<!-- USER_SUPPLEMENTS_START -->` ... `<!-- USER_SUPPLEMENTS_END -->` 原文内容，更新 `template_version`、`skill_version`、`last_synced_at` 与 `features/README.md`。

2. **模式 B：代码升级模式（带 `--to <commit>` 或 `--to HEAD`）**
   - 先执行 `git diff --name-status -M <old_commit>..<target_commit>`，审计本专项已有 `source_files` 的增删改以及与本功能调用链新关联的新文件/新层级；
   - 在确认 Checkpoint 中清晰呈报文件变更摘要、拟新增或移除的 Tier 1 / Tier 2 文件及分层调整方案，**等待用户确认**；
   - 确认后基于 `<target_commit>` 重新导出全部 Tier 1 快照，更新专项 `README.md`、快照焦点讲解与 `features/.manifest.json` 中的 `commit`、`layers`、`snapshots`、`explained_files`、`template_version`、`last_synced_at`，并严格保留 `USER_SUPPLEMENTS` 受保护区。

---

## 7. 确定性校验门禁（`scripts/verify_feature.py`）

每次生成、补全（`feature add`）或升级（`feature refresh`）专项课后，在完成 `export_snapshots.py --verify` 之后，必须运行：

```bash
python3 <skill_dir>/scripts/verify_feature.py <output_dir>/features/<feature-slug> \
  --manifest <output_dir>/features/.manifest.json \
  --feature <feature-slug> \
  --repo <repo_path>
```
*(脱离 manifest 独立校验时可传 `--tier1 ... --tier2 ... --shared ...`；传入 `--repo` 时自动启用静态基类源码追溯核验函数归属。)*

脚本以纯标准库执行以下 **6 项确定性校验**，任一项不通过均输出结构化 JSON 并返回非零退出码：

1. **Tier 1 快照完整性、总-分-总结构与函数归属**：`snapshots/<rel_path>.md` 存在，代码围栏外同时包含 `## 模块定位与核心组成`、至少一个 `### 讲解` 与文件级收束总结（如 `## 本文件总结`），非略读代码围栏均不超过 60 行（`oversized_code_blocks` 为空），非略读/非续段/非纯 `import` 代码围栏上方均含 `功能简介` 与 `存在必要性`（`missing_block_intros` 为空），快照「涉及的类/模块」无裸报名字（`bare_entity_mentions` 为空），正文首次登场实体卡片均含「在本项目/本专项中解决什么问题」（`missing_entity_project_grounding` 为空），非略读函数/方法零漏标且无 AST/MRO 归属矛盾（`untagged_functions`、`mismatched_function_tags` 为空），且该文件在专项顶层 `.md` 正文中被显式引用。
2. **共享文件焦点标注**：每一个标记为 `shared: true`（或位于 `shared_files` / `--shared`）的 Tier 1 快照，围栏外必须包含 `[本专项核心]` 标记。
3. **Tier 2 精确点名覆盖**：`explained_files` 中的每一个 Tier 2 文件，必须在专项正文按精确相对路径显式出现（禁止静默漏讲或通配符折叠）。
4. **第 7 节阅读深度覆盖**：当 `README.md` 存在 `## 7.` 章节时，所有 Tier 1 快照均须出现在第 7 节，且每行必须带有三档标准阅读深度标签之一（`略读 · 框架样板 / 工具生成`、`精读 · 框架骨架 + 项目定制`、`精读 · 项目手写`）。
5. **受保护区完整性**：`README.md` 必须完整包含 `<!-- USER_SUPPLEMENTS_START -->` 与 `<!-- USER_SUPPLEMENTS_END -->`。
6. **相对路径零断链**：扫描 `<feature_dir>` 下全部 `.md` 文件（排除代码围栏与行内代码），验证所有相对文件/目录 Markdown 链接目标真实存在。
