---
name: f-boot-agents
description: 兼容 shim。规则已迁到 f-boot-rules。本文件只保留映射。
requires:
  - f-boot-rules
legacyEntry: f-boot-agents
canonicalEntry:
  - f-boot-rules
owner: "f-boot-rules"
cataloged: false
migration: "v1 入口只转发到 canonical。任一登记机器未 verified 时保留本 shim，不切换共享项目路由。"
---

# f-boot-agents

canonical: f-boot-rules

本入口是迁移期 shim。调用时只解析 canonical 及其 requires 闭包，不加载无关领域。

mapping:
- legacyEntry: f-boot-agents
- canonicalEntry: f-boot-rules
- owner: f-boot-rules
- cataloged: false
