# Note move 的时间边界、音高端点与邻接处理

本批接续 `ab106e2`，适用 Synthesizer V Studio 2 Pro 2.2.1 build 131585。证据目录：`captures/revalidation-20261018/note-move-boundaries-v1/`。完整 ABI 复核仍在进行。

## 重新确认静态输入

IDA MCP 新捕获 move `140BFA7F0`、caller `140BF71F0`、pitch getter `140BEA770`、saved end `140766650`、collection check `14070EA10` 五个完整函数及时间接口表。`static-replay-v2` 25项检查通过，64个原始字节范围成为实机加载门禁。

move 的有效输入为真实 NoteSelection、signed64 time delta、signed32 pitch delta、忽略的第四参数、实际 Ref 第五参数，返回值忽略。核心先求所选音符的最小 saved onset，加上 Ref offset，再把 delta 限制为不越过工程起点0。onset／pitch 均由312B originals 计算；pitch 的连续 add／store 指令间没有0–127 clamp。因此本批在调用前验证所有目标 pitch，覆盖合法0和127，不调用越界 pitch，也不改变公共 C setter 的拒绝合同。

原始 overlaplessPlacement 描述符控制邻接处理。正 delta 选 saved end 最大者，非正 delta 选 saved onset 最小者；左右相邻音符需要时通过真实 Group snapshot 准备，按保存的端点处理，均保留44,100,000最小时值。本批没有修改偏好、grid或Ref。

## 先读后改

继续使用根目录样例的字节一致副本。零偏移目标为 track6/ref1 的12Note组；非零偏移目标为 track8/ref2 的13Note共享组（offset22,546,009,892），同时从 ref1 别名重新导航读取。

诊断沿用已验证的选择、真实 Ref、getter、history和GUI线程所有者；新增独立 `note-move-boundaries` action，使用 `moveDeltas`／`pitchDeltas`，输出实际receiver、Ref、reserved0、时间／音高delta。所有模型修改都由宿主 prepare／move／commit 完成。默认 resize action仍不接受move输入。move准入还要求已初始化的原始placement设置为1；没有伪造设置或模型字段。

| 证据 | native终态／RPC／控制器检查 | 独立检查 | 范围 |
| --- | --- | --- | --- |
| admission-live-v1／admission-replay-v2 | 4／21／446 | 640 | 两个源目标只读准入，move0 |
| first-live-v1／first-replay-v1 | 4／25／603 | 1806 | 首个右邻接案例，move2 |
| live-v1／replay-v1 | 18／109／2020 | 14328 | 八个独立场景，move16 |

helper-v1编译通过并仅用于admissionOnly读取；helper-v2增加调用前placement1门禁，冻结18份依赖，重新编译并用于所有修改。独立读取通过后才运行首例；首例独立复算通过后才执行完整矩阵。

八场景为左右小幅邻接、左右最小时值、零／非零偏移工程起点、单选低音高端点及双选高音高端点。每场景两次原值相对delta，随后 commit／undo／redo／undo，再原生GUI重载样例副本；没有把重复首例计为第九个场景。

## 实测结论

- 64阶段、2698方法调用、776Note记录；2328官方getter标量与2328实际导出C标量匹配源文件、整数位移和邻居区间 oracle。另有880条别名Note记录／2640个C标量，实际 Group／Note 身份一致。
- 35条active typed clone，20条onset／12条pitch／8条duration的canonical与getter差异符合快照可见性；提交前保持文件值，提交及redo后才暴露新值。selected duration保持，邻接duration按宿主路径变化。
- 四次请求被工程起点限制。非零Ref案例得到local onset −22,546,009,892、absolute onset0；4条负canonical记录中2条由commit／redo后的getter读出。2个时间值明确区别于强制offset0计算。
- 7条canonical记录到达合法pitch0／127。没有把原生核心视为越界pitch校验层。
- 左右floor案例原本只剩16／32blick，宿主保留44,100,000；共8条canonical阶段记录。该最小值可能保留音符重叠，不表示公共C setter会静默clamp。
- 8次commit／16次undo／8次redo，每场景一事务，选择及邻居一起恢复。8次原生样例重载后完整已采集model／current／history及文件投影恢复，history0/0 clean。所有native步骤正常run终态并卸载，无未知远程操作。

## 保存、失败留证与限制

layout定义旁已有状态、证据及限制注释，无新运行时地址／偏移／签名。8条IDA函数注释保留既有内容追加，MCP保存并逐条读回；IDB SHA256：`fd63c520a70d3ffabfecd86ca6669e91a6f19cd1edf8c59347065fb256f15016`。inventory17源／523定义／182VA／71函数指针词法命中，owner外数字地址0、字节不符0，只是审查清单。

`product-v1/compare`54项检查确认13产品消费者字节、layout代码tokens、前次完整汇编／native regression／guard证据及全部产品输出哈希保持。本批实际构建并实测的是诊断helper，沿用前次产品验证，没有产品重建部署或新跑完整产品回归。

`host-after-v1.json`确认仍为PID64984／FILETIME134368819959163195，inactive，commits150→152→155→179；该bookkeeping与已清理的模型history分开记录。无probe，10秒存活，源工程／副本／adapter哈希保持。owner为`factory-arity-v1/deployment-v1/report.json`，最新reference为本批`live-v1/report.json`。

保留三个工具失败：static-replay-v1写错floor十六进制及指令形态，v2按原始mov／lea修正；tool-failure-v1中生成器误要求重复文案只出现一次，尚未写出新工具或调用宿主；admission-replay-v1在控制器尚未终态时过早读取报告而停止，未重跑实机，确认终态后用v2离线复算通过。该失败报告记录的是当时可变live报告的哈希，控制器正常收尾后已改变，未保存当时报告的完整字节，不能据此声称失败输入可逐字重放。原始native请求／响应和最终成功报告均保留。

未覆盖invalid resulting pitch、disabled placement、方向反转、任意重叠拓扑／重排、空选择／失效对象、完整UI父控制器、逐次free／observer／重绘／audio。完整CRUD及剩余ABI仍继续核验。
