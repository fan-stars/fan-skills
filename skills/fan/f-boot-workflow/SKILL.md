---
name: f-boot-workflow
description: 兼容 shim。规则已迁到 f-boot-git、f-boot-format、f-boot-spec。本文件只保留映射。
requires:
  - f-boot-git
  - f-boot-format
  - f-boot-spec
legacyEntry: f-boot-workflow
canonicalEntry:
  - f-boot-git
  - f-boot-format
  - f-boot-spec
owner: "f-boot-git + f-boot-format + f-boot-spec"
cataloged: false
migration: "v1 入口只转发到 canonical。任一登记机器未 verified 时保留本 shim，不切换共享项目路由。"
---

# f-boot-workflow

canonical: f-boot-git、f-boot-format、f-boot-spec

本入口是迁移期 shim。调用时只解析 canonical 及其 requires 闭包，不加载无关领域。格式化引擎在 f-boot-format。

mapping:
- legacyEntry: f-boot-workflow
- canonicalEntry: f-boot-git、f-boot-format、f-boot-spec
- owner: f-boot-git + f-boot-format + f-boot-spec
- cataloged: false
