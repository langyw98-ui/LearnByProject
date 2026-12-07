# 基于项目代码生成教学文档 Skill 设计规范

- **Skill 名称（建议）**：`project-technical-mentor`
- **日期**：2026-12-07
- **状态**：Approved（2026-12-07 用户审核通过）
- **需求来源**：[教学skill需求.txt](file:///home/kgcda/data/projects/Agent/LearnByProject/docs/教学skill需求.txt) 及 2026-12-07 头脑风暴讨论

---

## 1. 意图与背景（Intent & Why）

普通代码库分析工具通常只做“逐文件解释”或生成项目架构说明书，读完后学习者虽然看懂了某个仓库，却依然没有系统掌握背后的框架与工具，无法迁移到其他项目中。

本 Skill 的核心意图是：**以真实项目代码作为学习入口，结合对应版本的官方文档建立正确知识体系，再紧扣项目真实代码（精确到源码位置与 Git Commit）生成符合学习顺序和学习曲线的简洁教学文档。**

随着项目不断迭代，文档不会一次性写死，而是随着项目引入新技术、使用现有技术的新特性、或对已有实现进行优化重构而**增量演进**——不仅教“现在怎么用”，还能借助 Git Commit 演进教“为什么要这样优化、优化思路和原理是什么”。

---

## 2. 目标、非目标与反目标（Goals / Non-Goals / Anti-Goals）

### 2.1 Goals（必须达成）
1. **文档生成优先**：核心产出是结构清晰、符合学习顺序与学习曲线的纯 Markdown 教学文档。
2. **多语言全栈通用**：能够处理真实的多语言混合项目（例如 Django + PostgreSQL + 前端 HTML/CSS/JS/框架 + Docker/配置等），不局限于纯 Python 仓库。
3. **混合文档结构**：提供「项目串联导读 + 学习路线图」与「按技术分册的精简手册」两层结构，兼顾全局协作视角与单技术可迁移性。
4. **按需裁剪与增量演进**：技术手册一开始不求大而全，**只覆盖当前项目实际用到的技术点及其必需的前置知识点**；随着项目代码丰富，逐步增量补全。
5. **强代码关联与 Commit 级优化教学**：
   - 文档中的项目实战引用精确到文件路径、符号/行号与 Git Commit SHA。
   - 增量更新发现已有功能被重构或优化时，结合前后 Commit 变化讲清优化思路、根因与官方建议。
6. **两步确认节奏**：每次首次生成或增量更新，先扫描并给出清单（技术栈 / 变更点 / 学习顺序）供用户确认或裁剪，再动手写文档。
7. **提供显式补充命令（技术补充与提问补充）**：
   - Skill 提供明确的子命令/调用入口，支持用户手动补充遗漏的技术栈或特性（`add`），以及在提出问题后直接触发补充命令（`supplement`），将结合项目代码与官方文档的解答写入对应教学文档，且后续增量更新保护这些内容不被覆盖。
8. **严格的知识真实性**：严格区分“官方文档/推荐实践”、“当前项目实际写法”和“AI 分析建议”；对齐项目实际依赖版本；优先通过 Context7 检索官方文档并在不可用时优雅降级。

### 2.2 Non-Goals（明确不做）
- 不做交互式逐课教学导师、对话式教学状态机。
- 不做考试、测验、练习题、作业批改与学习进度追踪（砍掉 `exercises/`、`LEARNING_PROGRESS.md`）。
- 不生成独立可运行示例工程（`examples/` + `pytest` 自动化验证）、Jupyter Notebook（`notebooks/`）或 MkDocs 站点配置（`mkdocs.yml`）。
- 不为每个框架套用冗长的“12 节百科全书式”模板。

### 2.3 Anti-Goals（即使技术上能跑通也算失败）
- **篇幅注水**：把当前项目根本没用到的框架特性硬塞进手册，破坏简洁性。
- **混淆来源或编造事实**：把项目里的非标准/临时写法描述为“官方最佳实践”，或编造官方文档结论、捏造项目中不存在的代码路径或调用关系。
- **流水账式演进**：把普通业务字段增删、文案修改或微小 bugfix 强行写成“优化教学”，淹没真正有价值的架构/性能/写法优化。
- **破坏用户沉淀**：增量更新时覆盖、删改用户手动补充的技术点或提问沉淀内容。
- **过度工程化**：陷入为每种编程语言编写重型 AST 静态分析器的泥潭。

---

## 3. 约束条件（Constraints）

1. **目标运行环境（用户已定）**：面向 **Codex** 与 **Antigravity (agy)**，采用标准 Agent Skills 目录规范（`skills/project-technical-mentor/` 下的 `SKILL.md` + `references/` + `templates/` + `scripts/`）+ 仓库根目录 `README.md`（提供 Codex / Antigravity 的安装与使用说明），不打包额外的平台专属插件清单。
2. **脚本依赖策略（用户已定）**：不将“零第三方依赖”作为硬约束。优先保持轻量以降低使用门槛，但当第三方库或工具（例如更准确的 YAML/TOML 解析器、代码分析工具等）能**明确提升结果质量**时，允许引入；需明确声明依赖与安装/运行方式（如 `uv` / `pip`），并在环境缺失或非 Git 仓库下保留优雅降级能力。
3. **可选外部文档检索**：Context7 作为优先推荐但**可选**的 MCP 工具接入；未配置或查无结果时降级到联网查阅官方文档，无法核验的内容必须显式标注“未通过官方文档核验”。
4. **中文为主、术语保留英文（我们的默认建议）**：教学正文默认使用中文，代码符号、配置项、专业术语（如 ORM、Middleware、`select_related`）保留英文原名；如目标项目或用户要求英文，可切换。

---

## 4. 架构方案对比与选型（Approaches）

在头脑风暴阶段对比了三种落地方式：

| 方案 | 核心思路 | 优点 | 缺点 / 风险 |
|---|---|---|---|
| **方案 A：纯提示词驱动** | 只有 `SKILL.md` + `references/` + `templates/`，全部扫描与增量比对靠 AI 用文件/git 工具完成 | 零环境依赖、最轻便、天然多语言 | 大型混合项目易漏扫、消耗大量上下文 token，增量范围与用户沉淀保护不稳定 |
| **方案 B：轻脚本辅助 + 强规范工作流（已选）** | 标准 Skill 外加轻量辅助脚本（项目快照 + 清单/Git 增量比对），确定性采集交给脚本，语义理解与写作交给 Agent；标准库优先，允许引入能明确提升质量的第三方依赖 | 兼顾多语言通用、增量更新确定性、Commit 级 diff 追踪与跨环境移植性 | 需维护辅助脚本及可选依赖声明（但支持降级） |
| **方案 C：插件化多语言静态分析引擎** | 为 Python/JS/SQL/Django 等分别写 AST/语法适配器生成特性图谱 | 对已支持框架的静态识别精度最高 | 开发维护成本极高，每遇新语言/前端框架都要补适配器，偏离核心目标 |

**最终选择：方案 B**。原因在于：用户明确需要**多语言全栈通用（如 Django + PostgreSQL + 前端）**、**按需增量补全**、**Commit 级演进优化教学**以及**保护用户补充内容**。方案 B 用轻量辅助脚本稳住“清单采集、版本提取、Git Commit 差异定位与 `.manifest.json` 状态管理”（按需引入能明确提升解析质量的第三方库），同时把“判断项目真正用到了哪些特性、最小前置知识边界、官方文档核验与简洁教学写作”交给 Agent，是性价比和可靠性最高的平衡点。

---

## 5. 详细设计（Detailed Design）

> 注：下文标注 `（用户已定）` 的为讨论中明确拍板的决定；标注 `（默认建议）` 的为基于需求做出的工程设计选择，审阅时可直接调整。

### 5.1 本仓库与 Skill 目录结构（目录定位用户已定，内部拆分为默认建议）

```text
LearnByProject/
├── README.md                                  # 仓库说明 + Codex / Antigravity 安装与使用指引
├── docs/
│   ├── 教学skill需求.txt
│   └── superpowers/specs/
└── skills/
    └── project-technical-mentor/
        ├── SKILL.md                           # Skill 入口：触发场景、4 条工作流编排、质量红线
        ├── references/
        │   ├── teaching-style.md              # 简洁写作规范、学习曲线编排原则、按需裁剪边界
        │   ├── official-docs-policy.md        # Context7 优先检索、版本对齐、来源标注与降级规则
        │   ├── source-grounding-and-commits.md # 源码引用规范、Commit 追溯、有价值优化的判定标准
        │   └── manifest-and-incremental.md    # .manifest.json 结构、增量合并与保护用户沉淀规则
        ├── templates/
        │   ├── readme-guide.md                # 项目串联导读 + 学习路线图模板
        │   ├── resources-index.md             # 官方参考资料与版本基准索引（RESOURCES.md）模板
        │   ├── tech-manual.md                 # 单项技术精简手册模板
        │   └── optimization-note.md           # Commit 优化演进笔记片段模板
        └── scripts/
            ├── scan_repo.py                   # 多语言项目快照与生态清单采集脚本
            └── diff_manifest.py               # .manifest.json 与 Git Commit 差异分析脚本
```

### 5.2 生成的教学文档目录结构（用户已定混合结构，细节为默认建议）

默认输出到目标项目的 `docs/learning/`（支持用户在调用时指定其他输出目录）：

```text
docs/learning/
├── README.md                # 项目串联导读 + 技术栈学习路线图 + 当前同步 Commit 摘要
├── RESOURCES.md             # 已核验的官方文档版本与链接索引（借鉴 Matt Pocock teach，防增量串版）
├── .manifest.json           # 状态清单（Commit、技术版本、覆盖特性、源码映射、用户补充保护索引）
└── tech/
    ├── django.md            # 单项技术精简手册（内容少时单文件）
    ├── postgresql.md
    ├── html-css-frontend.md
    └── ...                  # 当某项技术随项目深入变长（如 >400 行或主题过多）时，按需拆分为 tech/<slug>/README.md + 子主题文件
```

### 5.3 单篇技术精简手册内容结构（默认建议，取代原 12 节模板）

每篇手册以“简洁、符合学习曲线、强关联项目代码”为准则，固定包含 3 个必选块 + 2 个按需块：

```markdown
---
tech: django
version: "5.1.x"
last_synced_commit: "a1b2c3d"
status: active
---

# Django 精简手册

## 1. 定位与最小前置概念
- 它在本项目中承担什么角色、解决什么问题（2~3 句）。
- 仅列出理解**当前项目已用特性**所必需的前置概念（如 MTV / WSGI-ASGI / ORM 基础），不展开未涉及概念。

## 2. 核心机制与官方推荐用法
- 按学习曲线逐一讲清当前项目**实际用到**的特性（例如：Model 定义 → QuerySet 延迟求值 → URL 路由与视图）。
- 给出精简的最小示例与官方推荐实践，标注对应版本与官方文档链接（或未核验标记）。

## 3. 本项目实战对照
- 引用项目真实源码：`path/to/file.py#L12-L45`（基于 commit `a1b2c3d`）。
- 说明项目为什么这样写、与官方推荐用法是否一致、有哪些值得注意的工程取舍。

## 4. 项目演进与优化笔记（按需出现）
- 仅在增量更新捕获到**有教学价值的实现优化/重构**时记录。
- 结构：优化主题 | 变更 Commit（`old_sha -> new_sha`）| 原实现及问题 | 优化后实现 | 背后原理与官方建议。

## 5. 补充与问答沉淀（按需出现，受保护区）
<!-- USER_SUPPLEMENTS_START -->
- 记录用户手动补充的遗漏知识点，以及学习过程中提问后沉淀下来的解答（均结合项目代码与官方文档）。
- 增量更新时严格保留此区块内容，禁止覆盖或删改。
<!-- USER_SUPPLEMENTS_END -->
```

### 5.4 `.manifest.json` 核心状态契约（默认建议）

`.manifest.json` 是支撑“按需增量补全 + Commit 级优化追踪 + 保护用户补充”的唯一事实来源，核心字段如下：

```json
{
  "schema_version": 1,
  "output_dir": "docs/learning",
  "repo_root": ".",
  "git_enabled": true,
  "last_commit": "a1b2c3d4e5f6...",
  "last_synced_at": "2026-12-07T19:40:00+08:00",
  "learning_order": ["postgresql", "django", "frontend"],
  "excluded_technologies": ["html-basics"],
  "technologies": {
    "django": {
      "display_name": "Django",
      "version": "5.1.2",
      "doc_path": "tech/django.md",
      "origin": "detected",
      "covered_topics": [
        {
          "id": "orm-models-basic",
          "title": "Model 定义与基础查询",
          "source_refs": ["apps/blog/models.py", "apps/blog/views.py"],
          "introduced_commit": "9f8e7d6",
          "last_updated_commit": "a1b2c3d"
        }
      ],
      "optimizations": [
        {
          "id": "opt-n-plus-1",
          "title": "用 select_related 消除文章列表 N+1 查询",
          "from_commit": "9f8e7d6",
          "to_commit": "a1b2c3d",
          "source_refs": ["apps/blog/views.py"]
        }
      ],
      "user_supplements": [
        {
          "id": "qa-select-vs-prefetch",
          "type": "qa",
          "title": "select_related 与 prefetch_related 的区别与选型",
          "added_at": "2026-12-07T20:10:00+08:00"
        }
      ]
    }
  }
}
```

- `excluded_technologies`：记录用户在两步确认时主动划掉的技术（如已掌握的基础技术），下次增量更新不再重复骚扰，除非用户主动要求补充。
- `origin`：`detected`（自动扫描识别）或 `user_added`（用户手动补充的遗漏技术）。
- `covered_topics` & `source_refs`：把每个已讲知识点与项目源码路径及 Commit 绑定，便于 `diff_manifest.py` 判断某次代码改动影响了哪些已有知识点。

### 5.5 四条核心工作流与显式命令入口（用户已定核心行为）

为避免歧义，Skill 对外提供 **4 个清晰的显式命令/模式入口**（在 Codex / Antigravity 中既可通过子命令参数调用，也可通过对应自然语言意图触发）：

| 命令 / 模式 | 典型调用方式 | 核心作用 |
|---|---|---|
| `init` | 初始化生成教学文档 | 首次扫描仓库，经两步确认后生成整套基础教学文档与 `.manifest.json` |
| `update` | 增量更新教学文档 | 对比 `last_commit..HEAD`，经两步确认后补全新技术/新特性与 Commit 优化演进笔记 |
| `add` | `add <技术栈或特性>` | 补充自动扫描遗漏的技术栈或某项技术下遗漏的特性 |
| `supplement` | `supplement <具体问题>` 或在提问后触发 `supplement` | 针对用户提出的问题，结合项目源码与官方文档给出精炼解答，并**直接补充写入**对应教学文档的受保护区 |

#### 工作流 1：`init`（首次初始化生成）
1. **快照扫描与工作区检查**：运行 `scripts/scan_repo.py`，采集多语言生态清单（`pyproject.toml`/`requirements*.txt`/`uv.lock`/`poetry.lock`/`package.json`/`docker-compose.yml`/`Dockerfile`/`go.mod`/`Cargo.toml` 等）、目录与扩展名分布、框架特征线索（如 Django `manage.py`/`settings.py`、SQL/数据库配置、前端模板/构建配置）及当前 Git 状态。
   - **未提交改动处理（用户已定）**：在 Git 仓库中严格以已提交的 `HEAD` 为准。若检测到工作区有未提交改动（staged/unstaged），先暂停并提示用户“建议先 `git commit` 再生成，或确认忽略未提交改动仅基于当前 `HEAD` 生成”；绝不将未提交的临时代码写入教学文档。
2. **代码核实**：Agent 基于 `HEAD` 抽检入口文件与核心源码，过滤掉“依赖里声明了但项目未实际使用”的包，识别真实用到的核心特性与版本号。
3. **两步确认（Checkpoint）**：向用户展示：
   - 识别出的技术栈与版本清单
   - 建议的学习顺序（基于前置依赖关系，如先数据库概念再 ORM、先框架核心再扩展）
   - 每项技术本次**仅拟覆盖的项目已用特性**
   用户可删减不需要的技术、调整顺序、或立刻补充遗漏项。
4. **官方文档核验与文档生成**：对确认后的技术，优先调用 Context7（不可用则降级）核验对应版本官方文档，生成 `README.md`（串联导读 + 路线图）和 `tech/<slug>.md`，并写入 `.manifest.json`（`last_commit` 记录为当前 `HEAD`）。

#### 工作流 2：`update`（增量更新与优化演进）
1. **差异分析与工作区检查**：运行 `scripts/diff_manifest.py`，严格对比 `.manifest.json` 的 `last_commit` 与当前 `HEAD`（若检测到工作区存在未提交改动，同样先提示用户建议先提交，或确认忽略未提交改动仅基于 `last_commit..HEAD` 更新；若非 Git 仓库则降级为文件清单与内容哈希比对），输出：
   - 新增/变更的依赖清单文件
   - 变更源码文件及其命中的已有 `covered_topics`
   - `last_commit..HEAD` 区间内的 commit 列表与 diff 摘要
2. **语义归类**：Agent 阅读相关 diff，将有教学价值的变更归为三类：
   - **新增技术栈**（如新引入了 Redis / Celery / Tailwind）
   - **已有技术的新特性**（如 Django 项目新用上了自定义 Middleware 或 Signals）
   - **已有实现的优化/重构**（如优化 SQL 查询、加索引、改异步、改进前端加载或拆分组件）
   同时过滤掉无教学价值的纯业务文案/字段增删/小修补，避免流水账。
3. **两步确认（Checkpoint）**：向用户呈现本次增量更新提案（新增哪些、补全哪些、拟新增哪几条优化演进笔记），确认后执行。
4. **增量写入与保护**：
   - 仅更新受影响的章节与 `README.md` 路线图；更新引用处的 Commit SHA 与行号。
   - **严格保留** `<!-- USER_SUPPLEMENTS_START --> ... <!-- USER_SUPPLEMENTS_END -->` 区块及用户手动补充条目。
   - 更新 `.manifest.json` 的 `last_commit` 和相关记录。

#### 工作流 3：`add`（遗漏技术/特性补充命令）
1. 用户显式调用 `add <技术或特性>`（如“补充 PostgreSQL 索引”或“把项目里的 HTMX 补进去”）。
2. Agent 定位项目中该技术的真实源码、配置与版本，结合官方文档生成新手册或向现有手册增量补全。
3. 同步更新 `README.md` 学习路线图，并在 `.manifest.json` 中记录 `origin: "user_added"`（若原在 `excluded_technologies` 中则移除）。

#### 工作流 4：`supplement`（用户提问补充命令）
支持两种显式调用方式：
- **带问题直接调用**：用户直接调用 `supplement <具体问题>`（例如“为什么项目这里用了 `prefetch_related` 而不是 `select_related`？”）。
- **承接对话调用**：用户先正常提问讨论完之后，显式调用 `supplement`（如“把刚才的问答补充进文档”），由 Skill 提炼当前对话中的核心结论。

执行步骤：
1. Agent 结合**项目对应源码（标注文件路径与当前 `HEAD` Commit）**与**对应版本官方文档**整理出简洁、结构化的知识点条目。
2. 自动定位归属的 `tech/<slug>.md`（跨技术/架构类问题则写入 `README.md` 的补充区；若对应技术手册尚不存在则提示并新建）。
3. 将条目追加写入目标文档的「5. 补充与问答沉淀」受保护区块（`USER_SUPPLEMENTS_START/END`），并在 `.manifest.json` 的 `user_supplements` 中登记保护，最后告知用户写入位置与摘要。

### 5.6 质量控制与防幻觉规则（用户已定核心原则）

1. **三层来源隔离**：文档中明确区分【官方定义/推荐】、【本项目实际写法】与【AI 分析/改进建议】，不得把项目写法冒充为官方最佳实践。
2. **双版本一致性**：同时对齐**第三方依赖版本**（如 Django 5.1 / PostgreSQL 16）与**项目 Git Commit 版本**。
3. **源码可追溯**：引用项目代码必须给出真实文件路径、函数/类名或行号区间、以及所依据的 Commit 短 hash；禁止凭空补全或编造调用链。
4. **优化演进筛选门槛（默认建议）**：只有同时满足“代码实现方式发生实质改进（性能、可维护性、安全性、符合官方最佳实践）”和“具备可迁移的技术知识点”的变更，才写入「项目演进与优化笔记」。

### 5.7 辅助脚本契约与降级策略（默认建议）

1. **`scripts/scan_repo.py <repo_path> [--output-dir docs/learning]`**
   - 输出标准 JSON 到 stdout：包含 `git`（是否 git 仓库、当前 HEAD SHA、分支、工作区是否 dirty）、`manifests`（识别到的生态清单文件路径与解析出的包名+版本约束）、`languages_by_ext`（按扩展名统计的文件数与示例路径）、`framework_hints`（常见配置文件/目录线索，如 `manage.py`、`settings.py`、`alembic.ini`、`migrations/`、`templates/`、`docker-compose.yml` 等）。
2. **`scripts/diff_manifest.py <repo_path> --manifest <path/to/.manifest.json>`**
   - 输出标准 JSON 到 stdout：包含 `mode`（`git` 或 `fallback_hash`）、`from_commit`、`to_commit`、`commits`（区间内提交列表：sha、subject、files）、`changed_manifests`、`changed_files_by_tech`（按 `.manifest.json` 中 `source_refs` 匹配出受影响的已有技术与知识点）、`unmapped_changed_files`（未命中已有技术的变更文件，供 Agent 判断是否引入新技术/新特性）。
3. **优雅降级**：
   - 若宿主环境没有 `python3`：Skill 指示 Agent 直接用自带文件搜索与 `git log`/`git diff` 命令执行等价流程。
   - 若目标项目未初始化 Git：`.manifest.json` 标记 `git_enabled: false`，退化为基于关键文件路径与 SHA-256 哈希做增量变更检测（此时跳过 Commit 级前后优化对比，并在文档中注明无 Commit 版本号）。

---

## 6. 留给实现者决定的事项（Left to the Builder）

以下细节不影响产品形态与用户体验，交由后续实施计划与实现阶段自行决定：
- `scan_repo.py` 对各生态清单的具体解析实现细节（如兼容 Python 3.8~3.13 的 TOML 轻量解析方式、lockfile 裁剪策略以防输出过大）。
- `SKILL.md` 与 `references/*.md` 的具体字数拆分与渐进式加载组织方式（确保不撑爆 Agent 上下文窗口）。
- 单篇技术手册超过合理长度时，自动拆分为 `tech/<slug>/` 子目录的具体拆分阈值与迁移提示逻辑。
- 脚本的自动化单元测试结构、测试夹具（fixture repos）及回归验证方式。
