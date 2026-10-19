"""Prepend this milestone without rewriting historical ledger bytes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SUMMARY=('前一HEAD73d2330。note-selection-resize-v1完成真实grid/两项Editor设置/snap只读准入；resize和adjacent修改仍STATIC ONLY。'
'static-v1为13完整函数/2原始描述符，static-replay-v2为85检查；grid-static-v1另2构造函数/14RTTI范围，grid-static-replay-v1为48检查。'
'read-live-v1/v2正常terminal/unload但status−5，v2定位探针误要求editor+B8为base vptr14158DD58；实际派生vptr1415A23C0，真实owner构造与RTTI偏移零基类独立确认，失败证据保留且无snap/resize调用。'
'helper-read-v4下read-live-v3四native终态/23RPC/405检查，read-replay-v1独立213检查：实际scale1.3307823129251702e-7/division8/snap1/automatic8/minimum44100000；42snap结果与独立divmod算法一致，6负输入、18左/15右minimum调整、24结果区别输入。'
'只查原始overlaplessPlacement/Resizing描述符均AL1，singleton指针一致；无设置写入，行为含义仍待真实模型印证。'
'正常UI edge准备flag0，另一分支flag1先清canonical duration再复制originals，不能视为通用resize准备。完整model/current/history/file投影保持，history0/0 clean，session inactive/commits62不变。'
'layout集中16新定义及5有效签名并旁注；15IDA追加保存读回，IDB SHA3d3756dd9937b65ab7fedf759eca8fe50032ee909fb300ba7924cce6587e101a。'
'13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。'
'PID64984/FILETIME134368819959163195无残留probe/10s存活，source/copy/全部product哈希保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批read-live-v3/report.json。'
'inventory17源/520定义/181VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。'
'disabled/FF01/其它zoom与division/odd quantum及resize差异duration/adjacent trim/undo-redo/完整UI/逐free/重绘/audio未覆盖。下一项真实Ref/grid+flag0左右resize及恢复，完整goal active。详见docs/NOTE_RESIZE_READS_REVALIDATION.md。')
MARKERS={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：resize真实输入与snap读取通过。**',
         'docs/REVALIDATION.md':'**2026-10-19：resize网格读取独立核验。**',
         'docs/SESSION_STATE.md':'**2026-10-19 当前接续：resize只读输入准入通过。**'}
for relative,marker in MARKERS.items():
    p=ROOT/relative;b=p.read_bytes();assert marker.encode() not in b
    split=b.find(b'\n\n')+2 if b'\r\n\r\n' not in b[:200] else b.find(b'\r\n\r\n')+4
    assert split>2
    p.write_bytes(b[:split]+(marker+' '+SUMMARY+'\n\n').encode('utf-8')+b[split:])
p=ROOT/'docs/MILESTONE_COMMITS.md';b=p.read_bytes();token='## Note resize真实输入与snap只读准入';assert token.encode() not in b
at=b.index('## Note选择差异临时态与原生事务'.encode());p.write_bytes(b[:at]+(token+'\n\n'+SUMMARY+' 仅暂存本批checkpoint源码/证据及三台账新增前缀。\n\n').encode()+b[at:])
