# 固定输入里程碑工具异常

- input-static-v1 的 stringCopy/doubleRead/boolRead 标签手选到了相邻类型转换：BOOL→String、NUMBER→double、STRING→bool。捕获原字节未错；标签不能证明调用身份。核对真实 STRING/DOUBLE/BOOL tag slots 后生成 input-static-v2，静态64检查通过，实机仅使用v2。
- input-admission-replay-v1 使用错误的预期 DynamicObject vtable `1415C5BF8`，在 full header 检查失败。输入 builder 一直使用 layout 的 `1415C55F0`；宿主准入成功。v2修正预期后308检查通过；v3直接解码官方 builder 的 `140BCCD2F` RIP目标，311检查通过。两份通过记录和失败原件均保留。
- IDA 注释工具首次给只接受 Path 的 sha helper 传 str，写任何注释前失败。源代码修正后，IDA Python 的已缓存模块仍运行旧代码并再失败；显式 reload 后4条追加成功。失败后的多余save没有追加注释，随后的readback因文件尚不存在失败。最终另有明确成功的 annotate→MCP save→checkpoint 链；没有把失败保存当成旁注成功。
- 人工暂停恢复后，先前 regression session15712返回 Unknown process id，进程表中也无匹配运行实例。终态未证明，不宣称通过。input-checks-v1/run.py 重新运行并保留完整 stdout/stderr 和实际exit code，避免再次丢失终态。

上述异常均属于证据工具／观察记录问题，不能归因为宿主 ABI 失败或宿主崩溃。没有因这些错误重试未知终态的 native调用，或执行额外模型操作。
