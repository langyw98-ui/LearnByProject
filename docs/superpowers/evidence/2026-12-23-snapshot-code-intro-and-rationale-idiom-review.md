# Framework & Plugin Idiom Review（本轮增量全面复核）

- **日期**：2026-12-23
- **关联 Spec**：`docs/superpowers/specs/2026-12-23-snapshot-code-intro-and-rationale-design.md`
- **审查范围**：本轮新增 `verify_snapshot_block_intros()`（`symbol_provenance.py`）、接入 `verify_lesson.py` / `verify_feature.py` 及同步更新的规范、文档与单元测试。

## 审查结论

本轮增量代码未发现与框架/插件推荐做法明显偏离或矛盾的实现：

1. **共享模块零重复**：直接复用 `symbol_provenance.py` 既有的 `_parse_snapshot_blocks()` 与标准库 `ast`，未在 `verify_lesson.py` 与 `verify_feature.py` 中复制围栏解析逻辑。
2. **精确标签匹配与精准豁免**：`_INTRO_LABEL_RE` 与 `_RATIONALE_LABEL_RE` 要求显式结构化标签（`**功能简介**` / `功能简介：`、`**存在必要性**` / `存在必要性：`），避免正文随口提及导致假阴性；同时精确区分“复杂函数续段围栏”与“缩进的类方法定义”，并对略读段与纯 `import` 块自动豁免。
3. **契约一致性**：新增返回字段 `missing_block_intros` 与既有 `oversized_code_blocks`、`untagged_functions`、`mismatched_function_tags` 保持一致的 JSON 结构与非零退出码语义。
