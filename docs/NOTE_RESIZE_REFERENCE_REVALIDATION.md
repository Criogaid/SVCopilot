# 非零引用偏移下的 Note resize 复核

本批接续 `914d37d`，适用 Synthesizer V Studio 2 Pro 2.2.1 build 131585。证据目录为 `captures/revalidation-20261018/note-resize-reference-v1/`。

直接使用原样例已存在的引用：track8/ref2 与 ref1 共享13Note组，目标引用偏移22,546,009,892 blick，未对齐88,200,000吸附单位；track0/ref2 的23Note组首音符组内起点0，引用偏移26,107,200,000。没有修改引用偏移、网格、源文件或测试副本，也没有另造fixture。

## 先读后改

通过IDA MCP重新捕获官方 `NoteGroupReference.getTimeOffset` 的闭包表 `14159C378`、slot2 `B8D3B0` 和 BODY `BAE990`。`static-replay-v1` 15项检查通过，完整原始字节和既有resize/快照依赖组成64个加载核对范围。没有新增或复制公共合同、私有手写函数地址、字段偏移或签名。

诊断器把原来12Note样例的固定数量限制扩展为源文件声明的数量，并增加两个引用的独立C导航读取。实际模型对象始终由宿主持有，原生输入借用只在GUI回调内有效。

`admission-live-v1` 四个native终态/21RPC/443控制器检查；`admission-replay-v1` 794项独立复算通过：36Note记录、108官方与108实际C标量，以及49条别名Note记录／147个C值均与源文件一致。三个Ref偏移官方INT64和C读取一致，两个共享引用解析到相同Group和Note指针。只有选择、读取、导航恢复及session完成，resize调用为0，模型history保持0/0 clean。

## 非零偏移的实机行为

随后执行八个源文件定义场景：共享组的左右相邻裁剪、空隙、左右最小时值、左右双选，以及另一个组的工程起点限制。每场景两次像素差，调用真实Ref作为第五参数，flag0、实际division8/snap1网格，结束后undo/redo/undo并原生重载字节一致副本。

`live-v1` 为18native终态/109RPC/1982控制器检查；独立 `replay-v1` 为17650检查，全部通过：

- 64阶段、16resize、3113方法调用、912Note记录；2736官方getter与2736实际C标量匹配文件／像素／整数吸附 oracle。
- 36个时间值区别于强制offset0的计算，确认按工程时间吸附后减回引用偏移。未对齐的偏移还使左右最小时值结果分别为55,009,892与121,390,108，均满足44,100,000最小值，不能一律假设等于一个组内网格单位。
- 1640条别名Note记录／4920个实际C标量经每个引用重新导航获取，与同阶段所选组的可见值一致，Group和Note指针身份正确。
- 工程起点限制产生4条组内负起点canonical记录，其中2条在commit／redo后由官方与C getter公开读到；最终绝对起点为0。提交前仍读原始快照。负组内时间不是这条私有宿主路径的读取错误，也不改变公共setter的校验规则。
- 34条active typed clone、12条onset／24条duration差异、group pending与相邻指针均符合预期。8commit／16undo／8redo每场景一事务，选择及相邻音符一起恢复。八次原生样例重载后，完整已采集model/current/history和文件投影恢复，history0/0 clean。

## 保存、验证与边界

对应layout定义旁已注释；9条IDA函数注释保留旧文并追加，保存、读回通过。IDB SHA256为 `9118cd667737bf0ec2334a74cbd194bd658e0f96ee1922b0d64f216b0dbc582f`。

新诊断helper构建通过，冻结18份依赖并实机使用。产品源码字节与layout代码tokens保持上一里程碑；`product-v1` 54项检查确认13消费者完整汇编、既有native/guard日志和全部产品输出哈希仍适用。本轮沿用上一里程碑的产品回归结果，没有重新构建、部署或声称新跑完整产品回归。

最终 `host-after-v1.json` 确认PID64984 / FILETIME134368819959163195，session inactive、commits95→97→121（读取准入和修改session完成，区别于已恢复干净的模型history），无残留probe，10秒存活，源文件／副本／产品哈希保持。最初只读审计因父目录缺失无法写出v1 JSON，创建目录后用 `host-before-v2.json` 正常留证；该工具文件错误不是宿主ABI失败，见本批失败记录。

owner仍为 `factory-arity-v1/deployment-v1/report.json`，最新reference为本批 `live-v1/report.json`。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0、字节不符0；不等于全部ABI通过。

仍未核验flag1、完整GUI控制器、其它网格／设置模式、任意offset极值、逐次free／observer／重绘／audio完成。继续剩余输入分支和读取缺口；完整ABI goal保持active。
