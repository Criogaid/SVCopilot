# 剩余七处调用签名复核

适用 Synthesizer V Studio 2 Pro 2.2.1 / build 131585。7 个消费者调用点归并为 layout 中的 5 种类型：project open、binding unwrap、pool getter、pool entry、ntdll critical-section 操作。unwrap 仅有一个有效 DynamicObject 参数，返回借用模型或 NULL；project open 消耗拥有引用的路径 String，返回值忽略。pool 初始化、intern、pruning 存在辅助状态副作用，不能标为纯读取。

静态证据来自权威 IDA 的完整函数字节和指令；`inline-signatures-v1/static-replay-v3` 独立核对 43 项。锁目标的运行时身份、独立进程递归调用和静态导入目录限制见前一里程碑 `b0ee304`。原始 PE 重建目录不能独立命名两个旧 IAT 槽位。

`build-v2` 完整 SDK/adapter 构建和离线 native regressions/public guard 通过。`build-replay-v1` 473 检查确认仅 SDK 的 sv_thunk.o 改变，公共头、导出和导入保持。IAT 按真实函数指针类型读取；离线锁替身使用 LONG/NTAPI/LPCRITICAL_SECTION，避免通过整数别名读取函数指针对象。

部署 `playback-v1/inline-signatures-deployment-v1` 替换精确自有旧宿主后，以 detached flags 启动 PID **21328** / FILETIME **134368656666765123**。原生 GUI 方法加载字节一致样例副本。adapter SHA256 为 `72143455f7538d343e7697ff2de7ed4948d46238e6d952e8c9e5d5489575f564`；源/副本 SHA256 仍为 `577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098`。

`playback-v1/inline-signatures-reads-v1` 三轮 actual C/official/file 读取，独立回放 **41,694** 检查通过，42 引用/518 音符引用实例；含完整捕获 FX/descriptor/voice 状态和 31 个载入字节范围。普通、显式 session、空环境读取均通过，未播放或 seek。

`note-collection-setters-v1/inline-signatures-cold-live-v1` 三个 native load/run/unload 步骤终态通过。实际导出的 C Note 工厂经过产品单参数 unwrap，读到 detached 默认值，再通过 session_end 释放。独立 `factory-replay-v1` **1,111** 检查确认环境 NULL→连接→NULL、完整捕获工程/历史保持、32 个完整载入函数范围匹配。没有解引用已释放对象。它是正常路径的间接 ABI 执行证据，不是入口寄存器或精确 destructor 计数观察。

词法清单工具补识别 NTAPI/WINAPI 等调用约定。`layout-inventory-v3` 扫描 17 个源文件：51 个函数指针命中，其中 46 个在 layout；adapter 的另 5 个为 3 个系统 DWM 转发类型和 2 个自有 callback 声明。该范围内七处宿主/import 签名已归位；163 个 SV_VA 中 144 个入口、19 个数据或未分类，没有中部地址或字节不符，也没有 layout/生成目录外的裸宿主 VA。旧扫描器遗漏了 NTAPI 类型和三个 WINAPI 转发类型；词法命中仍不是全部十进制偏移、所有权、语义或 ABI 覆盖证明。

四条函数 IDA 注释追加保留旧注，保存后 4/4 读回；`ida-signatures-v1/checkpoint.json` IDB SHA256 为 `ebef2f1396180ab77f060ff6a07b25bf7a02f36997479ca228a002973bac40cb`。`postlive-host-v1.json` 确认 inactive/commits5、无遗留 probe、两个 DWM 模块来源及文件哈希保持，另存活 10 秒。

失败原件保留：build-v1 的 typed 替身揭示严格别名错误；static-replay-v1 的校验工具写错 RIP displacement，v2/v3 改为从实际指令求槽位目标。没有重试未完成宿主业务调用或把工具失败改写成通过。

前置产品基线已独立提交 `e7c28d4`，此签名修改另作提交。仍未覆盖 legacy diagnostic unwrap 的实机调用、Track 工厂专项、强制 pruning、并发竞争、异常/分配失败、任意 stale/pending、完整临时编辑态和全部 CRUD；完整目标继续。
