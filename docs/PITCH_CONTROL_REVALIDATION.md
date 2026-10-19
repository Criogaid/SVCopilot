# 音高控制对象读取与桥接类型复核

适用 Synthesizer V Studio 2 Pro 2.2.1 / build131585。证据根目录 `captures/revalidation-20261018/pitch-controls-v1/`。本批完成正常样例的读取和桥接返回类型修正；未执行音高控制对象的增删改。

样例包含17个控制对象（16个point、1个curve），曲线有208个点。旧目录将 `NoteGroup.getPitchControl` 固定标成 `PitchControlPoint`，导致实际curve的普通 `getPoints` 在分派阶段返回unknown method。新目录使用 `PitchControl` 家族标记，桥接先解包仍由结果拥有的模型，再通过两个已核对的RTTI目标选择具体类；未知或矛盾类型使编码失败，不生成猜测类型的handle。

| 读取 | closure table | BODY | 有效合同 |
| --- | --- | --- | --- |
| NoteGroup.getNumPitchControls | 14159C308 | 140BB0550 | arity0，Group+1BC的int32，NUMBER |
| NoteGroup.getPitchControl | 14159AA18 | 140BB0780 | arity1，按环境index base转换；Group+180容器返回完整对象，包装其+8的NestedObject，owned OBJECT |
| PitchControlPoint.getPosition / getPitch | 141599DB0 / 14159B488 | 140BB6950 / 140BB6720 | arity0，TD1418ADFD8；int64 local blick+40 / float32 semitones+48 |
| PitchControlCurve.getPosition / getPitch | 14159BA80 / 14159A890 | 140BB5470 / 140BB5240 | arity0，TD1418AE000；同宽度字段，不同RTTI类 |
| PitchControlCurve.getPoints | 14159A018 | 140BB4790 | arity0，tree+60；owned ARRAY内含owned [int64 blick,double-from-float32]数组 |

以上BODY均为 `(env-cell, Var*out, CallContext*) -> out`；closure先将receiver调整+8，不能当作普通标量C函数调用。`static-v2` 经IDA MCP捕获3类注册、15个完整函数、7张表和2个RTTI描述块，`static-replay-v2`57检查与原始解包image逐字节核对。layout集中新增RTTI、字段和诊断所需table，并写明范围。曲线tree节点的key/value与已核对的Automation节点布局相同；GUI诊断按实际树遍历、检测重复节点并与count和独立文件预期比较，没有模型写入。

`legacy-live-v2`在PID66412 / FILETIME134368673029754368执行2个native load/run/unload终态步骤和508条RPC。`legacy-replay-v2`1335独立检查覆盖28个库组+42个引用目标组、38次控制对象返回；其中2次curve返回（同一库对象经library/reference两条路径）被错误标成Point。只对错误标签测试安全的普通 `getPoints` 查表失败，随后调用已确认正确的qualified Curve getter，没有将curve传给Point原生getter。原生诊断同时读取typed字段和完整官方getPoints结果，所有自有结果在GUI释放、缓存清理后卸载。

曲线完整桥接读取返回 `-32006 resultTooLarge`：208个外层元素加416个pair元素，共624，超过共享512元素上限，编码文本也超过2048字节。这是既有wire限制，本批保持该合同。完整208点在原生诊断中均可读取；文件保存的小数先转换到已静态确认的float32，再与原生字段和getter输出精确比较。每轮2次native步骤的before/after合计4次完整官方曲线getter；84次raw控制对象快照读取包括curve，并非84个不同对象。没有新增公共typed C音高控制接口。

`catalogue-v1`先证明旧3份JSON能精确生成原C表，再只改一个返回家族标记并重新生成4文件；没有手改生成C。原始JSON随后从HEAD恢复并逐一匹配生成时SHA，保存在baseline子目录。`test_bridge_json.c`以真实产品编码分支和替身RTTI覆盖point、curve、解包失败、无匹配和双匹配。`build-v1`完整SDK/mock/native regressions/guard和adapter构建均终态0；449份构建输入冻结。构建后产品C/H变化仅为旁注，checkpoint核对有效tokens。

精确旧测试宿主退出后，`deployment-v1`用detached flags启动PID64904，通过内部GUI open载入字节一致样例副本。`fixed-live-v2`2个native终态步骤、508条RPC；`fixed-replay-v1`1329独立检查再次覆盖相同70组/38返回，具体类型均正确，普通position/pitch getter通过，2次普通curve getPoints明确返回容量错误。全部捕获的轨道、引用、音符、混音、FX、数据库、声学、历史和当前轨道保持；源/副本SHA仍为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

当前宿主PID64904，FILETIME `134368799652264756`。adapter SHA `349fbaa1f0175e5744ad9b6d747f343529d83f2044de72c16d15aeedca509d12`；live archive SHA `dd34e5dffe33ea7dd8193d756aaa6120160866fc3cf3194166ab198dafe4bce2`。`host-after-v1.json`确认inactive/commits1、无遗留probe、源副本和产品哈希一致，额外存活10秒。7条IDA函数注释保留旧注后追加、保存和7/7读回；IDB SHA `555bc4a0f3237063dfe209ad4a12870605d7cdb6e9740f915a974b55af6b125c`。

失败和早期材料保留：static-replay-v1将实际MOVSS/CVTPS2PD写成CVTSS2SD的工具断言错误；legacy-live-v1没有预期到curve wire overflow而停止，已完成原生读且清理了handles/session；legacy-replay-v1错误要求保存的double小数与float32精确相等，v2按存储宽度离线重放原件，无宿主重跑；fixed-live-v1在active session门槛停止，0个native步骤，随后只完成部署自有session并进行fixed-live-v2。native-build-v1是仅raw字段的早期成功版本；实际legacy/fixed分别使用v2/v3。初始layout快照恢复首次未考虑Git LF/工作区CRLF，未改变证据；最终17个源快照逐一匹配原inventory SHA。

`public-surface-v1`重新确认公共头129个函数都在adapter DEF和实际PE导出中；live archive定义128个，dispatcher由adapter拥有；mock按合同排除dispatcher。DEF有一个重复remove_note行但无缺失导出。此清单只证明符号存在，`sv_acoustics_sample_f0`等UNSUPPORTED路径不因导出存在而成为已支持。最终 `layout-inventory-v2`为17源/480定义/166个SV_VA，144函数入口、22数据或未分类，53个词法函数指针命中；没有中部入口、字节不符或owner外裸宿主VA，仍不证明全部十进制偏移、签名或语义。

下一项沿本批可靠读数，静态核验音高控制对象工厂、add/remove/setter的接收对象、所有权和事务，再进入增删改。非空曲线的公共C读取、桥接大结果方案、getValueAt插值、ID/script metadata、真实pending、stale/reentrancy和音频均未覆盖。完整ABI复核goal保持active。

复放命令（输出须为新目录）：

```powershell
python -X utf8 tools/verify_pitch_control_reads_static.py --out captures/revalidation-20261018/pitch-controls-v1/static-replay-new
python -X utf8 tools/verify_pitch_control_reads_live.py --live captures/revalidation-20261018/pitch-controls-v1/fixed-live-v2/report.json --out captures/revalidation-20261018/pitch-controls-v1/fixed-replay-new
```
