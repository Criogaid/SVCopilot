"""Prepend this completed scope, preserving historical dirty ledger bytes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SUMMARY=('前一HEADab106e2。note-move-boundaries-v1重新捕获moveBFA7F0/callerBF71F0/pitchBEA770/saved-end766650/collection70EA10；static-replay-v2为25检查/64loaded gates，原始指令确认delta=max(request,-(min saved onset+Ref offset))，312B originals相对time/pitch写入且无pitch clamp；仅准入结果0..127。'
'原样例track6/ref1零偏移12Note与track8/ref2 offset22546009892共享13Note/ref1别名，不改偏好/grid/Ref/fixture。helper-v1只读准入四native终态/21RPC/446检查、独立640；helper-v2加调用前placement1门禁，18依赖编译后用于修改。首例四终态/25RPC/603、独立1806后执行八场景完整矩阵。'
'完整live18native终态/109RPC/2020检查、独立14328：64phase/16move/2698方法/776Note，2328official+2328实际C标量及880alias记录/2640C值匹配file/整数位移/区间oracle。35active clones隐藏20onset/12pitch/8duration差异；4origin clamp、2offset-sensitive times、4negative canonical/2visible local onset、7合法pitch0/127记录。'
'左右floor只剩16/32blick仍保留44100000，共8canonical记录，允许残留重叠而非公共setter clamp。8commit/16undo/8redo每case一事务，邻居与所选一起恢复；8native样例重载后完整已采集model/current/history/文件投影恢复、history0/0 clean。'
'layout旁注，无新运行时定义/签名；8IDA保留旧文追加并保存读回，IDB SHAfd63c520a70d3ffabfecd86ca6669e91a6f19cd1edf8c59347065fb256f15016。product-v1/compare54检查复用13消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持，本批无产品重建部署或新跑完整产品回归。'
'PID64984/FILETIME134368819959163195 inactive/commits150→152→155→179（模型history已清）、无probe/10s存活、source/copy保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0不等于全ABI通过。'
'static-v1复算器floor hex/指令形态错误、generator文案重复断言、过早admission-replay-v1读未终态报告三工具失败原件保留；后者未保存当时可变报告完整字节，不能声称失败输入可逐字重放，终态后离线v2通过且未重跑实机。'
'invalid resulting pitch/disabled placement/方向反转/任意重叠拓扑重排/完整UI/逐free/observer/重绘/audio未覆盖；完整CRUD与ABI goal active，继续剩余读取及真实路径。详见docs/NOTE_MOVE_BOUNDARIES_REVALIDATION.md。')
MARKERS={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：move边界与邻接处理核验通过。**','docs/REVALIDATION.md':'**2026-10-19：move时间边界及合法音高端点独立核验。**','docs/SESSION_STATE.md':'**2026-10-19 当前接续：move边界八场景通过。**'}
for relative,marker in MARKERS.items():
    p=ROOT/relative;b=p.read_bytes();assert marker.encode() not in b;split=b.find(b'\n\n')+2 if b'\r\n\r\n' not in b[:200] else b.find(b'\r\n\r\n')+4;assert split>2;p.write_bytes(b[:split]+(marker+' '+SUMMARY+'\n\n').encode()+b[split:])
p=ROOT/'docs/MILESTONE_COMMITS.md';b=p.read_bytes();heading='## Note move时间边界与邻接处理';assert heading.encode() not in b;at=b.index('## Note prepare flag1与零时值originals'.encode());p.write_bytes(b[:at]+(heading+'\n\n'+SUMMARY+' 仅暂存本批checkpoint源码/证据及三台账新增前缀。\n\n').encode()+b[at:])
