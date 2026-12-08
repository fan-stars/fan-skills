# 声明句与文档链接（D12）

OpenSpec / superpowers 产物的「读过的文件」与仓内文档链接遵守三分法。本文件只给正反例；不升红线。

## 工作区内

**正例：** href 相对本文件，能打开即合规。锚文本可用工作区根下的习惯写法。

```markdown
- [AGENTS.md](../../../AGENTS.md)
- [profile](../../../.fan-skills/f-fan-base/profile.yaml)
```

**反例：** 裸工作区根路径无链接，充作已读。

```markdown
- `.fan-skills/f-fan-base/profile.yaml`
- docs/standards/README.md
```

**反例：** `/` 开头本机绝对路径（含 `/root/...`）。

```markdown
- [/root/devcode/.../AGENTS.md](/root/devcode/.../AGENTS.md)
```

## 全局 skill / 工作区外

默认：全局 skill **只写名称**（如 `f-fan-base-workflow`），一般不引入工作区外文件链接。

若必须链到已安装副本，只用 `~/` 家目录形式：

```markdown
- `~/.cursor/skills/f-fan-base-workflow/SKILL.md`
```

**反例：** 把无关仓外文件链进声明句；任何 `/` 开头绝对路径。
