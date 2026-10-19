# ABI 复核里程碑提交

按用户要求，以已验证的独立里程碑提交。工作区中的历史改动和后续未验证修改继续保留；每次只暂存本里程碑列出的文件。

## 静态 Mixer arity 提取

宿主版本：Synthesizer V Studio 2 Pro 2.2.1 / build 131585。

`tools/extract_structured_bindings_ida.py` 从权威 IDA 数据库提取所选注册及带地址的入口指令。入口识别窗口为 256 字节 / 96 条指令，遇到调用或控制流转移结束；识别 argc load、相邻比较和相等分支。它修复了旧工具只看前 20 条指令、漏掉 `TrackMixer.setFxParams` arity 1 的问题。

复核命令（`--out` 必须是新目录）：

```powershell
python -X utf8 tools/verify_structured_binding_arity.py --out captures/revalidation-20261018/milestone-commits-v1/arity-replay-v2
```

已留存的 `arity-replay-v1/report.json` 通过 67 项检查。独立 Capstone 解码与权威映像 SHA256 核对确认 10 个所选 Mixer 方法的闭包 slot2、主体字节和 argc guard；其余 9 个 arity 保持。真实长序言及提前调用、跳转、返回、破损比较等拒绝用例均通过。原有 v1、v2 提取记录和完整 FX 主体指令保留，未改写原始证据。

本里程碑仅提交提取器、独立回放工具、上述三份原始记录及本次回放报告。不更新生成目录，不新增公共 FX writer，不证明任意寄存器数据流、全部注册、宿主 ABI 或实机行为。仍待验证的 7 处签名修正不属于本提交。

提交：`7e963fb`。

## ntdll 锁导入目标与独立进程 ABI

`tools/verify_ntdll_lock_imports.py` 构建并运行 `sdk/tests/test_ntdll_critical_section.c`，只操作测试进程自己的锁。`LONG (NTAPI *)(LPCRITICAL_SECTION)` 调用得到四个状态 0，递归计数 `1→2→1→0`，线程所有者和最终释放状态正确；使用 Windows SDK 的 40 字节结构和 4 字节 LONG。

随后以仅 query/read/synchronize 权限打开已建立归属的测试宿主，核对精确 PID 60736 / FILETIME 134368610581586621、路径、源/副本和已安装 DLL 哈希。只读两个 8 字节槽位，确认 `0x1411FB4B0` / `0x1411FB4F8` 等于该宿主映射的 System32 ntdll 基址加 `RtlEnterCriticalSection` / `RtlLeaveCriticalSection` 导出 RVA。观察另存活 10 秒，文件哈希保持。没有执行宿主锁、RPC、注入、内存写或部署。

`inline-signatures-v1/import-abi-v3/report.json` 通过 25 项检查。运行示例（PID、创建时间及归属报告必须对应实际测试宿主，输出目录必须新建）：

```powershell
python -X utf8 tools/verify_ntdll_lock_imports.py --out captures/revalidation-20261018/inline-signatures-v1/import-abi-v4 --pid 60736 --creation-filetime 134368610581586621 --owned-report captures/revalidation-20261018/playback-v1/control-deployment-v1/report.json
```

两次失败保留：v1 错误假设重建 PE 导入目录能命名原 IAT 槽位；v2 的 MinGW printf `%zu` 编译错误。修正的是证据工具和独立测试打印格式。这些失败不归因于 SDK 或宿主。旁注明确原槽位身份来自限定运行时证据；两个 IDA 数据地址的 repeatable comment 追加保留旧注，保存与读回结果见 `ida-imports-v1/checkpoint.json`。

本里程碑只提交独立测试、工具和证据。消费者中的签名归位和单参数 unwrap 修改仍需产品构建、部署及相关实机回归，继续留在工作区；尚未证明宿主 pool 生命周期、并发竞争、异常路径或全部 ABI。

提交：`b0ee304`。三个台账仅将本轮新增接续段落单独暂存提交，既往未提交细项继续保留在工作区，按后续里程碑审查。
