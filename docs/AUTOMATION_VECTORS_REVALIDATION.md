# Automation 数组读取独立复核

适用 Synthesizer V Studio 2 Pro 2.2.1/build131585，承接 `d9ebdde`。证据根目录 `captures/revalidation-20261018/automation-vectors-v1/`。本批核验 get/getLinear 的 ARRAY 分支、借用整数输入与真实 native 结果所有权，并通过官方 Lua table 再比对。未新增公共 C API，未修改模型或重载工程。

## ABI 与所有权

`static-v1` 经 IDA MCP 捕获7完整函数及 ARRAY/INT64 两张13槽标签表；`static-replay-v2` 37检查，32条运行时不可变准入范围，包含前一批已证实的 evaluator、mode 与浮点常量。get `140BB89A0` 与 getLinear `140BB85F0` 仍从维护目录调用：BODY `(env-cell,Var*out,CallContext*) -> out`，arity1。

ARRAY metadata+8选择 tag+40：传入 value-slot 指针，解引用后 RTTI，返回真实 array object+10 的 header 或 NULL。`140733020` 按 header count+0C 检查 uint32 index，16B stride，经 element tag+60 拷贝 value，再按 tag+58 清理临时值。INT64 copy `1407FD4C0` 只有 qword load/store/ret；INT64 cleanup `1407067D0` 为 ret。因此本批允许同步读取的借用 INT64 子值，不能外推为可借用 String、OBJECT、ARRAY 的 owner。

固定调用栈 `SvThunkBorrowedArray` 使用已核验的真实 vtable `1415C6048`，refs0、capacity=count、空数组dataNULL；外层与整数子值均不作为 native owner 拷贝／释放。96次实际 tag+40 RTTI admission 指向预期 header。192个真实返回 ARRAY 的 owner 和非空元素 storage 与输入不同，读取后只释放真正结果一次，再逐字节比较借用 header 和全部513个输入槽保持不变。实际 ARRAY cleanup `14070A520` 在 oldrefs1 分支析构；这里没有逐次free追踪或逃逸所有权证明。

## 独立实机比对

从未变的源样例全部7条不同非空曲线（84控制点）及空 main pitchDelta，沿用前批501个文件定义 scalar 位置；每条生成 empty、singleton、all、reverse、duplicates、large513 六批。before/after 共192次 native vector 调用／20648值，与纯文件 SS/SD 精度 oracle 及留存 scalar 原始响应逐位一致，顺序、重复位置、空输出都验证。实际 C 全量点集、mode2/cubic、base count及working count0同时核对。

官方 Lua 路径使用已有 `sv_session_eval`，原始脚本与16份 TSV 全部保留。构造真正 Lua table 后调用 `a:get(x)`／`a:getLinear(x)`，同样192批／20648值与文件 oracle 一致；不使用旧skill的直接三参 engine槽猜测。

bridge 对空／非空 ARRAY get/getLinear 共32次返回 -32602：`parse_args` 不支持 ARRAY 输入，属于 wire 编码限制。native 与 Lua ARRAY 读取通过不能被这个拒绝否定，也不代表 bridge 已支持数组。40个 bridge handle 全部释放。513元素 native/Lua 测试超过现有 bridge 512输出上限，但本批没有扩展 wire 合同。

`live-v1` 10个native终态；`replay-v2`独立64237检查（v1为64212，仅v2补验session完整转移）从原始请求、native响应、TSV、RPC重新验证，不信任控制器的通过摘要。完整模型、所有已捕获history字段及源／副本保持。宿主仍PID64984/FILETIME134368819959163195；owner为 factory-arity-v1/deployment-v1/report.json，最新reference为本批live-v1/report.json。host-after-v1确认inactive/commits41、无probe、额外10秒存活。session.status的commits由33增至41：8次本批owned Lua session.finish完成回调逐次增加，实际model history始终count/cursor0且stamp不变；不是8个模型undo记录。source/copy SHA577adfb2…、adapter9f0448ed…及全部原build产物保持。

## 工具失败与交付边界

原 `static-replay-v1` 错误要求直接 `call [tag+60]`，实际为先load slot到RAX再callRAX；v2按真实指令修正。`helper-v1` 使用不存在的错误枚举导致编译失败，改用现有SV_ERR_INTERNAL后helper-v2成功。两份失败原件保留，均未调用错误宿主ABI。helper-v2冻结13源码，C11/O2/Wall/Wextra/Werror通过。

ABI旁注在 `sv_layout.h`；7条IDA函数注释追加并经MCP保存／读回，哈希见ida-v1/checkpoint.json。完整native regressions、guard自测及guard通过。产品仅layout注释变化，13消费者+layout与d9ebdde代码tokens相同，复用其13消费者汇编等价证据；没有产品重建／部署。checkpoint及commit-v1记录本批冻结源、证据与定向暂存，三份历史台账只提交新增前缀。

cosine mode、working/selected差异态、混合及嵌套owner、逃逸／并发生命周期、巨大端点、逐free、observer及音频尚未覆盖。全ABI目标继续active。下一项优先核验读取缺口及其实际消费者，不把本批数组通过称为全部读取完成。

```powershell
python -X utf8 tools/verify_automation_vectors_live.py --live captures/revalidation-20261018/automation-vectors-v1/live-v1/report.json --out captures/revalidation-20261018/automation-vectors-v1/replay-new
```
