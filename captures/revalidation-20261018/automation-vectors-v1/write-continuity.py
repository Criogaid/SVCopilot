import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];BATCH=Path(__file__).resolve().parent
live=json.loads((BATCH/'live-v1/report.json').read_bytes());replay=json.loads((BATCH/'replay-v2/report.json').read_bytes());ida=json.loads((BATCH/'ida-v1/checkpoint.json').read_bytes())
assert live['status']=='passed_automation_vectors_reads' and replay['status']=='passed_raw_automation_vectors_reads' and ida['status']=='saved_and_readback_passed'
text=(f"automation-vectors-v1静态37检查/32immutable ranges，live-v1十native终态/{len(live['calls'])}RPC/{len(live['checks'])}控制器检查，replay-v2独立{len(replay['checks'])}检查。全8curve/84源点，empty/one/all/reverse/duplicates/513六批，192native vector/20648值及192官方Lua table/20648值逐位匹配纯文件oracle和留存scalar响应；96真实RTTI admission，借用INT64输入清理后字节保持，真正返回owner/storage分离并释放。32bridge ARRAY输入-32602归类wire限制，40handle释放。static-replay-v1误要求直接call[tag60]、helper-v1无效错误枚举编译失败原件保留，未误试宿主ABI。7条IDA追加保存读回，IDB SHA "+ida['idb_sha256']+"。完整native regressions/guards通过，13产品消费者+layout与d9ebdde代码tokens相同并复用其汇编证据，产品未重建部署。模型/history/source/copy/全部product保持；PID64984/FILETIME134368819959163195 inactive/commits41（8个owned Lua session完成回调从33递增；实际model history始终0/0、stamp不变）无probe/10s存活，owner仍factory-arity-v1/deployment-v1/report.json，最新reference本批live-v1/report.json。cosine/working/混合嵌套owner/逃逸/巨大值/逐free/observer/audio未覆盖，完整ABI目标active。")
markers={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：Automation数组读取及整数借用输入通过。**',
'docs/REVALIDATION.md':'**2026-10-19：Automation native数组与官方Lua table核验。**',
'docs/SESSION_STATE.md':'**2026-10-19 当前接续：Automation数组读取及所有权限定核验通过。**'}
rows=[]
for rel,marker in markers.items():
 p=ROOT/rel;old=p.read_bytes();s=old.decode('utf-8').replace('\r\n','\n');head,body=s.split('\n\n',1);assert marker not in body
 new=head+'\n\n'+marker+' 前一HEADd9ebdde。'+text+'\n\n'+body;p.write_text(new,encoding='utf-8');assert p.read_text(encoding='utf-8').endswith(body)
 rows.append({'path':rel,'before_sha256':hashlib.sha256(old).hexdigest(),'preserved_body_sha256':hashlib.sha256(body.encode()).hexdigest()})
p=ROOT/'docs/MILESTONE_COMMITS.md';s=p.read_text(encoding='utf-8');head,body=s.split('\n\n## ',1);p.write_text(head+'\n\n## Automation 数组读取与官方Lua table\n\n'+text+' 只提交本批checkpoint源码/证据及三台账新前缀。\n\n## '+body,encoding='utf-8')
(BATCH/'continuity.json').write_text(json.dumps({'rows':rows,'text':text},indent=2)+'\n',encoding='utf-8')
