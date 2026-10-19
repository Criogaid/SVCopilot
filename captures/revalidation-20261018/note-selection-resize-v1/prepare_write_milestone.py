"""Prepend the completed resize milestone, preserving historical ledger bytes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SUMMARY=('前一HEADa13a4b4。note-selection-resize-v1在已通过真实grid/snap读取上核验实际resize。edge-static-v1捕获snapshot-aware end槽3及32B time表，独立v2为17检查/64loaded gates；v1误manifest键、helper-write-v1 Werror排版失败均保留且未调用宿主，唯一修改helper为v2。'
'首轮write-first-v1独立1555/v2加强1556检查通过后进入主矩阵；write-live-v1八场景17native终态/105RPC/1822检查，独立12195；左右adjacent-limit各3native终态/21RPC/423检查，独立各1557。'
'十个不同场景合计80phase/20resize/3332官方方法/960Note记录，2880official+2880实际C标量匹配独立file/pixel/signed snap oracle。真实grid8/snap1、enabled overlapless、flag0/实际Ref(offset0)；左右邻居裁剪、空隙、所选最小时值、绝对起点0、邻居端点限制、单/双选分支均通过，第二delta基于originals而不累加。'
'16onset/32duration canonical差异在commit前由snapshot隐藏，44active typed clones/8adjacent阶段与pending选择N+邻居1匹配，commit清零。10commit/20undo/10redo每场景单事务，邻居与所选一起恢复；每场景原生样例重开后完整已采集model/current/history及文件投影恢复、history0/0 clean。'
'layout集中3新定义并旁注；13IDA注释最终v2保存读回，SHA b9b03ae724db7375ce44d53a4f0dea11fd5abc3b8166581a7de8c023e1da6f79。v1三新增注释截短失败留存，v2保留全部旧注释并分行/精简数据注释。'
'13产品消费者旧新layout完整汇编一致，本批完整native regressions/guards通过，无产品重建部署。PID64984/FILETIME134368819959163195 inactive/commits95（初始62，含首轮session完成，模型history已清），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批write-right-limit-v1/report.json。'
'inventory17源/523定义/182VA/71指针词法命中，owner外数字地址0/字节不符0不等于全ABI通过。flag1/其它grid与settings/非零Ref偏移/固定floor以下比较/完整UI/逐free/observer/重绘/audio未覆盖；私有UI clamp不等于公共C setter可静默clamp。下一项非零引用偏移等输入范围和剩余读取缺口，完整goal active。详见docs/NOTE_RESIZE_REVALIDATION.md。')
MARKERS={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：resize与相邻音符实机核验通过。**','docs/REVALIDATION.md':'**2026-10-19：resize差异读取及undo独立核验。**','docs/SESSION_STATE.md':'**2026-10-19 当前接续：resize十场景通过。**'}
for relative,marker in MARKERS.items():
    p=ROOT/relative;b=p.read_bytes();assert marker.encode() not in b;split=b.find(b'\n\n')+2 if b'\r\n\r\n' not in b[:200] else b.find(b'\r\n\r\n')+4;assert split>2;p.write_bytes(b[:split]+(marker+' '+SUMMARY+'\n\n').encode()+b[split:])
p=ROOT/'docs/MILESTONE_COMMITS.md';b=p.read_bytes();heading='## Note resize与相邻音符实机核验';assert heading.encode() not in b;at=b.index('## Note resize真实输入与snap只读准入'.encode());p.write_bytes(b[:at]+(heading+'\n\n'+SUMMARY+' 仅暂存本批checkpoint源码/新增证据及三台账新增前缀。\n\n').encode()+b[at:])
