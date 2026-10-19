import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];BATCH=Path(__file__).resolve().parent
live=json.loads((BATCH/'live-v1/report.json').read_bytes());replay=json.loads((BATCH/'replay-v2/report.json').read_bytes());ida=json.loads((BATCH/'ida-v1/checkpoint.json').read_bytes())
assert live['status']=='passed_automation_modes_reads' and replay['status']=='passed_raw_automation_modes_reads' and ida['status']=='saved_and_readback_passed'
text=(f"automation-modes-v1静态30检查/28immutable ranges，live-v1十二native终态/{len(live['calls'])}RPC/{len(live['checks'])}控制器检查，replay-v2独立{len(replay['checks'])}检查。样例只有cubic，本批新建缩小linear/cosine读取fixture，保留43原音符/30点/原ref及voice，各测4/25/1/0点曲线；362查询、1448native/724bridge scalar与纯文件SS/SD oracle逐位一致含零符号，57cosine位置区别forcedlinear。原始pi字节为3.1415926535，非math.pi；float32 ratio后double cosine/weight再float32 lerp。实际field0/1及16native mode String/8bridge mode、40handle释放通过。v1独立10129有效初版保留，v2补每个加载composition独立文件投影/clean history。两测试文件只改组成范围和mode，Notes/points/ref/voice及项目metadata源字段独立验证不变；native project-open最后恢复原字节一致副本，完整model/current/history与baseline相同。PID64984/FILETIME134368819959163195 inactive/commits44（初始41；读取session完成增加3，模型history0/0、stamp不变）无probe/10s存活，source/copy/全部product保持；owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。5条IDA追加保存读回，IDB SHA "+ida['idb_sha256']+"。产品仅旁注，13消费者+layout与0e90e15 tokens一致并复用原汇编与0e90e15完整native/guards通过日志，本批无新产品编译部署。无运行时mode setter/undo、mode1 vector、working/selected差异态、巨大值/逐free/observer/audio证明，下一项临时编辑读取与剩余消费者；完整goal active。")

markers={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：Automation实际linear／cosine读取通过。**',
'docs/REVALIDATION.md':'**2026-10-19：Automation mode0／1与cosine精度核验。**',
'docs/SESSION_STATE.md':'**2026-10-19 当前接续：Automation实际mode0／1读取通过。**'}
rows=[]
for rel,marker in markers.items():
 p=ROOT/rel;old=p.read_bytes();s=old.decode('utf-8').replace('\r\n','\n');head,body=s.split('\n\n',1);assert marker not in body
 new=head+'\n\n'+marker+' 前一HEAD0e90e15。'+text+'\n\n'+body;p.write_text(new,encoding='utf-8');assert p.read_text(encoding='utf-8').endswith(body)
 rows.append({'path':rel,'before_sha256':hashlib.sha256(old).hexdigest(),'preserved_body_sha256':hashlib.sha256(body.encode()).hexdigest()})
p=ROOT/'docs/MILESTONE_COMMITS.md';s=p.read_text(encoding='utf-8');head,body=s.split('\n\n## ',1);p.write_text(head+'\n\n## Automation 实际linear／cosine模式读取\n\n'+text+' 只提交本批checkpoint源码/证据及三台账新前缀。\n\n## '+body,encoding='utf-8')
(BATCH/'continuity.json').write_text(json.dumps({'rows':rows,'text':text},indent=2)+'\n',encoding='utf-8')
