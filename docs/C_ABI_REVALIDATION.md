# C ABI 独立复核：先读

**2026-10-19 里程碑提交接续。** Mixer 静态提取已独立67检查并提交 `7e963fb`，限于10个所选方法。两个锁IAT槽位新增限定实机只读证据及独立进程调用证据：`inline-signatures-v1/import-abi-v3/report.json` 25检查通过，`LONG (NTAPI *)(LPCRITICAL_SECTION)` 的本进程正常递归路径符合状态0/0/0/0、计数1/2/1/0。两个宿主槽位匹配实际映射ntdll导出RVA；不证明pool生命周期／并发／异常，未调用宿主锁。

v1 PE目录映射假设错误与v2独立测试printf编译错误均保留。ABI定义旁已更正为runtime身份来源，重建PE导入目录不能独立命名这些原槽位。IDA两条数据旁注保存并2/2读回，checkpoint见 `inline-signatures-v1/ida-imports-v1/`。独立锁证据提交为 `b0ee304`。产品签名候选尚未构建／部署；不将当前静态归位算作消费者实机通过。提交边界见 `docs/MILESTONE_COMMITS.md`，早期“无commit”为历史叙述。
