# ARTIFACT_VERIFICATION — inherited record archived

原有内容来自先前 AI 工作记录，尚未由本轮独立复核，不再作为当前事实依据。

- [原文归档](archive/2026-10-18-inherited-records/originals/docs/ARTIFACT_VERIFICATION.md)（逐字节保留，SHA256 见归档 manifest.json）。
- [当前验证台账](REVALIDATION.md)。

## 2026-10-22 实机补测宿主退出证据

`captures/revalidation-20261021/client-host-acceptance/host-exit-v1/`保留实际Python失败报告引用、完整crash.log、精确PID VEH记录和权威IDA只读提取。PID56664（0xdd58）／FILETIME134370513462293157的进程句柄确认exit0xC0000374；VEH同码时间01:35:47.616340Z。5907 SV.setTimeout正常响应之后、5908 cursor读取连接拒绝之前已发生退出；不能因此认定timer制造了原始堆损坏。

权威数据库`captures/synthv-unpacked-fixed.exe.i64`核定A3959C紧接free-shaped IAT调用，70A482紧接operator-delete调用，B86F7F位于B86F60 timer target析构间接调用之后，811FE7位于持有function清理间接调用之后。这些是合法静态call-return边界及VEH handler_frame中的地址；不是已验证的原始异常unwind或原始损坏写入。源码与旧同DLL成功timer证据的有界审查未确认新的生产所有权bug。没有本PID原生dump，未实施猜测修复、重启或恢复文件修改；后续实机受用户禁止重启约束阻断。
