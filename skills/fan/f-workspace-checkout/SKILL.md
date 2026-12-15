---
name: f-workspace-checkout
description: 兼容 shim。规则已迁到 f-workspace-git。本文件只保留映射。
requires:
  - f-workspace-git
legacyEntry: f-workspace-checkout
canonicalEntry:
  - f-workspace-git
owner: "f-workspace-git"
cataloged: false
migration: "v1 入口只转发到 canonical。任一登记机器未 verified 时保留本 shim，不切换共享项目路由。"
---

# f-workspace-checkout

canonical: f-workspace-git

本入口是迁移期 shim。调用时只解析 canonical 及其 requires 闭包，不加载无关领域。

mapping:
- legacyEntry: f-workspace-checkout
- canonicalEntry: f-workspace-git
- owner: f-workspace-git
- cataloged: false
