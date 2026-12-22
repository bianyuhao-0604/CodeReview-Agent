# 简历及面试材料

**中文项目描述**  
CodeReview Agent：基于 FastAPI、React、SQLite FTS5 和 Tree-sitter 构建多语言代码审查与自动修复工作台，统一接入国内外大模型；实现有界异步智能体流程、混合 RAG、结构化补丁校验、隔离 Docker 测试设计和可复现实验策略，提供 SSE 进度与证据报告。

**English résumé description**  
CodeReview Agent is a multi-language code review and repair workbench using FastAPI, React, Tree-sitter and hybrid SQLite retrieval. Implemented provider adapters, bounded agent workflows, structured patch validation, Docker execution constraints and reproducible benchmark reporting.

## 面试技术问答

- 为什么采用混合 RAG？词法召回定位符号，向量排序补充相关上下文，RRF 合并排序。
- 如何限制模型的权限？模型仅产生结构化编辑；路径和原文匹配由程序验证，测试只在固定容器命令中执行。
- 如何避免评估泄露？测试和参考修复存在独立目录，模型仅接收源代码与有限测试反馈。
- 如何比较策略？统一场景、模型、预算、验收条件，记录实际任务状态、耗时、迭代和 Token。隔离环境不可用时记录 blocked，不计算修复成功率。
- 如何解释 Mock？它是确定性规则和接口验证工具，真实模型效果需要授权密钥及运行环境后再评估。

