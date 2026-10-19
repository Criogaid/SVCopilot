"""Prepend this verified milestone without rewriting historical ledger bodies."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SUMMARY=('前一HEAD914d37d。note-resize-reference-v1直接使用原样例track8/ref2非对齐offset22546009892的13Note共享组与track0/ref2 offset26107200000首音符local0的23Note组；无Ref/grid setter、源/副本补丁或新fixture。'
'IDA fresh getTimeOffset BODY BAE990/closureB8D3B0/table14159C378，static-replay-v1为15检查/64loaded gates。先admission-live-v1四native终态/21RPC/443检查，独立794：36Note/108official+108实际C值、49alias记录/147C值、3真实Ref偏移匹配文件且resize0/history clean。'
'live-v1八场景18native终态/109RPC/1982检查，独立17650：64phase/16resize/3113方法/912Note，2736official+2736实际C标量、1640alias记录/4920C值匹配独立file/pixel/global snap oracle。'
'36time区别强制offset0；先加offset全局吸附再减回，非对齐minimum左右为55009892/121390108而非一个local网格单位。工程起点0允许local负值，4canonical负记录/2commit-redo可见，快照前仍原值。12onset/24duration差异、34active typed clones与pending相符，8commit/16undo/8redo单事务恢复所选及邻居；每场景native样例重载后完整已采集model/current/history和文件投影恢复、history0/0 clean。'
'layout旁注，无新运行时定义/签名；9IDA追加保存读回，IDB SHA9118cd667737bf0ec2334a74cbd194bd658e0f96ee1922b0d64f216b0dbc582f。'
'helper冻结18依赖构建及实机通过；product-v1为54检查确认13产品源字节/layout tokens与上一里程碑一致，复用其完整汇编/native/guards，全部产品哈希保持，本轮无产品重建部署或新跑完整回归。'
'PID64984/FILETIME134368819959163195 inactive/commits121（初始95，准入后97；模型history已清）无probe/10s存活，source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。'
'首轮只读审计输出父目录缺失未产生v1 JSON，目录建立后host-before-v2通过，失败说明保留。inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/任意offset极值/完整GUI/逐free/observer/重绘/audio未覆盖；完整goal active，继续剩余分支与读取缺口。详见docs/NOTE_RESIZE_REFERENCE_REVALIDATION.md。')
MARKERS={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：非零引用偏移resize核验通过。**','docs/REVALIDATION.md':'**2026-10-19：工程时间吸附及共享组读取独立核验。**','docs/SESSION_STATE.md':'**2026-10-19 当前接续：非零Ref resize与共享组通过。**'}
for relative,marker in MARKERS.items():
    p=ROOT/relative;b=p.read_bytes();assert marker.encode() not in b;split=b.find(b'\n\n')+2 if b'\r\n\r\n' not in b[:200] else b.find(b'\r\n\r\n')+4;assert split>2;p.write_bytes(b[:split]+(marker+' '+SUMMARY+'\n\n').encode()+b[split:])
p=ROOT/'docs/MILESTONE_COMMITS.md';b=p.read_bytes();heading='## 非零引用偏移resize与共享组';assert heading.encode() not in b;at=b.index('## Note resize与相邻音符实机核验'.encode());p.write_bytes(b[:at]+(heading+'\n\n'+SUMMARY+' 仅暂存本批checkpoint源码/证据及三台账新增前缀。\n\n').encode()+b[at:])
