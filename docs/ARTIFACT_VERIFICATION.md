# ARTIFACT_VERIFICATION — inherited record archived

原有内容来自先前 AI 工作记录，尚未由本轮独立复核，不再作为当前事实依据。

- [原文归档](archive/2026-10-18-inherited-records/originals/docs/ARTIFACT_VERIFICATION.md)（逐字节保留，SHA256 见归档 manifest.json）。
- [当前验证台账](REVALIDATION.md)。

## 2026-10-23 SV 命名空间悬空指针：缺陷修复及双客户端实机通过

修复版现已部署：`captures/revalidation-20261023/client-host-acceptance`下`python-v2`及`typescript-v4`各275项业务正例、275项选定拒绝、5964真实RPC和556条返回／效果断言通过，包括实际timer事件、finish和会话清理。PID67712／FILETIME134372506501574771全程无重启或退出；最终四域恢复和inactive通过。独立复核483697项、0失败，见[双客户端验收](CLIENT_HOST_ACCEPTANCE.md)。恢复范围与保留失败见[会话首节](SESSION_STATE.md)：循环已关闭，但一拍区间仍保留；Mock未对齐。成功实机不证明旧退出的首个破坏写入或唯一原因。

适用 build131585。`client-host-acceptance/heap-origin-static-v1/independent-ownership/{index.json,report.json}`保留权威 IDA 完整函数提取及原 PE 字节对照：`BCF0B0`创建32B命名空间，`BCF0F4`置引用计数0；环境构造器`B85860`在`B85A36`把指针存入`env+88`，`B85A53`为临时 OBJECT Var 加引用至1。`B85A63 → B835D0 → F3D2F0 → B83310`逐属性复制成普通 Lua table，不保留命名空间对象。随后`B85A88 → 7FACF0 → 800480`释放临时引用并删除对象；`env+88`未清空，环境析构`B856B0`也不把此字段当 owner 释放。

旧`sv_thunk_env_sv_wrapper()`读取这个悬空字段，并以可读性检查代替生命周期证明。`SV.setTimeout`的`BC9E10`复制 context.self；timer析构`B86F60`先清理 self Var（tag+30/value+38），再清理 callback Var（tag+20/value+28）。`B86F7F`属于第一次 self 清理后的返回地址。由此确认 SDK 存在可达的释放后使用路径；它与此前堆错误现场一致，但没有原生 dump／有效原始异常 unwind，仍不能宣称已找到该次退出的第一处破坏写入或唯一原因。

修复在 GUI 线程直接调用原生工厂`BCF0B0(env)`，经 native OBJECT copy 建立 SDK 自有引用，供所有 SV 接收者借用。finish 保留；discard 在模型 owner 清理后、环境析构前释放；timer自己的拷贝继续独立持有。工厂创建37个方法属性和 QUARTER，不求值 Lua、不修改环境 finished 标记；原`env+88`常量及其历史验收归属已移除。诊断 DLL 的独立缓存由`pc_factory`在同步调用后立即释放，避免越过借用环境的结束。

修复阶段独立复核在`client-host-acceptance/sv-namespace-fix-review-v1/review.json`，六个完整函数再次匹配 PE，覆盖工厂能力查询及所有 getter 消费者。当时新 IDA 会话因已有 nexus lock 无法打开，未新增数据库注释；上述 VA／结论／限制在此持久记录。生产代码隔离回归覆盖旧字段、引用存活、清理失败与重试、地址复用和真实 session discard 顺序，旧 getter 负对照失败。该阶段构建记录见`sv-namespace-fix-build-v1/report.json`；后续部署用当前`build-v2`再次完整构建成功。先前本地证据不替代本节首段单独保存的真实客户端验收。

## 2026-10-22 实机补测宿主退出证据

`captures/revalidation-20261021/client-host-acceptance/host-exit-v1/`保留实际Python失败报告引用、完整crash.log、精确PID VEH记录和权威IDA只读提取。PID56664（0xdd58）／FILETIME134370513462293157的进程句柄确认exit0xC0000374；VEH同码时间01:35:47.616340Z。5907 SV.setTimeout正常响应之后、5908 cursor读取连接拒绝之前已发生退出；不能因此认定timer制造了原始堆损坏。

权威数据库`captures/synthv-unpacked-fixed.exe.i64`核定A3959C紧接free-shaped IAT调用，70A482紧接operator-delete调用，B86F7F位于B86F60 timer target析构间接调用之后，811FE7位于持有function清理间接调用之后。这些是合法静态call-return边界及VEH handler_frame中的地址；不是已验证的原始异常unwind或原始损坏写入。当时的有界源码审查未确认所有权缺陷；该结论已由上节完整构造／转换／释放链纠正。没有本PID原生dump，未重启或修改恢复文件；后续实机受用户禁止重启约束阻断。
