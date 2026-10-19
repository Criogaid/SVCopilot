import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];BATCH=Path(__file__).resolve().parent
live=json.loads((BATCH/'live-v1/report.json').read_bytes());replay=json.loads((BATCH/'replay-v1/report.json').read_bytes());ida=json.loads((BATCH/'ida-v1/checkpoint.json').read_bytes())
assert live['status']=='passed_automation_transient_reads' and replay['status']=='passed_raw_automation_transient_reads' and ida['status']=='saved_and_readback_passed'
text=(f"automation-transient-v1静态43检查/14完整函数/37immutable ranges，live-v1六native终态/{len(live['calls'])}RPC/{len(live['checks'])}控制器检查，replay-v1独立{len(replay['checks'])}检查。新native无hook诊断在GUI上对原样例4点mouthOpening做partial2/all4键、+16/+0.125及+32/+0.25两次shift；16phase四树完全匹配纯文件预期，第二次相对original不累加。1792标量IEEE值/48范围/16实际C点集及mode String owner通过。全选base0的3临时阶段getAllPoints/getPoints返回空，working4仍被标量优先读取，保留官方区别。2stage/4shift/2commit、实际4undo/2redo，history0/0->1/1 dirty->1/0 clean->1/1->1/0；两次native sample reload后完整model/current/history等于baseline、history0/0。key借用buffer/header逐字节保持，签名集中layout(stage curve*,borrowed16B header*;shift curve*,int64 RDX,float XMM2;commit curve*,returns ignored)。14IDA追加保存读回，IDB SHA "+ida['idb_sha256']+"。13产品消费者旧新layout汇编一致，本批完整native regressions/guards通过，无产品部署。PID64984/FILETIME134368819959163195 inactive/commits50（初始44；session完成计数与模型history区分），无probe/10s存活，source/copy/全部product保持；owner factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。非完整GUI controller/parent pending路径，碰撞/clamp/坏键/working vector/巨大值/逐free/observer/audio未测；下一项剩余消费者与读取矩阵，完整goal active。")

markers={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：Automation差异working读取与真实history通过。**',
'docs/REVALIDATION.md':'**2026-10-19：Automation临时四树读取独立核验。**',
'docs/SESSION_STATE.md':'**2026-10-19 当前接续：Automation差异临时态读取通过。**'}
rows=[]
for rel,marker in markers.items():
 p=ROOT/rel;old=p.read_bytes();s=old.decode('utf-8').replace('\r\n','\n');head,body=s.split('\n\n',1);assert marker not in body
 new=head+'\n\n'+marker+' 前一HEAD00e912c。'+text+'\n\n'+body;p.write_text(new,encoding='utf-8');assert p.read_text(encoding='utf-8').endswith(body)
 rows.append({'path':rel,'before_sha256':hashlib.sha256(old).hexdigest(),'preserved_body_sha256':hashlib.sha256(body.encode()).hexdigest()})
p=ROOT/'docs/MILESTONE_COMMITS.md';s=p.read_text(encoding='utf-8');head,body=s.split('\n\n## ',1);p.write_text(head+'\n\n## Automation 差异临时态与原生事务读取\n\n'+text+' 只提交本批checkpoint源码/证据及三台账新前缀。\n\n## '+body,encoding='utf-8')
(BATCH/'continuity.json').write_text(json.dumps({'rows':rows,'text':text},indent=2)+'\n',encoding='utf-8')
