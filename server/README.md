# SynthV 宿主 MCP 服务

`server/` 是 Synthesizer V Studio 2 Pro（已核对 `2.3.1.0`）的进程内 Streamable HTTP MCP 服务，监听 `http://127.0.0.1:28765/mcp`，提供 `sv_host_info`、`sv_project_overview`、`sv_eval`、`sv_list_singers`、`sv_set_singer`、`sv_vocal_mode_inheritance`、`sv_phoneme_timing`、`sv_synth_changes`、`sv_save_project`、`sv_open_project`、`sv_add_audio_track`、`sv_extract_notes`、`sv_render`。

所有宿主读写都派发到界面线程执行：服务端子类化宿主经 `dwmapi.dll` 转发入口最先传入的顶层窗口，向它发送带 token 的消息；没有可用窗口时改用界面线程上的 `WH_CALLWNDPROC` 钩子。启动画面销毁或宿主一时忙于别的工作时，发给界面线程的消息可能在接收前失效。单次发送超时且回调还没启动时，`ui_run` 用同一个 token 重试。锁内的 `running` 标记保证同一请求至多执行一次。回调 30 秒内仍未开始时返回 “The host UI thread is not available yet”。

`sv_save_project` 调用宿主自己的 `Document::save`（与菜单 File > Save 相同，含最近文件列表与“未保存”标记的更新）。带 `path` 时先把工程的文件路径换成该绝对 `.svp` 路径（与宿主 Save As 回调相同），再调用同一个保存函数。若保存目录改变，先让宿主按旧工程位置解析音频轨的相对路径，再按新位置重算（跨盘等无法相对表示时用绝对路径）。所有路径准备好才一起切换，未写出时同时恢复音频引用。保存前拒绝相对路径、非 `.svp`、不存在的目录、宿主恢复目录，以及未带 `overwrite=true` 时覆盖当前文件以外的已有文件；保存后按目标文件的修改时间判断宿主是否写出，未写出时恢复原路径并报错（宿主可能另外弹出自己的 “Save Failed” 提示）。

`sv_open_project` 调用菜单 File > Open Recent 使用的同一个加载函数，打开绝对路径下已存在的 `.svp`。打开前先每 100 ms 读一次合成器的待合成任务数（宿主导出时等待合成用的同一个计数函数，见 `sv_render`），等它连续 0.5 秒为 0 再加载（宿主在编辑约 90 ms 后才把合成任务入队，编辑刚结束时读到的 0 不算数），最多等 180 秒，超时报错且不打开；若无法读取计数则直接报错并保留当前工程。原因：用 `sv_eval` 改了组参数、另存后立即打开新文件，被改的组在之后的导出里一直是旧音频，等待或重开同一文件都不会恢复，也不报错；先等合成完再打开就不会出现。调用前还会在宿主外检查文件是 JSON 对象且含 `tracks` 数组；按宿主自己的规则判断未保存修改（当前撤销项的标记与 `Document::save` 记下的已保存标记不同），有修改且未带 `discardChanges=true` 时拒绝；宿主在主窗口之外还显示着带标题的窗口（例如上一次打开留下的询问）时也拒绝，避免叠出第二个询问。打开成功的判据是 Document 换上了新的工程对象且其文件路径就是目标文件；此时像 `Document::save` 一样把已保存标记设为新撤销历史的当前标记，所以刚打开的工程不算有修改。加载时若某分组超过 10% 的音符与下一个音符重叠、或在其前 1/32 音符以内结束，宿主会询问如何处理（“自动清理”/“我会手动处理”/取消）。`noteCleanup` 代用户回答：默认 `keep` 等同“我会手动处理”，音符保持文件原样；`clean` 等同“自动清理”，宿主把这些分组里间隙不为 0 且不超过 1/32 音符（含全部重叠）的音符结尾对齐到下一个音符的开头，与下一个音符同时开始的音符被删除，此后工程与文件不一致，已保存标记设为不可能匹配的值，算未保存；`ask` 照旧弹框。代答的做法：宿主启动时把加载函数里调用询问函数的 `call rel32` 改指向映像附近 ±2 GB 内分配的跳板，跳板转到服务端的钩子，此后常驻（见下文“打开与导入保持原样”）。钩子核对闭包的虚表后，以选定答案调用闭包（与用户点选后宿主自己的回调相同），再像询问函数那样销毁按值传入的 `std::function`。`ask` 时钩子把调用原样转给询问函数，宿主照常弹框。打开结束或放弃时答案恢复为 `keep`。代答发生时结果附 `noteCleanup`（`answer`、`groups` 分组数、`note`）。询问函数、调用点、闭包虚表、调用与销毁函数、答案处理函数的地址与前导字节都单独核对，不匹配时只有 `keep`/`clean` 报错，`ask` 与其余工具不受影响。宿主先弹其他询问时（`version` 低于 180 的 SV1 文件会询问“转换”还是“直接导入”；或 `noteCleanup="ask"`），工具每 200 ms 检查一次，最多等 60 秒由用户在宿主窗口作答；询问窗口关闭约 1 秒仍未换工程即视为取消或加载失败并立即报错。SV1 文件无论选哪个都会转成新格式，以未命名、未保存的工程打开，结果里附 `converted=true` 与 `note`；两种选择的区别只在音高：“转换”把音高偏移曲线改写成音高控制点，“直接导入”保留原曲线。转换会把每条轨道主分组的音符搬进以轨道命名的新分组（`<轨道名> 1`、`<轨道名> 2`…），并把轨道主引用的声线设置（响度、张力、气声、性别、音色偏移与非继承的声线模式）合并进该轨其他分组，但不写入这些新分组、主引用也被重置；工具在打开前从原文件读出这些设置，结果里以 `lostTrackVoices`（`trackIndex`、`trackName`、可直接交给 `setVoice` 的 `voice`，声线模式需关闭继承时附 `vocalModeInherited=false`）列出，供 `sv_eval` 写回这些新分组。

打开与导入保持原样：用户自己在宿主里打开或导入文件时（双击、菜单、拖入），下面两个询问也不再弹出，一律按“不改动文件内容”处理。清理短停顿/重叠音符的询问由上述钩子回答“我会手动处理”；导入 MP3 时“是否转换为 WAV”的询问直接跳过，按原文件导入，做法是把两处 `.mp3` 判断（音频文件选择框的回调、打开或拖入文件的导入函数）后面的 `je` 改成 `jmp`，走其他格式本来就走的分支。MP3 不支持精确到采样的定位，需要严格对齐时请自己转成 WAV 再导入。宿主可执行文件是加壳的，而本 DLL 是它的静态导入，先于解包加载，所以服务端等宿主建出第一个 `JUCE_` 窗口后才核对字节并改写（实测早于主窗口可用约 2 秒）。字节不匹配时不改写，宿主照旧询问。环境变量 `SVMCP_KEEP_HOST_CODE` 存在时不改写，`tools/reverify_host.py` 用它读取原始代码。SV1 工程的格式转换询问不受影响。

`sv_add_audio_track` 走宿主菜单 File > Import Audio 的同一条路径：先用宿主 `AudioFormatManager::findFormatForFileExtension` 检查格式（与菜单相同的拒绝条件），再通过官方 Lua `SV:getProject():newUndoRecord()` 开一步撤销，最后调用宿主的导入函数在工程末尾新建音频轨并同步载入文件。宿主处理不好的格式先由 `sv_audio.c` 在 HTTP 线程转成旁边的 32 位浮点 WAV 再导入：MP3 用 `third_party/dr_libs` 的 dr_mp3，M4A/AAC/WMA/WebM 用按需加载的 Windows Media Foundation；装着 Opus 的 Ogg 直接报错。各格式的实测表现与命名规则见 [docs/mcp-tools.md](../docs/mcp-tools.md)。参数错误、文件不存在、是文件夹或格式不支持时不执行任何 Lua。导入后的音频轨在 Lua 中可见：主引用 `isInstrumental()` 为 true，`getDuration()` 为音频长度（blicks），`setTimeOffset` 可移动。

`sv_extract_notes` 重现菜单 Edit > Extract Notes from Audio（命令 0x3a08）：该命令把“Voice-to-MIDI Conversion”对话框和一个 `std::function` 交给宿主，对话框的确定按钮调用它，它的 `_Do_call` 把 Document、编曲视图选中的组引用数组（`juce::Array<GroupReference*>`）和设置交给宿主的转换入口。服务端跳过对话框，自己构造只含目标音频轨主引用的数组和设置，直接调用这个入口：设置的前四个 double 与 int 20 取对话框确定处理函数使用的同一组常量，第三个 double 为 `1 - 灵敏度/100`，两个开关为“音高取整到半音”和“音素歌词转写”，语言是 juce::String（"" 即 Auto），由入口按值销毁。入口复制参数后排队，宿主随后在界面线程上转换（期间派发会超时，工具在宿主窗口仍在时继续等），完成时新建一条轨，组名取自音频文件名、组引用偏移复制自音频引用。实测（2.3.1.0，音频引用偏移 1.1892 秒）音符整体早了正好这一偏移，所以工具在新轨出现后按音频引用的偏移把新组后移。引用是否为音频由宿主取音频文件名的函数所查的 +0x200 音频源字段判断。全部位置由 `reverify_host.py` 定位核对。

`sv_render` 重现 Render 面板“导出到文件”按钮的流程：渲染设置全部取自工程（Render 面板里设的导出目录、文件名、格式、采样率、导出哪些轨或混音，随工程保存），工程没设导出目录时报错（Lua 改不了它，可在宿主面板里设好，或由 `start` 的 `destination` 指定）。`start` 带 `destination`（已存在的绝对目录）或 `filename`（不含目录、扩展名与 `<>:"/\|?*`）时，先把它们写进工程的渲染设置（宿主字符串字段，导出目录与文件名在工程对象里相邻），与在面板里填写相同，之后一直保留并随工程保存；混音导出的文件名为 `<filename>_MixDown.wav`。`start` 先用宿主自己的函数列出将写出的文件和其中已存在的文件，已存在时除非 `overwrite=true` 否则拒绝并列出；文件名重复（同名轨道）时拒绝；然后调用宿主的导出准备函数，成功后像按钮一样置“等待合成”与“导出中”标记、保存并把合成速率设为 1.0，立即返回；之后宿主引擎自己的定时回调等合成完成、写文件、清标记，不依赖面板。准备失败时按宿主同样的方式清理写入器并报错。`status` 返回 `idle`/`waiting`/`rendering`、进度（读位置 / 总长度，与面板显示一致）、`synthesisJobs`（合成器还没做完的合成任务数，与是否在导出无关；宿主引擎的定时回调在“等待合成”时调用同一个计数函数，计数为 0 才开始写文件。该函数逐个进入各合成单元的临界区计数，可在 UI 线程调用）和最近一次经本工具启动的导出（各文件是否已写出、是否中止）；`waitSynthesis` 单独等待合成完成，不启动导出。与打开工程前的检查相同，在 HTTP 线程每 100 ms 查询一次，相邻采样间隔达到 200 ms 就重新计算空闲时间，连续 500 ms 为零时返回 `ready=true`、`synthesisJobs=0` 和实际等待毫秒数 `waitedMs`。可传 `timeoutSeconds`（整数 1–300，默认 180），超时或读不到任务数时报错。`wait` 每 100 ms 检查一次导出，结束或等满 `timeoutSeconds`（整数 1–300，默认 300）就返回当时的状态，到时间不算错误，可再次调用 `wait` 接着等；`start` 带 `wait=true` 时同样可传 `timeoutSeconds`。`abort` 与面板 Abort 按钮相同，中止后已写的半截文件会留在磁盘上。导出进行中 `sv_open_project` 拒绝打开工程。

本次导出的格式可在 `start` 里单独指定，未传的项沿用工程设置。比如先调用 `{"action":"waitSynthesis"}` 等待刚编辑的乐句合成，再在已有导出目录的工程里用 `{"action":"start","filename":"preview","mixdown":true,"tracks":[],"channels":2,"sampleRate":48000,"bitDepth":24}` 导出立体声混音。

- `sampleRate` 支持 44100、48000、96000 Hz，`bitDepth` 支持 16、24、32 位（32 位 WAV 实测为 IEEE 浮点）。宿主在创建写出器和重采样器时读取这两项，准备结束就恢复。
- `channels` 支持 1、2，对应面板里的单声道和立体声。若工程把分离的气声打包在同一个文件里，宿主还会加上气声通道。写出线程在每个音频块都会读取声道数，服务端通过 UI 定时器在引擎空闲时自动恢复，即便调用方不再查询。准备失败、范围无效或中止后也会恢复。
- 临时切换声道数期间 `sv_save_project` 会拒绝保存。请等 `wait` 或 `status` 返回 `idle` 再保存、切换工程或手动改渲染面板。服务端无法拦截宿主菜单、快捷键或恢复文件写入，期间由宿主写出的文件可能带有临时声道数。`destination` 与 `filename` 仍会留在工程里。

导出哪些文件由工程里的两个设置决定：渲染设置里的“导出混音”（`exportMixDown`，工程对象 +0xd0 处的渲染设置结构 +0x50）和每条轨的“参与渲染”（`renderEnabled`，轨道对象 +0x48）。宿主的输出文件列表函数和导出准备函数都经合成器（+0x10）取工程（+0x1d8）读这两个标志：混音标志为真时加一个混音文件，每条参与渲染的轨各加一个文件（文件名模板 `<文件名>_%T`，`%T` 为轨道名或 `MixDown`）；准备函数为每个文件建一个按轨道下标（混音为 -1）区分的写出器，之后的写出阶段不再读这两个标志。`start` 带 `mixdown`（布尔）或 `tracks`（轨道名列表，按名字唯一匹配；给出时只有这些轨单独导出）时，先记下工程原值并按参数改写这两个标志，再列出文件、检查已有文件、调用准备函数，最后在同一次界面线程调用里把原值写回，所以工程的渲染设置不变，混音和各分轨来自同一次合成。

`start` 带 `range: [start, end]`（秒，从工程时间轴零点起，与 `TimeAxis:getSecondsFromBlick` 相同；`0 <= start < end <= 86400`）时只导出这一段：引擎的音频源（宿主引擎 +0x18 处的 juce `PositionableAudioSource`）没有起止位置设置，导出总是从读位置开始、读到 `getTotalLength()` 结束。准备函数成功后，服务端把音频源的虚表换成一份副本，副本里只换两个槽位：`getTotalLength` 返回 `end` 对应的采样数；`releaseResources`（导出结束或中止时引擎调用它）先调用宿主原函数把读位置归零，再把原虚表换回去，所以之后在宿主 Render 面板里直接导出不受影响。其余槽位不变。换好后用宿主自己的 `setNextReadPosition` 定位到 `start`。`end` 超过内容结尾时裁到结尾，结果里 `range` 为实际导出的 `{start, end}`；起点不早于内容结尾时拒绝。进度按这一段计。实测 10 秒的一段约 0.5 秒导完（整首 276 秒约 10 秒），与整首导出的对应片段逐采样相同，只是末尾按块多写约 70 ms；同时导出分轨时分轨也只含这一段。导出仍要等全工程的待合成任务做完。

`sv_list_singers` 的 `catalog` 说明列表能否当作完整：宿主的 `VoiceDbManager::getInstance` 第一次扫描声库后才把管理器发布到全局槽位，之后每次扫描（宿主其他服务通知管理器时触发）在重建列表期间置管理器 +0x98 处的扫描标志，并在锁内换入新列表。专用宿主实测：启动约 3 秒后工程窗口可用时，列表有约 0.1–0.4 秒是空的，随后才出现全部声库。所以槽位为空或扫描标志为真时报 `scanning`，拿不到锁时报 `busy`，列表里没有一个就绪的声库时报 `empty`，至少一个声库就绪才报 `ready`。`sv_set_singer` 找不到歌手、而列表不是 `ready` 或还有未就绪的声库（`notReady` 大于 0）时，报“宿主仍在加载声库列表，稍后重试”而不是“找不到歌手”。`notReady` 为已安装但数据库未就绪而未列出的声库版本数。

`sv_phoneme_timing` 可传单组 `{"trackIndex":1,"groupIndex":2}`，也可只传 `{"groups":[{"trackIndex":2,"groupIndex":3},{"trackIndex":1}]}`（1–256 项，整批合计最多 1,048,576 个音符）。省略 `groupIndex` 取主组 1。批量模式在一次 UI 线程调用中按请求顺序读取，返回 `{"groups":[...]}`，每项与单组返回一致，含两项索引、`computed`、`pending` 和 `notes`。一个索引无效会整批报错，指出第几项。相同组在不同时间的引用要分别请求。两种写法都可加 `range: [起, 止]`（工程秒），先照常读完并核对每个音符的布局，再只写出音符或音素与范围重叠的那些，因此只减少返回量，不减少读取量；此时 `pending` 只计返回的音符，另有 `index` 和 `noteCount`。编辑后先用 `sv_render` 的 `waitSynthesis`，再逐项核对合成状态和音符数。

`sv_phoneme_timing` 读宿主的合成结果：文档 +0x2cb0 处是各轨各组的合成结果表，服务端调用 Lua `SV:getPhonemesForGroup` 绑定所用的同一个查找函数取得该组引用的结果对象（只读查找，不触发合成）。结果对象 +0x18 是按组内顺序排列的音符结果数组；音符结果 +0x0/+0x8 为组内 blick 起止，+0x90/+0x98 为工程时间轴上的起止秒数（已含组偏移与变速），+0xf0 为 1 表示该音符的音素已算出，+0xd0 为音节数组（Lua 绑定只用第一个）；音节 +0x0 是第一个音素相对音符起点的偏移秒数（辅音在音符之前开始，为负），+0x18 是音素数组；音素 +0x0 为音素名，+0x10 为时长（秒，时长模型的输出；Lua `getComputedAttributesForGroup` 读的 `position`/`activity` 在同一对象 +0x18/+0x20）。服务端从“音符起点秒数 + 音节偏移”开始依次累加音素时长，得出每个音素的起止，与钢琴窗的音素时长视图一致：元音一直延续到下一个音符第一个音素开始，后面是休止时到音符结尾。查找函数、绑定的调用点与音符/音节字段的读取代码都按前导字节核对；读到的时长、偏移、秒数不在合理范围时报“布局不符”而不是返回猜测的值。就绪判断：组还没有合成结果时 `computed` 为 false、`notes` 为空、`pending` 为 0，所以调用方要同时看 `computed`、`pending` 和音符数。与 Lua 绑定一样只读每个音符的第一个音节；多音节的情况没有实机验证过。

`sv_synth_changes` 比较宿主里已合成的音频，不经过导出。合成器（引擎 +0x10）为每条轨保存一个条目（数组 +0x68，个数 +0x74），条目里每个组引用对应一个单元（数组 +0x30，个数 +0x3c，单元 +0x280 是组引用，主组在前），单元 +0x2b0 的 `shared_ptr` 指向音频块缓存。块长 0.5 秒（缓存 +0x18 为采样数、+0x1c 为采样率），从工程零点起编号。含音符的组把块存在宿主的数据库里，所以重开工程不用重新合成就有音频；主组和伴奏的缓存在内存里。两种缓存都用宿主自己的取块函数读取。块通常是一或两个声道；设了合唱的组（`choirNumStems`）每个声部各占一对，3 声部就是 6 声道，最多读 32 声道，电平与频段按各声部之和计。

读法与宿主的播放音频源（`sv_synth.c` 的 `RVA_BLOCK_SCAN_SITE` 所在函数）一致：锁合成器、锁轨道条目、问该块是否就绪、把共享指针的引用数加一，放开两把锁后再取块，用完释放。界面线程上只用 `TryEnterCriticalSection`，拿不到锁或该块正在写入就等下一次派发，10 秒没有进展才报错。每次派发最多复制 16 块或 15 ms，哈希和频谱在 HTTP 线程计算。基准只存每 0.1 秒的摘要，不存采样。实测一首约 230 秒、5 轨 70 组的工程，`mark` 或 `compare` 用 1.4–3 秒（含 0.5 秒的合成静默确认；刚打开工程、还在合成时更久），导出进行中也能比较，不影响写出的文件。

工程对象或全部组引用与基准对不上时报错，要求重新 `mark`；`sv_open_project` 成功后丢弃基准。

`sv_eval` 的脚本环境还提供纯 Lua 辅助函数（同在 `lua/eval_wrapper.lua`，不调用原生代码）：`SVMCP.readJson`/`writeJson`/`encodeJson`/`decodeJson` 与外部工具交换 JSON 数据文件（JSON `null` 解码为 `SVMCP.null`），`SVMCP.track`/`group`/`refs`/`indexOf` 按名字定位轨道与组、求引用的当前下标，`SVMCP.beats`/`toBeats`/`toSeconds`/`fromSeconds` 做时间换算，`SVMCP.pitchFrames(ref, step, params)` 在以工程 0 为原点、间隔 `step` blick 的网格上读取引用范围内的宿主计算音高（可同时按同一网格取 `params` 列出的曲线值，内部减去组偏移），宿主返回的帧数不足时报错而不是返回残缺数组。详见 `docs/sv-lua-api.md`。

`sv_eval` 对每个宿主对象做同样的过滤，包括方法返回的对象和数组中的对象。包装脚本保留 `__ptr__`、`isMemoryManaged` 等宿主元数据。将允许的方法放到元表 `__index`，便可保持对象表中没有 Lua 函数，避免宿主转换参数时报 `invalid key to 'next'`。每个原方法只调用一次，`addNote` 等方法会转移对象所有权。

`Track:getMixer()` 在人声、导入音频和混合轨道上都开放增益、声像、静音和独奏的读写。混音台使用独立白名单，`NoteGroupReference:setMuted` 继续隐藏。空间音效（房间与混响）、均衡器、压缩永久禁用，`getFxParams` 和 `setFxParams` 在普通脚本和专用探针中均不可用。既有工程中的设置原样保留。实际使用时只在工程内已挂接的轨道上操作，先核对停播和轨名，一次 `newUndoRecord()`，读回并另存。合成缓存不含推子和声像，须用渲染检查。

常规脚本另隐藏播放控制（仅保留 `getStatus` 和 `getPlayhead`）、视图导航、编曲视图、对话框、剪贴板、选区回调、轨道颜色与 `setBounced`。`SV:create` 只允许音符、组、引用、曲线、音高控制、轨道与 TimeAxis。`debug`、`package`、`require`、`dofile`、`loadfile` 已移除。`lua/eval_wrapper.lua` 中未列出的方法默认隐藏。`tools.probe` 以本次启动票据核实其他同步方法，也受混音台白名单、异步回调和分组静音限制。旧 `SVMCP_FULL_API=1` 开关无效。`sv_project_overview` 等固定内部脚本不受此过滤。Lua 仍有 `io` 和 `os`，只执行可信脚本。

多宿主：DLL 依次试 28765 到 28774，监听第一个空闲端口（`SO_EXCLUSIVEADDRUSE`；环境变量 `SVMCP_PORT` 指定单个端口时只试它），然后写 `%LOCALAPPDATA%\sv2-mcp\instances\<pid>.json`（`{pid, port, owner, startedAt}`），进程正常退出时删除。`owner` 在环境变量 `SVMCP_OWNER=agent`（`host_session.start_host` 设置）时为 `agent`，否则为 `user`；`sv_host_info` 也返回 `port` 与 `owner`。进程被强行结束留下的登记由 `tools/sv_instances.py` 按 pid 是否仍是 `synthv-studio.exe` 清理。不用端口扫描找宿主：Windows 上连接本机未监听的端口要约 2 秒才失败。

`sv_eval` 可用 `file` 代替 `source`：DLL 在 HTTP 线程里读入该绝对路径的 UTF-8 文件（去 BOM，最大 16 MiB，不能含 NUL），之后与 `source` 相同。过滤开启时，包装脚本把“attempt to call a nil value (method 'X')”这类报错后面附上 `ALLOWED` 里名字相近（编辑距离或子串）的方法，最多 5 个，不透露被隐藏的名字。

HTTP 每个连接一个线程，工具调用用两把锁排队。`g_toolMutex` 让各次调用按到达顺序逐个执行。`g_hostLock` 保证界面线程上同一时刻最多一次派发。`waitSynthesis`、`wait`、`start` 带 `wait=true` 以及 `sv_open_project` 打开前等合成时，两次检查之间会放开 `g_hostLock`，`sv_host_info` 与 `sv_render` 的 `status`、`abort` 不占 `g_toolMutex`，所以能在等待期间立即返回；其他工具（包括只读的）仍排到等待结束，先等合成再读数据的一组并发调用不会读到旧结果。脚本执行、打开工程和音符提取期间不放行。宿主没有可挂接的窗口时，派发改用 `WH_CALLWNDPROC` 钩子。系统会在安装钩子的线程退出时移除它，所以钩子只在一次 `ui_run` 内有效。

`initialize` 返回 `instructions`（`MCP_INSTRUCTIONS`，几行使用约定，须短于 4096 字符，Claude Code 截断超出部分）。`tools/list` 为每个工具附 `annotations`（`ANNOT`/`ANNOT_READ`）：只读探针 `readOnlyHint` 为真，客户端可并行执行；`idempotentHint` 只标在重复执行结果相同的工具上，因为客户端可能在连接中断后重发。工具描述只保留选择与调用要点，完整行为说明在 `docs/mcp-tools.md`；改描述或工具后用 `python -X utf8 tools/sv_mcp_proxy.py --write-snapshot` 更新 `tools/sv_mcp_snapshot.json`。`sv_render` 的 `start` 带 `wait=true` 时，开始导出后按 `wait` 的规则等待，再把状态以 `status` 键并入结果。

`sv_eval` 可另带 `args`（JSON 对象，最大 16 MiB）：DLL 把它序列化成 JSON 文本，与脚本源码一起作为 Lua 字符串拼进包装脚本开头，包装脚本解码后放进 `SVMCP.args`。小参数不必再经中间文件传递，静态脚本可以跨任务复用；大批数据仍用 `SVMCP.readJson`。

`sv_eval` 的脚本环境额外提供 `SVMCP.setVocalModeInherited(ref, inherited)`：脚本成功返回后，包装脚本（`lua/eval_wrapper.lua`）把请求换算成当时的 (轨道, 组) 下标，写到结果文件旁的 `.act` 文件；DLL 在同一次界面线程调用里用 `sv_voice_apply_deferred_inheritance` 原生执行。执行前先校验全部请求，写入时不新开撤销记录，并入脚本的撤销步骤。

读取用 `SVMCP.getVocalModeInherited(ref)`：每次 `sv_eval` 运行前，DLL 在同一次界面线程调用里用 `sv_voice_inheritance_snapshot` 原生读出全部组引用的 `vocalModeInherited`，以 “轨道 组 0/1” 文本交给包装脚本；包装脚本在用户脚本运行前按引用签名（与 `indexOf` 相同）建表。脚本里已请求过 `setVocalModeInherited` 的引用返回请求值，本脚本新建或移动过的引用报错，请在下一次 `sv_eval` 里读。

`sv_host_info` 的 `project` 返回 `fileName` 和 `modified`，后者和 `sv_open_project` 使用同一撤销记录标记。新建未命名工程的文件名为空字符串。`window` 返回主窗口是否可用、是否最小化和其他可见带标题窗口数（`enabled`、`minimized`、`otherWindows`）。无法读取时对应对象为 `null`。窗口可用仍可能有内嵌对话框，拿不准时用 `tools.host_window` 查看宿主截图。

`sv_project_overview` 的轨道数组仍按工程索引排列，`displayOrder` 是从 1 起算的界面顺序。`instrumental=true` 的轨道另给出宿主解析的绝对路径 `audioPath` 和文件是否存在 `audioExists`。无法确认的字段为 `null`。文件检查在 UI 线程外进行，只确认文件存在，能否解码、是否出声仍需渲染核验。

## 原生所有权与依赖方向

下表按谁能解释布局、谁交还资源划分。`sv_project → sv_render → sv_voice` 单向依赖：保存检查临时声道，打开检查导出忙碌，渲染只向 voice 查询轨道，不再调用工程模块释放字符串。`sv_synth` 向 render 借引擎、向 voice 查轨道与引用。所有借用仅限已核验的 UI 线程访问，不能把宿主对象交给 HTTP 线程解引用。

| 所有者 | 布局、借用与释放 | 锁或时机 |
|---|---|---|
| `sv_mcp.c` | 只派发，不持有宿主布局。工具结果中的 CRT 文本由调用方释放；Lua 延后操作在同一次 UI 派发里消费并释放 | `g_dispatchLock` 保护派发，`g_hostLock` 串行化宿主操作，轮询等待时让出后者 |
| `sv_lua.c` | PE、应用窗口、Document 定位、LuaEnv。借用文档；脚本缓冲和钉住的字符串由本模块分配，不交宿主释放。正常构造的环境先用宿主析构（不释放），再由本模块释放；构造结果异常时不猜析构方式 | `sv_host_verify` 校验版本和关键字节，`sv_host_readable` 检查待访问范围 |
| `sv_layout.h` | 只定义 Document 的工程字段、工程的轨道数组与数量。数组和元素归宿主；三处使用者不再各存一份偏移 | 保存与渲染分别定位工程字段，输出列表和渲染准备交叉核对轨道布局 |
| `sv_host_string.c` | 统一验证空串、UTF-8 构造与宿主释放入口。共享空串不释放；普通新串持有一个引用，交给消费方或用 `sv_host_string_release` 归还一次。不能用 CRT `free` 或渲染器的堆释放函数替代 | UI 线程核对字符串头；原子递减，最后一个引用由宿主释放。校验不全时不提供半套接口 |
| `sv_voice.c` | 轨道、组引用、声库和音素结果。解析出的 DBInfo 交宿主析构，移交给 set DB 的五个字段全部被消费，不再析构；只复制合成时间 | 声库管理器使用 `TryEnterCriticalSection`，退出前解锁。继承标记在引用编辑深度为零时开始、通知并结束编辑；延后提交不另开撤销 |
| `sv_project.c` | 文件、音频引用、保存标记与撤销条目。另存先保留旧路径，成功归还旧串，失败恢复并归还新串；打开和导入消耗传入字符串。打开等待状态由完成或 `sv_project_open_abandon` 收尾 | UI 线程在脚本前只复制撤销位置和事务标记，不暴露条目地址；有临时声道覆盖不保存，导出忙碌不打开 |
| `sv_render.c` | 渲染设置、引擎、输出列表和范围音频源。宿主数组先清元素再释放宿主堆块；复制给调用方的路径由 CRT 释放。临时轨道选择由启动路径恢复，范围回调恢复源，空闲后恢复声道 | UI 线程准备和轮询，宿主引擎负责导出和释放回调 |
| `sv_synth.c` | 合成器、条目、缓存和控制块。复制缓存引用后再取块，取完以 `release_cache` 归还；`sv_synth_mark` 接管完成的扫描，替换或遗忘时释放 | 依次试取合成器锁、轨道条目锁，逆序释放；缓存状态单独试锁。HTTP 线程只对复制块算摘要 |
| `sv_audio.c` | 不访问宿主对象，只复用工程模块的路径函数；转换结果由调用方 `sv_audio_release`，导入失败时按约定丢弃新副本 | HTTP 线程处理解码，不占 UI |

升级核对按定义文件归属，不按找到它的调用点归属。`tools/reverify_host.py` 保留共享字段的各处证据，缺项、重复定义、定位冲突或无对应定义都要先解决；`--write` 不会把同一偏移分别回写到多个消费者。只核对已定位的常量，不代表其余布局自动适配未来版本。

## 构建与检查

将 x64 MinGW GCC 和 Python 3 加入 `PATH`，在仓库根目录运行：

```powershell
cmd /c "cd server && build.bat"
python -X utf8 server/tests/test_mcp.py
python -B -X utf8 -m unittest tools.tests.test_reverify_host
```

构建产物为 `server/dwmapi.dll`。离线检查会启动假宿主验证 MCP 握手、工具目录、版本校验与错误处理；运行前请确保 `127.0.0.1:28765` 端口空闲。

## 实机检查与文档

- `python -X utf8 server/tests/live_check.py` 串行使用两个专用宿主（普通启动、保留原始导入代码），无需关闭用户宿主。需要时先安装当前 DLL。
- 加 `--architecture` 可在第二个专用宿主上同时核对升级锚点并用临时示例检查预览、实际撤销位置和重开。需要星尘与 AVER AI 2。只比较短测试工程的撤销位置，不操作桌面 Undo，不把游标差当成任意长工程的撤销计数。上面的离线 Lua 测试也可以用文件开头的现有 `.venv` 命令运行。
- 崩溃记录：环境变量 `SVMCP_CRASH_DIR` 指向一个已存在的文件夹时，DLL 会装一个顶层未处理异常过滤器。宿主崩溃时，它在该文件夹写入异常摘要 `synthv-<pid>-<时间>.txt` 和小型转储 `.dmp`，然后交回原来的过滤器。摘要包括异常码、出错地址和沿栈回溯的模块+偏移。`tools/host_session.py` 启动专用宿主时默认设成仓库的 `.cache/crash/`。这台机器关闭了 Windows 错误报告，不设这个变量时，宿主崩溃不会留下任何记录。转储里有宿主进程的内存，只留在本机，不外传。
- 官方 `SV.*` Lua API 速查：[../docs/sv-lua-api.md](../docs/sv-lua-api.md)
