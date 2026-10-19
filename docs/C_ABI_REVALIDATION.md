# C ABI 独立复核：先读

**2026-10-19：七处调用签名的限定闭环完成。** 前置基线 `e7c28d4` 可重建为原部署产物（385检查）。5种layout类型/7处消费者已完成静态43检查、完整SDK/adapter/native回归；产物473检查只见sv_thunk.o改变。新宿主PID21328／FILETIME134368656666765123上原生加载样例副本，3轮actual C/official/file读取独立41694检查通过，cold实际C Note工厂单参数unwrap/默认值/session_end释放独立1111检查通过，完整捕获工程/历史保持。

新词法清单51命中=46layout+3系统DWM类型+2adapter自有callback，7处宿主签名归位；旧扫描漏识别NTAPI/WINAPI已修正。四条IDA函数注释保存4/4读回；最终host审计inactive/commits5、无probe、哈希保持及10秒存活通过。状态/证据/失败/边界见 `docs/INLINE_SIGNATURE_REVALIDATION.md`；最终冻结见 `inline-signatures-v1/final-checkpoint-v1` 实际report。未将普通factory间接执行扩展为入口寄存器、精确析构计数、强制pruning或全部ABI证明。完整读取/临时态/CRUD目标继续；以下待部署文字为旧阶段。

**2026-10-19 里程碑提交接续。** Mixer 静态提取已独立67检查并提交 `7e963fb`，限于10个所选方法。两个锁IAT槽位新增限定实机只读证据及独立进程调用证据：`inline-signatures-v1/import-abi-v3/report.json` 25检查通过，`LONG (NTAPI *)(LPCRITICAL_SECTION)` 的本进程正常递归路径符合状态0/0/0/0、计数1/2/1/0。两个宿主槽位匹配实际映射ntdll导出RVA；不证明pool生命周期／并发／异常，未调用宿主锁。

v1 PE目录映射假设错误与v2独立测试printf编译错误均保留。ABI定义旁已更正为runtime身份来源，重建PE导入目录不能独立命名这些原槽位。IDA两条数据旁注保存并2/2读回，checkpoint见 `inline-signatures-v1/ida-imports-v1/`。独立锁证据提交为 `b0ee304`。产品签名候选尚未构建／部署；不将当前静态归位算作消费者实机通过。提交边界见 `docs/MILESTONE_COMMITS.md`，早期“无commit”为历史叙述。
