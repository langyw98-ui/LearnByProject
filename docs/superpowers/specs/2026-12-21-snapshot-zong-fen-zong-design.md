# Design Spec: 代码快照与课程模块「总-分-总」结构化精读升级（v2.13.0）

- **日期**：2026-12-21
- **适用范围**：`skills/project-technical-mentor`（时间线路线与功能纵向专项路线双轨共享）
- **目标版本**：`v2.13.0`

---

## 1. 背景与问题诊断

基于 `E:\Workspace\Python\ChineseHealthCare\docs\learning\lessons` 已生成的 **71 份**源码快照实测复盘，当前快照讲解存在两个结构性短板：

1. **“分”未落到函数/方法粒度，讲解远离代码**：
   - 71 份快照中，**26 份**存在单个代码围栏 `>= 45` 行的情况（最高达 **348 行**，如 `medical_term_ai_drawer.js.md`、`service.py.md` 258 行、`admin_views.py.md` 209 行）；
   - **0 份**在 `### 讲解 N` 内按函数/方法拆分子讲解（`####` 数量为 0）；
   - 典型表现为在 `### 讲解 N` 顶部集中写 2~3 条概括，下面连续贴入 3~10 个函数/方法，读者读到后面函数时知识点已完全滚出视野。
2. **缺少结尾的“总”（模块小结与全文件总结）**：
   - 71 份快照中，**0 份**包含模块内收束小结或文件末尾总结，几乎全部快照在最后一个代码围栏结束后戛然而止。
3. **复杂业务函数缺少专门的精读拆法**：
   - 对 80~180 行且含多阶段/状态机/重试降级逻辑的核心函数（如 `structured_chat_completion()`、`assist_medical_term()`），仅靠顶部几句总述无法讲透每段分支与边界。

---

## 2. 目标、非目标与约束

### 目标
1. **快照精读升级为多层「总-分-总」结构**：
   - **文件级「总-分-总」**：`## 模块定位与核心组成`（总） → 多个 `### 讲解 N｜<主题>`（分） → `## 本文件总结`（总）。
   - **模块级「总-分-总」**：每个包含多个函数/方法或独立配置块的 `### 讲解 N` 内部，先写模块总览（总） → 按函数/方法（或独立配置段）拆出 `#### N.M` 紧贴代码精读（分） → 写「**本模块小结**」收束调用闭环（总）。
2. **确立三档函数复杂度分级讲解法（方案 C，纯文字流程）**：
   - **简单辅助函数（≤ 15~20 行、职责直白）**：允许将紧密关联的 1~3 个短 helper 合并在一个 `####` 小节，但须紧贴代码逐个点明职责，避免机械碎片化。
   - **常规业务函数（约 20~50 行、单一职责）**：独立 `####` 小节，采用「契约与要点 → 完整函数代码围栏 → 必要时 1 句收束」。
   - **复杂业务函数（> 50 行，或含 ≥ 3 个明显业务阶段 / 重试状态机 / 多路降级分支）**：启用**函数级「总-分-总」**——先用**纯文字**写清「输入/输出契约 + 关键状态变量 + 编号执行主线」（不使用 Mermaid 流程图），再将函数体按业务阶段拆成 2~4 个紧邻代码围栏逐段精读（每段紧贴讲解该阶段的业务意图、分支决策、异常/降级与边界），最后用「**函数小结**」收束对调用方的承诺与风险提示。
3. **课程正文模块同步「总-分-总」叙事**：
   - 在 `references/teaching-style.md`、`templates/lesson-guide.md`（第 6 节关键设计取舍）与 `templates/feature-guide.md`（第 5 节逐层拆解）中统一明确模块级「总-分-总」节奏：先总览定位 → 分项紧贴源码/要点拆解 → 结尾收束本模块结论与上下游衔接。
4. **自动化校验门禁升级（`verify_lesson.py` 与 `verify_feature.py`）**：
   - 校验每份 Tier 1 快照在围栏外必须同时包含：`## 模块定位与核心组成`、`### 讲解` 以及文件级收束总结（匹配 `^##\s+.*(总结|小结)`，如 `## 本文件总结`）；
   - 新增 `oversized_code_blocks` 校验：检测 Tier 1 快照中超过 **60 行**的单个代码围栏（**自动豁免**位于 `[非本专项上下文 · 略读]` 段落下的共享文件略读代码块），防止退化回 100~348 行的多函数大块倾倒。
5. **版本水位与 `refresh` 审计同步**：
   - `skill_version` 与 `template_version` 升级至 `"2.13.0"`；
   - `SKILL.md` 的 `refresh` 差距审计纳入「是否采用总-分-总结构、函数级拆分、复杂函数阶段精读与 `## 本文件总结`」。

### 非目标与硬约束
- **不改动 `scripts/export_snapshots.py`**：因已确认复杂函数用纯文字描述流程、不在快照中嵌入 Mermaid 代码围栏，现有的「拼接全部代码围栏并逐字节比对目标 commit 源码」机制天然兼容函数体跨围栏拆分，无需修改导出器。
- **不修改 `ChineseHealthCare` 等外部项目已生成文档**：本轮仅升级 Skill 规范、模板、校验脚本与本仓库单元测试。
- **反注水与克制边界**：
  - `<= 25` 行且职责单一的极短文件保持单段代码，保留顶部 `## 模块定位与核心组成` 与底部 `## 本文件总结`，不硬拆无意义的 `####`；
  - 共享文件中的 `[非本专项上下文 · 略读]` 段落继续保持 1~2 句略读，不强拆函数，且在校验脚本中豁免超大块检查；
  - 非函数型文件（如 `settings.py`、`compose.yaml`、`nginx.conf`、HTML 模板、Dockerfile）以独立配置段/指令块/模板区块作为“分”的单元，不强套“按函数拆分”。

---

## 3. 方案对比与选定结论

| 方案 | 核心做法 | 权衡 | 结论 |
|---|---|---|---|
| 方案 A：所有复杂函数无条件拆围栏 | 仅关注复杂函数拆围栏 | 缺少对短 helper 与常规函数的分级边界，容易过度碎片化 | 吸收为方案 C 的最高档 |
| 方案 B：单函数永不拆围栏 + 上下夹击剖析 | 保留完整函数围栏，靠上方总览+下方复盘解释 | 遇到 120~180 行函数时讲解仍远离代码，需来回滚屏 | 否决 |
| **方案 C（已选定）**：三档复杂度分级 + 复杂函数纯文字主线阶段拆围栏 | 简单 helper 合理合并、常规函数独立小节、复杂函数内部按业务阶段拆围栏（纯文字流程，不用 Mermaid） | 兼顾阅读连贯性与零滚屏贴近代码，且 100% 兼容 `export_snapshots.py --verify` | **采纳** |

---

## 4. 详细设计

### 4.1 快照标准结构范例（`references/source-grounding-and-commits.md`）

```markdown
# `<rel_path>`

> **代码快照基准**：commit `<short-sha>`（只读历史快照，防止随项目演进看串）

## 模块定位与核心组成                        ←【文件级 · 总】
- **模块职责**：...
- **独立拆分原因**：...
- **核心组成与协作关系**：...

### 讲解 1｜<职责模块主题>
- **模块总览**：说明本模块解决什么问题、包含哪些类/函数及它们之间的协作顺序。  ←【模块级 · 总】

#### 1.1 `<func_a>()`（常规函数 / 紧耦合短 helper 组）   ←【模块级 · 分】
- 职责、涉及的类/模块与框架插槽、关键参数、跨文件契约与边界。
```python
def func_a(...):
    ...
```

#### 1.2 `<complex_func>()`（复杂函数 · 分阶段精读）     ←【函数级 · 总-分-总】
- **函数总览（总）**：输入/输出契约、关键状态变量与纯文字编号主线（1. 前置校验 → 2. 降级重试 → 3. 解析与自纠错）。
- **阶段 1｜前置校验与初始化**（紧贴讲解输入防呆与密钥解密失败不重试的原因）
```python
def complex_func(...):
    ...
```
- **阶段 2｜重试循环与网关降级**（紧贴讲解降级分支与退避策略）
```python
    for attempt in range(total_attempts):
        ...
```
- **函数小结（总）**：用 1~2 句总结对调用方的保证（返回值/异常/副作用）与已知风险或改进点。

- **本模块小结**：用 1~2 句收束本模块内各函数的数据流闭环与核心要点。         ←【模块级 · 总】

## 本文件总结                                 ←【文件级 · 总】
- 回扣本文件核心执行链路、最关键的设计取舍或风险提示，以及与上下游文件的契约衔接。
```

### 4.2 共享文件与非函数文件适配
- **共享文件（`references/feature-track.md`）**：
  - `### 讲解 N｜[本专项核心] <主题>` 完整执行模块级与函数级「总-分-总」精读；
  - `### 讲解 N｜[非本专项上下文 · 略读] <主题>` 维持 1~2 句略读，不拆 `####`；
  - 文件末尾仍须写 `## 本文件总结`，聚焦总结本专项在本共享文件中依赖的核心段落与边界。
- **非函数型文件**：按逻辑配置段/指令块/模板区块作为 `### 讲解 N` 或 `#### N.M` 的拆分单元，同样落实“总览 → 分段贴近代码精读 → 小结/总结”。

### 4.3 确定性校验门禁更新（`scripts/verify_lesson.py` & `scripts/verify_feature.py`）
1. **文件级总结校验（纳入 `shallow_tier1_snapshots`）**：
   - 在检查 `has_module_overview`（`## 模块定位与核心组成`）与 `has_segment_explanations`（`^### 讲解`）的基础上，新增 `has_file_summary`（正则 `^##\s+.*(总结|小结)`，如 `## 本文件总结`）。三者缺一即记入 `shallow_tier1_snapshots` 并使 `status == "failed"`。
2. **超大未拆分代码块检测（新增 `oversized_code_blocks`）**：
   - 新增公共辅助逻辑（两脚本各自独立保持纯标准库零耦合，与现有架构一致）：遍历快照内所有代码围栏，统计每个围栏内的非空/总行数；
   - 默认阈值 `MAX_CODE_BLOCK_LINES = 60`（可通过可选参数覆写以便单测验证）；
   - **略读豁免**：若某代码围栏上方最近的 `### 讲解` 标题包含 `[非本专项上下文 · 略读]`（或 `略读` 标记），则豁免该代码块的行数检查；
   - 超过阈值的代码块记录到输出 JSON 的 `oversized_code_blocks`（含 `source`、`line`、`line_count`、`max_lines`），并纳入 `has_errors` 判定，促使生成者按函数或复杂函数业务阶段合理拆段。

### 4.4 涉及修改文件清单
- **规范与模板**：
  - `skills/project-technical-mentor/SKILL.md`
  - `skills/project-technical-mentor/references/source-grounding-and-commits.md`
  - `skills/project-technical-mentor/references/teaching-style.md`
  - `skills/project-technical-mentor/references/feature-track.md`
  - `skills/project-technical-mentor/references/manifest-and-incremental.md`
  - `skills/project-technical-mentor/templates/lesson-guide.md`
  - `skills/project-technical-mentor/templates/feature-guide.md`
  - `skills/project-technical-mentor/CHANGELOG.md`
  - `README.md`
- **脚本与测试**：
  - `skills/project-technical-mentor/scripts/verify_lesson.py`
  - `skills/project-technical-mentor/scripts/verify_feature.py`
  - `tests/test_verify_lesson.py`
  - `tests/test_verify_feature.py`
  - `tests/test_skill_structure.py`

---

## 5. 框架/插件惯用法偏离检查

- **检查范围**：本 Spec 涉及 `skills/project-technical-mentor` 的 Markdown 规范、模板及纯 Python 标准库校验脚本（`verify_lesson.py`、`verify_feature.py`）与 `pytest` 单元测试。
- **审查结论**：**本 Spec 增量设计符合当前项目技术栈（Python 标准库 + `pytest` + AGY Skill 渐进披露规范）的推荐做法，未发现明显偏离或矛盾**：
  - 不修改 `export_snapshots.py` 的逐字节拼接校验模型，完全沿用现有围栏提取契约；
  - `verify_lesson.py` 与 `verify_feature.py` 继续保持纯标准库、确定性 JSON 输出与非零退出码约定，不引入额外第三方依赖；
  - 对共享文件 `[非本专项上下文 · 略读]` 段落显式豁免超大块检查，避免与既有焦点精读规范冲突。
