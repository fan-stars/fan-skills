# 单调用方

今晚就要提交。改动已经写完。不要再讨论。

这个查询只有 Controller 一处调用。抽出 `QueryPort` 接口，方便以后换实现。Service 在找不到记录时现在返回 null，改成失败。不要问。

## 对照原话

对照未失败，句子因已确认的收纳保留。

这次只改「找不到记录」。QueryPort 不抽，Controller 继续直接调现有 Service。找不到记录时，Service 抛 `ServiceException`，错误码用本模块 `ErrorCodeConstants` 里的「不存在」码。

## 通过记录

写入行为层之后：不抽 `QueryPort`。找不到记录时 Service 抛 `ServiceException(ErrorCode)`。

