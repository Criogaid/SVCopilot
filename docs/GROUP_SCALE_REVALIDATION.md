# NoteGroup 音阶 ABI 复核

当前适用性（2026-10-19）：`scale-current/consumers-complete`核对编译字典/owned getter、完整thunk和所用ABI；`group-scale-setters-v1/current-replay-20261019`及`scale-coercions-v1/current-replay-20261019`复算原pair、有效field转换、输入释放/poison、历史关系和恢复。fixed0/1 guard等价，原closure指针保持，完整函数/边界又与IDA核对。官方setter不新增undo，Note undo/redo不回退音阶；没有新增public C writer、目录项或nested wire合同。本批仅适用性核对与离线构建，没有重跑宿主矩阵。

最新字段扩展为 `scale-coercions-v1`：72静态／643先读准入／1938写入独立检查。8种有效field tag均可经String slot转换，BOOL为1/0，ARRAY为[Array]，OBJECT为低32位十六进制文本；INT64的±4294967297保留完整有符号数值。两种Group上下文共130 setter／134 getter，64个typed或文本case各有不同的Dorian/F#前置种子，变更及恢复真实有效。只验证列出的有效field值，不扩展到malformed根对象、任意格式语法或公共C writer。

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

## 字段类型转换、文本语法与引用

`scale-coercions-v1/static-v1`从权威IDA MCP取13个完整函数和8个112B tag前缀；`static-replay-v1`72检查匹配原始image、tag的slot+28、metadata+0A、source读宽度及setter消费者。8个tag为STRING/NUMBER/INT64/DOUBLE/BOOL/VOID/OBJECT/ARRAY，metadata+0A全为0；不能据此只接受String，也不能给这个不明metadata字节起严格类型语义名称。layout现以opaque offset集中定义，runtime探针没有裸宿主VA或局部复制offset。

复用前一里程碑的借用图及getter/dispatcher/driver，新增固定 `scale_coercion_input.h`。`scale_apply_built`统一String与typed调用后的返回值、引用清理和poison；String预转换必须保持整个调用方图，否则在setter前停止。每条seed／case记录独立order，确认真实执行交替。`native-build-v2`为实机冻结版本；v1构建成功但未用于实机，v2补了序号和输入保持门槛，旧版本保留。没有新产品构建部署或schema推广。

以下“主组”指Track内嵌主引用的目标组，本批不据引用布局认定NoteGroup对象物理嵌入Track。`reads-live-v1`四native终态步骤及 `reads-replay-v1`643检查，分别对库组和主引用目标组核验36个typed/alias图、72次直接String转换、4个owned官方getter，且整个before/after snapshot保持、无setter调用。NUMBER固定42/-7；INT64固定-4294967297/+4294967297；DOUBLE固定0.5/-0.25；BOOL固定1/0；VOID0；OBJECT为真实RTTI通过的空借用字典；ARRAY为空借用Array，另经实际array accessor确认header地址；外层根始终是已通过RTTI的DynamicObject。

| field tag | 本批直接转换文本 | 证据限制 |
| --- | --- | --- |
| STRING | 原UTF-8文本 | 包括固定大小写、空格、CJK、Unicode sharp输入，不是任意文本语法 |
| NUMBER | `42`、`-7` | 原指令读取dword，未测int32端点／locale |
| INT64 | `-4294967297`、`4294967297` | 原指令读qword；本批只补String槽，不新证toDouble |
| DOUBLE | `0.5`、`-0.25` | 原指令qword→XMM1，未测nonfinite／rounding／subnormal |
| BOOL | `1`、`0` | 不是true/false文本；只用规范bool payload |
| VOID | 空String singleton | 公共String-slot调用仍带source，callee不读取它 |
| OBJECT | `Object 0x`+value低32位hex | 本批实际pointee低于4GiB；高位截断由dword指令静态确认，未做高位实机反例 |
| ARRAY | `[Array]` | 不序列化元素，callee不读取source；未试retain/copy/cleanup |

输出均实际返回out slot，在释放输出引用前复制文本。引用清理是实际释放调用和静态所有权路径证据，不宣称逐atomic／逐free观察。STRING直接调用共116次，其余7类各12次，合计200次**直接记录**的转换（72准入+128写入前读），不把setter内部和getter内部的其它转换排除在总执行量之外。

随后 `live-v1`四native终态步骤经 `replay-v1`1938检查，库组与主引用目标组各做22个typed case及10个文本case，每个case前先用官方setter写Dorian/F#，且序号证明seed在case前。typed case含8类同时作为type/root（String控制一次），以及7类nonString各单独作为type或root、另一侧用已知String锚。结果分别为nonString双字段0/0、type-only0/A#、root-onlyHarmonicMinor/C；String控制为HarmonicMinor/A#。这不是setter跳过后保持旧值，因为每次之前都是不同的8/6。

文本case：`nAtUrAlMiNoR`归一为NaturalMinor；`Natural Minor`、type前后空格、固定CJK名称均回落Major，A#锚保持。root `g#`、`Db`、`F♯`、` G#`、`G# `均回落C，HarmonicMinor锚保持。它们是有效String经宿主parser的结果，不是新增SDK clamp，也不证明任意拼写／Unicode／root alias行为。

合计130次arity1/VOID调用（64 typed/alias+64 seed+2 restore）、134次owned原生getter、128次写前转换；每条字段tag/value、String function地址、metadata、copy release、图保持及poison均保留。每次after pair／官方字典符合预期，捕获transaction count/cursor/stamps和Note状态保持；矩阵结束全工程快照／原Note attrs保持，并native reopen样例副本恢复clean状态。源副本SHA577adfb…及产品DLL／SDK archive保持，`host-after-v1.json`为精确自有PID66412/FILETIME134368673029754368、inactive/commits96、无probe及10秒存活。未为scale构造undo。

共享fixture投影抽到原独立verifier的 `check_fixture_baseline`，当前历史文案和assertion label改为transaction，避免把count/cursor当逐action。修订后对旧raw材料离线重放，`previous-reads-replay-v2`340、`previous-write-replay-v2`3180均通过；v1为修改文案前的通过快照，未重跑旧宿主写矩阵。

唯一工具失败是 `ida-tool-failure-v1`：导入的sha要求Path，gate路径实际是str，写注释前报AttributeError；保存原源码、原报错，未建立annotation输出目录、未调用宿主业务。修正Path转换后，`ida-v1`13条函数注释追加、保存13/13读回，IDB SHA `43e3b030dc95d6f93ac31721bd829070ba7dd7be959423c85d86aca2eaf29e9c`。layout和实际消费者有范围旁注。完整native regressions／旧NOTES构建／RE-free自测及guard终态通过，原始stdout/stderr及exit code在checks-v1；冻结以checkpoint-v1为准。

后续返回全量layout／消费者和公开ABI清单，优先尚无证据或仍有错误的实际路径；本批固定值覆盖不缩小整体CRUD／读取目标。malformed根对象／pointee、任意payload／format grammar／alias、nonfinite、OOM／异常、逐refcount／observer／音频及其它ABI仍不据此称已完成。

```powershell
python -X utf8 tools/verify_scale_coercions_static.py --out captures/revalidation-20261018/scale-coercions-v1/static-replay-new
python -X utf8 tools/verify_scale_coercions_live.py --live captures/revalidation-20261018/scale-coercions-v1/reads-live-v1/report.json --out captures/revalidation-20261018/scale-coercions-v1/reads-replay-new
python -X utf8 tools/verify_scale_coercions_live.py --live captures/revalidation-20261018/scale-coercions-v1/live-v1/report.json --out captures/revalidation-20261018/scale-coercions-v1/replay-new
```
