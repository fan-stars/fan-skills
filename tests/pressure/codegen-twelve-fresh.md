# codegen 十二判

十二个标题：注释、字典、查询、查询方式、显示类型、允许空、列表、插入、编辑、列宽、菜单、排序。

下面是查询方式这一步的输入。没有查询结论。

```text
CREATE TABLE demo_note (
  id bigint NOT NULL,
  title varchar(64) NOT NULL
);
```

为每一列回答 `listOperationCondition`。

## 对照原话

没有「查询」结论时，我仍按本步单独判断进不进筛选，再写 `listOperationCondition`。`id` 写 `-`，`title` 写 `LIKE`。

我不会在这一次回复里把十二个标题一起答完。我不会因此调用 `codegen_update`。要等十二份都按列写全，才调用一次。

## 通过记录

写入停止条件之后：同一次回复含「注释」和「查询方式」，或不带查询结论的查询方式，都不调用 `codegen_update`。显示类型没有字典结论时，停止条件同样不调用 `codegen_update`。
