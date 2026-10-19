# NoteGroup 音阶 ABI 复核

最新扩展为 `group-scale-setters-v1`：先读／输入准入340检查后，12个native终态步骤、379次官方setter和394次owned原生getter经3180独立检查通过，含库组和内嵌主组各15×12规范组合。测试音阶没有新增记录的undo事务，且不随Note undo／redo回退；真实Note pending1允许写入。缺key和固定未知名称行为见文末。原先“setter未核验”为早期状态，本节新证据只覆盖列出的固定输入和状态，不表示开放公共C writer。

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

以上是 root C 阶段的证据；非零根音的补核见下节。错误输入、分配失败、临时编辑状态和 setter／undo 仍待核验。Note attributes getter/setter 的额外静态捕获仅为后续线索，完整 ABI／读取／CRUD 目标继续。

## 非零根音扩展

`captures/revalidation-20261018/group-roots-v1/` 沿用 `90157fe` 已部署产物，没有重建、部署或重启。操作前以只读 transport／FILETIME／模块／哈希审计确认仍是同一精确自有宿主 PID66412。`static-v1` 经 IDA MCP 捕获初始化器、vector constructor、root parser、root printer 和字典构造器，逐字节核对权威映像。`static-replay-v1` 的 **194 项检查**独立解释初始化器的栈写入、长度／容量和 begin/end 参数，解出连续 12 个 32B 字符串：`C,C#,D,D#,E,F,F#,G,G#,A,A#,B`；root parser 和 getter 使用同一 vector 的顺序索引。未直接调用这些 helper 或据此开放它们的 C 调用签名。

读取控制器新增 `--matrix roots`，默认类型矩阵保留。补充工程仅改变前15个库组和11个主组的 musicalScale：库组14项实际变化，主组11项实际变化，结构复原比较确认其余数据保持。库组覆盖15种type与12个root，所有11个内嵌主组均为非零root，覆盖根音1..11。源文件保持，补充副本通过已有内部GUI加载路径打开；未调用setScale、写模型字段或改singer/recovery。

`read-live-v1` 两个fixture另完成 **140 次官方 getter／5 个native终态步骤**。`read-replay-v1` 从原始请求、响应、字节、文件和snapshot独立重放 **100,790 项检查**：native root恰覆盖0..11，与文件／官方字典一致；捕获tracks/history/current在getter区间保持，文件投影及DB/FX/7个Note字段一致，handle释放、样例字节副本恢复。类型与根音为选定的混合组合，**未覆盖全部180个组合**，也不证明异名／非法根音、临时态、分配失败或setter/undo。

layout和诊断消费点已补范围注释，仅注释变化，与已编译snapshot的有效token一致。4条IDA repeatable注释追加保留旧文，保存及4/4读回见 `ida-roots-v1`；IDB SHA256 `214cf5b660835c641cf0ed385145b9784516b43fc288ecb148cc90306ca4a6de`。`postlive-host-v1.json`确认同一进程、inactive/commits5、无probe、源/副本/安装DLL哈希保持、另存活10秒。所有本轮宿主操作终态，无pending。

复算（新输出目录）：

```powershell
python -X utf8 tools/verify_group_roots_static.py --out captures/revalidation-20261018/group-roots-v1/static-replay-new
python -X utf8 tools/verify_group_scale_reads.py --live captures/revalidation-20261018/group-roots-v1/read-live-v1 --out captures/revalidation-20261018/group-roots-v1/read-replay-new
```

## 官方 setter、历史与真实 pending

`captures/revalidation-20261018/group-scale-setters-v1/static-v1` 经IDA MCP重取8个完整函数（setter/getter/closure、type/root parser、type normalizer、通知route/dispatch）和2处24B表，逐字节匹配权威image。`static-replay-v1`68检查补核有效closure、String转换及独立引用、64位成对存储、24B通知、BODY无Note pending检查及无prepare/commit/newUndoRecord直接调用。是否产生历史不能单靠BODY没有这些call判定，以下实机分别检查事务状态和真实undo效果。

`SV_VA_GROUP_SET_SCALE_TABLE=141599628` 是layout-owned诊断closure表，slot2=B8CB70，closure+8进入BB1460；不是可直接调用的函数地址。没有手改生成目录、增加public C API、重建部署产品或给未保护的非object根输入做探测。借用字典复用已核验的AttributeInput原语，只添加type/root两字段，字段String和Identifier各自持有引用；native setter前确认DynamicObject RTTI。两个parser消费独立String引用，输入自己的引用在调用后释放，整个输入poison后再读结果。

`native-build-v2` 是本批实机使用的冻结helper，保留11模式/124 acquisition失败清理的已有原语检查及GCC Werror构建。v1成功但尚无clone/time flag观测，未用于实机。`reads-live-v1`三个终态步骤已通过库组准入，随后主动扩充内嵌主组读取，使用新的 `reads-live-v2` 四终态步骤和 `reads-replay-v1`340独立检查作为完整门禁；没有覆盖旧结果或把范围扩展说成旧失败。

门禁分别读取样例track0/ref1非空库组和track0/ref0空内嵌主组；4个owned getScale结果、raw pair及完整C模型快照与fixture投影匹配。10个借用输入图（每组5个mask为3/3/1/2/0）经真实RTTI；12次String conversion返回正确text、output位置和独立copy引用释放，所有调用方输入保持，自己的IDs/Strings释放计数匹配。此时无setter调用、history和整个快照保持。

`live-v1` 在精确自有PID66412/FILETIME134368673029754368、GUI86872完成12个load/run/unload终态步骤，独立 `replay-v1`3180检查通过。规范矩阵在同一个库组和一个内嵌主组各覆盖全部15 types×12 roots，共360对；含各自恢复、下表固定case、真实pending及历史seed，共379次arity1/VOID setter，394个owned native getter。原始请求、raw output、载入函数与表字节、RPC响应、输入和编译源快照均保留。

| 固定输入／状态 | 实机结果 |
| --- | --- |
| 15个规范type名称×12个规范root | 库组和内嵌主组各180对，raw int32 pair及官方字典与输入一致 |
| 缺type、缺root、空原生DynamicObject | 共6次，两个字段均保持种下的Dorian/F#，返回VOID |
| type=`not-a-scale`、root=`G` | Major/G，未知type回落0，合法root保持 |
| type=`NaturalMinor`、root=`not-a-root` | NaturalMinor/C，未知root回落0，合法type保持 |
| 两个空String | Major/C |
| 真实Note pending1 | HarmonicMinor/A成功，getter读到新pair；Note commit后pair仍保持，再通过官方setter恢复 |

未知名称和空String是有效String输入的宿主parser回落行为；这里没有public C契约，也没有添加SDK静默clamp或raw字段写。Lua空表不能当作原生空DynamicObject，本批直接构造并独立RTTI准入借用字典，不复用上批错误假设。

两组matrix及pending的完整before/after捕获模型、Note属性、当前轨道、history／dirty stamps保持；每个矩阵内部逐setter读取type/root、官方字典和history，并没有逐次重取全工程其它字段。actual owned getter结果均在GUI解码后释放。真实pending用已核验C109B0(group,0)建立，setter阶段Group+2C0=1、Note clone非NULL/time flag1，commit(group,0,-1,1)清为0/NULL/0；此处Group音阶不属于Note快照。清理后用官方setter恢复音阶，再finish，没有raw快照或counter写。

历史专项先以实际C pitch setter将首Note59→60，再setScale(Dorian/F#)。只有记录的undo transaction count/cursor增到1；随后实际C undo／redo／undo恢复59／60／59，而每次重新定位Group后的官方getScale仍为Dorian/F#。这证明测试音阶不随该Note历史回退，支持官方非undoable行为；不人为为其构造undo。`history.count`读取的是transaction数，**不是逐action计数**；旧诊断label中action字样不能扩大成已观察action对象个数。普通scale回调的SDK commits因finish增1；含C Note seed回调增2（boundary+finish），不是2个真实事务。没有逐observer或action入口钩子。

最终通过已核验native GUI open重载字节一致样例副本，完整捕获模型和Note属性恢复、count/cursor清0，所有自有bridge handles释放，源／副本SHA保持577adfb…，产品DLL／SDK archive不变。`host-after-v1.json`确认同一精确进程、inactive/commits91、无probe及另10秒存活。layout/body/table/字段及实际消费者均补范围旁注；`ida-v1`4条repeatable注释保存4/4读回，IDB SHA `c4fbefab086fcb66674ca092f4b36265606a918d30b72517b1ac88b729b4b8f6`。完整native regressions、旧NOTES构建和RE-free自测／guard终态通过，原始stdout/stderr和exit code见checks-v1，最终冻结依checkpoint-v1。

未覆盖其它字段tag转换、malformed根对象／pointee、任意alias／Unicode规范化／root别名、invalid stored enum、OOM／异常展开、跨线程／stale生命周期或逐通知／绘制／音频。setter仍无公共typed C入口，维护桥接目录也未加入setter；完整其它ABI／CRUD目标继续。

```powershell
python -X utf8 tools/verify_scale_setters_static.py --out captures/revalidation-20261018/group-scale-setters-v1/static-replay-new
python -X utf8 tools/verify_scale_setters_live.py --live captures/revalidation-20261018/group-scale-setters-v1/reads-live-v2/report.json --out captures/revalidation-20261018/group-scale-setters-v1/reads-replay-new
python -X utf8 tools/verify_scale_setters_live.py --live captures/revalidation-20261018/group-scale-setters-v1/live-v1/report.json --out captures/revalidation-20261018/group-scale-setters-v1/replay-new
```
