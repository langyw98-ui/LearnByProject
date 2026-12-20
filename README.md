# LearnByProject — `project-technical-mentor` Agent Skill

一个面向 **Codex** 与 **Antigravity (agy)** 的标准 Agent Skill：以真实多语言项目源码与 Git 提交阶段为驱动，结合对应版本官方文档，按**「一课一阶段（独立文件夹 + 只读源码快照）」**生成并增量演进项目实战教学文档。

> 设计演进与版本决策记录详见 [skills/project-technical-mentor/CHANGELOG.md](./skills/project-technical-mentor/CHANGELOG.md)。

## 核心特性

- **项目目标驱动 + 选型原因（Why）优先**：每课围绕一个项目提交阶段展开，先讲清「本阶段要达成什么目标」「为什么选用这些技术/特性、解决什么痛点」，再跨技术串联整体实现脉络，最后深入新代码细节。
- **本地 Markdown 自足 + 框架扩展点透明化 + 快照就地讲解**：一课的 README 依次讲目标、项目目录结构与本阶段文件变化、必需概念、端到端链路、框架扩展点与触发机制、关键取舍和快照阅读顺序；快照在关键代码围栏外解释其作用、框架固定插槽归属与参数。官方链接用于核验与延伸阅读，不作为理解本课的前提。
- **一课一文件夹 + 只读源码快照 + 实机部署/构建/运维全覆盖校验**：每课独立存放在 `lessons/NN-<slug>/`，聚焦实机部署、构建（含锁文件契约）与线上运维文件，按 Tier 1（独立分段快照精读）与 Tier 2（正文逐文件要点讲解）全覆盖并默认过滤测试/CI/过程文档。讲解后同时运行 `export_snapshots.py --verify`（校验源码逐字节保真）与 `verify_lesson.py`（校验 Tier 1/Tier 2 覆盖度与相对路径零断链）。
- **增量演进 + 跨课去重**：默认按 `last_commit..HEAD`（可选 `--to <commit>`）生成下一课，通过 `.manifest.json` 追踪已讲技术与知识点，前课已讲基础不重复科普，只聚焦新技术、新特性与新代码。
- **官方文档版本对齐 + 三层来源隔离与反强行合理化**：严格区分【官方文档/推荐】、【本项目实际写法】与【AI 分析/建议】，优先通过 Context7 MCP 核验，不可用时自动降级并显式标注；发现明显 Bug、安全隐患或非最佳实践时在 Checkpoint 前置提示，并在文档中显式标注 `【潜在 Bug/安全风险】` 或 `【非最佳实践/可改进】`，绝不强行洗白。
- **双重视角查阅 + 用户沉淀保护**：`README.md` 同时提供「课程目录（按阶段）」与「技术维度知识索引（按技术栈跳转）」；所有课程与总导读均保留 `<!-- USER_SUPPLEMENTS_START --> ... <!-- USER_SUPPLEMENTS_END -->` 受保护区。

## 生成的教学文档结构预览

默认输出到目标项目的 `docs/learning/`（可在调用时通过 `--output-dir` 自定义）：

```text
docs/learning/
├── README.md                                  # 项目总览 + 课程目录 + 技术维度跳转索引 + 跨课问答沉淀
├── RESOURCES.md                               # 已核验的官方文档版本与链接索引
├── .manifest.json                             # 状态清单（Schema v2：课次、Commit 区间、已讲知识点、快照索引）
└── lessons/
    ├── 01-m0-skeleton-and-deployment/
    │   ├── README.md                          # 第 1 课教学正文
    │   └── snapshots/                         # 第 1 课核心源码及围栏外的就地讲解
    │       ├── config/settings.py.md
    │       ├── home/models.py.md
    │       └── compose.yaml.md
    └── 02-article-models-and-listing/
        ├── README.md                          # 第 2 课教学正文（仅讲新目标、新技术/新特性与新代码）
        └── snapshots/                         # 第 2 课新增/改动核心源码快照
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

- **Python 辅助脚本**：`scripts/scan_repo.py`、`scripts/diff_manifest.py`、`scripts/export_snapshots.py` 与 `scripts/verify_lesson.py` 默认使用 Python 3.11+ 标准库即可运行；若需更准确解析 `docker-compose.yml`，可通过 `uv run --with pyyaml` 或 `pip install pyyaml` 启用 PyYAML。若环境无 `python3`，Skill 会自动降级为 Agent 直接检查清单与执行 `git` 命令。
- **快照校验**：先按目标 commit 导出原文件，再在代码围栏外补讲解；使用相同的 `--commit`、`--out`、`--files` 参数加 `--verify` 校验。原文件没有末尾换行或不是 UTF-8 时，脚本会明确跳过并报告原因。
- **Context7 MCP（可选但推荐）**：在 Codex 或 Antigravity 中配置 Context7 MCP 后，Skill 会自动优先通过 Context7 检索与项目依赖版本对齐的官方文档，并在 `docs/learning/RESOURCES.md` 中记录版本号与文档 ID；未配置时自动降级为查阅官方 Web 文档或显式标注 `【未通过官方文档核验】`。

## 五条核心命令用法示例

| 命令 | 示例指令 | 说明 |
|---|---|---|
| `init` | `使用 project-technical-mentor 执行 init，为当前项目生成第 1 课教学文档` | 扫描 `HEAD` 代码、目录全景与依赖，经两步确认后生成总导读、`RESOURCES.md`、第 1 课（含源码快照）与 `.manifest.json` |
| `lesson`（别名 `next`） | `使用 project-technical-mentor 执行 lesson` 或 `lesson --to <commit>` | 默认对比 `last_commit..HEAD`，经两步确认后跳过已讲基础，针对新目标、文件变化、新技术与新代码生成下一课与独立快照 |
| `add` | `使用 project-technical-mentor 执行 add PostgreSQL 复合索引` 或 `add --lesson 01 Nginx 代理头` | 补漏遗漏技术或代码点，按 commit 区间自动归位（或显式指定课次）并按该课 commit 补采快照 |
| `supplement` | `使用 project-technical-mentor 执行 supplement 为什么这里用 prefetch_related？` 或对话后执行 `supplement` | 结合源码快照与官方文档沉淀问答条目，自动定位对应课程（或全局 `README.md`）写入受保护区 |
| `refresh` | `使用 project-technical-mentor 执行 refresh --all` 或 `refresh --lesson 01`（可选 `--readme-only`） | 对照最新 Skill 能力清单审计已有课程差距，按历史 commit 区间重塑升级 `README.md` 与快照讲解层（允许破坏式结构重组，以最终课程效果为目标），严守历史锚点、源码 `--verify` 保真与受保护区 |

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
