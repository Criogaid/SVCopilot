# NoteGroup 音阶读取复核

适用 Synthesizer V Studio 2 Pro 2.2.1 / build 131585。证据根目录为 `captures/revalidation-20261018/group-scale-v1/`，只为本页列出的范围背书。

`getScale` 的 BODY `0x140BB1A60` 接收 `(env-cell, Var*out, CallContext*)` 并返回 out；closure table `0x14159BC40` 的 slot2 `0x140B8CAC0` 将 closure 加 8 后调用 BODY。它解析 typed Group，把内嵌 `+0x298` 交给字典构造器，返回拥有引用的 `{type:String, root:String}` 对象。两个字段是 `int32` type/root，分别位于 `+0x298/+0x29C`。不是音高数组，也不是可用 `Group*` 直接调用的标量 C getter。

`static-replay-v3/report.json` 的 97 项检查核对 IDA 捕获与原始映像、注册名、闭包槽位、argc guard、字段访问、加载器存储和类型名称跳转表，独立解出 enum 0..14 的 15 个规范名称。注册提取有 15 个 NoteGroup 方法，但本次只将 `NoteGroup.getScale` 加入维护目录：372 项，arity 0，返回 class 为 NULL（普通字典不注册为模型 handle）。三个 JSON 与生成 C 一起由现有生成器输出；继承条目保持，不表示这些旧条目均已复核。

`setScale` BODY `0x140BB1460` / table `0x141599628` / closure `0x140B8CB70` 只作静态、部分确认。它要求两个 key，检查各属性 tag 的 metadata byte `+0x0A`，再经 `+0x28` 转为 String，交给两个 parser。**这不是 String 身份检查**：IDA 重取并核对的 STRING、NUMBER、OBJECT、VOID 四个 tag 的该字节均为 0。缺 key 跳过，非对象存在未检查 cast，不能用畸形对象做实机试探。BODY 写入成对字段并发通知，但通知后果、接受类型细节、临时状态和 undo 未验证；没有将 setter 加入维护目录或开放公共 C writer。

完整 SDK、adapter 和 native regressions 构建通过，`build-v1` 留存 370 份当时源码、原产物、候选和完整日志。`build-replay-v2` 的 489 项检查确认 10 个 SDK member 仅 `sv_thunk_tables.o` 改变，adapter 的 imports、exports／ordinal／forwarder 和公共头保持。后续 layout／诊断旁注与构建快照的 token 等价由最终 checkpoint 核对；注释修订未重复构建。

`deployment-v1` 只替换已有精确归属的样例测试宿主，detached 启动 PID **66412** / creation FILETIME **134368673029754368**。已部署 DLL SHA256 为 `4f7c1aebb6805492b8f0f0de55a3acad92e1c08a9d0fb56a4439bda877d9d2e1`，SDK archive 为 `ea8b1f049c8b6469a05347ea53b0de6c55eeb752a1a6c20c14949809b00a1f00`。原生 GUI 方法打开源样例的字节一致副本，源 SHA256 保持 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

`read-live-v2` 完成两个 fixture。其一是字节一致样例；其二只把前 15 个 library group 的音阶类型设为规范枚举名称、根音均为 C，其中实际改变 14 个 group，其余工程结构逐项保持。通过内部加载器加载补充副本，没有写源文件、singer 或 recovery。每个 fixture 对 28 个 library group、42 个 reference target 运行官方 `getScale`，合计 **140 次读取**；5 个已 load/run/unload 终态的原生诊断步骤在 GUI 线程读取 typed fields 和现有 exported C 模型快照。结束内部重载字节一致样例、释放取得的 handles、finish session，并检查存活和文件哈希。

`read-replay-v1` 从原始 RPC journal、请求、响应、native JSON、源文件和副本独立重算 **100,622 项检查**：15 个 type 枚举及 root 0=C 与文件一致，getter 前后的完整捕获 tracks/history/current 保持，7 个 Note 字段、引用偏移和捕获 mixer／FX／database 符合文件预期，源与副本保持。这里的 C 侧音阶值来自私有诊断字段读取；没有新增公共 typed C scale getter。模型快照中的 voice／FX 保持不能扩展成新的全面语义审核。

失败原件保留：`static-replay-v1` 的解码预期把实际 `movsxd` 错写为 `mov`；`build-replay-v1` 误要求只收录模型 class 的 returns map 为普通字典增加条目；`read-live-v1` 的相对 helper DLL 路径导致 LoadLibrary 终态 0，未进入 run。`load-failure-resolution-v1` 又漏计失败前合法的 session.finish，修正后的 v2 只读核对加载终态、无 probe 模块、精确身份、哈希及存活，共 12 检查，解除 pending；没有改写旧失败报告。随后采用绝对 helper 路径的新 v2 完成读取矩阵。不能把这些工具失败报告为宿主崩溃或 SDK ABI 失败。

layout 与实际诊断消费点均有范围旁注。5 条 IDA 函数 repeatable 注释保留旧文后追加，保存及 5/5 读回见 `ida-scale-v1`；IDB SHA256 `912f9e889f48693729144e01aaae918ec65e47c5e1af3f5c8d98c96b694e22af`。`postlive-host-v1.json` 确认相同进程、inactive／commits3、无 probe、源／副本／DLL 哈希保持并另存活 10 秒。全部本轮已知工具操作终态，没有悬挂的宿主调用。

复算示例（输出目录必须新建）：

```powershell
python -X utf8 tools/verify_group_scale_static.py --out captures/revalidation-20261018/group-scale-v1/static-replay-new
python -X utf8 tools/verify_group_scale_reads.py --live captures/revalidation-20261018/group-scale-v1/read-live-v2 --out captures/revalidation-20261018/group-scale-v1/read-replay-new
```

非零 root、错误输入、分配失败、临时编辑状态和 setter／undo 仍待核验。Note attributes getter/setter 的额外静态捕获仅为后续线索。本批不宣告完整 ABI／读取／CRUD 目标完成，继续按查→增→删→改推进。
