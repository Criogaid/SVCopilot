# Automation 实际 linear／cosine mode 独立复核

适用 Synthesizer V Studio 2 Pro 2.2.1/build131585，承接 `0e90e15`。证据根目录 `captures/revalidation-20261018/automation-modes-v1/`。样例全部曲线的 mode 为 cubic，前批仅通过 getLinear 强制走 mode0；本批补实际 field0／field1 的读取，并核验 cosine 精度。没有新增公共 API，也没有直接写模型 mode 字段。

## 静态 ABI 与数值预期

IDA MCP `static-v1` 捕获 evaluator、原生 cosine kernel、mode 文本 parser、curve loader、mode getter 五完整函数。`static-replay-v1` 30检查逐字匹配原始image，连同前批代码／数值常量共28条不可变范围在实际宿主准入；mutable CPU dispatch DATA不参与静态字节门禁。

getter仍经维护目录闭包，BODY `(env-cell,Var*out,CallContext*) -> out`，get/getLinear arity1，mode getter arity0，mode结果为真正owned String。evaluator有效三参 float32 `(Automation*,int64 blick,int32 mode/R8D)` 沿用前批已纠正类型。mode0直接linear，mode1在 float32 时间比例之后转double，乘原始字节 `44174154fb210940`，实际值为 **3.1415926535**，不是完整math.pi；再调用native cosine kernel `140A2C280`，double `(1−cos)*0.5` 后转float32 weight，float32两次乘法与加法得到结果。

`tools/automation_cosine_oracle.py`只读文件点集，按这些SS/SD边界舍入；常量使用原始IEEE值。数学cos由Python标准库实现，最终float32提升后的IEEE值在本批所有位置精确一致（含零符号）；不宣称两种cos实现对任意输入、CPU分支或巨大幅度普遍逐位相同。原 `automation_interpolation_oracle.py` 保持不变，旧证据哈希继续有效。

文件loader `140C39440` 的mode字段通过tag28转成owned String，交给 `140BE2D80` 精确文本parser，结果EAX写入typed curve+38。linear/cosine/cubic映射0/1/2，unknown回0仅静态确认；没有独立调用parser/kernel，也没有在未经核验的运行时setter上试探。

## 缺失场景与实机结果

`tools/build_automation_modes_fixture.py`生成两个新的缩小读取工程：从样例保留同一原始轨道及3个原始group/reference，43音符、30控制点、数据库／声库／voice参数及其它内容原样。保留4点、25点、单点曲线，并在第一个library group的空pitchDelta上补同mode空场景。只有组合范围及这些曲线的mode改为linear或cosine；源样例和原字节一致副本不变。

独立verifier将每个group的mode还原后逐字段与源group比较；轨道除选择的groups列表外整体相等，引用逐项属于原始轨道，所有项目metadata相等。它另外从每个加载文件推导完整音符／引用预期，检查实际native投影，不靠生成器或控制器的通过摘要。

`live-v1`在精确owned PID64984/FILETIME134368819959163195中通过内部GUI project-open依次打开linear、cosine工程，最后恢复原样例副本。复用已经冻结并通过的 `automation-vectors-v1/helper-v2`；没有新host ABI或探针代码，没有重建／部署产品。

每个mode覆盖4／25／1／0点曲线及181个文件定义位置（点本身、间隙内部、边界前后、负／零），合计362查询。12native终态及912RPC／7552控制器检查。`replay-v2`独立10135检查确认724native get＋724native getLinear、362bridge get＋362bridge getLinear与纯文件精度oracle一致；57个cosine位置区别于forced-linear。16个实际mode String读取／释放和8个bridge mode，实际int32 field0／1、16份C完整点集（120输出点）均符合文件。40个bridge owner释放；所有native结果status／tag／cleanup和GUI线程均核对。

`replay-v1`为10129检查的有效初版；v2补强每个新加载composition的独立文件投影和clean history，两个原件均保留。没有把工具的历史结果改写为新报告。

恢复后完整轨道、音符、引用、混音、数据库及voice读取与样例baseline相同，path/current/history全部保持；count/cursor0、stamp不变。`host-after-v1`确认inactive/commits44、无probe、10秒存活。session完成计数从41增至44，对应三个工程加载后的读取环境完成，区别于模型undo history；没有将其宣称为3次模型修改。source/copy SHA577adfb2…、adapter9f0448ed…和原build全部产物保持。

## 交付与边界

`sv_layout.h`在get/getLinear、mode getter和int32 field旁写明本批通过与未测范围。5条IDA函数注释追加、MCP保存并读回，IDB SHA `37ee6cd85448b7f8c8f099cc8030ba4f7f63cfc9680a8330d14b389ceeeb8fe7`。产品仅注释变化；`product-source-v1`核对13消费者＋layout与0e90e15代码tokens相同，并验证前批13消费者汇编证据仍适用。复用0e90e15的完整native regressions/guard自测/guard通过日志，并在checkpoint校验日志、原native/helper源码及当前代码一致；本批不将旧检查写成新执行。

checkpoint-v1因脚本沿用不存在的static-replay-v2/tool.py路径而中止；工具／报告／错误说明原件保留，改指实际static-replay-v1后在checkpoint-v2复算，不重跑宿主或改写失败。

这里证明的是补充fixture的正常读取，尚未证明运行时mode setter、undo、mode1 vector、working/selected差异态、巨大端点、任意参数类型、逐free、observer或音频。下一项继续Automation临时编辑态读取及剩余layout消费者证据，完整ABI目标保持active。

```powershell
python -X utf8 tools/verify_automation_modes_static.py --out captures/revalidation-20261018/automation-modes-v1/static-replay-new
python -X utf8 tools/verify_automation_modes_live.py --live captures/revalidation-20261018/automation-modes-v1/live-v1/report.json --out captures/revalidation-20261018/automation-modes-v1/replay-new
```
