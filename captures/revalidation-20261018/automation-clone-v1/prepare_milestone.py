"""Record this completed scope without rewriting historical dirty ledgers."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SUMMARY=('前一HEADae4f9c4。automation-clone-v1经IDA fresh registration/table/closure/BODY及copy/ownership静态77检查、56唯一loaded gates，确认arity0的owned Automation OBJECT合同，不是raw pointer clone。'
'普通样例7条非空曲线84点加1条空主组曲线，独立2530检查：16operation/32个两代clone、336实际C clone点、704源/clone标量匹配file/精度oracle，provider0、typed raw/树头/root独立，逆序native cleanup返回0且SDK slot清零，sourceBefore/After相同。'
'真实partial2/all4选择、两次原值相对shift、commit/undo/redo/undo的16phase，原有源状态独立4099检查，clone独立19250检查：20operation/40clone、124clone点/136source点/8960标量。clone只深复制base，selected/original/working为空；6个clone为空而source working4，1206项clone标量区别于source但符合base-only oracle。'
'2commit/4undo/2redo及两次原生样例重载恢复完整已采集model/current/history/file投影，history0/0 clean，源/副本字节不变。first-live-v2为297独立检查，首轮误比较clone地址的失败保留并以289检查确认原生读取/释放和源状态；普通32加临时40共72clone，首轮及首例重试另有8个。'
'layout旁注，无新运行时定义/签名、无公共C clone API或重复mapping。8IDA追加旧文后保存读回，IDB SHA96b354277d7ec334734d1a3f1a399d50a1dc9188fbbc3ad69f81012b7eb65428。helper-v2冻结15依赖编译并用于全部实机，默认legacy14依赖另编译通过。'
'product-v1/compare54检查复用13产品消费者完整汇编/native/guard，源字节/layout tokens/全部产品哈希保持；本批无产品重建部署或新跑完整产品回归。inventory17源/523定义/182VA/71指针词法命中、owner外数字地址0/字节不符0，不等于全部ABI通过。'
'最终PID64984/FILETIME134368819959163195 inactive/commits215（起始179，失败后181、首例重试后183、普通矩阵后199；bookkeeping不是undo action数），无probe/10s存活、source/copy/adapter保持。owner factory-arity-v1/deployment-v1/report.json，最新reference本批transient-live-v1/report.json。'
'static-v1范围重复、helper-v1 Werror、生成器过宽替换、first-live-v1控制器地址比较、transient-replay-v1错误history断言均留存，修正后独立复算，不改写失败或重跑已完成实机。'
'mode0/1、非空suffix/metadata、任意树/大点集、clone后增删改/附着、bridge.clone、无效self/arity/OOM、逐atomic/free/完整lifetime/observer/audio未覆盖。继续剩余读取与真实CRUD，完整goal active。详见docs/AUTOMATION_CLONE_REVALIDATION.md。')
MARKERS={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：Automation.clone所有权与base-only语义核验通过。**','docs/REVALIDATION.md':'**2026-10-19：Automation两代克隆与真实临时态独立核验。**','docs/SESSION_STATE.md':'**2026-10-19 当前接续：Automation.clone普通及临时态通过。**'}
for relative,marker in MARKERS.items():
    p=ROOT/relative;b=p.read_bytes();assert marker.encode() not in b;split=b.find(b'\n\n')+2 if b'\r\n\r\n' not in b[:200] else b.find(b'\r\n\r\n')+4;assert split>2;p.write_bytes(b[:split]+(marker+' '+SUMMARY+'\n\n').encode()+b[split:])
p=ROOT/'docs/MILESTONE_COMMITS.md';b=p.read_bytes();heading='## Automation.clone所有权与base-only复制';assert heading.encode() not in b;at=b.index('## Note move时间边界与邻接处理'.encode());p.write_bytes(b[:at]+(heading+'\n\n'+SUMMARY+' 仅暂存本批checkpoint源码/证据及三台账新增前缀。\n\n').encode()+b[at:])
