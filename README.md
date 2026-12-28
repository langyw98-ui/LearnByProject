# LearnByProject — `project-technical-mentor` Agent Skill

一个面向 **Codex** 与 **Antigravity (agy)** 的标准 Agent Skill：以真实多语言项目源码与 Git 提交为驱动，结合对应版本官方文档，提供**两条完全平行的学习路线**：
1. **时间线课程路线（`lessons/`）**：以 Git 提交阶段为驱动，按「一课一阶段（独立文件夹 + 只读源码快照）」从 0 到 1 增量演进；
2. **功能纵向专项路线（`features/`）**：不依赖 `init`，随时基于最新 `HEAD` 或任意 `--commit` 按单个业务功能从底层到最上层纵向全栈切片，共享文件源码保真并聚焦精读。

> 设计演进与版本决策记录详见 [skills/project-technical-mentor/CHANGELOG.md](./skills/project-technical-mentor/CHANGELOG.md)。

## 两条平行学习路线对比

| 对比维度 | 时间线课程路线（Timeline Track） | 功能纵向专项路线（Feature Vertical Track） |
|---|---|---|
| **核心驱动** | Git 提交阶段横向演进（`from_commit..to_commit`） | 单个业务功能纵向全栈切片（`L1 → LN`） |
| **适用场景** | 跟随项目从 0 到 1 迭代理解架构演化与阶段取舍 | 随时基于成熟代码库搞懂某个具体功能如何端到端落地 |
| **锚定基准** | 首次 `init` 锚定 `HEAD`，`lesson` 推进 `last_commit..HEAD`（或 `--to`） | 随时独立运行，默认锚定 `HEAD`，支持 `--commit <sha>` |
| **输出目录** | `docs/learning/lessons/NN-<stage-slug>/` + `.manifest.json` | `docs/learning/features/<feature-slug>/` + `features/.manifest.json` |
| **典型入口** | `init` → `lesson` / `next` | `feature <功能主题>`（无需先执行 `init`） |

> 两条路线共享 `docs/learning/RESOURCES.md` 官方文档索引，正文与元数据完全隔离、互不引用。

## 核心特性

- **双轨自由切换 + 先全景定锚再自底向上**：时间线课程聚焦阶段演进；功能专项先用用户视角端到端全景定锚，再默认按 `--direction bottom-up`（可选 `--direction top-down`）逐层精读。
- **项目目标驱动 + 选型原因（Why）优先**：讲清「为了完成什么目标」「为什么选用这些技术/特性、解决什么痛点」，跨技术串联端到端实现脉络。
- **本地 Markdown 自足 + 实体项目问题绑定 + 框架扩展点透明化 + 三层「总-分-总」快照精读与函数归属就近标注**：无需跳转外部文档即可读懂首次登场组件基本用法及「在本项目中解决什么问题」、端到端链路、框架扩展点与触发机制与代码细节；快照在代码围栏外按「文件级总-分-总 → 模块级总-分-总（按函数/配置段贴近代码拆解）→ 复杂函数纯文字主线分阶段精读」组织（非略读单块 ≤ 60 行、末尾必含 `## 本文件总结`），并就近标注 `[框架覆写]` / `[框架约定]` / `[框架钩子/入口]` / `[自定义]` 归属（纯自定义模块可顶部声明豁免）以及每个代码块的「功能简介 + 存在必要性」；专项线中的共享文件在保留完整源码的同时用 `[本专项核心]` 与 `[非本专项上下文 · 略读]` 突出焦点。
- **双轨独立全覆盖与自动化校验门禁**：时间线聚焦实机部署/构建/运维范围（Tier 1 快照 + Tier 2 正文逐文件点名 + `[A]/[M]/[R]/[D]` 闭环），由 `export_snapshots.py --verify` 与 `scripts/verify_lesson.py` 校验；专项线聚焦功能纵向切片，由 `export_snapshots.py --verify` 与 `scripts/verify_feature.py` 校验（含共享文件 `[本专项核心]` 焦点标注、Tier 2 点名、第 7 节三档阅读深度与相对路径零断链）。
- **官方文档版本对齐 + 三层来源隔离与反强行合理化**：严格区分【官方文档/推荐】、【本项目实际写法】与【AI 分析/建议】，优先通过 Context7 MCP 核验，不可用时自动降级并显式标注；发现明显 Bug、安全隐患或非最佳实践时在 Checkpoint 前置提示，并在文档中显式标注 `【潜在 Bug/安全风险】` 或 `【非最佳实践/可改进】`，绝不强行洗白。
- **双轨防呆路由 + 用户沉淀保护**：`add`、`supplement`、`refresh` 支持对称别名与显式作用域，双轨并存有歧义时单句确认、严禁盲猜写串；所有课程与总导读均保留 `<!-- USER_SUPPLEMENTS_START --> ... <!-- USER_SUPPLEMENTS_END -->` 受保护区。

## 生成的教学文档结构预览

默认输出到目标项目的 `docs/learning/`（可在调用时通过 `--output-dir` 自定义）：

```text
docs/learning/
├── RESOURCES.md                                  # 双轨共享：已核验的官方文档版本与链接索引
├── README.md                                     # [时间线] 总导读（课程目录 + 技术维度索引 + 跨课沉淀）
├── .manifest.json                                # [时间线] 状态清单（Schema v2）
├── lessons/                                      # [时间线] 按 Git 提交阶段组织的课程
│   ├── 01-m0-skeleton-and-deployment/
│   │   ├── README.md
│   │   └── snapshots/
│   │       ├── config/settings.py.md
│   │       └── compose.yaml.md
│   └── 02-article-models-and-listing/
│       ├── README.md
│       └── snapshots/
└── features/                                     # [专项线] 平行独立的功能纵向专项课程（无需 init）
    ├── README.md                                 # 专项总导读（专项目录 + 技术与层级索引 + 跨专项沉淀）
    ├── .manifest.json                            # 专项线独立状态清单（Schema v1）
    └── article-llm-translation/
        ├── README.md                             # 9 节纵向专项正文（可按层拆分）
        └── snapshots/                            # 锚定 commit 的完整只读快照（共享文件标注 [本专项核心]）
            ├── config/settings.py.md
            └── articles/llm/service.py.md
```

## 安装与使用（Codex & Antigravity）

本仓库中的 Skill 位于 `skills/project-technical-mentor/`。

### 1. Codex 安装方式

可安装到用户全局目录（所有项目可用）或目标仓库本地目录：

```bash
# 全局安装（推荐）
mkdir -p ~/.codex/skills
cp -r skills/project-technical-mentor ~/.codex/skills/project-technical-mentor
# 或使用软链接便于同步更新：
# ln -s /path/to/LearnByProject/skills/project-technical-mentor ~/.codex/skills/project-technical-mentor

# 或仅安装到单个目标仓库
mkdir -p <target-repo>/.codex/skills
cp -r skills/project-technical-mentor <target-repo>/.codex/skills/project-technical-mentor
```

安装后，在目标项目中直接向 Codex 发起指令（例如 `$project-technical-mentor init` 或自然语言触发）。

### 2. Antigravity (agy) 安装方式

可安装到用户全局目录或工作区本地目录：

```bash
# 全局安装（推荐，适用于本机所有工作区）
mkdir -p ~/.gemini/config/skills
ln -sfn /path/to/LearnByProject/skills/project-technical-mentor ~/.gemini/config/skills/project-technical-mentor
# 或直接复制：
# cp -r skills/project-technical-mentor ~/.gemini/config/skills/project-technical-mentor

# 或仅安装到单个工作区
mkdir -p <target-repo>/.agents/skills
cp -r skills/project-technical-mentor <target-repo>/.agents/skills/project-technical-mentor
```

安装后，在目标项目中通过 Antigravity (agy) 直接调用 `project-technical-mentor` 即可。

### 3. 可选依赖与 Context7 MCP 配置

- **Python 辅助脚本**：`scripts/scan_repo.py`、`scripts/diff_manifest.py`、`scripts/export_snapshots.py`、`scripts/symbol_provenance.py`、`scripts/verify_lesson.py` 与 `scripts/verify_feature.py` 默认使用 Python 3.11+ 标准库即可运行；若需更准确解析 `docker-compose.yml`，可通过 `uv run --with pyyaml` 或 `pip install pyyaml` 启用 PyYAML。若环境无 `python3`，Skill 会自动降级为 Agent 直接检查清单与执行 `git` 命令。
- **快照校验与共享文件焦点精读**：先按目标 commit 导出原文件，再在代码围栏外补讲解（专项线共享文件须标注 `[本专项核心]` 与 `[非本专项上下文 · 略读]`）；使用相同的 `--commit`、`--out`、`--files` 参数加 `--verify` 校验逐字节保真，再运行 `verify_lesson.py`（时间线）或 `verify_feature.py`（专项线）做覆盖度与零断链校验。原文件没有末尾换行或不是 UTF-8 时，脚本会明确跳过并报告原因。
- **Context7 MCP（可选但推荐）**：在 Codex 或 Antigravity 中配置 Context7 MCP 后，Skill 会自动优先通过 Context7 检索与项目依赖版本对齐的官方文档，并在 `docs/learning/RESOURCES.md` 中记录版本号与文档 ID；未配置时自动降级为查阅官方 Web 文档或显式标注 `【未通过官方文档核验】`。

## 命令与用法速查（全部 7 条核心命令）

| 命令 | 适用路线 | 对称别名与示例指令 | 说明 |
|---|---|---|---|
| `init` | 时间线 | `init` / `init --output-dir docs/study` | 扫描 `HEAD` 代码、目录全景与依赖，经两步确认后生成时间线总导读、`RESOURCES.md`、第 1 课（含源码快照）与 `.manifest.json` |
| `lesson`（别名 `next`） | 时间线 | `lesson` / `next` / `lesson --to <commit>` | 默认对比 `last_commit..HEAD`，经两步确认后跳过已讲基础，针对新目标、文件变化、新技术与新代码生成下一课与独立快照 |
| `feature` | **专项线** | `feature 文章翻译功能` / `feature 文章翻译 --commit <sha> --direction bottom-up` | 无需 `init`，锚定 `HEAD` 或 `--commit` 先全景定锚再逐层拆解功能切片，经两步确认后生成 `features/<slug>/` 与焦点精读快照 |
| `add` | 双轨 | 时间线：`add [--lesson 01] <主题>`（别名 `lesson add 01 <主题>`）<br>专项线：`add --feature <slug> <主题>`（别名 `feature add <slug> <主题>`） | 向指定时间线课次或功能专项补漏遗漏技术/文件，并按该课或该专项的锚定 commit 补采快照 |
| `supplement` | 双轨 | 时间线：`supplement [--lesson 01 \| --global] [<问题>]`（别名 `lesson supplement ...`）<br>专项线：`supplement --feature <slug> \| --feature-global [<问题>]`（别名 `feature supplement ...`） | 结合源码快照与官方文档沉淀问答条目，写入对应 `USER_SUPPLEMENTS` 受保护区 |
| `refresh` | 双轨 | 时间线：`refresh --lesson 01 \| --all [--readme-only]`（别名 `lesson refresh ...`）<br>专项线：`refresh --feature <slug> \| --all-features [--to <commit>] [--readme-only]`（别名 `feature refresh ...`） | 对照最新 Skill 能力清单审计差距并重塑正文与快照讲解层；专项线额外支持 `--to <commit>` 升级到新提交并重导快照 |
| `help` | **全局** | `help` / `help feature` / `help timeline` / `help <command>` | 只读、零副作用，即时输出双轨说明、全部命令与参数速查、防呆路由规则及调用示例 |

### 常用参数速查

| 参数 | 适用命令 | 说明 |
|---|---|---|
| `--commit <sha>` | `feature` | 为功能专项指定锚定的 Git Commit（默认 `HEAD`） |
| `--direction bottom-up\|top-down` | `feature` | 控制第 5 节逐层源码拆解方向：默认先全景定锚再 `bottom-up` 自底向上；排障逆向追踪可用 `top-down` |
| `--feature <slug>` / `--feature-global` / `--all-features` | `add`、`supplement`、`refresh` | 显式将操作路由到功能专项线（指定某专项、`features/README.md` 或全部专项） |
| `--lesson <id>` / `--global` / `--all` | `add`、`supplement`、`refresh` | 显式将操作路由到时间线课程（指定某课、根 `README.md` 或全部课次） |
| `--to <commit>` | `lesson`、`feature refresh` | 时间线推进至指定提交；专项线 `refresh` 将既有专项课代码锚点升级到目标提交并重导快照 |
| `--output-dir <dir>` | 全局命令 | 自定义教学文档输出目录（默认 `docs/learning/`） |
| `--readme-only` | `refresh` | 仅重塑课程 `README.md` 正文，跳过快照讲解层更新 |

### 双轨防呆路由说明

- **显式作用域优先**：使用 `--feature` / `--feature-global` / `--all-features` 或 `feature add|supplement|refresh` 前缀固定写入 `features/`；使用 `--lesson` / `--global` / `--all` 或 `lesson add|supplement|refresh` 前缀固定写入 `lessons/`。
- **单轨存在自动路由**：仅初始化了其中一条路线时，无参命令会自动路由到唯一存在的路线并告知实际写入路径。
- **双轨并存歧义确认**：同时存在时间线与专项线且未指定作用域时，若存在跨线歧义（如共享文件同属两线），Skill 会先用一句话向用户确认目标路线，严禁盲猜写串。

## 仓库目录结构

```text
LearnByProject/
├── README.md
├── skills/
│   └── project-technical-mentor/
│       ├── SKILL.md
│       ├── CHANGELOG.md
│       ├── references/
│       ├── templates/
│       └── scripts/
└── tests/
```

## 运行测试

```bash
uv run --with pytest --with pyyaml pytest tests/ -v
```
