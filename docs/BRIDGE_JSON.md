# 本轮核查的 JSON 桥接边界

2026-10-22当前状态：双客户端逐项正反例补测未完成，原宿主在Python末阶段异常退出，保持不重启；Mock也未全量对齐。见[最新实机状态](CLIENT_HOST_ACCEPTANCE.md)，下方既有通过证据均保留其历史适用范围。

本页由当前源码与本轮离线检查重新整理。旧说明的[完整原文](archive/2026-10-18-inherited-records/originals/docs/BRIDGE_JSON.md)已归档。当前范围见[进度入口](PROGRESS.md)和[C ABI专项](C_ABI_REVALIDATION.md)，历史领域证据保留在[验证台账](REVALIDATION.md)。

2026-10-21新增交付：[275项逐项业务验收](BRIDGE_BUSINESS_ACCEPTANCE.md)、[TypeScript客户端](../sdk/clients/typescript/README.md)、[Python客户端](../sdk/clients/python/README.md)。275项选定正常业务场景通过；7,131条真实响应以交付TS编解码器往返，再由Python精确核对。TS宽整数使用bigint，不能先经普通Number舍入；客户端处理完整缓存分页和owner／session清理。该结论不扩大下述wire预算，也不代表穷举全部输入／undo／寿命。

## 共享限制

`ui.open_project` 的路径边界已独立修复，见 [project-open-json-v1](../captures/revalidation-20261018/project-open-json-v1/)。该 live endpoint 解析 `params.path`，使用 yyjson 解码 JSON escape，再复用 `bridge_copy_string`：非空 UTF-8、无嵌入 NUL、解码后小于 512 字节，不截断。错误 params 返回 -32602，非法 JSON 返回 -32700，错误 envelope 返回 -32600；SDK 的后续后缀／文件存在检查失败仍为 -32000 并保留 sdkCode 信息。返回 filename 及 id 使用 JSON 序列化，不再手工拼接／截断。schema 仍为 status／trackCount／fileName，源工程不保存。

实机默认 ensure_ascii=True 的 Unicode／emoji 路径加载、读取、filename caller copy 保留与原副本恢复通过（28 RPC／204 检查）；13 个拒绝场景中 12 个未进入 SDK，缺失文件仅进入 SDK，全部未进入 native loader，旧 Project handle 仍有效。根批次旧 Unicode escape 失败与字面 UTF-8 成功的原始证据保持历史状态。隔离测试另覆盖代理对／非法 UTF-8／非法 escape／长度／控制字符与响应容量；不把隔离测试冒充全部实机边界。该批只改变加载 endpoint；顶层 method escape 后续由下述公共入口统一，其它 legacy payload helpers 未整体改写。

## 公共 C RPC 入口

`sv_rpc_dispatch` 的 live/mock 入口共用信封与完整响应检查。请求必须为UTF8 JSON object；method为非空、无嵌入NUL且至多95字节的string；id接受string/number/null并按值回传（包括转义、Unicode、大整数），缺省id回复null。兼容缺省jsonrpc，提供时必须为`"2.0"`；params提供时必须是object。重复的method/id/jsonrpc/params在任何后端调用前拒绝。未实现batch和无响应notification语义；此处不宣称完整JSON-RPC规范符合性。

空C参数或输出容量小于64返回-1；可写输出在容量大于0时清空。协议解析/验证错误以完整JSON错误返回，C返回0。每个正常返回0的响应必须完整、具有对应id及result/error；截断或非法后端编码改为完整错误，错误响应仍无法容纳则返回-1并清空输出。调用者提供独立输入/输出存储；响应编码/容量失败不撤销已执行的后端动作，不能据此盲目重试。方法支持集合、GUI/session及业务校验仍由各endpoint负责。

legacy产品读取现由`sv_rpc_reads.h`统一这六条路由的直接字段解析、GUI快照及JSON编码，具体默认值和返回字段见下文。文本在下一次SDK读取前复制，正确转义引号、反斜杠、换行与Unicode；音符列表不使用8192字节中间拼接缓冲，超出调用者响应容量返回`-32006`，不发布残缺列表。这不统一其它legacy路由或diagnostic raw-result语义。

维护回归为`test_rpc_dispatch.c`（两端完整C入口；live在独立进程拒绝GUI回调）及`test_rpc_legacy_reads.c`（实际生产读取header和mock C模型）。此前公共信封修复的原始失败与结果保存在`captures/revalidation-20261019/rpc-dispatch/`；该历史批次不证明本轮扩展的完整产品合同，也不能将隔离运行视为宿主ABI、undo或渲染证明。

源码定义在 [sv_bridge_json.h](../sdk/core/sv_bridge_json.h)，解析/编码在 [sv_bridge_json.c](../sdk/core/sv_bridge_json.c)。

| 项目 | 当前实现 |
| --- | --- |
| 句柄槽位 | 最多512个同时存活的登记项 |
| 句柄编号 | 不透明整数1–2147483647；复用槽位时分配新编号 |
| 最多参数 | 8 |
| 方法字符串缓冲 | 96 字节，含终止符 |
| 参数字符串缓冲 | 256 字节，含终止符 |
| 输入容器预算 | 累计512个值、8层嵌套、键与字符串合计8192字节；字典键小于96字节 |
| 结果字节限制常量 | 2048 |
| 结果容器项目上限 | live 结果树累计512，数组元素与普通字典属性共用预算 |
| 结果容器嵌套深度 | live 数组／普通字典混合最多8层；过限返回 `-32006` |

参数字符串复制要求 JSON 字符串能放入缓冲，且不含内嵌 NUL；边界按字节计数。各 backend 对常量的使用范围不同，不能将桥接限制推及所有 legacy RPC。

`bridge.call.args` 接受 JSON null、boolean、有限数、字符串、数组及普通字典，保留空数组／空字典和数组中的null。布尔值使用原生BOOL。JSON整数在int32范围内使用NUMBER，其余signed64范围使用INT64，不经double；uint64大于INT64_MAX前置拒绝。小数／指数形式仍使用有限double及原有int32整值规则。客户端应避免先用JavaScript Number舍入宽整数。超出解析器int64／uint64范围的整数词元会按double处理，不属于精确整数合同。重复或空字典键、嵌入NUL、`__ptr__`、超预算树在调用前拒绝。`{"__handle__":id}`（可带`__type__`）仍表示原生对象引用；该键保留，不能作为普通业务属性。嵌套过期token同样返回-32602。live在GUI构造独立原生值owner，插入时复制子owner，调用后释放；宿主setter保留的值不借用请求缓冲。mock复用输入校验，但仍只实现其既有方法子集。

递归输入与固定回调的实机证据为`expanded-capabilities/bridge-live-v4`及独立`bridge-replay-v1`：嵌套metadata、空容器、null、Unicode及真假布尔读回与独立官方Lua一致，真实undo/redo/undo恢复；scale和FX为字典路径的无变化往返。新目录包含NoteGroup.setScale和PitchControlPoint.isTemporary，当前369项覆盖全部已复核直接注册；其余方法仍按各自静态／分域实机范围解释。

`structured-writes/{live-v1,replay-v2}`补齐普通bridge的FX／scale真实改值。`TrackMixer.setFxParams`沿用官方输入schema，例如`{"eq":{"filters":{"1":{"gain":3}}},"reverb":{"enabled":true,"type":1,"dryWet":0.25}}`；getter对应字段则是`postRoomEq.filters`数组、`reverb.type:"hall"`和`dryWetRatio`，不能把getter字典视为通用setter模板。本次稀疏写入只改变对应字段，其余完整FX保持；FX支持undo／redo。`NoteGroup.setScale({type:"Dorian",root:"F#"})`按官方行为不记录undo，FX撤销不恢复scale，调用者须显式恢复。

`retake-core/fixed-curve-{live-v1,replay-v1}`验收`PitchControlCurve.setPoints`的owned嵌套数组输入：`args`中放一个点对数组，每对为`[相对位置,点值]`。代表性无序／重复四对实际变成三个排序唯一点，普通`getPoints`可读回小结果；原208点由完整native官方getter／原始树／文件核对，并在undo／redo／undo后完整恢复。原大结果仍受上述wire预算约束；非法嵌套模型token在native前拒绝，不据此保证宿主对任意malformed点对的原子性。撤销可替换Curve，后续应重新取得当前wrapper。旧`curve-wire/{live-v1,replay-v1}`保留raw功能记录，但组合诊断helper重复释放cached Identifier，其cleanup验收已由修复后的结果替代；产品owned数组实现未改变。

`retake-core/{live-v2,replay-v2}`验收普通bridge的`Note.getRetakes`及四个RetakeList方法。先检查`getNumNotes`再取得既有Note；`generateTake(true,false,true)`返回实际take ID（本样例为1），不应把ID当作数组索引。实际count由1变2，active保持0，新增duration／pitch／timbre seed为1／0／1、liked=false；生成只改变记录，不代表波形已生成。`setActiveTake(1)`及`deleteTake(1)`返回VOID，删除active时回到base0并移除1；不存在的active ID为官方无变化。调用者以`Project.newUndoRecord`分开三笔事务，逐级undo／redo／undo恢复；删除的两项变化在一笔事务中恢复，不承诺内部action节点数。该范围仅样例既有attached Note及新生ID1，未验删除base0、任意flag组合或失效wrapper；没有新增公开Retake C方法。独立原始列表按源文件和完整native core核对，全部owner／session与重开后的模型／history／文件恢复通过。

`arrangement-selection/{live-v2,replay-v1}`验收编排视图的干净片段选择。以`SV.getArrangement`、`ArrangementView.getSelection`取得选集后，`ArrangementSelectionState.selectGroup`接收Ref句柄并返回null；普通歌声main Ref拒绝。`getSelectedGroups`返回的每个嵌套模型仅含`__handle__`，调用者应使用完整方法名如`NoteGroupReference.getTarget`，并逐个`bridge.free`。不要依赖嵌套模型具有`__type__`字段。`unselectGroup`和`clearGroups`的BOOL表示是否提交了暂存编辑，干净状态返回false也会改变选集；用`hasSelectedGroups`及实际数组读回判断成员变化，修改前检查`hasUnfinishedEdits`。本次跨轨道两片段多选／取消／清空及歌声main拒绝、原空选集和当前编辑上下文恢复通过，没有新增history；不外推pending提交或持久回调的注册／解除。`Track.getGroupReference`实参与`NoteGroupReference.getIndexInParent`返回均含main：Lua1 main、Lua2首extra。

句柄编号包含槽位代际；客户端只能保存返回的编号，不应以编号索引512项数组或自行构造。free、工程重载和mock reset均保留代际记录，旧编号不能解析为替代对象。对过期接收者调用返回`-32004`（裸方法及完整类名方法一致），过期对象参数返回`-32602`；合法但过期编号的free保持幂等成功，不影响新登记项。每个槽位用尽正int32编号后永久退役，不回绕；512是同时容量，不是累计分配上限。编号只在当前服务进程内有效，重连到新进程后必须重新取得根对象。

live结果树编码与完整响应共用句柄检查点。`bridge.call`／`bridge.root`的完整成功信封放不下时，只释放本次新登记、尚未发布给调用者的原生引用，并恢复已有句柄被本次编码改变的类型；既有编号及owner保留。失败分配仍消耗该槽位的代际，不回收编号。该清理不撤销宿主方法已经执行的模型修改或撤销记录，不能据响应失败盲目重试写入。

`owner-publication/live-v1`及独立`replay-v1`通过真实C的小缓冲／长id工厂与callback创建失败、后续槽位复用、既有对象继续可用及完整模型保持。嵌套新旧对象、已有类型恢复、连续失败不耗尽槽位及受控失败分支由`test_bridge_json.c`隔离回归覆盖；不把它们扩大为全部对象组合的实机证明。

修复前实机证据见`captures/revalidation-20261018/handle-identity-v1/baseline-v1/`：旧编号读到另一轨道，过期free使新登记项失效；工程重载后也复现。修复后[live-v1](../captures/revalidation-20261018/handle-identity-v1/live-v1/report.json)共3,143 RPC／2,105检查，含520轮分配／释放、复用后stale bare／qualified接收者、对象参数和stale free／同副本重载，全部通过；完整内容、曲线、属性／FX及原生所有权回归另通过。编号耗尽／退役和512同时容量由实际live bridge.c的隔离C测试覆盖，未称为实机最大容量验证。该编号机制不证明底层weak target在模型删除后仍有效，详情见[C ABI专项](C_ABI_REVALIDATION.md)。

共享 envelope parser 要求顶层 object、params object，以及缺省/string/number/null 的 id。错误码包括 JSON 解析失败 `-32700`、envelope 错误 `-32600`、参数错误 `-32602`。本页没有宣称完整 JSON-RPC 规范符合性。

播放C入口的已知音频观察：`audio-acquisition/{process-live-v4,process-replay-v1}`以独立fixture验证实际worker C `sv_playback_play`／`pause`／`seek`，Windows进程loopback按exact PID／creation FILETIME采得左997Hz／右1499Hz并与原WAV独立匹配；paused与录音末尾50ms为量化底噪。采集器Stop及COM／文件／进程handle清理通过，原样例模型、history和文件恢复。`tools/process_audio_capture.cpp`是独立诊断工具，没有新增音频RPC或公开C导出；固定48000Hz／stereo16只描述采集文件。该路径需要Windows进程loopback支持，本机build26100实际通过；不证明三库合成、离线导出、其它音频后端或任意seek波形对齐，也不替代回调同步合同。

### 保留结果与分页（live）

`bridge.call`可显式提供`retainResult:true`，成功只返回`{"__result__":token}`，保留完整原生结果，不先受2048字节编码限制。默认调用保持原合同。缓存最多64个owner，与模型句柄分开；调用前检查容量，满时不执行宿主方法。原生结果复制失败或完整响应失败仍可能发生在宿主方法执行之后，不能据此重试修改。

`bridge.result.read {handle:token,path?:[],offset?:0,limit?:32}`只读取已保留的值，不再次调用原方法。`path`最多8段，每段为零基非负整数数组索引，或非空、无NUL、合法UTF8且小于96字节的字典键；只允许普通字典，不访问模型属性。字典路径每层最多扫描4096项。选中数组时，`offset`为0..count，`limit`为1..64，返回`{value:[本页],count:完整数量,offset:起点}`；offset等于count返回空页。选中非数组时返回`{value:所选值}`，不能提供offset或limit。参数须为严格JSON整数，拒绝浮点形式、重复和未知字段。

每页仍遵守2048字节、累计512项及8层结果预算；`-32006`保留cursor，可缩小limit或用path进一步定位后重试，没有静默截断。完整响应容量失败同样保留cursor，并回滚未发布的模型句柄。分页产生的模型`__handle__`沿用普通结果owner合同，调用者逐个`bridge.free`；释放cursor不会释放已发布的模型owner。

`bridge.result.free {handle:token}`返回`{freed:true}`，旧编号返回`{freed:false}`；失败的原生释放返回`-32005`并保留owner供清理。cursor编号独立于模型编号，不可用作`__handle__`。缓存记录创建时的环境和callback epoch，`session.finish`、真实C end及工程重载后read返回`-32004`；客户端应在同一session结束前完成分页并释放。工程重载释放全部缓存。此机制持有返回值，未将模型weak target变成跨删除或跨undo稳定对象。

本轮实机证据位于`revalidation-20261021/native-bridge-coverage`：`nonui-live-v2`验证精确整数和TimeAxis换算；`paging-live-v2`从一次保留调用完整重建208对Curve点，并覆盖字典路径、scalar、独立模型owner及finish到期。`native-before-v1`／`native-after-v1`核已捕获tracks／TimeAxis／current／history与源／副本字节保持，真实C end和最终inactive通过。计算接口本次返回官方允许的空数组，未据此声称非空声学数据已验证。

`native-275-sweep/live-v1`进一步在同一PID逐项请求全部275个非UI目录方法：1248总RPC／496次原生通用调用、275项均至少一次成功result、六域及847项代表性读回通过，零错误响应。setter主要作用于owned clone，Project集合及Retake使用临时成员；`finalize-v1`真实C undo／redo／undo及同进程native重开后，`native-after-v1`确认四域和clean history恢复。没有重启、产品构建／部署或外部Lua执行。本轮正常请求通过不等于每个方法全部参数／拒绝／undo／通知／寿命分支均已验证；独立`native-275-sweep/replay-v1`复算15,786项通过；具体请求与限定结论见生成的SDK_ACCEPTANCE表。

### 原生事件回调（live）

2026-10-23实现修正：SV 接收者改为 SDK 持有的原生命名空间，避免使用环境构造时已释放的`env+88`；finish保留引用，discard在销毁环境前释放。修复版已部署，[双客户端实机验收](CLIENT_HOST_ACCEPTANCE.md)各275项正例和275项选定反例通过，包括实际timer事件及finish。历史失败记录保留，原堆错误的首个破坏写入／唯一原因未证实；见[缺陷证据与验证范围](ARTIFACT_VERIFICATION.md)。

`bridge.callback.create {}`返回`{__handle__:id,__type__:"ScriptCallback"}`。把这个结果或`{"__handle__":id}`作为普通`bridge.call.args`参数传给原生方法，例如`SV.setTimeout`的第二参。它是真实Lua Function的原生wrapper，collector固定返回nil；不提供调用者Lua代码或同步业务返回逻辑，`session.eval`仍未开放。

create失败时关闭未发布collector并释放其native owner。响应容量失败时，调用前已有active session则保留调用者的会话；已有inactive环境则只finish本次开启的会话，不销毁环境及其原有工厂owner；调用前没有环境则清理本次创建的环境。原生求值错误仍可按既有合同销毁环境，此时不为删除旧collector再创建环境。`owner-publication/live-v1`实测上述三种响应失败归属及失败后的可用性；导航／求值错误分支为隔离回归范围。

`bridge.callback.poll {handle:id,limit:8}`返回`{events:[...],dropped:0}`；limit为1..8整数、默认8。每个事件有`argc`和非nil的`arg1`、`arg2`等字段，所以nil位置仍可从argc判断。每collector保留32条，之后的事件计入dropped。包含JSON-RPC信封与转义后id的完整成功响应写入调用者缓冲区后，才移除本次事件并清空已回报的dropped；结果树能编码但完整响应放不下时，同样保留事件及dropped，释放本次未发布结果新建的参数句柄。容量不足返回-32006；连完整错误都放不下时按公共C入口合同失败并清空输出。原生脚本或队列确认错误返回-32005。这里的成功边界是完整C响应，不承诺网络断开后的投递确认。mock仍只实现原有方法子集。

事件可含递归字典／数组及模型句柄。嵌套模型结果只含`__handle__`，类型未知时使用完整类名方法；成功poll发布的模型owner独立于事件队列及collector，消费事件或free collector后仍须由调用者逐个free。相同Lua模型表的不同出现可能转换成不同包装器编号，不承诺token相同；应按返回的唯一编号分别释放，按模型的父对象／索引等核对身份。工程重载清除旧模型及callback句柄；旧timer通过环境弱引用检查跳过调用，这不承诺物理取消已排队任务。代表性实机与独立复算见`callback-lifetime/{live-v2,replay-v2}`，不扩称任意异步／并发寿命。

2026-10-20新增的`test_bridge_json.c`隔离回归覆盖小响应缓冲、长id占用、未发布对象句柄释放、确认失败及扩大缓冲后有序取回32条事件。`rpc-followup/old-live-v2`实际C复现两种容量失败均丢前8事件；`live-v1`及独立`replay-v1`验证失败后仍从1开始完整交付32事件，dropped8只确认一次，guard保持。此前真实timer和生命周期证据仍按`expanded-capabilities/bridge-live-v4`原范围适用。

创建collector显式开始SDK session；`session.finish`或真实C `sv_session_end`使其过期，poll返回-32004，作为函数参数使用返回-32602。C newUndoRecord的通用commit计数变化不会误使其过期。`bridge.free`关闭collector并释放其native owner；宿主已经复制的timer/job继续按自己的寿命运行，不承诺取消任务。工程重载重置handles。没有`session.end` RPC；C end的pending-timer分支由同一GUI callback内先排timer、再结束env的native验收覆盖。旧的死协程错误来自slot10函数结果双重弹栈，已在私有求值器修正，原失败保留为历史证据。

`ArrangementSelectionState.registerSelectionCallback`已在`selection-callback/{live-v1,replay-v2}`验收：传入collector后，实际选择片段收到`{argc:2,arg1:"group",arg2:true}`。注册返回null，不返回取消句柄；完整静态函数证明重复注册会追加，nil不是解除方式。`session.finish`使公开callback过期，但原生登记仍保留；后续Lua求值会清除宿主暂停标记。`bridge.free`只关闭collector。需要移除持久listener时，调用真实C `sv_session_end`结束所属环境，或使用已验证的工程重载；当前没有`session.end` RPC。本次GUI内直接读登记表，确认finish保留、C end移除、新collector再触发及最终清理，原空选集／编辑上下文／工程和history均恢复；不外推clear callback、TrackInner接收者或并发行为。

`ArrangementSelectionState.registerClearCallback`另由`clear-callback/{live-v1,replay-v1}`验收：它在清空时收到`{argc:1,arg1:"groups"}`，使用独立的clear登记数组。选择一个extra Ref时，先等另一个selection collector实际收到`group,true`以确认异步派发已推进，此时clear队列为空；随后干净`clearGroups`返回false、选集为空，clear队列交付一条`groups`事件并确认取走。最后真实C end移除同env两类登记，原UI／工程／history及所有owner恢复。共用寿命机制沿用前一项证据，不外推pending提交或TrackInner接收者。

### 原生空结果

`Project.getNoteGroup` 按 UUID 字符串查询未命中时，返回 JSON `null`。这是宿主的正常空结果，官方 Lua 对应 `nil`；数值索引越界仍按原生错误路径处理。私有调用层区分 NULL、VOID 和未知 tag，空结果及数组中的空元素均不读取值槽或建立对象 handle。

### `invoke.chain` legacy诊断

结果仍为`{steps:[...]}`，OBJECT值保留诊断地址形式；native真实结果在GUI持有到后续步骤或复制完成后释放，synthetic shell为借用。INT64按完整signed64编码，String经JSON转义／复制；整个结果须放入2048B缓冲，超限返回`-32001`并清理，不发布残缺JSON。ARRAY仍是首64项的诊断表示，不提供递归typed结果。`probe.p2718`直接取Document的Project槽，新增`raw`显示有效weak cell目标；`cast`新增`h/cell/value/unwrapped`，与旧`stage/msg`并存。参数解析、raw对象输入和多文档选择不因此获得通用支持；释放次数为隔离证据，非实机析构轨迹。

### `diag.chain` 诊断快照

此live诊断在一次GUI派发内读取typed模型，保留原字段：`pitchRaw`是canonical值，`undoState`/`stPitch`是owned clone指针/值，缺少Note或clone时仍保留原十六进制标记。导航复用C SDK，失败派发或未通过clone类型/跨度检查返回`-32005`，不返回部分快照。它不开始或完成caller session，不提供任意stale指针/并发删除安全保证。样例空组、C插入后非空、undo/redo及显式session保持的证据见`diag-chain/live-v1`和独立`replay-final`；活动clone分支没有新增live覆盖。

### 产品读取的六条live路由

这些路由只读取`params`的直接成员；显式索引须为JSON整数，不接受布尔值、字符串、`0.0`或超出int32的值。重复已知参数、错误类型及越界参数在GUI派发前返回`-32602`。未知扩展字段忽略，嵌套同名字段不会代替直接参数：必填索引仍缺失时报错，可选字段仍采用其默认值。公共信封检查另要求提供的`params`必须是object。

| 方法 | 直接参数与默认值 | 成功result |
| --- | --- | --- |
| `sv_get_track_info` | `trackIndex`缺省0，范围0..INT32_MAX | `{status:"ok",name,numGroups,mainGroupUuid}` |
| `sv_get_notes` | `track`缺省0；`ref`缺省0，允许-1表示主组；`max`缺省32，范围0..256；其它索引范围0..INT32_MAX | `{total,notes:[{p,on,d,dt,l,ph,lang},...]}` |
| `sv_timeaxis_info` | 无业务参数 | `{tempoCount,meterCount}` |
| `sv_timeaxis_get_tempo` | 必填`index`，范围0..INT32_MAX | `{index,blick,bpm}` |
| `sv_timeaxis_get_meter` | 必填`index`，范围0..INT32_MAX | `{index,blick,measure,numerator,denominator}` |
| `sv_get_project_info` | 无业务参数 | `{fileName,durationBlick,trackCount,playbackStatus,playheadSeconds}` |

索引均为零基。notes的`total`是完整组音符数，数组最多含`max`项；`max:0`仅返回数量。`p/on/d/dt/l/ph/lang`依次为实际C读取的pitch、组内onset、duration、detune、lyrics、phonemes和language override。`ref:-1`直接读主组；`ref:0`通过主引用取目标组。Tempo的`blick`对应C位置；Meter的`index`是数组索引，`measure`是C的零基小节索引，`blick`是该小节对应的时间位置，两者不能混用。

一次同步GUI回调完成模型导航、全部getter及借用文本复制。session归属在根Project getter之前确定；本次隐式开启的session在成功或失败后finish，进入时已有active session保留。SDK标量／数量getter原有的零值与失败歧义仍存在，例如TimeAxis count为0不构成更强的就绪保证。SDK `INVALID_ARG`映射`-32602`，`OUT_OF_PROJECT`映射`-32004`，`OUT_OF_RANGE`映射`-32007`，`UNSUPPORTED`映射`-32006`，其它可见SDK／收尾错误映射`-32000`，并带`sdkCode`与`cleanupCode`；分配／编码失败为`-32603`。目标轨／引用／标记超出现有数量与参数本身超界是不同错误。

### `sv_set_mixer_params` 的稀疏混音写入

live只接受直接字段`trackIndex`、`gainDb`、`pan`、`reverbMix`。`trackIndex`缺省0，显式值须为非负int32整数；三个写字段至少提供一个，且须为有限JSON数值。`gainDb`范围[-24,24] dB，`pan`范围[-1,1]。重复、未知、错误类型、嵌套诱饵字段及空写入整单返回`-32602`，不会先应用其中的合法字段。

本轮明确规定wire字段`reverbMix`为[0,1]归一化混合比例，映射完整v2 FX快照中的`reverb.dryWetRatio`。这是此RPC的显式定义，不以旧mock的`reverb.mix`单位作为native证据。先调用`sv_mixer_get_fx_params_v2`，只改变该比例并复用完整v2校验；`enabled`、`type`、`preDelay`、`decay`及其它所有FX字段保留，不因提供`reverbMix`而强行开启混响。完整输入验证及必要FX读取／校验先于任何setter。

一次GUI回调按gainDb、pan、reverbMix的顺序，只调用本次提供字段对应的公开C setter。每个setter保留原生撤销记录语义；三个字段的复合请求不是单个原子事务，RPC不另加撤销边界。session归属在根getter前确定，隐式调用在全部写入和读回后finish，调用者已有active session保留。

成功返回`{status:"ok",trackIndex,...}`，额外字段仅包含本次提供的`gainDb`／`pan`／`reverbMix`，数值来自实际C getter。Gain的系数与dB往返允许`16*DBL_EPSILON*max(1,abs(requested))`舍入误差，输出仍保留实际读回；pan须与请求double一致，混合比例须与请求的float32投影一致，读回异常不能变成成功。派发前按最长数值响应预留调用者容量；容量不足不执行修改。

参数、空目标及越界目标等`INVALID_ARG`／`NULL_PTR`／`OUT_OF_PROJECT`／`OUT_OF_RANGE`映射`-32602`，`UNSUPPORTED`映射`-32006`，其它SDK／读回／finish失败映射`-32000`。错误带`sdkCode`、`cleanupCode`、`completedFields`和`mutationMayHaveOccurred`：完成数只计成功返回的setter，后者表示是否已经尝试修改。中途失败保留已执行前缀，读回或收尾失败也不自动撤销模型／历史；不能将错误当成整单未发生而盲目重试。

### 选择、播放与历史的九条live控制路由

`sv_rpc_control.h`只解析直接业务参数。未知字段、重复字段和错误类型返回`-32602`；无参数方法接受缺省params或空object。选轨的`trackIndex`和`index`是互斥别名，即使值相同也不能同时提供；索引缺省0，显式值须为非负int32整数。Seek必须直接提供有限、非负的数值`seconds`；缺失、布尔、字符串或仅在嵌套对象提供值均拒绝，不能隐式跳到0。

| 方法 | 参数 | 成功result |
| --- | --- | --- |
| `sv_select_track` | `trackIndex`或`index`，缺省0 | `{status:"ok",trackIndex,trackName}` |
| `sv_get_selection` | 无 | `{status:"ok",trackIndex,hasGroup,groupTimeOffset}` |
| `sv_playback_play`／`sv_playback_pause` | 无 | `{status:"ok",playbackStatus}` |
| `sv_playback_seek` | 必填`seconds` | `{status:"ok",playheadSeconds}` |
| `sv_playback_status` | 无 | `{playbackStatus,playheadSeconds}` |
| `sv_new_undo_record` | 无 | `{status:"ok"}` |
| `sv_undo`／`sv_redo` | 无 | `{status:"ok",undone:<bool>}`／`{status:"ok",redone:<bool>}` |

选择和读回在同一GUI回调完成。`sv_select_track`返回setter之后实际选中的轨道索引及名称，不回显请求索引；官方选择器可能保持另一轨道，例如当前宿主对伴奏轨的既有选择限制。名称复制并经JSON编码，支持引号、换行和Unicode。`sv_get_selection`读当前Group Reference的真实time offset；没有当前轨时index为-1，没有当前组时`hasGroup:false`、offset为0，不将所有引用的offset写成0。选轨在修改前检查完整响应及各现有轨名所需容量。

播放控制复用现有C API，成功状态和秒数来自getter。状态词为`STOPPED`／`PLAYING`／`PAUSED`／`LOOPING`；当前宿主的pause对应停止态，不能凭方法名虚构`PAUSED`。Seek继续遵守C层样本计数范围限制，控制响应不证明可听音频输出。一般控制入口只finish本次隐式session，保留进入时已有session；SDK及可见finish错误保留`sdkCode`、`cleanupCode`、`mutationMayHaveOccurred`，`INVALID_ARG`映射`-32602`、`OUT_OF_PROJECT`映射`-32004`、`OUT_OF_RANGE`映射`-32002`、`UNSUPPORTED`映射`-32006`，其它映射`-32000`。

`sv_new_undo_record`仅标记下一次动作的事务边界，本身不创建模型撤销动作。Undo／redo返回现有C API的实际bool；false同时可能表示没有记录或内部拒绝，不能把它细分为一个未经C接口提供的原因。历史动作成功时，底层C API可能主动finish调用者原本active的session；这两条路由不承诺显式session始终保持active。bool接口也未单独暴露其内部finish错误，RPC不能补造该错误状态。

上述六条读取、mixer和九条控制已完成本轮完整构建及代表性宿主验收，证据见[product-controls/live-v2](../captures/revalidation-20261020/product-controls/live-v2/report.json)。六条读取与C快照／官方getter核对，错误输入保持模型；选中第0轨第2引用后读回真实offset `26107200000`，并恢复原选择。第1轨完整保留中文、emoji、引号和换行名称，选轨返回实际索引／名称，undo恢复。混音实际改变gainDb、pan和reverbMix，其余完整FX保持；分别执行三次undo、三次redo、三次undo并核对C模型及历史游标，另覆盖仅写pan的稀疏请求和显式caller session保留。

播放验收覆盖seek到2.5秒、非法seek保持原位置、实际`PLAYING`→`STOPPED`及归零的C读回；不构成波形或可听输出证明。最终采集的模型、TimeAxis及当前轨恢复，controller通过原生重开测试副本清理history至0/0/clean，源fixture和测试副本字节保持，报告为`restored:true`、`pending_remote_completion:false`。本批helper未采集automation曲线；生产header隔离回归另覆盖受控SDK／读回／收尾失败及session归属，实机范围不扩展到任意并发、失效对象或所有产品状态。

[live-v1](../captures/revalidation-20261020/product-controls/live-v1/report.json)保留为模型写入前的验收脚本失败：只读阶段session已inactive，脚本却要求重复finish返回true。修正工具为先检查active、按需finish并核对inactive后，使用同一DLL完成live-v2；产品代码未因此修改。[replay-v1](../captures/revalidation-20261020/product-controls/replay-v1/report.json)独立复算原始RPC和native证据通过，结论为`passed_product_controls_raw_evidence_replay`。

## 离线服务与实机的区别

### 共享scalar写入边界

`sdk/core/sv_rpc_scalar.c`由live和mock共用，只读取params直接字段。`params`必须是object，下面列出的索引和`value`均必填；索引须为非负int32 JSON整数，不接受布尔、字符串、小数或溢出。每条路由只检查它解释的已知字段是否重复，解码后的转义同名键也算重复；未知扩展字段保留兼容并忽略。嵌套字段不能补齐缺失的必填值。

| 方法 | 必填索引 | `value`合同 |
| --- | --- | --- |
| `sv_set_group_ref_time_offset` | `trackIndex,refIndex` | 完整signed int64 blick整数，允许负值 |
| `sv_set_group_ref_pitch_offset` | `trackIndex,refIndex` | 有限数值，范围INT32_MIN..INT32_MAX；C层向零截断后存储 |
| `sv_set_track_muted`／`sv_set_track_solo`／`sv_set_track_bounced` | `trackIndex` | JSON boolean |
| `sv_set_mixer_gain` | `trackIndex` | 有限数值[-24,24] dB |
| `sv_set_mixer_pan` | `trackIndex` | 有限数值[-1,1] |
| `sv_set_note_lyrics`／`sv_set_note_phonemes` | `trackIndex,refIndex,noteIndex` | 无嵌入NUL的UTF-8 string，允许空串 |

成功为`{value:<实际C getter结果>}`；例如pitch offset 2.75读回2。借用文本在GUI回调内复制，再完成通知和编码；只沿用各C setter的原生历史语义，`setBounced`仍不增加undo。整个成功信封包含转义后的id，在GUI／根导航前检查能否放入输出缓冲：数字预留相应类型的最大编码宽度，文本使用实际请求的完整JSON转义结果。容量拒绝不会调用setter；长id使连完整错误也无法容纳时，公共C入口返回-1并清空out，而非发布截断JSON。

session归属在根Project getter前记录，覆盖getter隐式激活后导航失败的早退；只finish本次隐式session，进入时已有active session保留。参数／C `INVALID_ARG`为`-32602`，其它可见SDK／读回／收尾失败保持此scalar路由原来的`-32000`映射。可完整编码的业务错误带`sdkCode`、`cleanupCode`和`attempted`；attempted只表示已经调用setter，不证明没有部分效果。写后读回或finish失败不自动回滚模型。容量／编码错误继续适用公共响应合同。

### `sv_get_track_name`／`sv_set_track_name`

这两个live入口要求params对象及必填的直接`trackIndex`，须为非负int32整数；setter还要求直接`name`。已知参数重复（含转义同名）、错误类型、嵌套替代值和非法索引拒绝，未知扩展字段忽略。名称合同保持为最多255个UTF-8字节、无嵌入NUL，允许空串；256字节及更长输入不会截断。getter读到现有名称超出同一缓冲容量时返回`-32006`，不输出部分名称。

成功保持`{status:"ok",name:<实际读回>}`，支持Unicode、emoji、引号、反斜杠和换行。setter在GUI前检查完整转义名称和id的成功响应容量；实际模型操作及getter文本复制在同一个GUI回调，session归属在根getter前取得，所有早退仅finish本次隐式session。错误保留`sdkCode`、`cleanupCode`与`mutationMayHaveOccurred`：参数及`INVALID_ARG`／`NULL_PTR`为`-32602`，目标轨不在工程为`-32004`，读取长度超限／`UNSUPPORTED`为`-32006`，其它SDK／收尾错误为`-32000`。不会为改名追加C setter之外的undo边界；收尾失败不撤销已经发生的改名。

### 旧 `sv_track_add_main_ref` 与正常库组引用

旧RPC仍按`trackIndex`从当前Project取得Track，这样取得的正常Track始终是attached；其主组和主引用已嵌入Track，C索引0已经存在。`sv_track_add_main_group_ref`的已验证合同只允许detached Track额外共享自己的主组，因此此旧RPC对正常工程轨返回真实`INVALID_ARG`（wire `-32602`），没有可成功的普通新增请求。本轮不放宽C合同、不补造成功结果，也不将旧mock初始化主组的行为当作live语义。

该兼容入口现用请求局部回调数据替代全局索引槽。`params`缺省或object，直接`trackIndex`缺省0，显式值须为非负int32整数；重复该已知键拒绝，未知字段忽略。完整成功响应按最大索引／计数在GUI前检查容量；根getter前记录session归属，早退也完成本次隐式session，调用者已有active session保留。保留真实C负错误码及非负结果读回，不额外执行`newUndoRecord`。业务错误带`sdkCode`、`cleanupCode`和`mutationMayHaveOccurred`；参数／空对象／目标范围类错误映射`-32602`，UNSUPPORTED为`-32006`，其余为`-32000`。错误消息区分attached限制、未就绪、目标缺失和收尾失败。

正常的“把当前工程库组加入轨道”使用现有`bridge.call`组合，不新增wire或C API：

1. `getProject`取得Project；在它上面调用`Project.getTrack(trackIndex+1)`和`Project.getNoteGroup(libraryIndex+1)`，保留真实返回的Track／NoteGroup句柄，并可用`NoteGroup.getUUID`核对donor。
2. 调用全局`create`，args为`["NoteGroupReference",{"__handle__":groupHandle}]`，保留返回的新Ref owner。factory返回的类型元数据可能是`Unknown`；作为对象参数传递不要求猜测类型名称。
3. 调用`sv_new_undo_record`后，在Track句柄上调用`Track.addGroupReference`，args为`[{"__handle__":refHandle}]`。官方返回索引为Lua一基；对应C索引为返回值减1。新引用按宿主范围排序插入，不保证追加到末尾。
4. 按需finish活动session，核对实际目标、索引及数量。对每个临时句柄恰好free一次；挂接后模型归Track所有，释放wire owner不等于删除已挂接模型。历史操作可能删除／重建Ref，故应在undo前释放此新Ref句柄，后续需要时重新查询。

本批[scalar-boundaries/live-v1](../captures/revalidation-20261020/scalar-boundaries/live-v1/report.json)及独立[replay-v1](../captures/revalidation-20261020/scalar-boundaries/replay-v1/report.json)首轮通过，未发生工具假设修正或失败重跑。15项实际导出C边界覆盖冷导航失败、重复直接参数、小容量／长id、caller session保持和旧main-ref的真实attached拒绝；五笔实际写入为两次Ref pitch offset、两次Unicode轨名和一次含引号／反斜杠／换行的lyrics，核对实际读回、通知收尾及相应历史。共享voice读取新增的重复参数及收尾边界仍按隔离回归范围解释，其既有实机读取证据见下节。

同批现有bridge组合完成普通library Ref的真实创建／挂接，核对donor UUID、文件音符、实际插入索引、默认offset、继承数据库及原有完整模型保持；所有临时句柄在undo前释放，随后undo／redo／undo均核对C状态与历史游标。最终采集的完整模型、TimeAxis、当前轨及history0/0/clean恢复，源fixture和测试副本字节不变，报告为`restored:true`、`pending_remote_completion:false`；收尾只读传输检查通过且session inactive。171份SDK／adapter源码及4项产物与本次完整冻结构建一致。本批不提供波形／可听输出、任意对象生命周期，或新建共享引用后的多引用编辑传播保证。

### 安装版本 descriptor 查询与直接绑定

`sv_get_installed_database {name,version}` 返回 `{database:{name,language,phoneset,languageOverride,phonesetOverride,backend,version}}`。两个参数均必填，直接字符串、非空、无NUL、严格UTF-8，分别小于64／32字节；版本是宿主的opaque identifier，不进行SemVer解释或旧版本选择。使用安装列表的准确name／version，在宿主manager锁内唯一选择当前preferred已初始化本地版本；七个有效空String逐槽构造后交官方producer生成，完整复制和释放后才解锁。它不建立工程session，不初始化声库、刷新账户或读取授权缓存，也不从目录／工程donor补造安装状态。

`sv_bind_installed_singer {trackIndex,name,version}` 在同一GUI callback内先查询，再于锁外复用 `sv_track_set_database`，成功返回 `{status:"ok",trackIndex,database:{实际七字段读回}}`。trackIndex必填且为非负int32 JSON整数。已知参数重复（含转义后同名键）、类型错误及嵌套替代拒绝；未知扩展字段忽略。查询失败不导航工程、不尝试setter。完整成功响应及id容量在setter前预检；保留已存在caller session，仅finish本次隐式session。不添加额外undo，沿用数据库setter已有历史行为。

无匹配／歧义或非法参数为`-32602`，未就绪为`-32000`及`sdkCode:-5`，目标轨不存在为`-32004`，SDK OUT_OF_RANGE为`-32007`，不可表达／容量不足为`-32006`。错误含真实`sdkCode`、`cleanupCode`和`attempted`；执行过setter后的读回／收尾／编码失败不会自动回滚模型，不能盲目重试。四条既有donor绑定别名保持原含义。mock以显式模拟目录构造descriptor，不是宿主库存证明。

本次接口、锁内所有权及shared RPC隔离回归已实现；正向host producer、三库绑定与合成尚未验收。当前宿主安装查询的NOT_READY仅表明该进程注册状态不可用，不能据此断言购买或授权无效；拒绝路径不作为正向完成证据。

### `sv_get_voice` 的稀疏声学结果（voice-c-v1）

该 endpoint 由 `sdk/core/sv_rpc_scalar.c` 统一编码，mock/live 共用，要求params对象及必填的直接`trackIndex`，值为非负int32 JSON整数。重复trackIndex（包括解码后的转义同名键）、错误类型／越界和嵌套替代值拒绝；未知扩展字段忽略。响应保留请求 id，并正确转义字符串；返回 `status`、`vdbUri`（有效数据库名称）、`vocalMode`（本地存储的 preset 标签）、`database`、`singers`、`spacing`。`database` 包含 `name/language/phoneset/languageOverride/phonesetOverride/backend/version`。名称与绑定描述不能证明音源安装或激活。

六项局部声学字段为 `loudness/tension/breathiness/gender/toneShift/consonantStrength`；未设置的 C float 是 NaN，JSON **省略对应键**，显式零仍输出。不能将缺省解读为零。完整 mode 参数字典继续通过官方 `getVoice` 读取；`vocalMode` 不是该字典，也不表示最终发声继承结果。非 NaN 的无穷值或非有限 spacing 返回 `-32006`，不输出非法 JSON 数值。

非法 index 类型／负数／int32 溢出返回 `-32602`，不存在的轨道返回 `-32004`，UNSUPPORTED及不可JSON表达的结果返回`-32006`，其余读取失败为`-32000`。业务错误包含`sdkCode`、`cleanupCode`和`attempted:false`。getter首错立即返回；session归属在根getter前记录，早退仅finish本次隐式session，已有caller session保留。读回完成后按调用方容量编码完整信封，容量不足为`-32006`，分配／编码失败为`-32603`；不套用bridge结果的2048字节限制。长id使完整错误也无法放入缓冲时，公共C入口返回-1并清空out。

实机 [sdk-live-v1](../captures/revalidation-20261018/voice-c-v1/sdk-live-v1/report.json) 的 11 轨结果及六种 index 拒绝，通过 [sdk-replay-v1](../captures/revalidation-20261018/voice-c-v1/sdk-replay-v1/report.json) 独立按原始响应与文件重放。NaN 省略、显式零、转义、id、SDK 首错及容量边界另由隔离 `test_rpc_voice.c` 验证；未将隔离场景宣称为全部实机边界。

`voice-setters-v1` 修复的是其下游公共 C acoustic setters：full 写八个 scalar，masked 只传选中键；未选值（包括 NaN／非法数值）不参与数字验证或覆盖。spacing 合同为0.5..2、consonant为0..2、singers为1..16；前两者 ordered 越界包括 Inf 拒绝，NaN 交官方转换，前五 float 无旧 UI 范围。非空 vdbUri 是有效绑定名称的 exact assertion；vocalMode 不被这些 setter 写入，换库仍走独立数据库绑定 API。

`database-setters-v1` 另修复公共 C `sv_track_set_database`／`sv_group_ref_set_database`：复制完整七字段并逐字段有界UTF8验证，在同一GUI回调完成类型／mainRef解析及session/history；不会用同名donor丢弃其它字段。已实测4绑定／8no-op／12history／20拒绝及完整恢复。API调用者提供known-good非空name描述；它不查询安装／激活。legacy `sv_bind_singer`／`sv_set_database` 从当前工程的主轨绑定寻找同名donor，再调用这条C路径；它不查询installed inventory，也不搜索额外Ref作为donor。

这两个live别名现在按JSON对象解析`params`：`name`解码后必须非空、无NUL且小于64 UTF-8字节；`trackIndex`缺省0，显式值须为非负int32整数。重复的name／trackIndex、嵌套同名诱饵、超长文本、小数／字符串／超范围索引不会被截断或代用为0。参数错误-32602，找不到目标轨-32002，无匹配可读主轨绑定-32602；SDK绑定、读回或session收尾失败-32000。成功schema保持`{status,trackIndex,name,language,phoneset}`，所有文本通过JSON编码。校验完成后在同一GUI回调查donor、复制完整七字段、执行setter与读回；成功绑定仍独立提交，已存在的session会先finish，读回产生的session也完成通知。失败不会撤销已完成的模型写入。专项和完整SDK离线回归通过；`bind-database-json/live/report.json`实际覆盖转义名称绑定、alias no-op、拒绝、C读回、undo／redo／undo与完整工程/history恢复。mock方法集合未新增这些live别名。

`sv_set_singer`／`sv_set_track_singer`现复用上述同一绑定与读回路径，移除原先只回显参数的假成功。两者保留`params.singer`及成功结果`{status,trackIndex,singer}`；返回singer来自实际数据库读回。名称、索引及错误规则与上述name别名相同，名称须精确匹配当前工程主轨已有绑定；仅在安装列表中出现并不足以作为这四个RPC的donor。`singer-aliases/offline-v1/report.json`保存严格C边界和完整live dispatcher隔离回归。`rpc-followup/old-live-v2`复现未知名称假成功；`live-v1`及独立`replay-v1`通过两个别名拒绝、转义键真实绑定、第二别名no-op、七字段C读回、undo／redo／undo和完整恢复；已安装声库的任意名称解析不在这条donor路径内。


实际 C Track/Ref 四入口的14写／13拒绝／42 history及恢复后的42完整官方voice已在 [独立重放](../captures/revalidation-20261018/voice-setters-v1/sdk-replay-v2/report.json)核对。上述C-only批次没有覆盖当时legacy `sv_set_voice` 的旧数字／字符串提取、double→int singers 转换和响应编码；以下为后续独立修复的live wire合同。`bridge.call` 的通用 dictionary 输入、preset／mode 参数写入与完整合成不在本批证明范围。

### `sv_add_notes` / `sv_batch_edit_notes` 批量插入

两个live别名均向指定轨道主组插入新音符；`sv_batch_edit_notes` 不修改已有音符。`params.notes` 必须为非空对象数组；`trackIndex` 默认0，显式值须为非负int32整数。完整数组在GUI派发前验证，已移除64音符截断。known字段重复、错误类型、非法pitch/time、嵌入NUL整单拒绝，返回`-32602`且不创建或插入音符。

音符字段默认pitch60、onset为前一输入音符的结尾（首个0）、duration为一拍、lyrics为`la`、phonemes为空。pitch接受有限0..127数值，通过原C setter保留官方转换；官方pitch getter为整数，小数不承诺存储为微分音。lyrics/phonemes使用JSON解码文本，不再截为31字节。

推荐显式`timeUnit:"blick"`，onset/duration须为非负signed-int64范围内的JSON整数，duration须大于0，且结尾不得溢出。不传timeUnit保留旧兼容转换：小于100乘每拍blick，小于10000000乘1000，其余直接视作blick；转换检查溢出，正浮点值截去小数部分。其他显式timeUnit拒绝。例：`{"method":"sv_add_notes","params":{"timeUnit":"blick","notes":[{"pitch":60,"onset":0,"duration":705600000,"lyrics":"歌"}]}}`。

GUI回调在首次Project／Track／主组导航之前记录session归属；缺少目标、分配失败以及后续失败均进入统一收尾。只在进入时没有caller session且查询／操作后确实active时finish，保留已有caller session。GUI内先创建并设置所有独立音符，再通过官方addNote路径一次事务插入；只释放本批保留的工厂wrapper。

成功保留status/diagStatus/trackIndex/added/notesCount/durationBlick/refreshed；durationBlick为本批最大结尾，只有本次实际finish了自有session且finish成功时refreshed才为true，caller session中的成功插入为false。导航／插入／释放／finish失败保留首个SDK错误，并返回cleanupCode、实际added和请求notesCount；不能假报整批成功，也不承诺自动回滚已插入前缀。响应仍受公共完整信封检查约束；写入后的编码／容量失败不会撤销模型变化，不是写前容量准入或全局原子性保证。

`batch-notes-json/live/report.json`验证非法尾项不改模型/history、Unicode及小blick的三音符C读回、单次undo/redo/undo、alias插入、显式session保留和完整工程恢复；离线覆盖65音符及受控工厂／setter／附加／finish失败。mock方法集合未新增此live endpoint。

### `sv_edit_note` / `sv_remove_note` 单音符操作

live入口要求params对象。索引`track`、`ref`、`note`默认0；显式track/note须为非负int32整数，ref只额外接受`-1`表示主组。其他负值、小数、布尔、溢出、known字段重复均拒绝。索引只从params直接成员读取，嵌套同名成员不影响目标；GUI内再检查真实轨道、组和音符范围。

edit至少提供pitch/onset/duration/lyrics/phonemes之一，完整解析全部字段后才GUI派发。pitch为有限0..127数值；onset/duration为精确int64 blick整数，onset非负、duration大于0；新结尾（含当前未修改的另一个时间字段）不得溢出。文本须为无嵌入NUL的JSON字符串，正确解码、不再使用128/192字节截断。remove只执行索引指定的删除。缺省索引保持原行为；建议调用者明确提供目标。

上述便捷 RPC 保留自己的非负 onset／结尾校验。公开 C `sv_note_set_onset` 与 `_in_group` 则按官方 Note setter 接收 signed-int64 组内时间，允许负值；`bridge.call` 的原生 `Note.setOnset` 也沿用官方行为。带正时间偏移的 Ref 可以引用负 onset 的音符。

公开 C 的 double pitch 先向零截断，再检查整数0～127，所以有限输入 `-1 < pitch < 128` 合法，`-0.5→0`、`127.5→127`。mock 的 C／通用 bridge 复用这一转换；mock `Note.setOnset/setDuration` 也按原生数值→int64转换截断小数，onset允许负值，duration在转换后仍须为正。通用 bridge 的signed64 JSON整数现保留精度；小数／指数仍经过double，typed C time参数保持int64。便捷add/edit RPC保留文中独立的pitch／时间范围校验。

现有公开C setter与事务边界保持：edit按pitch/onset/duration/lyrics/phonemes顺序执行，每个提供字段使用自己的撤销记录；这与批量插入的单次事务不同。GUI回调仅finish自身隐式session，保留caller已有session。成功schema保持status/noteIndex/remaining，noteIndex回显请求索引，remaining现返回真实组音符数；改变onset导致重排后应重新查询索引。

无效字段整单返回`-32602`，不会继续应用其余字段；SDK/finish失败返回实际sdkCode及cleanupCode。错误的completedFields只计成功返回的edit setter数，mutationMayHaveOccurred表示已尝试修改；晚失败可能已产生效果，不承诺自动回滚。`edit-note-json/live/report.json`验证拒绝不改完整模型/history、共享组五字段长Unicode读回及原逐字段undo/redo/undo、显式session中的编辑/删除、删除history和最终完整恢复；专项离线另覆盖精确大整数、受控中途失败、finish失败和入口派发拒绝。

`sv_set_pitch`复用上述单音符GUI owner，只应用pitch，不增加额外undo记录。`track/ref/note`沿用相同索引与缺省规则；pitch必填且须为有限0..127数值，重复已知字段、错误类型及嵌套同名诱饵拒绝。完整成功信封的最大尺寸在派发前检查。成功仍返回`{status:"ok",pitch:<实际C getter值>}`，保留一位小数编码；例如61.9写入后读回61.0。参数／目标范围错误为-32602，UNSUPPORTED为-32006，其余SDK或收尾错误为-32000，并保留sdkCode、cleanupCode及修改进度。`owner-publication/live-v1`及`replay-v1`覆盖样例一个已有组的单音符实际修改、拒绝、完整模型读回和undo／redo／undo；该组在样例中仅有一个引用，本批不证明多引用传播。容量及受控失败为隔离回归范围。

### `sv_set_voice` 的声学参数写入

live要求`params`为对象，trackIndex缺省0，显式值须为非负int32整数；至少提供一个声学字段。`loudness/tension/breathiness/gender/toneShift`接受有限且在float32范围内的JSON数字，按C合同不添加UI滑杆范围；`consonantStrength`为0..2，`spacing`为0.5..2，均在float转换前按原double检查。`singers`要求JSON整数1..16。重复的已知成员、错误类型、NUL／超长字符串、小数singers及float32溢出整单返回-32602，校验全部通过后才进入GUI／SDK；未知键忽略，不从嵌套对象提取参数。

可选`vdbUri`正确解码且小于256 UTF8字节，非空时按C setter断言当前数据库名称；可选`vocalMode`小于32字节，只断言当前存储的preset标签，不能用它选择preset。两者都不改变数据库／preset。只写mask中指定的八个声学字段，未提供字段保持。成功schema仍为`{status,trackIndex,vdbUri}`，vdbUri由实际C读回并JSON编码；SDK错误保留sdkCode，参数错误-32602、UNSUPPORTED -32006、其它失败-32000，不再把读回或通知失败当成功。模型写入已完成后出现错误不会自动回滚。

GUI回调内完成可选标签断言、masked setter、读回与收尾；本次隐式创建的session完成通知后结束，进入时已有session则留给caller finish。直接C接口接受的NaN／Inf不由JSON传输。示例：`{"method":"sv_set_voice","params":{"trackIndex":0,"tension":1.5,"singers":2}}`。专项与完整SDK离线回归通过；`set-voice-json/live/report.json`实际覆盖拒绝与通知、完整C位值、已有session保留、no-op及undo／redo／undo和工程恢复。mock方法集合未新增此live endpoint。

### Tempo／Meter 写入RPC

`sv_add_tempo_mark`必填`blick`和`bpm`，`sv_remove_tempo_mark`必填`blick`；blick为完整signed-int64范围内的JSON整数，允许负值，不经double转换，`0.0`或指数形式也不作为整数接受。bpm须为有限正数。`sv_add_meter_mark`必填`measure`、`num`、`den`，`sv_remove_meter_mark`必填`measure`；measure为非负int32整数，num／den为正int32整数，不额外要求den为2的幂。

四个live入口由`sv_rpc_timeaxis.c`解析params直接成员；缺失、错误类型、越界、重复已知字段返回`-32602`，不会默认成零、截断小数或使用嵌套同名字段。未知扩展字段忽略。完整成功响应无法放入调用者缓冲区时，在派发和修改之前拒绝；通过验证后，一次GUI回调导航到当前TimeAxis并调用对应公开C接口。只finish本次隐式开启的session，保留已有caller session。

成功仍返回`{status:"ok"}`；失败改为JSON-RPC error，保留SDK错误：INVALID_ARG映射-32602、OUT_OF_PROJECT映射-32004、UNSUPPORTED映射-32006、OUT_OF_RANGE映射-32007，其余映射-32000。错误容量不足仍沿用公共响应合同。最后一个tempo／meter标记的保护继续由既有C接口执行。setter已执行后发生finish或响应错误不自动回滚。

`test_rpc_timeaxis.c`的实际生产解析器隔离回归通过，覆盖精确int64、必填／重复／嵌套诱饵拒绝、四条C路径、受控SDK错误、session所有权和容量预检；完整dispatcher离线回归另核四条路由。`rpc-followup/live-v1`及独立`replay-v1`通过705600000blick处173.5BPM与measure3处7/8的真实增删、C值/位置读回及各自undo／redo／undo／undo；有两个tempo时缺失／错误类型／嵌套／溢出位置整单拒绝，完整模型/history保持。最终native重开样例副本并恢复history0/0/clean，文件字节不变。

### `sv_tune`／`sv_tune_track` 的稀疏声学写入

两个live别名现复用`sv_set_voice`的masked C setter及读回owner，写入目标轨道的tension／breathiness。`trackIndex`缺省0，显式值须为非负int32整数；至少提供一个支持字段，数值须有限且在float32范围内。只读取params直接成员；重复键、错误类型、未知字段及空写入返回-32602。显式vibrato／pitchShift尚无目标和单位合同，在其余参数合法时整单返回-32006及UNSUPPORTED，不先应用同请求中的有效声学字段。

成功返回`{status:"ok",trackIndex,tuning:{...}}`，tuning只含本次提供字段的实际C读回值，未提供字段保持；不再回显未执行的输入。session归属在获取Project之前确定，隐式调用完成通知并finish，原本active的调用者session保持。SDK和收尾失败保留实际sdkCode；写入后的读回、响应或收尾失败不承诺模型回滚。`owner-publication/live-v1`及独立`replay-v1`覆盖两个别名的真实稀疏写入、字段保持、非法／未支持输入拒绝、no-op、显式session以及undo／redo／undo和完整恢复。冷导航与受控错误路径另有生产片段隔离回归。


`sdk/backend/mock/server.py --port <port>` 以 loopback HTTP 运行 mock DLL，单线程，最大请求 65536 字节，要求一个十进制 Content-Length，不接受 Transfer-Encoding。bridge 支持的方法由 `sdk/backend/mock/sv_mock_bridge.c` 的表定义，mock 不等于宿主能力清单。

```powershell
python -X utf8 sdk/backend/mock/server.py --port 28766
```

本轮 SDK 构建运行 bridge JSON、mock bridge/JSON 边界、harness 3 项和 socket 6 项检查，其中 socket 测试调用共享 conformance 子集。日志见 [sdk-build.log](../captures/revalidation-20261018/sdk-build.log)。这不证明 live undo、FX、音频或观察者刷新与官方一致。

真实宿主现有[正常内容读取](../captures/revalidation-20261018/read-fixes-v1/deployed-content-v1/report.json)与[完整曲线读取](../captures/revalidation-20261018/read-fixes-v1/deployed-curves-v1/report.json)证据。encoder 支持嵌套数组，351条曲线的完整点集与示例副本一致，原7个非空集合编码失败已解决；超深、循环引用、累计元素过限及原有字节边界有离线回归。字节上限仍在完整 JSON 转义后判定。任意对象、全部 getter 和通用生命期不因这些结果而获得证明。

## 普通字典结果（structured-reads-v1）

live bridge 将未标注返回类（顶层传入 `Unknown`，嵌套传入NULL）的已识别原生 DynamicObject 字典递归编码成 JSON object。模型 wrapper 与普通字典共享同一 vtable，必须检查 `__ptr__` OBJECT 是否包含原生 weak handle；模型仍返回句柄。普通字符串键 `__ptr__` 本身不表示模型。目录有明确模型返回类的接口保留其句柄合同，其它未知原生对象仍按既有句柄路径处理。

`Note.getAttributes` 此前返回 opaque handle，现直接返回字典；调用方读取返回值，不能再对整份属性调用 `bridge.free`。`TrackMixer.getFxParams` 已通过受控注册提取加入生成目录，零参数，返回完整嵌套字典。这项 wire 行为变化不表示公开 C 函数 `sv_mixer_get_fx_params` 已支持；其 `sv_fx_params_t` 缺少 EQ filters/q、reverb type 等字段，当前仍返回 `UNSUPPORTED`。

公开 C 读取新增 `sv_mixer_get_fx_params_v2(mixer, &snapshot)`，输出 `sv_fx_params_v2_t`，完整保留官方 `room`、`postRoomEq`（3 个有序 filters，各含 freq/gain/q，以及独立 lowShelf）、`compressor`（attack/ratio/threshold）、`reverb`（type/preDelay/decay/dryWetRatio）。数值使用 double，按官方 getter 原值返回，不沿用旧结构未经核实的单位、范围或额外字段；type 枚举对应 clean/hall/room。这是独立的固定版本结构，旧结构大小和函数签名不变。live 同步在 GUI 线程校验 Mixer 类型、调用官方 closure、复制结果并释放唯一外层 native owner；输出完全归 caller 所有，无需 free，后续读取或 session 销毁不会使它失效。NULL 返回 NULL_PTR，错误对象返回 INVALID_ARG，无法派发返回 NOT_READY，未知或畸形结果返回 INTERNAL；失败不改变输出。不经过 bridge JSON 编码，不结束已有 session。mock 未建模这份完整 schema，v2 明确返回 UNSUPPORTED；旧 mock FX 不作为 live 证明。该getter本身只读；完整公开写入现由下面的v2 setter提供。

公开C写入现使用`sv_mixer_set_fx_params_v2`：先取得完整v2快照，修改需要的字段，再调用setter；若读取开启了session，最后由caller finish。C层转换官方`eq`／`dryWet`、canonical filter对象和整数type，拒绝非法范围／NaN／Inf，精确接受getter的float32端点投影。实际C写入、official/C读回、undo/redo及恢复见`captures/revalidation-20261019/fx-public/live/report.json`。`bridge.call`现能传递该嵌套输入，已验收getter字典的无变化往返；专用C setter的实际修改/history证据仍单独适用。legacy `invoke.chain`仍为flat参数并返回-32001；目录存在不代表全部高层场景都已验收。旧legacy结构无法无损映射，旧live get/set继续明确拒绝；mock完整v2也不虚构支持。

实机证据为 [bridge-live-v1](../captures/revalidation-20261018/structured-reads-v1/bridge-live-v1/report.json)：451属性／11 FX、1,526 RPC、6,901检查。每份 JSON 与原生owned结果相符，GUI线程观察到每个外层结果的cleanup。完整FX与文件相符；属性按官方投影比较，107个保存的phoneme `alt:0` 未被官方builder返回，逐条保留在 `file_only_differences`，不从文件补造。原 [native-v1失败](../captures/revalidation-20261018/structured-reads-v1/native-v1/report.json)保持不变。

空字典编码为 `{}`；属性与数组元素共用512项预算，混合深度8层。重复键或无效容器返回编码错误 `-32603`，超预算／字节限制返回 `-32006`。嵌套模型在外层释放前单独retain，编码失败回滚新句柄；这两项新增字典路径有离线测试，样例没有证明任意嵌套模型组合的实机生命期。mock 支持集合仍以其实现为准，没有因live字典能力自动扩大。

补充[变化输入核验](../captures/revalidation-20261018/structured-boundary-v1/matrix-sdk-v2/report.json)：11份不同FX配置含20个enabled效果器、变化的非零参数／正负EQ gain和clean/hall/room三类；12份显式属性override覆盖8种数值、布尔组合、English/arpabet与四个phoneme字段。完整451属性／11 FX的原生字典、wire及文件投影一致，原有容量／所有权边界不变。加载派生fixture后恢复原示例副本；这是读取／加载覆盖，不是setter／undo或音频效果证明。

另已补齐公开C language／detune两个原有getter导出，451个Note上902次GUI C调用与独立文件／官方标量读取一致。它们的C调用证据独立于字典wire；旧版`sv_mixer_get_fx_params`仍UNSUPPORTED，完整v2 getter见上文。

`sv_list_singers` 由 mock/live 共用的 `sdk/core/sv_rpc_singers.c` 编码，枚举各轨 mainRef 再 extra Refs 的有效工程绑定，按精确名称去重并保留首个描述；返回 `{count,singers}`，各项字段仍为 `name/vendor/version/lang/pitchRange/vdbUri`，其中 `vdbUri` 在本版本是数据库名称。完整收集后使用 yyjson 编码，不再固定截断为16项或手工拼接未转义字符串。两种列表查询均复用公共请求／响应信封，完整保留id；params缺省或object，其他类型返回-32602，未知扩展字段忽略。公共method解码与重复信封成员规则同样适用，不因此扩大其它legacy payload的校验范围。

共享GUI回调在count及可能触发冷启动的Project root读取之前捕获session归属。count为零、负错误、分配失败、scan失败或返回数量异常，均经过同一收尾；成功列表只使用scan实际返回的记录。只有进入时没有caller session且查询后确实active才finish，caller session始终保留。SDK查询错误保留为sdkCode，独立cleanupCode记录finish结果；查询成功而finish失败也返回错误。UNSUPPORTED映射-32006，OUT_OF_RANGE映射-32007，其余SDK／finish错误映射-32000。

列表查询及自有session收尾先完成，再编码完整响应。结果超出容量返回-32006 `resultTooLarge`，编码失败返回-32603；完整错误也容纳不下时，可写out清空，公共C `sv_rpc_dispatch`返回-1，不发布截断列表或截短id。这是响应一致性与资源收尾合同，不承诺因响应失败撤销宿主动作。

`sv_list_installed_singers` 现通过独立 `sv_singers_get_installed_count` / `sv_singers_scan_installed` 返回宿主已注册且初始化成功的首选本地版本，schema 同 `{count,singers}`。仅在线目录项排除；`version` 是本地版本标识（如201），`vdbUri` 是准确名称，`lang/pitchRange`现读取同一持锁manager entry的描述字段（+118h语言数组、+70h音域String），语言按宿主顺序用逗号连接；缺失描述保持空串，超出固定C字段容量则拒绝且输出保持。完整原生metadata读写／catalogue合并函数已核，字段可能来自catalogue描述，并不表示实际phoneme能力或强制音高边界；只对已筛出的真实本地版本读取，不能用描述记录证明安装。新增字段已由`voice-properties-acceptance/signed-in-live-v1`及独立`signed-in-replay-v1`完成真实worker C/RPC验收：三个language均japanese，Mai 2音域B3 - B4，Teto/AVER为空；容量拒绝输出保持，完整工程/history与文件字节不变。这是用户登录后同一进程的当前会话，不证明自动离线冷启动。宿主尚未注册或首选版本不可用返回 `code:-32000,sdkCode:-5`，不把未就绪当零安装；参数合同与 `sv_list_singers` 相同。它查询已有状态，不刷新账户或执行新的授权验证。build131585三个实际C/RPC结果与独立本地元数据一致，见 `installed-singers/{live-v1,replay-v1}`。mock使用其明确模拟的四条catalogue。旧工程伪库存和随后固定UNSUPPORTED均已替换；工程查询与安装查询保持独立。

installed实际查询只读取现有manager快照，不经Project root，不因本次共享收尾逻辑主动创建session；正常未激活session时不额外finish。installed错误不回退到工程绑定或模拟数据，进入时已有caller session也不结束。

公开 C count/scan 无固定16/8结果上限，返回非负数量或负的 `sv_error_t`。scan 的 NULL 输出为-2，非正容量为-3，容量不足为-7；失败不写输出，成功只写返回的记录。live `sv_is_voice_valid` 仅作精确工程名称匹配，NULL/空/读取失败均false；mock另有明确模拟的 catalogue。签名／结构／导出保持，旧截断和 substring 接受行为已改变。实机 [fixed-live-v2](../captures/revalidation-20261018/project-singers-v1/fixed-live-v2/report.json)／[fixed-replay-v3](../captures/revalidation-20261018/project-singers-v1/fixed-replay-v3/report.json)覆盖11轨／42Refs／5名称、worker/GUI、容量1/8/16/64及装饰名称反例；20个 extra-only 名称和字符串转义等在隔离测试中覆盖，不冒充实机最大规模证明。

legacy `sv_add_track` 仍要求显式`jsonrpc:"2.0"`，省略时返回-32600；公共信封的缺省版本兼容不会取消该入口既有的额外要求。它只解释params直接成员name／singer；已知字段重复在GUI派发、工厂创建或挂接之前返回-32602，包括JSON转义后相同的键。未知扩展字段及其重复保持兼容，嵌套同名字段不代替直接参数。params缺省或object；name／singer提供时须为无嵌入NUL的字符串。name缺省仍为`Track 1`，显式空name保持原行为；singer缺省／空串可用，非空仍返回-32000，数据库身份绑定需专用接口。

该入口使用yyjson解码name并编码响应，按真实C `sv_track_create`／`sv_project_add_track`执行；成功返回 `{status:"ok",trackIndex:<zero-based>,trackName:<decoded name>}`，创建或挂接失败不再返回旧末轨假成功，未移交owner在GUI清理。原有创建／挂接／undo及session归属合同保持；写入后的响应编码／容量失败不回滚已挂接Track，不能当成全局写前容量保证。`object-creation-v1/c-live-v4` 覆盖Unicode／emoji／引号／换行／反斜杠输入的实际C调用、读取、session和undo/redo/undo，源码边界测试覆盖错误传播／编码／拒绝。这不扩大bridge.call的容量或对象类型合同。

本轮[rpc-session-cleanup/build-v2](../captures/revalidation-20261020/rpc-session-cleanup/build-v2/report.json)完整SDK／adapter构建通过，[live-v2](../captures/revalidation-20261020/rpc-session-cleanup/live-v2/report.json)为`passed_rpc_session_cleanup`，独立[replay-v1](../captures/revalidation-20261020/rpc-session-cleanup/replay-v1/report.json)为`passed_rpc_session_cleanup_raw_evidence_replay`。九项实际导出C边界覆盖batch冷／caller导航拒绝、工程列表冷／caller读取及小容量完整错误／长id空out、add-track的name及转义singer重复无操作。冷session中实际插入两个音符，C与官方getter读回及undo／redo／undo通过；Unicode新轨add／redo选择index11，undo后的合法survivor由官方getCurrentTrack／getIndexInParent独立核对。redo重建主组UUID按合法格式及官方读回核验，不错误要求旧UUID保持；其余完整采集模型、TimeAxis及最终current／history0/0/clean恢复，源／副本字节保持，restored=true、pending_remote_completion=false。

保留`build-v1`隔离测试遗漏jsonrpc造成的失败，以及`live-v1`工具误要求新增轨道后current不变的失败；后者完整恢复且无pending，修正工具后同DLL完成v2，一次部署。171份SDK／adapter源和四项产物匹配冻结build-v2，`host-after.json`只读收尾通过、session inactive且无probe。本批installed共享wire仅有隔离覆盖，没有新增实机库存／就绪或音频证明；列表分配失败仅静态核查，不冒充实机验证，也不扩大为任意对象寿命保证。阶段3–7仍未完成。

这三个C Track接口的模型寿命与wire token独立：detached工厂对象由SDK native owner持有，finish保留，end／eval错误／工程open销毁未移交者；成功addTrack转交Project。返回裸指针不是bridge handle，调用方不得在对象删除、撤销或工程替换后继续使用。redo可生成新主组UUID及新模型地址，必须重新查询。实机创建／挂接及清理范围见[C ABI专项](C_ABI_REVALIDATION.md)的实际C批次，不能从导出齐全推断所有方法安全。

`sv_project_remove_track` 现同步在GUI校验Project与零基索引，再调用官方removeTrack closure。NULL／负索引／错误类型返回INVALID_ARG，index>=count为OUT_OF_RANGE，缺失selected Track或无法派发为NOT_READY；仅结束隐式session。删除使旧Track及其嵌入对象裸指针失效，undo重建后必须重新查询对象和主组UUID。`track-removal-v1/live-v1`覆盖首／中／末轨、5类拒绝、显式／隐式session及12次history；没有新增删除RPC或验证旧wire handle在模型删除后的普遍有效性检查，也不证明最后剩余轨道／dirty指示／FX及声库配置的undo保存。

最新[Var所有权核验](../captures/revalidation-20261018/curve-sdk-v1/ownership-v1/verification-v1.json)后，live registry每个槽位独立持有一个原生OBJECT引用，编码完成清理返回值；嵌套数组对象先retain，重复映射不重复retain，编码失败回滚新增handles。free/reset在GUI线程释放，root和registry查找也统一GUI线程。完整内容／曲线比较重新通过；原生跟踪观察到OBJECT 1->2->1和free后析构、String cleanup及嵌套ARRAY析构，扩展root／裸方法解析检查通过。详情和失败工具预期见[C ABI专项](C_ABI_REVALIDATION.md)。这不证明handle编号重用后的generation/ABA安全、所有消费者均无泄漏或reset派发失败后的完整恢复。

公开SDK曲线getter现通过官方thunk读取，但不受桥接的512元素／2048字节限制。[600点mouthOpening fixture](../captures/revalidation-20261018/curve-sdk-v2/boundary-v2/report.json)中SDK完整读出600点，bridge getAllPoints返回-32006的原响应保留，官方逐点get值另与文件核对。不要把该预期编码限制归因于宿主getter失败，也不要把SDK读取测试称为扩大了桥接wire容量。该fixture结束后已恢复示例副本并完整内容读回通过。


最后歌声轨删除的build131585合同补充：官方轨道菜单要求vocal目标删除后仍有vocal轨，回调仍调用原删除核心。Lua在无vocal survivor时已有fatal证据；SDK的NOT_READY是已验收保护，不能以等待消除，也不表示成功删除至零。`track-final-contract/static`与`track-removal-v1/boundary-reuse-20261019-v5`分别保存新UI静态事实和旧实机证据的当前适用性；没有重放已知fatal操作。
