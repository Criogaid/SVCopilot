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
