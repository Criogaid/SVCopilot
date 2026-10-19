"""Prepend verified scope without rewriting historical ledger bodies."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SUMMARY=('前一HEAD82119e8。note-prepare-clear-v1继续真实flag1 prepare/resize；IDA fresh prepareBFAE90/UI callerD08860/controllerBF7150，static20检查/64loaded gates确认先undo快照再清canonical duration0，之后312B originals复制。'
'两组原样例（track6/ref1零偏移12Note，track8/ref2非对齐22546009892共享13Note及ref1别名），真实grid8/snap1，无Ref/grid/settings setter或文件补丁。'
'只读admission四native终态/21RPC/444检查、独立640；首案例四终态/25RPC/601、独立1797后进八场景矩阵。完整live18终态/109RPC/2018检查，独立15424：64phase/2774方法/16resize/800Note，2400official+2400实际C标量，1216alias记录/3648C值匹配file/清零/整数snap oracle。'
'10prepared canonical duration0、70originals记录0而38active typed clones/saved time仍文件正值；8onset/38duration差异符合getter读取快照。右resize由0开始，左保留清零后原始end即onset；18time区别offset0。'
'8commit/16undo/8redo每case一事务，所选及邻居一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。originals缓存只跟踪至重载前undo/redo/restored，未证明跨重载缓存寿命。'
'layout旁注，无新运行时定义/签名；11IDA追加保存读回，v1一处缓存范围措辞过宽，v2仅修正本批后缀并保留原记录，最终IDB SHAda346c6d64b369530781cb348ce40cf08ab50b61d18d15b461c90b6efb032a3e。'
'helper18冻结依赖重新编译并实机通过；product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/所有产品哈希保持，本批无产品重建部署或新跑完整产品回归。'
'PID64984/FILETIME134368819959163195 inactive/commits121→123→126→150（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。'
'inventory-v2为17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。failure-only原生零像素resize清理分支未触发/未核验，所有正常case normalizedCleanup=false。'
'UI caller仅静态right flag1，两left为直接core组合；公共零时值setter/完整UI新建/其它grid和settings/任意offset极值/逐free/observer/重绘/audio未覆盖。继续剩余分支与读取缺口，完整goal active。详见docs/NOTE_PREPARE_CLEAR_REVALIDATION.md。')
MARKERS={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：flag1 prepare与零时值originals核验通过。**','docs/REVALIDATION.md':'**2026-10-19：清零基线与undo快照独立核验。**','docs/SESSION_STATE.md':'**2026-10-19 当前接续：flag1八场景通过。**'}
for relative,marker in MARKERS.items():
    p=ROOT/relative;b=p.read_bytes();assert marker.encode() not in b;split=b.find(b'\n\n')+2 if b'\r\n\r\n' not in b[:200] else b.find(b'\r\n\r\n')+4;assert split>2;p.write_bytes(b[:split]+(marker+' '+SUMMARY+'\n\n').encode()+b[split:])
p=ROOT/'docs/MILESTONE_COMMITS.md';b=p.read_bytes();heading='## Note prepare flag1与零时值originals';assert heading.encode() not in b;at=b.index('## 非零引用偏移resize与共享组'.encode());p.write_bytes(b[:at]+(heading+'\n\n'+SUMMARY+' 仅暂存本批checkpoint源码/证据及三台账新增前缀。\n\n').encode()+b[at:])
