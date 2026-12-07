# LearnByProject — `project-technical-mentor` Agent Skill

一个面向 **Codex** 与 **Antigravity (agy)** 的标准 Agent Skill：以真实多语言项目源码与 Git Commit 历史为入口，结合对应版本官方文档，生成并增量维护简洁、按学习曲线编排的纯 Markdown 教学文档。

## 核心特性

- **项目实战驱动 + 官方文档对齐**：严格区分【官方文档/推荐】、【本项目实际写法】与【AI 分析/建议】，按项目实际依赖版本核验（优先 Context7 MCP，不可用时自动降级并显式标注）。
- **混合文档结构**：兼顾全局串联导读（`README.md` + 学习路线图）与单项技术精简手册（`tech/<slug>.md`），只讲当前项目实际用到的特性与最小前置知识，绝不注水。
- **Commit 级增量演进**：通过 `.manifest.json` 与轻量扫描/差异脚本追踪 `last_commit..HEAD`，增量补全新技术/新特性，并提炼有教学价值的架构与性能优化笔记。
- **用户沉淀保护**：通过 `<!-- USER_SUPPLEMENTS_START --> ... <!-- USER_SUPPLEMENTS_END -->` 与 `.manifest.json` 保护用户手动补充的技术点与提问问答，增量更新绝不覆盖。

## 生成的教学文档结构预览

默认输出到目标项目的 `docs/learning/`（可在调用时通过 `--output-dir` 自定义）：

```text
docs/learning/
├── README.md                # 项目串联导读 + 学习路线图 + 当前同步 Commit 摘要
├── RESOURCES.md             # 已核验的官方文档版本与链接索引
├── .manifest.json           # 状态清单（Commit、技术版本、覆盖特性、源码映射、用户沉淀保护）
└── tech/
    ├── postgresql.md        # 单项技术精简手册（内容变长时按需拆分为 tech/<slug>/ 子目录）
    ├── django.md
    └── html-css-frontend.md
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
# 全局安装（推荐）
mkdir -p ~/.gemini/antigravity/skills
cp -r skills/project-technical-mentor ~/.gemini/antigravity/skills/project-technical-mentor
# 或使用软链接：
# ln -s /path/to/LearnByProject/skills/project-technical-mentor ~/.gemini/antigravity/skills/project-technical-mentor

# 或仅安装到单个工作区
mkdir -p <target-repo>/.agent/skills
cp -r skills/project-technical-mentor <target-repo>/.agent/skills/project-technical-mentor
```

安装后，在目标项目中通过 Antigravity (agy) 直接调用 `project-technical-mentor` 即可。

### 3. 可选依赖与 Context7 MCP 配置

- **Python 辅助脚本**：`scripts/scan_repo.py` 与 `scripts/diff_manifest.py` 默认使用 Python 3.11+ 标准库即可运行；若需更准确解析 `docker-compose.yml`，可通过 `uv run --with pyyaml` 或 `pip install pyyaml` 启用 PyYAML。若环境无 `python3`，Skill 会自动降级为 Agent 直接检查清单与执行 `git` 命令。
- **Context7 MCP（可选但推荐）**：在 Codex 或 Antigravity 中配置 Context7 MCP 后，Skill 会自动优先通过 Context7 检索与项目依赖版本对齐的官方文档，并在 `docs/learning/RESOURCES.md` 中记录版本号与文档 ID；未配置时自动降级为查阅官方 Web 文档或显式标注 `【未通过官方文档核验】`。

## 四条核心命令用法示例

| 命令 | 示例指令 | 说明 |
|---|---|---|
| `init` | `使用 project-technical-mentor 执行 init，为当前项目生成教学文档` | 扫描 `HEAD` 代码与依赖，经两步确认后生成 `docs/learning/` 整套文档与 `.manifest.json` |
| `update` | `使用 project-technical-mentor 执行 update，同步最新提交到教学文档` | 对比 `last_commit..HEAD`，经两步确认后补全新技术/新特性与 Commit 优化演进笔记 |
| `add` | `使用 project-technical-mentor 执行 add PostgreSQL 复合索引` | 补充扫描遗漏的技术栈或特性，更新路线图并登记 `origin: "user_added"` |
| `supplement` | `使用 project-technical-mentor 执行 supplement 为什么这里用 prefetch_related 而不是 select_related？` 或对话后执行 `supplement` | 结合当前 `HEAD` 源码与官方文档沉淀问答条目到受保护区，后续 `update` 严格保留 |

## 仓库目录结构

```text
LearnByProject/
├── README.md
├── skills/
│   └── project-technical-mentor/
│       ├── SKILL.md
│       ├── references/
│       ├── templates/
│       └── scripts/
└── tests/
```

## 运行测试

```bash
uv run --with pytest --with pyyaml pytest tests/ -v
```
