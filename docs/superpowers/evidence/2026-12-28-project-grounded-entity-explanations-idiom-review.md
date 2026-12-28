# Framework & Plugin Idiom Review（本轮增量全面复核）

- **日期**：2026-12-28
- **关联 Spec**：`docs/superpowers/specs/2026-12-28-project-grounded-entity-explanations-design.md`
- **审查范围**：本轮新增 `verify_entity_project_grounding()` 与 `verify_snapshot_entity_mentions()`（`symbol_provenance.py`）、接入 `verify_lesson.py` / `verify_feature.py` 及同步更新的模板、规范与单元测试。

## 审查结论

本轮增量代码未发现与框架/插件推荐做法明显偏离或矛盾的实现：

1. **共享模块复用**：两项新增校验均收口于纯标准库共享模块 `symbol_provenance.py`，由 `verify_lesson.py` 与 `verify_feature.py` 复用，无重复解析代码、无新增第三方依赖。
2. **括号/反引号感知拆分，零误报**：`_split_top_level_entity_items()` 按括号层级与反引号状态安全拆分单行实体清单，仅拦截真正无任何说明文字的裸反引号名称，不误伤带中文括号或冒号说明的正常条目。
3. **向后兼容**：保留既有「基本功能」「使用场景」「基本使用方法」三项命名并追加「在本项目中解决什么问题」，且仅对实际出现 `**基本功能**` 的卡片执行校验，对无第 3/4 节的极简夹具零误报。
