"""Refresh the single acceptance table from maintained headers and consumers.

Lexical inventory only. Evidence references are review leads, never automatic
acceptance. Keep reviewed conclusions here; generated captures stay local.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
import re
import subprocess

from audit_c_abi_ida import without_comments
from revalidate_binding_string_current import NAMES as BINDING_STRING_ABI
from verify_diag_chain_evidence import NOTE_ABI
from revalidate_automation_read_current import METHODS as AUTOMATION_READ_METHODS, OWNERSHIP_ABI
from revalidate_playback_dependencies import DEPENDENCY_ABI as PLAYBACK_DEPENDENCY_ABI
from verify_legacy_chain import NAMES as BINDING_WRAPPER_ABI
from revalidate_sdk_admission import POLICIES as ADMISSION_POLICIES, SPANS as ADMISSION_SPANS, NATIVE_FACTS as ADMISSION_FACTS, METHODS as ADMISSION_METHODS
from extract_nested_bindings_ida import NO_INDEX as NESTED_NO_INDEX, SHARED_TABLES as NESTED_SHARED_TABLES
from verify_remaining_catalogue import REVIEWED_METHODS as REVIEWED_CATALOGUE_METHODS
from revalidate_layout_remainder import REVIEWED_NAMES as REVIEWED_LAYOUT_REMAINDER, BODY_ALIASES as REMAINDER_BODY_ALIASES, DATA_SLOTS as REMAINDER_DATA_SLOTS
from report_bridge_coverage import UI_CLASSES as BRIDGE_UI_CLASSES, UI_GLOBALS as BRIDGE_UI_GLOBALS

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'docs/SDK_ACCEPTANCE.md'


def domain(name):
    value = name.lower().replace('notegroupreference', 'group_ref').replace('notegroup', 'note_group')
    for title, pattern in (
        ('Automation', r'auto|curve|interpol'),
        ('Voice / database', r'voice|singer|database|db_desc|descriptor|preset'),
        ('FX / mixer', r'fx|mixer|reverb|equaliz|compress'),
        ('Pitch control / computed pitch', r'pitch_control|pitchcontrol|computed|acoustics_sample_f0'),
        ('Note', r'note(?!_group)|selection'),
        ('Track / references', r'track|ref_|ngr_|group_ref'),
        ('Group', r'group|ng_'),
        ('Time axis', r'timeaxis|time_axis|tempo|meter|measure'),
        ('Playback', r'playback|transport'),
        ('Project / editor', r'project|proj_|editor|document|window'),
    ):
        if re.search(pattern, value):
            return title
    return 'Shared boundary / lifecycle'


def collect():
    paths = subprocess.check_output(['git', 'ls-files', 'sdk', 'adapter', 'tools'],
                                    cwd=ROOT, text=True).splitlines()
    sources = {p: without_comments((ROOT / p).read_text(encoding='utf-8-sig'))
               for p in paths if Path(p).suffix in ('.c', '.cpp', '.h', '.py')
               and p != 'tools/generate_sdk_acceptance.py'
               and '/third_party/' not in p and (ROOT / p).is_file()}
    uses = {}
    for path, code in sources.items():
        for line, text in enumerate(code.splitlines(), 1):
            for token in set(re.findall(r'\b(?:sv_\w+|SV_\w+|Sv\w+)\b', text)):
                uses.setdefault(token, {}).setdefault(path, line)
    evidence = {}
    for path in sorted((ROOT / 'docs').glob('*.md')):
        if path == OUTPUT:
            continue
        for line, text in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
            for token in set(re.findall(r'\b(?:sv_\w+|SV_\w+|Sv\w+)\b', text)):
                evidence.setdefault(token, []).append(f'{path.relative_to(ROOT).as_posix()}:{line}')
    items = []
    for path in sorted(p for p in sources if p.startswith('sdk/include/')):
        for match in re.finditer(r'\b(sv_\w+)\s*\([^;{}]*\)\s*;', sources[path]):
            items.append(('Public C', match[1], path, sources[path].count('\n', 0, match.start()) + 1))
    # This named task requirement is a wire method, not a C declaration or
    # native closure. Extract its actual dispatch owner without counting it
    # as a public C function or silently losing it when the route disappears.
    required_wire = {'sv_list_installed_singers', 'sv_get_installed_database', 'sv_bind_installed_singer'}
    wire_owners = {}
    for path in sorted(p for p in sources if p.startswith('sdk/core/')):
        for match in re.finditer(r'\bstrcmp\s*\(\s*method\s*,\s*"(sv_\w+)"', sources[path]):
            if match[1] in required_wire:
                wire_owners.setdefault(match[1], (path, sources[path].count('\n', 0, match.start()) + 1))
    if wire_owners.keys() != required_wire:
        raise RuntimeError('Required inventory wire capability has no dispatch owner')
    for name, (path, line) in wire_owners.items():
        items.append(('Required wire capability', name, path, line))
    bridge_path='sdk/backend/live/bridge.c'
    for op in ('callback.create','callback.poll','result.read','result.free'):
        match=re.search(r'\bstrcmp\s*\(\s*op\s*,\s*"'+re.escape(op)+r'"',sources[bridge_path])
        if not match:raise RuntimeError('Missing bridge dispatch: '+op)
        items.append(('Required wire capability','bridge.'+op,bridge_path,sources[bridge_path].count('\n',0,match.start())+1))
    layout = 'sdk/backend/live/sv_layout.h'
    code = sources[layout]
    for match in re.finditer(r'^[ \t]*#define[ \t]+(SV_\w+)[ \t]+[^\s][^\n]*', code, re.M):
        name = match[1]
        kind = 'Private address' if name.startswith('SV_VA_') else 'Field / size / slot / constant'
        items.append((kind, name, layout, code.count('\n', 0, match.start()) + 1))
    for match in re.finditer(r'\(\*\s*(Sv\w+)\)\s*\(', code):
        items.append(('Private function signature', match[1], layout, code.count('\n', 0, match.start()) + 1))
    for match in re.finditer(r'\}\s*(Sv\w+)\s*;', code):
        items.append(('Private aggregate layout', match[1], layout, code.count('\n', 0, match.start()) + 1))
    tables = json.loads((ROOT / 'captures/thunk-tables.json').read_text(encoding='utf-8'))
    for name in tables:
        items.append(('Generated closure catalogue', name, 'captures/thunk-tables.json', 0))
    for cls in NESTED_NO_INDEX:
        items.append(('Disproved catalogue entry', cls+'.getIndexInParent', 'tools/extract_nested_bindings_ida.py', 0))
    items.append(('Disproved catalogue entry','SV.pitch2freq','tools/revalidate_remaining_catalogue.py',0))
    keys = [(kind, name) for kind, name, _, _ in items]
    if len(set(keys)) != len(keys):
        raise RuntimeError('Duplicate inventory keys')
    return items, uses, evidence, sources


def render():
    items, uses, evidence, sources = collect()
    nonui_catalogue = {name for kind, name, _, _ in items
                       if kind == 'Generated closure catalogue'
                       and name.split('.', 1)[0] not in BRIDGE_UI_CLASSES
                       and name not in BRIDGE_UI_GLOBALS}
    if len(nonui_catalogue) != 275:
        raise ValueError('Non-UI request sweep scope changed; review its evidence before regenerating')
    # Extract qualified tokens once per source instead of scanning every file
    # once per catalogue method. Preserve full tokens, including dotted suffixes.
    method_uses = {name: [] for kind, name, _, _ in items if kind == 'Generated closure catalogue'}
    qualified = re.compile(r'(?<![\w.])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+(?![\w.])')
    for path, code in sources.items():
        if path == 'sdk/backend/live/sv_thunk_tables.c':
            continue
        for name in set(qualified.findall(code)) & method_uses.keys():
            method_uses[name].append(path)
    lines = ['# SDK 验收总表', '',
             '由 `python -X utf8 tools/generate_sdk_acceptance.py` 从全部维护中的公开 C 头文件、',
             '`sv_layout.h`、生成目录输入及实际源码消费者提取；`--check` 检测范围和接线漂移。',
             '各类别独立计数，不相加为函数总数。消费者列列出实际引用文件（含测试）；',
             '无引用的 layout 定义仍保留。词法提取不等于完整 C 调用图。', '',
             '安装声库 RPC 与既有 bridge callback.create／poll、原生结果游标 result.read／free 单列为 Required wire capability；从实际派发器提取，',
             '不计入公开 C 或 native closure；库存、固定原生事件collector与原生结果分页分别保留验收范围，不提供外部Lua执行或子协程接口。', '',
             'Disproved catalogue entry保留已从生成目录删除的错误推导，单列阴性结论，不计为可调用方法。', '',
             '状态：待核证＝尚无适用性签核；待复用＝找到旧证据入口，先核对源码／宿主／构建后采用；',
             '缺口＝已知不满足合同；静态通过＝仅明确的静态结论。引用源码、旧报告或旁注本身不证明通过。',
             '读取采用样例文件独立预期；共用 ABI 验证一次，消费者核对接线；写路径验收包含读回、',
             '官方支持的 history、通知完成、所有权释放和恢复。已有材料入口为 PROGRESS.md 和 C_ABI_REVALIDATION.md。', '',
             '2026-10-19 共用调用边界更新：`thunk-errors/replay-v2`证明原thunk叶路径仅改为经真实Lua C帧/宿主pcall调用及错误返回；',
             '原领域证据保留其范围，新增代表性拒绝/后续正常调用与真实C Note CRUD/history恢复见`thunk-errors/live-v1`。',
             '此共享签核不把待核领域、任意stale/SEH/OOM/async或模型回滚升级为通过。', '']
    lines += ['2026-10-21 交付范围复核：sv_sdk.h 的公开 C 声明名均包含于实际 adapter/dwmapi.def；sv_mock.h 为独立 mock 合同。',
              'legacy FX 由完整 v2 替代，pitch_auto_mode 在本版官方没有 setter；未发现其它常态空实现方法族。',
              'ready-installed 七字段 descriptor、无 donor 绑定及三库计算恢复已由 installed-database-ready/live-v1 与 replay-v1 关闭；',
              '用户登录注册后的同一 owner 实际取得 Teto201／AVER200／Mai201，C／RPC 七字段、no-op、history 和每库17 voiced／3 VOID通过，',
              '原生重开恢复完整模型与 clean history。此前 manager／上游两头为空的历史拒绝保留，不推断账户原因或自动离线冷启动。',
              '离线 render 为未实现的 private 新业务，保留调查限制；未测 Lua 目录与无消费者私有 ABI 逐项保留原状态，',
              '不将它们自动加入现有公开 C 的必做功能，也不因此提升未签核项目。', '']
    lines += ['2026-10-23 当前状态：修复版Python／TypeScript各275项业务正例及275项选定反例实机通过，详见 CLIENT_HOST_ACCEPTANCE.md。',
              '旧 SV 接收者使用构造时已释放的 env+88；原生工厂创建及 SDK 引用所有权修复已部署，两端各5964真实RPC，同一PID67712测试中未重启或退出。',
              '最终原生四域及会话状态恢复；循环已关闭但保留不生效的一拍区间。选定反例不穷举业务边界，Mock未全量对齐，历史退出首个破坏写入／唯一原因未证实。',
              '下方历史成功场景保持原范围，不自动升级未验收方法；详见 ARTIFACT_VERIFICATION.md 及 SESSION_STATE.md。', '']
    counts = Counter(kind for kind, _, _, _ in items)
    lines += ['| 范围 | 项数 |', '| --- | ---: |']
    lines += [f'| {kind} | {count} |' for kind, count in sorted(counts.items())]
    lines += ['', '以下每项只保存消费者、证据来源、状态、具体缺口和完成条件。', '']
    for area in sorted({domain(name) for _, name, _, _ in items}):
        lines += ['## ' + area, '']
        for kind in sorted(counts):
            rows = sorted((name, path, line) for k, name, path, line in items if k == kind and domain(name) == area)
            if not rows:
                continue
            lines += ['### ' + kind, '', '| 项目／消费者 | 证据来源 | 当前状态 | 具体缺口 | 完成条件 |',
                      '| --- | --- | --- | --- | --- |']
            for name, path, line in rows:
                callers = sorted(p for p in uses.get(name, {}) if p != path)
                if kind=='Required wire capability' and name.startswith('bridge.'):
                    callers=sorted(p for p,code in sources.items() if p!=path and re.search(r'[\'"]'+re.escape(name)+r'[\'"]',code))
                if kind == 'Generated closure catalogue':
                    # A short method such as Automation.get must not inherit
                    # callers of Automation.getAllPoints/getType/etc.
                    callers = sorted(method_uses[name])
                consumer = ', '.join(callers) or ('无直接引用；目录项由 bridge／legacy 动态查找'
                                                if kind == 'Generated closure catalogue' else '无外部引用')
                refs = evidence.get(name, [])[:2]
                source = f'{path}:{line}' if line else path
                status = '待复用' if refs else '待核证'
                gap = '核对已有证据对当前实现的适用性' if refs else '缺少逐项适用证据'
                done = ('文件预期／真实 C 结果；写路径按域验收' if kind == 'Public C' else
                        '完整静态链与字节一致；仅未决机制补实机')
                if kind == 'Generated closure catalogue':
                    gap = '目录存在不证明 BODY 签名、参数或结果所有权'
                    done = '实际调用项核对注册→slot2→BODY、参数范围和结果类型'
                if name == 'SV_PRODUCT_FIELD_STATE':
                    status = '静态通过；license_type 字段'
                    source += '；captures/revalidation-20261019/inventory-state/static/index.json；captures/revalidation-20261019/inventory-state/replay-v1/report.json'
                    gap = '历史STATE/state命名保留；实际为signed int32授权类型trial1/permanent2/other0，不能判断安装或激活；registered-live-20261020已观察四个permanent产品'
                    done = '原解析器栈位移与trial/permanent字节、复制和UI消费者已闭环；字段静态调查停止，真实inventory另行验收'
                    source += '；captures/revalidation-20261019/inventory-source/installed-status-producer/index.json'
                if name in ('SV_DB_ENTRY_FIELD_PREFERRED','SV_DB_ENTRY_FIELD_FALLBACK','SV_PRODUCT_FIELD_TRIAL_EXPIRED'):
                    status = '静态通过；安装分类消费者'
                    source += '；captures/revalidation-20261019/inventory-source/installed-status-static/index.json；captures/revalidation-20261019/inventory-source/installed-status-producer/index.json'
                    gap = 'versionLatestInstalled可取备用版本；UI按license_type/剩余试用天数及fallback分类，非独立激活来源；非空本地版本另见installed-singers实机验收'
                    done = '完整生产者/消费者及原函数字节一致；不由字段名、物理文件或空列表宣称真实inventory通过'
                if name in ('SV_AUTO_ACCESS_BYTES','SV_AUTO_FIELD_OVERLAY_COUNT',
                            'SV_AUTO_FIELD_SELECTED_ORIGINAL_COUNT','SV_AUTO_FIELD_WORKING_COUNT'):
                    status = '限定通过；当前Automation暂存拒绝消费者'
                    source += '；captures/revalidation-20261019/automation-private-current/report.json；captures/revalidation-20261019/automation-add/replay-final/report.json'
                    gap = 'GUI读三个uint64暂存计数，任一非零在session/history/native前返回SDK NOT_READY；复用部分/全选状态和add验收；非官方pending拒绝或新实机setter证明'
                    done = '原ctor/stage/shift/commit字节与IDA bounds、当前消费者及字段值保持；90h仅最小读跨度，非分配大小或stale安全'
                if name in ('SV_AUTO_FIELD_TYPE_ID','SV_AUTO_FIELD_TYPE_SUFFIX','SV_AUTO_FIELD_INTERPOLATION',
                            'SV_VA_AUTO_DEFINITION_TABLE','SV_AUTO_DEFINITION_BYTES','SV_AUTO_DEFINITION_COUNT','SV_AUTO_DEFINITION_DEFAULT',
                            'SV_AUTO_FIELD_BASE_TREE','SV_AUTO_FIELD_BASE_COUNT','SV_AUTO_FIELD_OVERLAY_TREE',
                            'SV_AUTO_FIELD_SELECTED_ORIGINAL_TREE','SV_AUTO_FIELD_WORKING_TREE',
                            'SV_AUTO_NODE_LEFT','SV_AUTO_NODE_PARENT','SV_AUTO_NODE_RIGHT','SV_AUTO_NODE_NIL','SV_AUTO_NODE_BLICK','SV_AUTO_NODE_VALUE',
                            'SV_VA_AUTO_STAGE_SELECTED','SV_VA_AUTO_SHIFT_SELECTED','SV_VA_AUTO_COMMIT_SELECTED',
                            'SvHostBlickKeyArray','SvHostAutomationTree','SvHostAutomationStageFn','SvHostAutomationShiftFn','SvHostAutomationCommitFn',
                            'Automation.get','Automation.getLinear','Automation.getPoints','Automation.getInterpolationMethod'):
                    status = '限定通过；Automation诊断消费者及原始结果复用'
                    source += '；captures/revalidation-20261020/automation-diagnostics/ida-final/report.json；captures/revalidation-20261020/automation-diagnostics/reuse-verified/report.json'
                    gap = '四棵点树/16B header与borrowed key-array、实际模式0/1/2、scalar/vector INT64输入和owned结果按原文件oracle复算；两次shift相对original，工作树标量与base空时列表结果不同；非完整GUI拖动/碰撞/clamp/任意生命周期'
                    done = '当前诊断函数/used常量及五声明与原compiled helper保持；56完整原函数/表核当前IDA与PE；stage/shift/commit和history原记录有效，生产protected边界仅新增独立NULL分类；definition全局含可变String指针，不作为immutable loaded gate'
                if name in ('SV_VA_AUTO_GET','SV_VA_AUTO_GET_LINEAR','SV_VA_AUTO_GET_POINTS','SV_VA_AUTO_GET_INTERPOLATION',
                            'SV_VA_AUTO_GET_TYPE','SV_VA_AUTO_CLONE','Automation.clone'):
                    status = '静态通过；Automation BODY/闭包及owner'
                    source += '；captures/revalidation-20261020/automation-diagnostics/ida-final/report.json；captures/revalidation-20261020/automation-diagnostics/reuse-verified/report.json'
                    gap = '地址是BODY(env-cell,Var*out,CallContext*)，非raw Automation*函数；slot2闭包加8。clone创建90h对象、深复制base并返回owned OBJECT；scalar/array/string路径与不同输入/结果owner保持分开'
                    done = '完整closure/BODY/构造器/树copy/结果release和当前所用catalogue条目核定；原clone verifier改为逐项table/arity比较，未修改历史输入或产品行为；非新增直接调用准入或本轮clone实机重跑'
                if name in ('SV_AUTO_FIELD_TYPE_NAME','SV_AUTO_FIELD_POINTS_BEGIN','SV_AUTO_FIELD_POINTS_END'):
                    status = '已否定；无消费者的旧布局解释'
                    source += '；captures/revalidation-20261020/automation-diagnostics/ida-final/report.json'
                    gap = '原type-name/连续point-vector解释错误：类型使用40h ID/48h suffix，点存于四棵树；保留旧数值供审计，不授权解引用'
                    done = '完整getType/copyAll/ctor/stage/clone证明旧解释不成立；当前无外部消费者，不补造vector读数'
                if name == 'SV_AUTO_POINT_BYTES':
                    status = '静态通过；临时点记录stride'
                    source += '；captures/revalidation-20261020/automation-diagnostics/ida-final/report.json'
                    gap = '16B是copyAll临时记录stride，值在+8为float；不是树node尺寸、直接点数组或公开double布局'
                    done = '完整copyAll/构造器/深拷贝与原PE一致；树node48B与临时record16B分别保留，当前无直接消费者'
                if name in ('sv_session_begin','sv_session_finish','sv_session_end','sv_session_is_active',
                            'sv_session_commit_count','sv_session_env','sv_session_document','sv_session_wire','sv_session_eval',
                            'SV_LUA_ENV_SIZE','SV_VA_LUA_ENV_CTOR','SV_VA_LUA_ENV_VTABLE','SV_VA_HOST_OPERATOR_NEW',
                            'SV_ENV_FIELD_DOCUMENT','SV_ENV_FIELD_OBSERVER','SV_ENV_SLOT_RUN_SOURCE','SV_ENV_SLOT_FINISH',
                            'SV_ENV_SLOT_RELEASE','SV_OBSERVER_VTABLE_SLOTS','SV_OBSERVER_STORAGE_WORDS',
                            'SvHostAllocateFn','SvHostLuaEnvCtorFn','SvHostEnvFinishFn','SvHostEnvReleaseFn','SvHostLuaSourceFn','SvHostScriptObserverVtable'):
                    status = '限定通过；会话消费者证据复用'
                    source += '；captures/revalidation-20261019/session-current/reuse-complete/report.json；captures/revalidation-20261019/session-current/ida-bytes.json'
                    gap = '原worker C创建/接线/嵌套begin、只读eval、三类错误/重建、长源码/拒绝/finish已复算；仅空C工厂owner表，非async/并发/模型回滚或通用UI证明'
                    done = '当前wrapper/dispatch/observer类型及used ABI保持；仅新增discard空表cleanup准入，非空owner另按工厂域验收；历史DLL按原owner哈希核对'
                if name in ('sv_list_installed_singers','sv_singers_get_installed_count','sv_singers_scan_installed',
                            'SV_VA_VOICE_DB_MANAGER_SLOT','SV_TAG_VOICE_DB_MANAGER','SV_DB_MANAGER_FIELD_ENTRIES','SV_DB_MANAGER_FIELD_LOCK',
                            'SV_DB_ENTRY_FIELD_VENDOR','SV_DB_ENTRY_FIELD_PREFERRED','SV_DB_ENTRY_FIELD_VERSIONS','SV_DB_ENTRY_ACCESS_BYTES',
                            'SV_TAG_DB_VERSION_NATIVE','SV_TAG_DB_VERSION_LEGACY','SV_DB_VERSION_FIELD_NAME','SV_DB_VERSION_FIELD_VERSION',
                            'SV_DB_VERSION_FIELD_INITIALIZED','SV_DB_VERSION_FIELD_LOAD_FAILED','SV_DB_VERSION_COMMON_BYTES',
                            'SvVoiceArrayHeader','SvVoiceSharedPair','SvVoiceVersionVector','SvVoiceVersionKey'):
                    status = '限定通过；真实注册本地版本枚举'
                    source += '；captures/revalidation-20261018/voice-inventory-live-v1/registered-live-20261020/report.json；captures/revalidation-20261020/installed-singers/live-v1/report.json；captures/revalidation-20261020/installed-singers/replay-final/report.json'
                    gap = 'GUI持锁真实版本向量/首选key/ready，无刷新或目录回退；实际worker导出C及RPC恰好三库，与独立物理元数据一致；拒绝/完整输出/readonly模型与history保持。非fresh license validation、全部版本或任意故障状态保证'
                    done = '完整manager/本地构造器/版本formatter原字节及loaded门禁一致；97个无本地版本目录项排除；用户确认三库可用，Mai2真实F0另验；mock仅模拟四条，未就绪非零安装结论'
                if name in ('Note.getAttributes','Note.setAttributes','SV_VA_NOTE_GET_ATTRIBUTES','SV_VA_NOTE_SET_ATTRIBUTES',
                            'SV_NOTE_FIELD_ATTRIBUTES','SvHostNoteAttributes','SvHostNotePhoneme'):
                    status = '限定通过；原生属性字典消费者复用'
                    source += '；captures/revalidation-20261019/attributes-current/consumers-complete/report.json；captures/revalidation-20261018/note-attributes-v1/current-basic-replay-20261019/report.json；captures/revalidation-20261018/note-attributes-v1/current-clear-replay-20261019/report.json'
                    gap = '原选定Note读写/清空/强制转换/有限边界与history复算；不是public typed C属性API或nested JSON输入保证；detached/pending保留原采集C-owner范围'
                    done = '当前字典/owned结果与原closure保持；thunk叶路径复用及共享保护更新见表首；exact0/1 guard、原IDA完整字节/输入释放/poison与恢复有效'
                if name in ('NoteGroup.getScale','SV_VA_GROUP_GET_SCALE','SV_VA_GROUP_SET_SCALE','SV_VA_GROUP_SET_SCALE_TABLE',
                            'SV_GROUP_FIELD_SCALE_TYPE','SV_GROUP_FIELD_SCALE_ROOT'):
                    status = '限定通过；原生音阶字典消费者复用'
                    source += '；captures/revalidation-20261019/scale-current/consumers-complete/report.json；captures/revalidation-20261018/group-scale-setters-v1/current-replay-20261019/report.json；captures/revalidation-20261018/scale-coercions-v1/current-replay-20261019/report.json'
                    gap = '原library/main-reference规范pair/有效field转换、owned释放和恢复复算；official setter非undo，不随Note undo/redo回退；没有public C writer/nested wire保证'
                    done = '当前字典/owned结果/原used ABI保持；共享thunk保护更新见表首；原始get/set完整字节再核IDA；不新增未承诺的undo或目录项'
                if name == 'sv_rpc_dispatch':
                    status = '限定通过；RPC信封/完整响应及C导出'
                    source += '；sdk/tests/test_rpc_dispatch.c；sdk/tests/test_rpc_legacy_reads.c；adapter/dwmapi.def；docs/BRIDGE_JSON.md；captures/revalidation-20261019/rpc-dispatch/targeted-v2.json；captures/revalidation-20261019/rpc-dispatch/read-encoders.json；captures/revalidation-20261019/rpc-dispatch/live-native-v2/report.json；captures/revalidation-20261019/rpc-dispatch/postflight.json'
                    gap = '顶层解析/ID/重复成员/NULL及容量/完整响应已核；legacy Track/Note编码已修复。非全部legacy payload/诊断语义、batch/notification规范或native业务普遍证明'
                    done = '两端完整C入口测试、named export及宿主实际C正常/拒绝/缓冲区边界通过；全样例C模型/history保持并完成通知；legacy参数helpers未整体改写，模型/GUI事务按各domain证据'
                    source += '；sdk/tests/test_rpc_bind_database.c；captures/revalidation-20261019/bind-database-json/live/report.json'
                    gap += '；两个live数据库绑定别名已补严格params、文本编码和GUI读回/收尾，实际绑定/alias no-op/history及恢复通过'
                    source += '；sdk/tests/test_rpc_set_voice.c；captures/revalidation-20261019/set-voice-json/live/report.json'
                    gap += '；live声学写入已拒绝小数singers/错误字段/溢出，补loudness、完整读回及session所有权，C位值/history和恢复通过；非preset选择'
                    source += '；sdk/tests/test_rpc_add_notes.c；captures/revalidation-20261019/batch-notes-json/live/report.json；captures/revalidation-20261019/batch-notes-json/owner-preservation.json'
                    gap += '；live批量插入别名已完整验证数组/精确blick，移除64/文本截断，实际C三音符单次history及显式session保留通过；native晚失败诚实报告前缀'
                    source += '；sdk/tests/test_rpc_edit_note.c；captures/revalidation-20261019/edit-note-json/live/report.json'
                    gap += '；单音符edit/remove已验证完整字段与精确索引/时间，保留原逐字段事务及caller session，读回/编辑删除history和恢复通过；不是全部legacy endpoint或晚失败原子回滚保证'
                    source += '；sdk/tests/test_rpc_timeaxis.c；captures/revalidation-20261020/rpc-followup/old-live-v2/report.json；captures/revalidation-20261020/rpc-followup/live-v1/report.json；captures/revalidation-20261020/rpc-followup/replay-v1/report.json'
                    gap += '；两个singer别名移除假成功，按同工程主轨donor真实绑定/读回/no-op/history；四个Tempo/Meter写RPC严格直接params与精确整数、错误传播及真实增删/history通过'
                    source += '；sdk/tests/test_rpc_pitch.c；captures/revalidation-20261020/owner-publication/live-v1/report.json；captures/revalidation-20261020/owner-publication/replay-v1/report.json'
                    gap += '；tune两别名真实masked tension/breathiness及稀疏/no-op/history，vibrato/pitchShift无定义而整单拒绝；pitch严格数值/索引并实际61.9→61读回/history。普通bridge完整响应失败清未发布owner，非模型回滚'
                    source += '；sdk/tests/test_rpc_reads.c；sdk/tests/test_rpc_control.c；sdk/tests/test_rpc_mixer.c；captures/revalidation-20261020/product-controls/live-v2/report.json；captures/revalidation-20261020/product-controls/replay-v1/report.json'
                    gap += '；六读取/九控制/mixer严格直接参数及实际结果通过，非零选区/完整轨名、normalized reverbMix到FXv2且保持其余字段、三记录history与seek/play/pause恢复已核；C history false不区分空历史/内部拒绝'
                    source += '；sdk/tests/test_rpc_scalar.c；sdk/tests/test_rpc_track_name.c；sdk/tests/test_rpc_main_ref.c；captures/revalidation-20261020/scalar-boundaries/live-v1/report.json；captures/revalidation-20261020/scalar-boundaries/replay-v1/report.json'
                    gap += '；scalar/name及main_ref的冷session、已识别重复字段和完整响应容量边界已核；真实小数pitch、Unicode轨名/歌词与caller session、实际读回/history及恢复通过。legacy main_ref继续真实拒绝attached Track，普通库组挂接由现有bridge组合实测'
                    source += '；sdk/tests/test_rpc_singers.c；sdk/tests/test_rpc_track_add.c；captures/revalidation-20261020/rpc-session-cleanup/live-v2/report.json；captures/revalidation-20261020/rpc-session-cleanup/replay-v1/report.json'
                    gap += '；批量音符/工程声库列表冷session及早失败收尾、caller保留和add_track已识别重复字段准入已核；真实冷态双音符与Unicode新轨、官方/C读回/history及完整恢复通过。建轨/撤销的当前选择按官方读回，redo主组UUID重新获取；非新installed就绪或任意生命周期证明。第2批列明缺口关闭，第3至7批仍开放；写后响应失败不承诺模型回滚，非全部legacy语义证明'
                if name in ('sv_mock_reset', 'sv_mock_create_project', 'sv_mock_create_track',
                            'sv_mock_create_group', 'sv_mock_create_group_ref', 'sv_mock_create_note',
                            'sv_mock_create_automation', 'sv_mock_playback_tick'):
                    status = '离线通过；mock专用合同'
                    source += '；sdk/tests/test_mock_lifecycle.c；captures/revalidation-20261019/mock-lifecycle/targeted.json；captures/revalidation-20261019/mock-lifecycle/build.json'
                    gap = '仅离线工厂/registry ownership、容量/UTF8与数值拒绝、失败回滚、reset/session/history清理及constant120BPM tick；不是native ABI/删除身份/tempo-map或音频证明'
                    done = 'Track/Ref满表先拒绝；Automation纳入reset；便利Note复用setter；替换前复制borrowed文件名；原失败保留，新实际C及SDK构建/回归通过'
                if name == 'sv_fx_params_init_defaults':
                    status = '静态通过；legacy纯C初始化'
                    source += '；sdk/backend/live/sv_live.c；sdk/backend/mock/sv_mock.c；captures/revalidation-20261019/mock-lifecycle/defaults.json'
                    gap = 'live/mock相同纯C函数，NULL no-op、整struct清零及固定兼容值；不是host完整FX模板或legacy live读写支持'
                    done = '当前两实现tokens相同，无宿主调用；公开合同明确legacy用途，编译/现有mock消费者通过'
                if name in ('sv_mixer_get_fx_params', 'sv_mixer_set_fx_params'):
                    status = '旧合同不兼容；完整v2已接入'
                    source += '；sdk/include/sv_sdk.h；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json'
                    gap = '旧单EQ/缺失或合成字段无法无损表示宿主；保留mock兼容，live明确拒绝'
                    done = '使用完整v2 get/set；不虚构旧字段映射或改变旧结构ABI'
                if name in ('sv_project_remove_track', 'Project.removeTrack', 'SV_VA_PROJECT_REMOVE_TRACK', 'SV_VA_PROJ_REMOVE_TRACK_NATIVE'):
                    status = '限定通过；宿主零歌声轨限制'
                    source += '；captures/revalidation-20261019/track-final-contract/static/index.json；captures/revalidation-20261018/track-removal-v1/boundary-reuse-20261019-v5/report.json'
                    gap = '官方菜单禁删最后歌声轨；Lua路径已有fatal证据，SDK的NOT_READY为已验收保护，不提供删至零歌声轨'
                    done = '普通删除/history与无vocal survivor拒绝证据复用；未修改宿主二进制，不宣称零轨成功'
                if name in ('sv_mixer_get_fx_params_v2', 'TrackMixer.getFxParams', 'SV_VA_MIXER_GET_FX_PARAMS'):
                    status = '限定通过；完整v2读取当前证据复用'
                    source += '；captures/revalidation-20261019/fx-getter-current/replay.json；captures/revalidation-20261019/fx-getter-current/source-objects.json；captures/revalidation-20261019/fx-getter-current/ida-checkpoint.json；captures/revalidation-20261019/fx-public/live/report.json'
                    gap = '原样例/FX变体的文件/官方/raw200B C读取、cold env、GUI释放、拒绝及caller retention已复算；mock无完整schema而明确拒绝，非DSP/stale/overlay保证'
                    done = '当前decoder/used ABI与固定0参准入保持；公开C实编布局相同，FX/thunk对象等于已验收C读写对象；IDA完整字节/边界及closure表已核保存'
                if name in ('sv_mixer_set_fx_params_v2', 'TrackMixer.setFxParams', 'SV_VA_MIXER_SET_FX_PARAMS'):
                    status = '限定通过'
                    source += '；captures/revalidation-20261019/fx-public/static/index.json；captures/revalidation-20261019/fx-public/live/report.json'
                    gap = '完整公开C写入、stored端点/equal回写、官方/C读回、history/session与拒绝恢复已闭环；不扩称音频DSP证明'
                    done = '完整v2写入替代不兼容legacy；flat RPC无嵌套输入合同而明确拒绝'
                if name == 'Automation.remove':
                    status = '限定通过'
                    source += '；captures/revalidation-20261019/automation-remove/static/index.json；captures/revalidation-20261019/automation-remove/product-live/report.json'
                    gap = '本轮范围已闭环：部署后C索引删除/history、bridge/legacy半开区间及0/3参拒绝'
                    done = '代表性产品删除和既有空／非空clone CRUD完成；不重复同机制矩阵'
                if name == 'SV_VA_AUTO_REMOVE':
                    status = '限定通过'
                    source += '；captures/revalidation-20261019/automation-remove/static/index.json；captures/revalidation-20261019/automation-remove/product-live/report.json'
                    gap = '本轮要求无剩余：BODY字节、范围、attached/detached删除、释放和恢复已核'
                    done = '目录1～2参与C/bridge/legacy接线完成；异常／OOM不扩称通用保证'
                if name == 'sv_automation_remove_point':
                    status = '限定通过'
                    source += '；captures/revalidation-20261019/automation-remove/product-live/report.json'
                    gap = '新产品C单点删除、undo/redo/undo、隐式finish及完整恢复通过'
                    done = '本轮门禁改变完成实际C回归；其它旧边界按原有效证据复用'
                if name in ('Automation.removeAll','SV_VA_AUTO_CLEAR_NATIVE'):
                    status = '限定通过；附着曲线清空/history'
                    source += '；captures/revalidation-20261019/automation-clear/live/report.json；captures/revalidation-20261019/automation-clear/replay-v2/report.json'
                    gap = '官方bridge清空非空BASE、VOID与C读回、空清空不新增history、undo/redo/undo及恢复通过；overlay/pending不外推'
                    done = '原BODY/closure/core与IDA一致，loaded完整字节和原始请求/点集/history独立复算；detached clone沿用已有验收'
                if name in ('sv_acoustics_sample_f0', 'SV.getComputedPitchForGroup'):
                    status = '限定通过；真实发声及VOID样本'
                    source += '；captures/revalidation-20261019/computed-pitch/static/index.json；captures/revalidation-20261019/computed-pitch/live-v3/report.json；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json；captures/revalidation-20261019/inventory-source/blocker-current-20261020/report.json'
                    source += '；captures/revalidation-20261019/computed-pitch/installed-voice-live-20261020/report.json；captures/revalidation-20261020/installed-singers/f0-replay-final/report.json'
                    source += '；captures/revalidation-20261020/installed-database-ready/live-v1/report.json；captures/revalidation-20261020/installed-database-ready/replay-v1/report.json'
                    gap = '真实C descriptor绑定Mai2的旧对照保持；新增无donor三库Teto201／AVER200／Mai201，每库17发声半音float32及3无声VOID／坐标／count均与官方Ref结果一致，C／RPC绑定undo/redo/undo及完整文件模型/history恢复。旧未就绪／拒绝保留；非所有声库、实时计算竞态、PCM或音频质量证明'
                    done = '原DLL按retained artifact核hash；当前采样/结果owner源码保持，完整static/loaded字节与raw C/official响应独立复算；通知、receiver释放、源副本与恢复通过'
                if name in ('sv_automation_get_type', 'sv_automation_get_points_count', 'sv_automation_get_point'):
                    status = '限定通过'
                    source += '；captures/revalidation-20261018/automation-clone-crud-v1/first-replay-v1/report.json；captures/revalidation-20261018/automation-clone-crud-v1/representative-replay-v1/report.json'
                    gap = '空／非空源及detached克隆正常读取已闭环；其它历史域按原证据范围复用'
                    done = '本轮文件点集／类型与实际C结果一致；实现未改，无需重复正常读取'
                if name in {'sv_automation_add_point','Automation.add','SV_VA_AUTO_ADD','SV_VA_AUTO_ADD_NATIVE'}:
                    status = '限定通过；新增/覆盖证据已复用'
                    source += '；captures/revalidation-20261019/automation-add/replay-final/report.json；captures/revalidation-20261019/automation-add/ida-bounds.json；captures/revalidation-20261019/automation-add/boundaries/report.json'
                    gap = '固定Automation.add的完整可达owner/定义校验保持；原实际C新键/覆盖/no-op、范围拒绝/history与恢复已核；不扩称所有类型/overlay/stale或direct core实机'
                    done = '原完整字节/IDA bounds与冻结源码/COFF/DLL匹配；新增其它类型分支不可达，固定2参及definition0参/BOOL语义保持；当前生产边界回归通过'
                if name in {'sv_pitch_to_freq','sv_freq_to_pitch','sv_seconds_to_blick','sv_blick_to_seconds',
                            'sv_quarter_to_blick','sv_blick_to_quarter','sv_blick_round_div','SV_VA_PITCH_TO_FREQ',
                            'SV.pitch2Freq','SV.freq2Pitch','SV.seconds2Blick','SV.blick2Seconds','SV.quarter2Blick',
                            'SV.blick2Quarter','SV.blickRoundDiv'}:
                    status = '已修复；代表性真实C/官方闭包一致'
                    source += '；sdk/core/sv_math_contract.h；captures/revalidation-20261019/math/replay-signed-final/report.json；captures/revalidation-20261019/math/after-signed/report.json；captures/revalidation-20261019/math/ida-signed-checkpoint.json'
                    gap = '修复quotient/负值/wrap、float32舍入、BPM fallback与运算顺序；保留零unit的SDK特有fallback，不宣称穷举CRT末位/FP flags或Lua解析'
                    done = '实际旧C差异保留；新版C/官方结果与原字节/正确注册接线、模型/history保持、SDK/adapter构建和live/mock回归通过；两后端共用纯C规则'
                if name in {'sv_init','sv_is_ready','SV_HOST_INIT_CODE_BYTES','SV_HOST_INIT_CODE_FNV1A64'}:
                    status = '已修复；初始化拒绝/重试及当前GUI就绪'
                    source += '；captures/revalidation-20261019/initialization/foreign-before/report.json；captures/revalidation-20261019/initialization/foreign-after/report.json；captures/revalidation-20261019/initialization/static/playBody.json；captures/revalidation-20261019/initialization/live/report.json'
                    gap = 'Live固定映像/完整code fingerprint准入，ready实际GUI barrier；Mock工程存在/分配失败；不是全部ABI、工程、声库或计算就绪，也不认证任意宿主版本'
                    done = '旧真实C错误成功保留；foreign新版拒绝，隔离权限/字节/GUI/分配失败与retry、adapter失败不启动RPC；真实C worker/GUI/ping和样例/模型/history保持通过'
                if name in {'sv_open_project','SV_VA_HOST_OPEN_PROJECT_PATH','SvHostProjectOpenFn'}:
                    status = '限定通过；当前工程打开接线/合同已核'
                    source += '；captures/revalidation-20261019/project-open-current/replay-final.json；captures/revalidation-20261019/project-open-current/ida-bounds.json；captures/revalidation-20261019/initialization/deployment/report.json'
                    gap = '先结束活动SDK session，消费owned UTF8 String，GUI native handoff后须读回确认；非旧格式/损坏文件UI、任意stale/ABA或direct C与bridge混合生命周期证明'
                    done = '完整原字节/IDA与当前消费者保持；仅显式独立mov调度改变及无关声明增加；旧active reload/Unicode/拒绝和当前部署完整C读回已复算；修正头文件错误的active refusal说明'
                if name in {'sv_note_is_detached','sv_note_get_pitch_auto_mode','Note.getPitchAutoMode'}:
                    status = '限定通过；Note便利读取/恒定AUTO'
                    source += '；captures/revalidation-20261019/note-capabilities/replay-complete/report.json；captures/revalidation-20261019/note-capabilities/ida-checkpoint.json；captures/revalidation-20261018/note-attributes-v1/detached-capabilities-replay2-20261019/report.json'
                    gap = '当前GUI/RTTI及标量分支保持；原grouped/worker C与detached->attached C/provider已核；false/MANUAL也覆盖读取失败，不是stale安全或宿主mode字段'
                    done = '完整官方getter/注册/ctor字节与IDA一致；BOOL1映射AUTO1，detached是SDK便利谓词而非官方方法；现有布局/拒绝回归通过'
                if name=='sv_note_set_pitch_auto_mode':
                    status = '已定案：本版官方无setter'
                    source += '；captures/revalidation-20261019/note-capabilities/static/index.json；captures/revalidation-20261019/note-capabilities/registration/registrations.json；captures/revalidation-20261019/note-capabilities/inherited-registration/registrations.json'
                    gap = 'build131585完整Note/基类注册无此方法，getter恒true；有效Note/模式返回UNSUPPORTED，NULL/非法enum按现有前检；mock独立模拟'
                    done = '完整注册链/原字节与getter已独立核实并保存IDA；公开合同明确本版限制，不伪造字段/写入/undo，不外推其它版本'
                timeaxis_reviewed = {
                    'sv_project_get_time_axis', 'sv_timeaxis_get_tempo_count', 'sv_timeaxis_get_tempo',
                    'sv_timeaxis_get_meter_count', 'sv_timeaxis_get_meter', 'sv_timeaxis_add_tempo_mark',
                    'sv_timeaxis_remove_tempo_mark', 'sv_timeaxis_add_meter_mark', 'sv_timeaxis_remove_meter_mark',
                    'SV_VA_PROJECT_GET_TIME_AXIS', 'SV_VA_TIMEAXIS_ADD_TEMPO', 'SV_VA_TIMEAXIS_REMOVE_TEMPO',
                    'SV_VA_TIMEAXIS_ADD_METER', 'SV_VA_TIMEAXIS_REMOVE_METER', 'SV_TD_TIMEAXIS',
                    'SV_PROJECT_FIELD_TIMEAXIS', 'SV_TIMEAXIS_ACCESS_BYTES', 'SV_TIMEAXIS_MUTATION_ACCESS_BYTES',
                    'SV_TA_FIELD_TEMPO_ARRAY', 'SV_TA_FIELD_TEMPO_COUNT', 'SV_TA_FIELD_METER_ARRAY',
                    'SV_TA_FIELD_METER_COUNT', 'SvHostTempoMark', 'SvHostMeterMark', 'Project.getTimeAxis',
                    'TimeAxis.addTempoMark', 'TimeAxis.removeTempoMark', 'TimeAxis.addMeasureMark',
                    'TimeAxis.removeMeasureMark', 'TimeAxis.getAllTempoMarks', 'TimeAxis.getAllMeasureMarks',
                }
                if name in timeaxis_reviewed:
                    status = '限定通过；最后标记保护'
                    source += '；captures/revalidation-20261019/timeaxis-final/static/index.json；captures/revalidation-20261019/timeaxis-final/reads-reuse/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-live-20261019/report.json；captures/revalidation-20261018/timeaxis-crud-v1/reuse-extension-20261019/report.json；captures/revalidation-20261019/timeaxis-final/live/report.json'
                    gap = '正常读取／增删／原点重插／重复键与history已复用；新产品最后标记拒绝、absent no-op、普通删除与恢复通过；任意整数极值及非整除分母未扩称'
                    done = 'C删除最后一枚存在标记返回NOT_READY，保留至少一枚；不伪造默认标记或重放危险Lua删空'
                if name in ('SV_DOC_FIELD_COMPUTED_PITCH_CACHE', 'SV_COMPUTED_ARRAY_FIELD_DATA',
                            'SV_COMPUTED_ARRAY_FIELD_COUNT', 'SV_COMPUTED_REF_FIELD_PHRASES',
                            'SV_COMPUTED_REF_FIELD_PHRASE_COUNT', 'SV_COMPUTED_PHRASE_FIELD_STATE',
                            'SV_COMPUTED_PHRASE_FIELD_PREREQUISITE'):
                    status = '静态通过；限定只读实机'
                    source += '；captures/revalidation-20261019/computed-pitch/readiness-static/index.json；captures/revalidation-20261019/computed-pitch/readiness-live/report.json；captures/revalidation-20261019/computed-pitch/cause-live/report.json'
                    gap = '全样例缓存A8=2/AC=0，当前manager无注册条目；不证明计算完成、公共触发接口、installed/activated或每次state2的原因'
                    done = '仅定位当前官方空数组分支，诊断不调用计算/状态setter；真实音高数据另验收'
                root_reviewed = {
                    'sv_get_current_project','sv_get_main_editor','sv_get_playback_control',
                    'sv_editor_get_current_track','sv_editor_get_current_group','sv_project_get_file_name','sv_project_get_duration',
                    'SV_VA_PROJECT_GET_FILE_NAME','SV_VA_PROJECT_GET_DURATION','SV_VA_EDITOR_GET_CURRENT_TRACK',
                    'SV_VA_EDITOR_GET_CURRENT_GROUP','SV_VA_GET_ACTIVE_WINDOW','SV_VA_PROJECT_DURATION_NATIVE',
                    'SV_DOC_FIELD_PROJECT','SV_DOC_FIELD_PLAYBACK','SV_WIN_FIELD_MAIN_EDITOR',
                    'SV_PROJECT_FIELD_FILE_NAME','SV_EDITOR_FIELD_CURRENT_TRACK','SV_EDITOR_FIELD_CURRENT_GROUP',
                    'SV_TD_MAIN_EDITOR','SV_EDITOR_ACCESS_BYTES','SvHostActiveWindowFn','SvHostProjectDurationFn',
                    'SV.getProject','SV.getMainEditor','SV.getPlayback','MainEditorView.getCurrentTrack',
                    'MainEditorView.getCurrentGroup','Project.getFileName','Project.getDuration',
                }
                if name in root_reviewed:
                    status = '限定通过；有效证据已复用'
                    source += '；captures/revalidation-20261019/root-reuse/reads-v5/report.json；captures/revalidation-20261018/root-reads-v1/static-v1/index.json；captures/revalidation-20261018/session-foundation-v1/sdk-live-v5/report.json'
                    gap = '七个读取正常/拒绝、文件时长及Unicode保留已核；cold wiring采用后续编译源码与GUI环境重建；不含宿主启动/多窗口/删除后生命周期或setter'
                    done = '当前相关函数/回调布局/签名/常量/FLS及七条目录接线相符；旧C和文件证据重放，不重复实机同机制'
                if name in {'sv_editor_set_current_track','sv_editor_set_current_group',
                            'SV_VA_EDITOR_SET_CURRENT_TRACK','SV_VA_EDITOR_SET_CURRENT_GROUP',
                            'SV_VA_PROJECT_SET_CURRENT_TRACK','SV_VA_EDITOR_FOCUS_GROUP',
                            'MainEditorView.setCurrentTrack','MainEditorView.setCurrentGroup'}:
                    status = '限定通过；有效证据已复用'
                    source += '；captures/revalidation-20261019/editor-current/reuse-final.json；captures/revalidation-20261019/editor-current/ida-readback.json；captures/revalidation-20261019/editor-current/boundaries/report.json'
                    gap = '正常跨轨/主与额外引用、NULL/错类型及恢复已核；保留官方instrumental忽略/聚焦限制，foreign/stale仅隔离；不证明pending edit终结或全局绘制'
                    done = '当前入口/归属检查、固定arity1及双borrowed wrapper/VOID cleanup保持；原实际C/官方/文件及完整恢复重放，原字节/IDA完整bounds相符'
                if name in {
                    *[f'sv_playback_{method}' for method in ('get_status','get_playhead','seek','play','pause')],
                    *[f'PlaybackControl.{method}' for method in ('getStatus','getPlayhead','seek','play','pause')],
                    *[f'SV_VA_PLAYBACK_{method}' for method in ('GET_STATUS','GET_PLAYHEAD','SEEK','PLAY','PAUSE','HEAD_NATIVE','PLAY_NATIVE','PAUSE_NATIVE')],
                    'SvHostPlaybackHeadFn','SvHostPlaybackPlayFn','SvHostPlaybackPauseFn',
                    'SV_PLAYBACK_ACCESS_BYTES','SV_PLAYBACK_HEAD_ACCESS_BYTES','SV_PLAYBACK_FIELD_STATUS',
                    'SV_PLAYBACK_FIELD_HEAD_OVERRIDE','SV_PLAYBACK_FIELD_START_HEAD','SV_PLAYBACK_FIELD_OVERRIDE_HEAD',
                    'SV_PLAYBACK_FIELD_PAUSED_HEAD','SV_PLAYBACK_FIELD_STREAM','SV_PLAYBACK_FIELD_SAMPLE_INTERFACE',
                    'SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE','SV_PLAYBACK_SAMPLE_FIELD_POSITION','SV_PLAYBACK_SAMPLE_SLOT_GET_POSITION',
                }:
                    status = '限定通过；Playback有效证据复用'
                    source += '；captures/revalidation-20261018/playback-v1/current-control-reuse-final-v2-20261019/report.json；captures/revalidation-20261018/playback-v1/current-read-replay-v3-20261019/report.json；captures/revalidation-20261018/playback-v1/current-seek-replay-v2-20261019/report.json；captures/revalidation-20261018/playback-v1/current-head-replay-20261019/report.json；captures/revalidation-20261018/playback-v1/current-observer-replay-20261019/report.json'
                    gap = '实际C停止/活动读取、seek/拒绝/非undo、loop0的play/pause及恢复已复用；document/display消费已证，非逐callback或像素/波形证明'
                    done = '当前consumer/依赖/布局/ABI相符；seek新增TimeAxis guard不可达、固定1参准入等价；旧paused guard前缀等价，active span增强由后续control/bracket覆盖'
                if name in PLAYBACK_DEPENDENCY_ABI:
                    status = '限定通过；当前播放控制依赖'
                    source += '；captures/revalidation-20261019/playback-dependencies/static/report.json；captures/revalidation-20261019/playback-dependencies/dependencies-current-reuse/report.json'
                    gap = '完整函数/表及当前准入接线已核，原实际C play/pause的wrapper创建/复用、速率、session/history与完整恢复复算；仅loop0/pauseBehavior0/mode0。无独立音频调用、replacement/free计数、波形、逐callback或任意queue/lifetime证明'
                    done = 'slot9的EDX为document selector，非EBX声道数；init保留EDX frames/XMM2 rate，TimeAxis转换为RCX/RDX→XMM0。ACCESS_BYTES仅SDK读取跨度，allocation1E8来自真实caller；当前产品执行tokens与已部署构建保持，无重建或新host操作'
                if name in BINDING_WRAPPER_ABI:
                    status = '修复通过；document与wrapper实际消费者'
                    source += '；captures/revalidation-20261019/binding-wrapper/static/index.json；captures/revalidation-20261019/binding-wrapper/method-table.json；captures/revalidation-20261019/binding-wrapper/build-v1/report.json；captures/revalidation-20261019/binding-wrapper/replay-v1/report.json'
                    gap = '旧legacy probe多解引用document、误把weak handle当Var及INT64截断已修复；回调释放全部real结果、复制后编码字符串并显式拒绝超限。释放次数为隔离回归，非宿主析构轨迹；不扩称多文档active选择、任意raw/stale/ABA、borrowed-input copy或全生命周期'
                    done = '完整原函数/表与PE/IDA一致；root node+28为borrowed，entry.value直接weak handle，token+28/alive+8/cell+10。method3slot prefix/closure16/context24分开；历史产品实际C/weak/unwrap/完整时长/string/limit恢复与全模型/history/file保持，完整构建回归及raw复算通过。原env+88可借用结论已被完整构造释放链推翻；新SV接收者所有权的后续选定实机证据另见CLIENT_HOST_ACCEPTANCE.md，不归入本历史批次'
                if name in {'SV_VA_SV_NAMESPACE_CREATE', 'SvHostSvNamespaceCreateFn'}:
                    status = '静态／离线及双客户端选定实机通过'
                    source += '；captures/revalidation-20261021/client-host-acceptance/heap-origin-static-v1/independent-ownership/report.json；captures/revalidation-20261021/client-host-acceptance/sv-namespace-fix-review-v1/review.json；captures/revalidation-20261021/client-host-acceptance/sv-namespace-fix-build-v1/report.json；captures/revalidation-20261023/client-host-acceptance/replay-v2/report.json'
                    gap = '选定场景不穷举全部寿命／并发；已确认悬空指针缺陷不等于证实此前堆损坏的第一处写入或唯一原因'
                    done = '完整工厂及构造释放链原字节核定；原生工厂refs0返回经OBJECT copy变为SDK owner，finish保留，discard先释放namespace再销毁env；隔离回归覆盖timer引用存活、清理重试及地址复用；两端各275正例／275选定反例、真实timer事件及finish，同PID无重启／退出'
                if name in (*ADMISSION_POLICIES, *ADMISSION_SPANS, *ADMISSION_FACTS, *ADMISSION_METHODS):
                    source += '；captures/revalidation-20261019/sdk-admission/static/report.json；captures/revalidation-20261019/sdk-admission/replay/report.json；captures/revalidation-20261018/track-removal-v1/admission-current-reuse-20261020/report.json'
                    if name in ADMISSION_POLICIES:
                        status = '已审查；SDK准入策略'
                        gap = 'code/table为SDK半开plausibility窗口，非PE节界或执行页验证；stack范围仅VEH候选过滤，非返回地址或unwind证明'
                        done = '当前调用者与完整实编producer保持；原handler synthetic回归适用，不制造实机异常；已核具体native入口另以完整字节签核'
                    elif name in ADMISSION_SPANS:
                        status = '限定通过；SDK读取前缀'
                        gap = 'Ref218/Track61C/Project180/MixerD0是当前消费者所需跨度；不是分配尺寸或任意stale/并发寿命保证'
                        done = '当前完整实际C/file/history保持；原Ref offset、Track删除及相关setter有效证据复用。Track覆盖mainRef与pending DWORD，Project覆盖filename指针，Mixer覆盖undo owner'
                    elif name in ADMISSION_FACTS:
                        status = '限定通过；当前固定构建与数据契约'
                        gap = 'fixed image base核PE/IDA；DB为七owned Strings而非inventory；Track618为独立Ref事务DWORD计数，不等同NoteGroup计数'
                        done = '完整resolver/release及prepare/commit原字节核当前IDA；当前编译producer与原实际C读取/事务/恢复证据适用，partial descriptor逐非NULL逆序释放'
                    else:
                        status = '限定通过；当前根与instrumental消费者'
                        gap = 'ArrangementView root和typed selection真实只读通过；instrumental BOOL与文件一致，原实际C单/混合轨道删除及完整恢复复用；不外推多窗口/stale/pending'
                        done = '完整三slot前缀/slot2/BODY及loaded字节一致；GUI调用与全部wrapper释放、完整C模型/history/文件保持。isInstrumental仅写BOOL低byte，当前producer先清零整个value，读取正确'
                if name in {
                    'sv_group_ref_get_time_offset','sv_group_ref_get_pitch_offset','sv_mixer_get_gain_db','sv_mixer_get_pan',
                    'sv_track_is_bounced','sv_track_is_muted','sv_track_is_solo',
                    'NoteGroupReference.getTimeOffset','NoteGroupReference.getPitchOffset','TrackMixer.getGainDecibel',
                    'TrackMixer.getPan','TrackMixer.isMuted','TrackMixer.isSolo','Track.isBounced',
                    'SV_VA_MIXER_GET_GAIN_DB','SV_VA_MIXER_GET_PAN','SV_VA_TRACK_IS_BOUNCED',
                    'SV_REF_FIELD_TIME_OFFSET','SV_REF_FIELD_PITCH_OFFSET','SV_TRACK_FIELD_BOUNCED',
                    'SV_MIXER_FIELD_GAIN','SV_MIXER_FIELD_PAN','SV_MIXER_FIELD_MUTED','SV_MIXER_FIELD_SOLO',
                }:
                    status = '限定通过；模型标量读取证据复用'
                    source += '；captures/revalidation-20261018/model-scalars-v1/current-reuse-final-20261019/report.json'
                    gap = '七个C getter正常/NULL/错类型、GUI/worker及文件预期重算；bounced未序列化，仅官方/C一致，不伪造文件值'
                    done = '当前读取函数/回调enum-union-struct/所用常量及声明一致；不含并发删除、任意编辑临时态或音频DSP'
                if name in {
                    'sv_group_ref_set_time_offset', 'sv_group_ref_set_pitch_offset',
                    'NoteGroupReference.setTimeOffset', 'NoteGroupReference.setPitchOffset',
                    'SV_REF_FIELD_TIME_OFFSET', 'SV_REF_FIELD_PITCH_OFFSET',
                    'SV_VA_TRACK_PREPARE_REF_UNDO', 'SV_VA_TRACK_COMMIT_REF_UNDO',
                }:
                    status = '限定通过；Ref偏移当前产品验收'
                    source += '；captures/revalidation-20261019/ref-offsets/static/index.json；captures/revalidation-20261019/ref-offsets/live/report.json；captures/revalidation-20261019/ref-offsets/replay-final/report.json'
                    gap = '非空extra Ref的宽int64时间、小数pitch截断、官方/C读回、undo/redo及完整捕获模型/history0/0恢复通过；拒绝实机在wire层，直接C边界为离线；core仅经官方setter间接调用'
                    done = '完整BODY/slot2/Track Ref事务字节相符，当前wrapper和owner对象匹配SDK构建；读取矩阵沿用已签核证据，不扩大到detached/worker setter/equal/reorder'
                if name in {
                    'sv_project_get_track', 'sv_track_get_group_ref', 'sv_group_ref_get_target',
                    'sv_track_get_main_group', 'sv_track_get_mixer', 'sv_project_get_track_count',
                    'sv_track_get_num_groups', 'sv_track_get_num_group_refs', 'sv_track_get_index',
                    'Project.getTrack', 'Track.getGroupReference', 'NoteGroupReference.getTarget',
                    'Track.getMixer', 'Project.getNumTracks', 'Track.getNumGroups', 'Track.getIndexInParent',
                    'SV_PROJECT_FIELD_TRACK_ARRAY', 'SV_PROJECT_FIELD_TRACK_COUNT',
                    'SV_TRACK_FIELD_REF_ARRAY', 'SV_TRACK_FIELD_REF_COUNT', 'SV_TRACK_FIELD_MAIN_REF',
                    'SV_REF_FIELD_GROUP', 'SV_TRACK_FIELD_MIXER', 'SV_INDEX_PROVIDER_SLOT_INDEX',
                    'SvHostIndexProviderFn', 'SV_VA_PROJECT_GET_TRACK', 'SV_VA_TRACK_GET_NUM_GROUPS',
                }:
                    status = '限定通过；模型导航有效证据复用'
                    source += '；captures/revalidation-20261018/parent-navigation-v1/current-reuse-complete-20261019/report.json；captures/revalidation-20261018/navigation-v1/current-reuse-final-20261019/report.json'
                    gap = '文件/C/官方正常值和指针、主/额外引用、GUI-worker链、索引/NULL/错类型拒绝与句柄释放已复算；返回borrow，不证明stale/并发删除；巨大数组/guard page/adjusted receiver仅离线'
                    done = '当前wrapper/helper/布局/所用ABI保持；指针callback只排除不可达Editor arm，数量/index callback完全相同；目录fixed arity/返回类保持。BODY地址静态核字节，非直接C函数ABI'
                if name in {
                    'sv_group_ref_get_voice','sv_track_get_voice','sv_group_ref_get_database','sv_track_get_database',
                    'SV_REF_VOICE_LOUDNESS','SV_REF_VOICE_TENSION','SV_REF_VOICE_BREATHINESS','SV_REF_VOICE_GENDER',
                    'SV_REF_VOICE_TONE_SHIFT','SV_REF_VOICE_CONSONANT','SV_REF_VOICE_SINGERS','SV_REF_VOICE_SPACING',
                    'SV_REF_VOICE_INHERITED','SV_REF_VOICE_PRESET','SV_VA_REF_RESOLVE_DB_DESC','SvHostResolveDatabaseFn',
                    'NoteGroupReference.getVoice',
                }:
                    status = '限定通过；Voice/DB读取证据复用'
                    source += '；captures/revalidation-20261018/voice-c-v1/current-read-reuse-complete-20261019/report.json'
                    gap = '四public C读取的文件/官方/worker/typed refusal与输出保持已复算；当前reader/布局/声明/used ABI一致；canonical声学和effective descriptor，不是有效发声或installed/activated'
                    done = '归档SDK/DLL按原build hash核对，当前进程另验；保留字符串容量、pending/stale与其它宿主状态的原范围'
                if name in {'sv_singers_get_project_count','sv_singers_scan_project','sv_is_voice_valid'}:
                    status = '限定通过；工程绑定查询证据复用'
                    source += '；captures/revalidation-20261018/project-singers-v1/current-reuse-v2-20261019/report.json'
                    gap = '样例五名字/42 effective Ref、GUI-worker、容量不足输出保持及exact membership已复算；>16/extra-only为离线，不证明安装或激活'
                    done = '当前typed reader/public布局及聚合保持，原build归档hash匹配；新共享wire另已实机证明工程五名与安装三名独立'
                if name in {
                    'sv_track_set_voice','sv_track_set_voice_fields','sv_group_ref_set_voice','sv_group_ref_set_voice_fields',
                    'sv_track_set_database','sv_group_ref_set_database','NoteGroupReference.setVoice',
                    'SV_VA_REF_SET_DB_DESC','SvHostDatabaseSetterFn','SV_REF_FIELD_DATABASE',
                }:
                    status = '限定通过；当前Voice/DB写入验收'
                    source += '；captures/revalidation-20261019/voice-current/live/report.json；captures/revalidation-20261019/voice-current/replay-final/report.json'
                    gap = '当前worker C Track full/extra Ref sparse voice和两database setter、C拒绝、official/C读回、history、caller覆盖及完整捕获模型/history0/0恢复通过；其它full/fields为同wrapper别名；非安装/激活或音频证明'
                    done = 'public/private wrapper与validation保持，改变的共享owner用当前代表性C重新验收并匹配完整SDK对象；旧完整matrix不自动升级，equal/atomic/stale/pending保留原范围'
                if name in {
                    'sv_mixer_set_gain_db','sv_mixer_set_pan','sv_track_set_muted','sv_track_set_solo','sv_track_set_bounced',
                    'TrackMixer.setGainDecibel','TrackMixer.setPan','TrackMixer.setMuted','TrackMixer.setSolo','Track.setBounced',
                    'SV_VA_MIXER_SET_GAIN_DB','SV_VA_MIXER_SET_PAN','SV_VA_TRACK_SET_BOUNCED','SV_MIXER_FIELD_UNDO_STATE',
                }:
                    status = '限定通过；混音标量写入证据复用'
                    source += '；captures/revalidation-20261018/mixer-setters-v1/current-reuse-final-20261019/report.json；captures/revalidation-20261018/mixer-setters-v1/current-boolean-reuse-final-20261019/report.json'
                    gap = 'gain/pan/mute/solo的C changed/equal/history/拒绝和26FX保持已核；bounced官方非undo，验证history保持及C恢复，不制造undo'
                    done = 'wrapper/session/默认值和可达owner相同，固定1参表/slot2相同；新增Playback/TimeAxis/Group分支不可达；不重复实机或扩称pending/atomic/音频'
                if name in {
                    'sv_track_set_name','sv_note_group_set_name','sv_track_get_name','sv_note_group_get_name','sv_note_group_get_uuid',
                    'Track.setName','NoteGroup.setName','Track.getName','NoteGroup.getName','NoteGroup.getUUID',
                    'SV_VA_TRACK_SET_NAME','SV_VA_GROUP_SET_NAME','SV_VA_TRACK_GET_NAME','SV_VA_GROUP_GET_NAME',
                    'SV_TRACK_FIELD_NAME','SV_GROUP_FIELD_NAME','SV_GROUP_FIELD_UUID',
                    'SV_VA_TRACK_SET_NAME_CORE','SV_VA_NG_SET_NAME_CORE',
                }:
                    status = '限定通过；名称/共享组证据复用'
                    source += '；captures/revalidation-20261018/name-setters-v1/current-reuse-final-20261019/report.json；captures/revalidation-20261018/name-setters-v1/current-shared-reuse-final-20261019/report.json'
                    gap = 'Track/main/library/shared Group的Unicode/空/NULL/equal/长文本、caller释放/history及全捕获模型恢复已核；库UUID按文件，main UUID按加载后的官方/C状态'
                    done = '当前wrapper/读取callback/FLS/session与可达owner相同；共享String机制复用Note签核；核心仅静态+公开C间接，不冒充直接核心/原子/任意生命周期证明'
                if name in {
                    'sv_note_create','sv_note_group_add_note','sv_note_group_remove_note',
                    'sv_note_group_get_num_notes','sv_note_group_get_note',
                    'sv_note_group_get_num_notes_direct','sv_note_group_get_note_direct',
                    'SV_VA_NOTE_CTOR','SvHostNoteCtorFn','SV_VA_NG_ADD_NOTE_NATIVE','SvHostNoteGroupAddFn',
                    'SV_VA_NG_REMOVE_NOTE_NATIVE','SvHostNoteGroupRemoveFn',
                    'SV_VA_NOTE_COLLECTION_GET','SvHostNoteCollectionAtFn','SV_GROUP_FIELD_NOTE_COLLECTION',
                    'NoteGroup.addNote','NoteGroup.removeNote','NoteGroup.getNumNotes','NoteGroup.getNote',
                }:
                    status = '限定通过；当前C集合路径'
                    source += '；captures/revalidation-20261018/note-collection-setters-v1/current-replay-complete-20261019/report.json；captures/revalidation-20261018/note-collection-setters-v1/current-live-20261019/report.json；captures/revalidation-20261018/note-collection-setters-v1/current-cleanup-20261019/report.json'
                    gap = '样例读取/Note工厂/排序增删/history及attached/index==count拒绝通过；构造/集合核心ABI仅静态加间接C，不扩称直接调用/原子owner/任意pending或stale安全'
                    done = '当前产品实机与独立文件/RPC重放、完整恢复history0/0；空组/sole-child等旧矩阵保留原范围，不当成本轮新增覆盖'
                note_scalars={f'sv_note_set_{field}{suffix}' for field in ('pitch','onset','duration','lyrics','phonemes') for suffix in ('','_in_group')}
                note_scalars.update({'sv_note_set_pitch_direct',*[f'Note.set{field}' for field in ('Pitch','Onset','Duration','Lyrics','Phonemes')],
                                     *[f'SV_VA_NOTE_SET_{field}' for field in ('PITCH','ONSET','DURATION','LYRICS','PHONEMES')]})
                if name in note_scalars:
                    status = '限定通过；当前代表路径及有效证据复用'
                    source += '；captures/revalidation-20261018/note-collection-setters-v1/scalar-replay-v2-20261019/report.json；captures/revalidation-20261018/note-numeric-setters-v1/current-reuse-final-v2-20261019/report.json；captures/revalidation-20261018/note-text-setters-v1/current-reuse-final-v2-20261019/report.json'
                    gap = '当前裸小数pitch及组内Unicode lyrics、session/history/拒绝与完整clean恢复通过；其余固定setter复用相同wrapper/ABI旧矩阵，旧pending/atomic观察保留原时点范围'
                    done = '源码/声明/所用常量与slot2接线核对；shared owner/intern变化由当前C代表补齐；不扩称任意detached/stale/reorder/极值或渲染'
                if name in ('sv_note_set_onset','sv_note_set_onset_in_group','Note.setOnset','SV_VA_NOTE_SET_ONSET','sv_mock_create_note'):
                    status = '修复通过；有符号组内onset'
                    source += '；captures/revalidation-20261019/note-onset-signed/static/index.json；captures/revalidation-20261019/note-onset-signed/before-replay/report.json；captures/revalidation-20261019/note-onset-signed/build-v2/report.json；captures/revalidation-20261019/note-onset-signed/replay-v1/report.json'
                    gap = '旧C负onset拒绝已纠正，历史拒绝证据不再是当前合同。实机限正offset Ref下attached首Note的-16；int64极值仅隔离位宽回归，mock工厂仅离线；不外推overflow/stale/detached/reorder或渲染。便捷RPC非负bounds独立保留'
                    done = '完整官方BODY/INT64槽转换无sign guard；新产品两C入口保留GUI/parent/notify/session，C/官方/文件模型及单事务undo/redo/undo/clean恢复通过；duration0仍拒绝。SDK/adapter完整构建回归、mock signed工厂所有权/reset及原始数据独立复算通过'
                if name in ('sv_note_set_pitch','sv_note_set_pitch_in_group','sv_note_set_pitch_direct','Note.setPitch','SV_VA_NOTE_SET_PITCH','sv_mock_create_note'):
                    status = '修复通过；先截断再校验整数音高'
                    source += '；captures/revalidation-20261019/note-pitch-conversion/static/index.json；captures/revalidation-20261019/note-pitch-conversion/before-replay/report.json；captures/revalidation-20261019/note-pitch-conversion/build-v1/report.json；captures/revalidation-20261019/note-pitch-conversion/replay-v1/report.json'
                    gap = '旧C按原double的[0,127]拒绝已纠正。实机限attached样例bare -0.5→0／group127.5→127和128拒绝；mock工厂及generic bridge signed/fractional time仅离线，不扩称任意tag/coercion、溢出、detached或渲染。工厂signed onset沿用上批证据'
                    done = '完整BODY先tag+10 int32转换再unsigned<=127；DOUBLE cvttsd2si、整数low32转换已核。共享纯规则与C/mock一致，GUI/通知/单事务history/session及全模型/文件/源副本恢复通过；mock time复用既有int64转换，便捷RPC独立bounds保持；完整构建回归及raw复算通过'
                if name in {
                    *[f'sv_note_get_{field}' for field in ('pitch','onset','duration','lyrics','phonemes','detune','language_override')],
                    *[f'Note.get{field}' for field in ('Pitch','Onset','Duration','Lyrics','Phonemes','Detune','LanguageOverride')],
                    *[f'SV_VA_NOTE_GET_{field}' for field in ('PITCH','ONSET','DURATION','LYRICS','PHONEMES','DETUNE','LANGUAGE')],
                    'SV_VA_NOTE_PITCH_NATIVE','SvHostNotePitchFn','SvHostNoteTimeFn','SV_VA_NOTE_TIME_ONSET','SV_VA_NOTE_TIME_DURATION',
                    'SV_NOTE_FIELD_DETUNE','SV_NOTE_FIELD_LYRICS','SV_NOTE_FIELD_PHONEMES','SV_NOTE_FIELD_LANGUAGE',
                    'SV_NOTE_FIELD_PITCH_SNAPSHOT','SV_NOTE_FIELD_TIME_SNAPSHOT_ACTIVE',
                    'SV_NOTE_FIELD_SNAPSHOT_ONSET','SV_NOTE_FIELD_SNAPSHOT_DURATION',
                }:
                    status = '限定通过；样例C读取及旧临时态证据复用'
                    source += '；captures/revalidation-20261018/note-collection-setters-v1/scalar-replay-v2-20261019/report.json；captures/revalidation-20261018/note-read-boundary-v1/current-replay-20261019/report.json；captures/revalidation-20261018/note-time-v1/current-replay-v2-20261019/report.json；captures/revalidation-20261018/note-text-v1/current-replay-20261019/report.json'
                    gap = '当前七字段按完整文件预期；旧effective pitch/time快照、worker/typed拒绝及文本读取重放；读取回调/布局/FLS与已编译源保持，不含任意悬空receiver'
                    done = '读取独立预期/字节/消费者已核；所有权为caller文本副本，旧临时态不宣称当前新仪器观测或通用atomic lifetime'
                if name in ('sv_track_create','sv_project_add_track','Project.addTrack','SV_VA_PROJECT_ADD_TRACK'):
                    status = '限定通过；当前生产C创建/挂接'
                    source += '；captures/revalidation-20261018/object-creation-v1/current-product-live-20261019/report.json；captures/revalidation-20261018/object-creation-v1/current-product-replay-final-20261019/report.json'
                    gap = '生产RPC在GUI括号内调用公开C；Unicode名称/main Ref/完整C及官方读回/history与clean恢复通过；未作直接worker工厂或单原子owner追踪'
                    done = '泛化Track分支由当前产品验收；旧其它factory/attached/foreign/pending情形保留各自证据范围'
                if name in ('sv_track_add_main_group_ref','Track.addGroupReference','SV_VA_TRACK_ADD_REF'):
                    status = '限定通过；main-ref有效证据复用'
                    source += '；captures/revalidation-20261018/object-creation-v1/current-main-ref-reuse-20261019/report.json；captures/revalidation-20261018/object-creation-v1/c-live-v4/report.json'
                    gap = '固定C参数/表地址/相关常量与helpers保持；attachment仅owner函数改名，main_ref分支跳过该清理；原C正向/拒绝/恢复已重算，不是新实机'
                    done = '当前创建/所有权转移另由生产C验收；不扩称任意Ref排序、拓扑、pending或生命周期'
                if name == 'SV.create':
                    status = '范围静态通过；Note/Track C限定通过'
                    source += '；captures/revalidation-20261018/factory-arity-v1/live-v2/report.json；captures/revalidation-20261018/object-creation-v1/current-product-replay-final-20261019/report.json；captures/revalidation-20261018/note-collection-setters-v1/current-replay-complete-20261019/report.json'
                    gap = '1..2目录/拒绝及实际Note/Track C路径有证据；其它工厂类型按各域验收，不从同一入口推全类型parity'
                    done = '固定C两参保持准入；factory结果持有/转移/释放按实际类型证明'
                if name in ('sv_project_new_undo_record','sv_project_undo','sv_project_redo',
                            'SV_VA_PROJECT_NEW_UNDO_NATIVE','SV_VA_UNDO_MANAGER_UNDO','SV_VA_UNDO_MANAGER_REDO',
                            'SV_PROJECT_FIELD_UNDO_MANAGER','SV_PROJECT_SLOT_NEW_UNDO_RECORD','SV_UNDO_MANAGER_ACCESS_BYTES',
                            'SvHostProjectUndoBoundaryFn','SvHostUndoManagerStepFn'):
                    status = '限定通过；当前历史消费者复用'
                    source += '；captures/revalidation-20261019/history-current/reuse-complete/report.json；captures/revalidation-20261019/history-current/ida-bytes.json'
                    gap = '完整history/finish消费者、dispatch状态和used ABI保持；原worker C边界/拒绝/空false及undo/redo/undo已复算；原Note同步监听观察保持采集范围'
                    done = '原完整函数与IDA字节/边界一致；不推任意action/stale Project/async/paint；当前其它域history按各自实机验收'
                if name == 'sv_run_on_main_thread':
                    status = '限定通过；生产派发完成/取消及正常C回调'
                    source += '；captures/revalidation-20261019/history-current/reuse-complete/report.json；captures/revalidation-20261018/factory-arity-v1/build-v2/report.json'
                    gap = '完整生产dispatch、回归测试/提取/执行方式保持；复用修复后完成/取消测试，另复算现产品C GUI完成/terminal释放；旧bug复现退出0不是通过'
                    done = '借用参数保留至回调返回；30s只取消未开始请求，已开始必须等待；非业务成功或任意host busy/paint保证'
                if name in ('SV_APP_FIELD_SESSION_CREDENTIAL','SV_APP_FIELD_REGISTRY_PHASE','SV_APP_FIELD_TIMER_GATE'):
                    status = '限定通过；registry只读存在性/原始状态'
                    source += '；captures/revalidation-20261019/inventory-source/catalogue-publication-replay-final/report.json；captures/revalidation-20261019/inventory-source/session-presence-live/report.json'
                    gap = '凭据只读首字节并仅输出boolean，false/phase0/gate0；当前compiled helper/typed GUI/完整loaded字节保持；非session有效性或安装/激活证明'
                    done = '完整AF3FA0与IDA bounds、当前helper privacy/refusal/释放已核；不读取cache或凭据内容，不用空std::function尝试目录请求'
                if name in ('SV_VA_PRODUCT_CATALOGUE_LOAD','SV_CATALOGUE_JOB_FIELD_RECORD_COUNT','SV_HOST_CATALOGUE_CALLABLE_STORAGE',
                            'SvHostProductCatalogueLoadFn','SvHostCatalogueCallable','SvHostCatalogueCallableVtable'):
                    status = '限定通过；正常目录请求inline callback'
                    source += '；captures/revalidation-20261019/inventory-source/catalogue-request-replay-final/report.json；captures/revalidation-20261019/inventory-source/catalogue-live-v2/report.json'
                    gap = '当前严格helper实际GUI调用；copy1/move2/destroy4、invoke1、refs0/GUI barrier与卸载通过，发布记录0；非installed/activated或HTTP成功'
                    done = '完整原字节/IDA bounds与pdata恢复run已核；限制为空目录/phase0/inactive、inline target；RTTI slot3/heap/取消/shutdown不外推'
                if name in ('SV_TD_PITCH_CONTROL_POINT','SV_TD_PITCH_CONTROL_CURVE',
                            'SV_GROUP_FIELD_PITCH_CONTROL_DATA','SV_GROUP_FIELD_PITCH_CONTROL_COUNT',
                            'SV_PITCH_CONTROL_NESTED_OFFSET','SV_PITCH_CONTROL_FIELD_POSITION',
                            'SV_PITCH_CONTROL_FIELD_PITCH','SV_PITCH_CURVE_FIELD_TREE',
                            'NoteGroup.getNumPitchControls','NoteGroup.getPitchControl',
                            'PitchControlPoint.getPitch','PitchControlPoint.getPosition',
                            'PitchControlCurve.getPitch','PitchControlCurve.getPosition','PitchControlCurve.getPoints'):
                    status = '限定通过；当前PitchControl正常读取接线'
                    source += '；captures/revalidation-20261019/pitch-controls-current/ida-current.json；captures/revalidation-20261019/pitch-controls-current/replay-closed/report.json；captures/revalidation-20261018/pitch-controls-v1/current-static-20261019/report.json'
                    source += '；captures/revalidation-20261019/thunk-errors/replay-v2/report.json'
                    gap = 'encoder/handle/解析及thunk叶路径保持；共享保护更新见表首；正常样例类型/字段/释放复用，Curve完整native读取与wire溢出分开；当前wrong-qualified-self由共享保护捕获，不新增pending/写入/失效保证'
                    done = '完整BODY/slot2 closure/描述符原字节与当前IDA一致；compiled producer→部署→原始RPC/native/文件独立重放及恢复通过；保留已有512元素/2048字节wire合同'
                if name in ('SV_VA_DYNAMIC_CAST','SvHostDynamicCastFn','SV_TD_NESTED_OBJECT',
                            'SV_TD_PARENT_OBJECT','SV_TD_GROUP_REF','SV_TD_TRACK','SV_TD_PROJECT',
                            'SV_TD_NOTE','SV_TD_NOTE_GROUP','SV_TD_MIXER','SV_TD_TIMEAXIS',
                            'SV_TD_AUTOMATION','SV_TD_PLAYBACK','SV_TD_JEFUHNTJ','SV_TD_MIDUYS'):
                    status = '静态通过；当前RTTI接线复用'
                    source += '；captures/revalidation-20261019/rtti-current/replay.json；captures/revalidation-20261019/rtti-current/static-v2/index.json；captures/revalidation-20261019/rtti-current/ref-static/index.json'
                    gap = '完整原字节/类型名/官方cast实参及Win64签名已核；修正wrapper方向注释及IDA合并边界，当前C执行token保持；不证明任意指针/RTTI存活或异常安全'
                    done = 'PE unwind独立分开dynamicCast及邻函数；R8 source/R9 target、stack+20h flag0及对照复算通过；只复用既有C模型/history范围，无新宿主操作'
                control_methods = {
                    'NoteGroup.addPitchControl','NoteGroup.removePitchControl',
                    'PitchControlPoint.setPitch','PitchControlPoint.setPosition',
                    'PitchControlCurve.setPitch','PitchControlCurve.setPosition','PitchControlCurve.setPoints',
                }
                control_abi = {
                    'SV_PITCH_CONTROL_FIELD_TRANSIENT','SV_PITCH_CONTROL_FIELD_ID','SV_PITCH_CONTROL_FIELD_UNDO_CLONE',
                    'SV_PITCH_CONTROL_FIELD_POSITION','SV_PITCH_CONTROL_FIELD_PITCH','SV_PITCH_CURVE_FIELD_TREE','SV_PITCH_CURVE_FIELD_COUNT',
                    'SV_GROUP_FIELD_CHILD_SNAPSHOTS','SV_GROUP_FIELD_CHILD_SNAPSHOT_ACTIVE',
                    'SV_VA_CONTROL_UNDO_PREPARE','SV_VA_CONTROL_UNDO_COMMIT','SvHostControlUndoPrepareFn','SvHostControlUndoCommitFn',
                    'SV_VA_PITCH_POINT_TRANSFORM','SV_VA_PITCH_CURVE_TRANSFORM','SV_PITCH_CONTROL_TRANSFORM_SLOT_OFFSET',
                    'SvHostPitchControlTransformFn','SV_VA_PITCH_CURVE_GET_POINTS_TABLE',
                }
                if name in control_methods | control_abi:
                    status = '限定通过；当前Control消费者及CRUD复用'
                    source += '；captures/revalidation-20261019/pitch-control-current/ida-complete/report.json；captures/revalidation-20261019/pitch-control-current/reuse-v4/report.json'
                    gap = '原生诊断C工厂/增删/五setter及history、pending拒绝/两次有限平移复用；4C只验默认/采样0；非公开Control C接口或新增bridge结构化array支持；不外推malformed原子/nested/任意matrix/stale/observer/audio'
                    done = '当前原函数字节/IDA与编译producer及原始file/owned清理/history恢复匹配；原flags预处理仅已核arity门禁/不可达新transform分支变化；2C4 child括号与Note 2C0/2C9语义分开，共享保护另验'
                if name == 'SV_GROUP_FIELD_PITCH_CONTROL_CAPACITY':
                    status = '限定通过；Control容量布局'
                    source += '；captures/revalidation-20261019/pitch-control-current/ida-complete/report.json；captures/revalidation-20261019/pitch-control-current/reuse-v4/report.json'
                    gap = 'Group+180传入indexed/sorted/pointer insert，int32 capacity+38=>1B8；普通样例/CRUD计数一致，不是helper直接调用/并发生命周期或OOM签核'
                    done = 'C124E0→7747B0→775690→769650及73FEA0完整字节/宽度/8字节分配与IDA相同，相关读取消费者值保持'
                if name in ('SV_GROUP_FIELD_DEFERRED_CONTROL_DATA','SV_GROUP_FIELD_DEFERRED_CONTROL_CAPACITY','SV_GROUP_FIELD_DEFERRED_CONTROL_COUNT'):
                    status = '静态通过；deferred布局及空前置'
                    source += '；captures/revalidation-20261019/pitch-control-current/ida-complete/report.json；captures/revalidation-20261019/pitch-control-current/reuse-v4/report.json'
                    gap = 'C09650读取/清理data2B0、int32 capacity2B8/count2BC；当前诊断仅count0准入，非空deferred释放/通知仍未实机验'
                    done = '完整原函数与IDA/PE一致，原pending/transform消费者保持空集合前置；不把静态非空分支升为实机通过'
                if name == 'SV.create':
                    source += '；captures/revalidation-20261019/pitch-control-current/reuse-v4/report.json'
                    status = '范围静态通过；Note/Track C及Control原生工厂限定通过'
                    gap += '；Point/Curve argc2默认值/owned包装器、挂接转移和释放由Control原生C诊断复用，未新增公开Control工厂'
                if name in ('SvHostClosureInvokeFn','SV_THUNK_METHOD_INVOKE_OFFSET',
                            'SV_ENV_FIELD_LUA_STATE','SV_LUA_FIELD_STATUS','SV_VA_LUA_CHECK_STACK',
                            'SV_VA_LUA_GET_TOP','SV_VA_LUA_SET_TOP','SV_VA_LUA_PUSH_C_CLOSURE',
                            'SV_VA_LUA_PUSH_LIGHT_USERDATA','SV_VA_LUA_TO_USERDATA','SV_VA_LUA_CALL_K','SV_VA_LUA_PCALL_K',
                            'SvHostLuaCFunction','SvHostLuaCheckStackFn','SvHostLuaGetTopFn','SvHostLuaSetTopFn',
                            'SvHostLuaPushCClosureFn','SvHostLuaPushLightUserdataFn','SvHostLuaToUserdataFn','SvHostLuaCallKFn','SvHostLuaPCallKFn'):
                    status = '限定通过；当前宿主保护调用'
                    source += '；captures/revalidation-20261019/thunk-errors-static/ida-api-v2/report.json；captures/revalidation-20261019/thunk-errors/replay-v2/report.json；captures/revalidation-20261019/thunk-errors/live-v1/report.json'
                    gap = '两层真实Lua C帧/宿主pcall捕获wrong-self及int/String非法索引；参数释放/后续正常Curve/C Note CRUD/history恢复；仅NULL continuation，不保证stale/SEH/OOM/async/yield或模型回滚'
                    done = '完整API/core/CallInfo/FH4与原PE及loaded字节相同；原thunk叶路径仅替换保护调用和错误返回；SDK/adapter与离线边界通过，实际原生终态/恢复重放通过'
                if name in BINDING_STRING_ABI:
                    status = '静态通过；当前binding/String消费者复用'
                    source += '；captures/revalidation-20261019/binding-string-current/ida-final/report.json；captures/revalidation-20261019/binding-string-current/reuse-final-v2/report.json'
                    gap = '完整unwrap/UTF8 ctor/String copy-release及pool get/prune/intern已核；当前实编私有源码保持，原实际C文本/错误清理/history恢复适用；不外推stale/并发弱token、强制TLS/pruning、OOM或普遍无泄漏'
                    done = '借用模型与owned Identifier/String分开；ctor复制/返回out，release不清slot且忽略返回；pool外锁/递归prune及owned key清理接线保持。IAT身份沿用已核独立import证据，无新宿主调用'
                if name in NOTE_ABI:
                    status = '限定通过；当前Note读取及诊断GUI快照'
                    source += '；captures/revalidation-20261019/diag-chain/static-complete.json；captures/revalidation-20261019/diag-chain/replay-final/report.json；captures/revalidation-20261019/diag-chain/live-v1/report.json'
                    gap = '当前Note读取/容器及已核旧pending证据保持；diag.chain改为单次GUI快照、typed导航及clone拒绝，实际空/非空与session/history恢复通过；活动clone仅旧原生加离线，不外推stale/SEH或分配尺寸'
                    done = '完整原函数/IDA及time vptr-slot、canonical/saved/clone布局匹配；其它私有执行tokens保持，原诊断跨线程raw数组路径移除；实际C三音符读写/history及原始终态/恢复独立重放'
                    if name in ('SV_NOTE_ACCESS_BYTES','SV_GROUP_ACCESS_BYTES'):
                        status = '静态通过；SDK读取准入跨度'
                        gap = 'Note138覆盖clone130指针，Group2C4覆盖Note pending int32 2C0；这是SDK保护查询跨度，不是host allocation或对象存活证明'
                    if name == 'SV_GROUP_FIELD_NOTE_ARRAY':
                        status = '静态通过；Note集合数组布局'
                        gap = 'official getNote把Group58传入锁定helper；array30/count3C=>Group88/94；当前SDK/诊断均复用导航，不提供raw数组并发/生命周期合同'
                    if name == 'SV_NOTE_FIELD_UNDO_STATE':
                        status = '静态通过；旧诊断别名无产品消费者'
                        gap = '与PITCH_SNAPSHOT同为130处owned Note*；新诊断统一用PITCH_SNAPSHOT，别名保留历史命名，不是第二种undo状态'
                if name in AUTOMATION_READ_METHODS:
                    status = '限定通过；当前Automation读取消费者复用'
                    source += '；captures/revalidation-20261019/automation-read-current/ida-final-v2/report.json；captures/revalidation-20261019/automation-read-current/reuse-final-v2/report.json'
                    gap = '三closure固定0参、STRING/ARRAY/OBJECT及完整原函数/所有权链已核；当前C模块仅数组view等价迁移，原样例/600点/definition raw C证据复用；不扩称cold/pending/任意生命周期或新实机'
                    done = '原file/native/SDK/清理oracle及全部输入hash保持，当前实际编译consumer/叶helper相同；返回owned，数组/字典child借用到outer cleanup前，caller文本副本独立'
                if name in OWNERSHIP_ABI:
                    status = '静态通过；Var布局及owning copy/cleanup接线'
                    source += '；captures/revalidation-20261019/automation-read-current/ida-final-v2/report.json；captures/revalidation-20261019/automation-read-current/reuse-final-v2/report.json'
                    gap = '八tag身份及58/60 owning槽、16B Var/24B entry/32B容器与完整函数匹配；不是所有转换槽语义或任意borrowed值的copy/释放许可；已有真实C返回/清理按原范围复用'
                    done = 'String减至-1释放text-16；ARRAY/OBJECT refs+8 old1时虚析构；嵌套child与key逐项清理。当前叶helper及实编模块保持；owned/borrowed由caller合同决定，读取span不等于存活'
                if name in ('Project.getNoteGroup', 'SV_THUNK_TAG_NULL'):
                    status = '静态通过；UUID空结果及正常命中实机通过'
                    source += '；captures/revalidation-20261019/null-result/static/report.json；captures/revalidation-20261019/null-result/replay-final/report.json；captures/revalidation-20261019/null-result/live-v1/report.json'
                    gap = '完整BODY区分数值索引与UUID String；缺失UUID的NULL tag按官方Lua转nil并编码JSON null，值槽不解引用；不外推其它null producer或全部library C调用适用性'
                    done = '完整原函数/表前缀及loaded字节匹配；原生no-op cleanup/QWORD copy已核。当前产品缺失/命中查询、对象释放、C文件模型/history保持及源/副本哈希通过，无新模型写入'
                if name in ('Project.getNumNoteGroupsInLibrary', 'Project.getNoteGroup', 'SV_REF_FIELD_TARGET_UUID'):
                    status = '静态通过；当前C库挂接消费者复用'
                    source += '；captures/revalidation-20261019/library-parent-current/static/report.json；captures/revalidation-20261018/object-creation-v1/current-library-parent-reuse-final-20261020/report.json'
                    gap = '库count固定0参/NUMBER，取组固定1参/base1 numeric/owned OBJECT；当前C校验比较Ref存储UUID48与Group UUID40并在release前读完；旧populated挂接/缺库拒绝/history按原范围复用，不补签全部工厂或任意拓扑'
                    done = '完整closure/BODY/Ref ctor及表前缀与PE/IDA相同；整条C校验/挂接/owner与used常量保持，目录只升级为兼容固定实参的known range；String UUID空结果另有当前产品验收'
                if name in ('SV_NESTED_SLOT_GET_PARENT', 'SvHostParentQueryFn', 'SV_NESTED_FIELD_INDEX_PROVIDER'):
                    status = '静态通过；当前parent消费者复用'
                    source += '；captures/revalidation-20261019/library-parent-current/static/report.json；captures/revalidation-20261018/object-creation-v1/current-library-parent-reuse-final-20261020/report.json'
                    gap = 'Note/Automation/Ref primary slot3同为709A80，返回借用ParentObject+28；D9B110测试NULL为detached。当前owner按ParentObject RTTI转Group/Track，不把接口当raw Group；不扩称任意子类/生命周期或新增Ref/Automation live'
                    done = '完整构造器/leaf/主vtable前缀字节一致；有效Win64指针/AL bool类型已核。完整scalar owner与actual C Note/history编译源一致，原独立oracle verifier/所有输入hash保持，未重复实机'
                if name == 'sv_project_add_track':
                    source += '；captures/revalidation-20261018/object-creation-v1/current-library-parent-reuse-final-20261020/report.json'
                    gap += '；library校验/Project挂接当前源码及固定参数接线与原C populated/缺库拒绝/history producer保持，非main-ref分支补充复用通过'
                if name in ('SV_VA_NOTE_UNDO_PREPARE', 'SV_VA_NOTE_UNDO_COMMIT', 'SvHostNoteUndoPrepareFn', 'SvHostNoteUndoCommitFn'):
                    status = '静态通过；直接pending括号限定复用'
                    source += '；captures/revalidation-20261019/note-bracket-current/static-replay/report.json；captures/revalidation-20261019/note-bracket-current/assembly/report.json；captures/revalidation-20261018/note-attributes-v1/bracket-reads-replay-20261020/report.json；captures/revalidation-20261018/note-attributes-v1/bracket-rejections-replay-20261020/report.json'
                    gap = 'Note prepare两输入且无返回合同；commit四输入，EAX为新排序int32索引，非成功/历史状态；typedef已补正，当前调用仍丢弃返回值。仅原有效index0/target-1/record1直接括号与无变化history中性，不外推嵌套/非法索引/其它flags/异常'
                    done = '完整原函数及当前IDA/PE、快照/计数/释放/通知/返回尾部已核；旧新header下全部生产模块与两种完整诊断配置汇编相同。原文件/C/原生读取及pending拒绝/清理/history oracle重放通过，无新宿主业务'
                if name in ('SV_SELECTION_FIELD_NOTES','SV_NOTE_SELECTION_FIELD_DATA','SV_NOTE_SELECTION_FIELD_COUNT',
                            'SV_NOTE_SELECTION_FIELD_ORIGINALS','SV_NOTE_SELECTION_FIELD_ORIGINAL_COUNT',
                            'SV_NOTE_SELECTION_ORIGINAL_BYTES','SV_NOTE_SELECTION_FIELD_ADJACENT_LEFT',
                            'SV_NOTE_SELECTION_FIELD_ADJACENT_RIGHT','SV_NOTE_SELECTION_ADJACENT_MIN_BLICK',
                            *['SV_VA_NOTE_SELECTION_'+x for x in ('PREPARE','COMMIT','MOVE','RESIZE')],
                            *['SvHostNoteSelection'+x+'Fn' for x in ('Prepare','Commit','Move','Resize')]):
                    status = '限定通过；原生Note selection消费者复用'
                    source += '；captures/revalidation-20261019/note-selection-current/ida-complete/report.json；captures/revalidation-20261019/note-selection-current/reuse-verified/report.json；captures/revalidation-20261018/note-selection-transient-v1/current-replay-20261020/report.json'
                    gap = '签核限adapter/tests维护的原生消费者，非历史Python工具准入；四core忽略返回，move第四占位/第五Ref保持。originals是312B值副本且可保留，非pending；flag1先清duration再复制。仅原固定grid/preference、有效pitch、Ref/邻居/core分支，非全UI/任意输入/异常或新的公开C接口'
                    done = '完整原函数字节匹配当前IDA/PE，当前helper及used ABI/三C getter与原编译源保持；旧resize的alias/flag/move新增分支逐项核兼容。原文件/官方/C、快照分歧/提交、undo/redo/清理/全模型恢复oracle有效，未重复宿主业务；IDA有效Win64类型保存'
                if name in ('SV_EDITOR_FIELD_SELECTION','SV_TD_TRACK_SELECTION','SV_VT_TRACK_SELECTION',
                            'SV_VA_SELECTION_HAS_UNFINISHED','SV_SELECTION_FIELD_REF_HANDLE',
                            'SV_SELECTION_FIELD_POINT_SETS','SV_SELECTION_FIELD_SET_COUNT',
                            'SV_POINT_SET_FIELD_TYPE','SV_POINT_SET_FIELD_SUFFIX','SV_POINT_SET_FIELD_KEYS','SV_POINT_SET_FIELD_KEY_COUNT',
                            'SV_EDITOR_FIELD_TIME_GRID','SV_TIME_GRID_FIELD_SCALE','SV_TIME_GRID_FIELD_DIVISION',
                            'SV_TIME_GRID_FIELD_SNAP_ENABLED','SV_VT_TIME_GRID_BASE','SV_VT_TIME_GRID_EDITOR',
                            'SV_TIME_GRID_DIVISION_AUTOMATIC','SV_TIME_GRID_RESIZE_FALLBACK_DIVISION',
                            'SV_VA_TIME_GRID_AUTOMATIC','SV_VA_TIME_GRID_SNAP','SvHostTimeGridAutomaticFn','SvHostTimeGridSnapFn',
                            'SV_VA_PREFERENCES_INSTANCE_SLOT','SV_VA_PREFERENCES_GET','SV_VA_PREFERENCES_BOOL',
                            'SV_VA_PREF_OVERLAPLESS_PLACEMENT','SV_VA_PREF_OVERLAPLESS_RESIZING',
                            'SvHostPreferencesGetFn','SvHostPreferencesBoolFn','MainEditorView.getSelection',
                            *['TrackInnerSelectionState.'+x for x in ('getSelectedNotes','getSelectedPoints','hasSelectedNotes',
                              'hasSelectedContent','hasUnfinishedEdits','selectNote','unselectNote','clearNotes','selectPoints','unselectPoints','clearAll')]):
                    status = '限定通过；原生selection/grid消费者复用'
                    source += '；captures/revalidation-20261019/selection-grid-current/ida-final/report.json；captures/revalidation-20261019/selection-grid-current/reuse-final/report.json'
                    gap = '限维护adapter/tests原生消费者；clear BOOL是提交编辑，非选中变化；Ref180为弱句柄，token存活才解cell。getter可建point set；grid派生/base vptr不同。实机仅原有效Note/INT64 keys、fixed8/snap1及已初始化两偏好，非pending clear/全UI/expired/stale/任意设置或通用wire数组'
                    done = '完整closure/BODY/固定argc、ctor/lookup/弱绑定、grid及偏好函数/RTTI/描述符核当前IDA与PE；当前整个helper/used ABI及原编译来源保持。原file/official/C、选择CRUD/快照/history/恢复和signed snap oracle源/全输入hash有效；无新增host操作，IDA有效Win64类型保存'
                if kind == 'Generated closure catalogue' and name.rsplit('.',1)[1] in NESTED_SHARED_TABLES and status.startswith(('待核证','待复用')):
                    status = '静态通过；NestedObject共用闭包与继承'
                    source += '；captures/revalidation-20261020/nested-bindings/static-v1/registrations.json；captures/revalidation-20261020/nested-bindings/types-v1/report.json；captures/revalidation-20261020/nested-bindings/current-compatibility-final/report.json'
                    gap = '完整注册/slot2/BODY、固定argc、转换及native Var所有权已核；ScriptData仅两scriptable RTTI基类，11具体类继承和Point/Curve调整+8已核；非新增metadata写入/history或stale安全证明'
                    done = '48完整函数/10组表和78段RTTI与原映像一致；Parent为owned wrapper或NULL、managed BOOL、generic index provider+env base；Ref专用索引保持。抽象类别名不是单独具体类注册'
                if kind == 'Generated closure catalogue' and name in ('TrackMixer.getIndexInParent','RetakeList.getIndexInParent'):
                    status = '限定通过；当前桥接与官方Lua索引'
                    source += '；captures/revalidation-20261020/nested-bindings/live-before-verified/report.json；captures/revalidation-20261020/nested-bindings/live-after/report.json；captures/revalidation-20261020/nested-bindings/current-compatibility-final/report.json'
                    gap = '样例附着Mixer/RetakeList返回1，与独立官方Lua一致；非任意detached/worker/stale receiver；ScriptData写入未做新实机验收'
                    done = '旧Ref专用闭包实机拒绝已保存，改用A210通用闭包后通过；全捕获模型/history、文件字节、owned wrapper释放和通知完成保持'
                if kind == 'Disproved catalogue entry':
                    status = '已否定；宿主未注册且目录已移除'
                    source += '；captures/revalidation-20261020/nested-bindings/static-v1/registrations.json；captures/revalidation-20261020/nested-bindings/live-after/report.json'
                    gap = '旧shared-impl传播错误；不能将Ref闭包分派给这些类，也不能凭通用基类方法存在就补注册'
                    done = '完整具体注册关闭includeIndex且无override；官方Lua lookup为nil，新桥接在native之前unknown method拒绝；保留阴性条目防止范围消失'
                if kind == 'Generated closure catalogue' and name in REVIEWED_CATALOGUE_METHODS and status.startswith(('待核证','待复用')):
                    status = '静态通过；完整注册／closure ABI与argc'
                    source += '；captures/revalidation-20261020/remaining-catalogue/static-v1/registrations.json；captures/revalidation-20261020/remaining-catalogue/current-compatibility-final/report.json'
                    gap = '该行限注册和closure调用ABI，不是本功能新增实机验收；modal/widget/clipboard/async生命周期未试调，字典／回调等输入不能由flat wire表达即不宣称支持'
                    done = '完整registrar/slot2/BODY原字节及inheritance路径一致；实际宿主BODY保留参数转换和错误分支，当前生成表对应原闭包；print为变参，refresh为忽略参数的inline虚调用，非固定BODY0x40'
                if kind == 'Generated closure catalogue' and name in ('SV.scaleTypes','SV.scaleNotes','Automation.simplify','Project.addNoteGroup'):
                    status = '限定通过；目录修正后的代表性实机路径'
                    source += '；captures/revalidation-20261020/remaining-catalogue/live-after/report.json；captures/revalidation-20261020/remaining-catalogue/current-compatibility-final/report.json'
                    gap = '音阶数组与独立Lua一致；simplify为detached clone三参及owned点结果，不代表所有算法边界；library为first-index二参插入／undo-redo-undo／全UUID次序及模型恢复，非任意拓扑/并发/生命周期'
                    done = '旧目录拒绝保存；原BODY固定范围与独立raw解码一致，六处argc修正/两读取增项/错拼写移除通过生成器；完整构建与文件、真实C历史、通知/释放及native重开恢复通过'
                if kind == 'Disproved catalogue entry' and name=='SV.pitch2freq':
                    source = 'tools/revalidate_remaining_catalogue.py；captures/revalidation-20261020/remaining-catalogue/static-v1/registrations.json；captures/revalidation-20261020/remaining-catalogue/live-after/report.json'
                    gap = '原目录错误兼容别名；宿主只注册大小写敏感pitch2Freq'
                    done = '完整全局注册与官方Lua缺失成员一致；旧bridge错误别名可调用，新目录移除且native之前unknown method拒绝'
                if name in REVIEWED_LAYOUT_REMAINDER and status.startswith(('待核证','待复用')):
                    status = '静态通过；分域原证据对当前声明适用'
                    source += '；captures/revalidation-20261020/layout-remainder/static-v1/report.json；captures/revalidation-20261020/layout-remainder/replay-complete/report.json'
                    gap = '原完整语义owner/当前IDA边界与字节一致，声明和所有已构建消费者保持；不是新增直接调用、任意生命周期、音频或可变全局状态证明；原分域限制继续有效'
                    done = '现有公开C域验收不重复；本行限字段用途／有效声明／地址角色，未消费的低层入口不当成支持能力；只加旁注，当前产物保持'
                    if kind=='Private address':
                        status = '静态通过；原函数入口／地址角色'
                        if name in REMAINDER_BODY_ALIASES:
                            status = '静态通过；脚本BODY别名'
                            gap = 'env-cell/Var-out/CallContext，不是raw模型参数；与真实注册slot2/BODY一致，不能按旧C-like名字调用'
                        elif name in REMAINDER_DATA_SLOTS or name=='SV_VA_EMPTY_STRING_SINGLETON' or name.endswith(('LISTENER_TABLE','VAR_ARRAY_VTABLE')):
                            status = '静态通过；数据／导入槽角色'
                            gap = '可变全局/导入值不是immutable code gate；空String宏指向text，三QWORD dump含text，不是三个32位字段；只有原指定PID映射观测，未给当前所有进程背书'
                    elif kind=='Private function signature':
                        status = '静态通过；有效Win64声明'
                        gap = '原callee/caller输入寄存器／返回消费一致；audio ratio/init的void是忽略未证明返回，非native无返回断言；不授权新增独立core/音频调用'
                    elif kind=='Private aggregate layout':
                        gap = 'COL六uint32共24B，原11具体type记录独立解码一致；非六指针或任意virtual-base/construction RTTI安全'
                if name=='SV_TRACK_FIELD_INDEX':
                    status = '已否定；旧字段不是Track索引'
                    gap = '保留+10仅供历史审计；旧真实C的11个大数与文件0..10全不符，official1..11来自provider+28虚槽'
                    done = '原错误记录和当前正确provider产品路径均保留，不允许新代码读取该字段当索引'
                if name=='SV_APP_FIELD_NUM_USED_VOICES':
                    status = '静态通过；product记录数，旧voice解释已否定'
                    gap = 'registry+B4是280B product记录数量；不是voice manager本地版本或激活数，不用于已安装枚举'
                if name in ('SV_DIAG_PTR_FLOOR','SV_DIAG_PTR_CEILING'):
                    status = '策略常量；非宿主ABI'
                    gap = '诊断地址合理性过滤，不证明内存可读、对象类型、宿主生命周期或安全调用；不能代替VirtualQuery'
                if kind=='Generated closure catalogue' and name in ('Project.setScriptData','Project.getScriptData','Project.getScriptDataKeys','NoteGroup.setScriptData','NoteGroup.getScriptData','NoteGroup.getScriptDataKeys','NoteGroup.removeScriptData','NoteGroup.clearScriptData','Automation.simplify'):
                    status='限定通过；attached写入与真实history恢复'
                    source+='；captures/revalidation-20261020/expanded-capabilities/writes-live-v1/report.json；captures/revalidation-20261020/expanded-capabilities/writes-replay-v1/report.json'
                    gap='Project/NoteGroup两种metadata布局的字符串插入，Group remove/clear与真实undo/redo；simplify为五点常量线确实减至两端点；不外推任意schema/算法极值/并发/stale'
                    done='实际桥接调用、C history/完整捕获模型与官方Lua独立读回一致；五点→两点及undo/redo/undo、所有权/通知和native重开clean恢复，源/副本字节保持'
                if name in ('SV_VA_PLAYBACK_AUDIO_CTOR','SV_VA_PLAYBACK_AUDIO_RATIO','SvHostPlaybackAudioCtorFn','SvHostPlaybackAudioRatioFn','SvHostPlaybackAudioInitFn','SvHostAudioDestroyFn','SvHostAudioReleaseFn','SV_PLAYBACK_AUDIO_WRAPPER_SLOT_RELEASE','SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT','SV_PLAYBACK_AUDIO_WRAPPER_SLOT_DESTROY','SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES','SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE','SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO','SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS','SV_VA_NESTED_ROOT_LOOKUP','SvHostNestedRootLookupFn','SV_VA_TIMEAXIS_BLICK_FROM_SECONDS_NATIVE','SvHostBlickFromSecondsFn','SV_VA_AUTO_ADD_NATIVE','SvHostAutomationAddFn'):
                    status='限定通过；独立native core调用'
                    source+='；captures/revalidation-20261020/expanded-capabilities/audio-static-v2/index.json；captures/revalidation-20261020/expanded-capabilities/cores-live-v1/report.json；captures/revalidation-20261020/expanded-capabilities/cores-replay-v2/report.json'
                    gap='GUI受控AudioSource、mode0/channels2实际ctor/ratio/init/release/dtor；root/TimeAxis读取及detached curve add(record0)。非设备/波形/其它mode/任意生命周期或新的公开C接口'
                    done='完整原函数和loaded字节一致；480帧/原生一ULP采样率、init1/release1/sourceDestroy0、独立文件BPM推导时间值、单点读回/owner释放、全捕获模型/history与文件保持'
                if name in ('SV_ENV_SLOT_EVALUATE_VALUE','SV_VA_LUA_VALUE_WRAPPER_TABLE','SV_LUA_VALUE_FIELD_STATE','SV_LUA_VALUE_FIELD_KIND','SV_LUA_VALUE_ACCESS_BYTES','SvHostLuaEvaluateValueFn','SV_VA_VALUE_DICTIONARY_INSERT','SV_VA_VALUE_ARRAY_APPEND','SvHostDictionaryInsertFn','SvHostValueArrayAppendFn') or (kind=='Required wire capability' and name.startswith('bridge.callback.')):
                    status='限定通过；递归值与原生回调'
                    source+='；captures/revalidation-20261020/expanded-capabilities/bridge-static-v1/index.json；captures/revalidation-20261020/expanded-capabilities/callback-stack-static-v2/index.json；captures/revalidation-20261020/expanded-capabilities/bridge-live-v4/report.json；captures/revalidation-20261020/expanded-capabilities/bridge-replay-v1/report.json'
                    gap='固定Lua collector，32事件/每poll最多8/溢出计数；实际timer/混合参数、finish/end失效。非任意Lua RPC、callback返回逻辑、modal/UI/yield/取消原生任务或全部方法实机支持'
                    done='值owner复制/释放、空容器/null/BOOL、真实metadata history；修复slot10函数返回双重弹栈，仅成功status0恢复绝对top；异步错误复制，C undo边界不误使callback过期，pending timer后真实C end与完整恢复'
                if kind=='Required wire capability' and name=='bridge.callback.poll':
                    source+='；sdk/tests/test_bridge_json.c；captures/revalidation-20261020/rpc-followup/old-live-v2/report.json；captures/revalidation-20261020/rpc-followup/live-v1/report.json；captures/revalidation-20261020/rpc-followup/replay-v1/report.json'
                    done+='；完整响应含id成功写入caller buffer后才ack；实际C小容量/长id失败保留32事件及dropped8，后续只交付一次；旧版两例均丢前8事件已复现。未发布新对象handle释放另有离线回归'
                if kind=='Required wire capability' and name=='bridge.callback.create':
                    source+='；sdk/tests/test_bridge_json.c；captures/revalidation-20261020/owner-publication/live-v1/report.json；captures/revalidation-20261020/owner-publication/replay-v1/report.json'
                    done+='；完整响应失败清本次未发布handle/native引用/Lua collector，恢复既有handle类型；原caller不finish、inactive只收本次bracket、cold新env释放。实际C短容量/长id及后续正常collector验证，无模型回滚/任意并发保证'
                if kind=='Generated closure catalogue' and name in ('NoteGroup.setScale','PitchControlPoint.isTemporary','TrackMixer.setFxParams','SV.setTimeout','NoteGroup.setScriptData','NoteGroup.getScriptData'):
                    status='限定通过；结构化输入／回调路径'
                    source+='；captures/revalidation-20261020/expanded-capabilities/bridge-live-v4/report.json；captures/revalidation-20261020/expanded-capabilities/bridge-replay-v1/report.json'
                    gap='NoteGroup嵌套metadata实际写入/history；scale/FX字典为无变化往返；detached Point.isTemporary=false；setTimeout使用原生Lua collector。其余setter业务与UI/任意callback逻辑不外推'
                    done='全部已复核直接注册包含在当前369目录，新增两项真实slot2/BODY；raw C、独立Lua与JSON读回，队列/失效/通知/完整clean恢复通过'
                if name in ('SV_DB_ENTRY_FIELD_PITCH_RANGE','SV_DB_ENTRY_FIELD_LANGUAGES'):
                    status='静态及真实C/RPC描述字段通过'
                    source+='；captures/revalidation-20261020/expanded-capabilities/voice-properties-static-v1/index.json；captures/revalidation-20261020/expanded-capabilities/voice-properties-static-v2/index.json；captures/revalidation-20261020/expanded-capabilities/voice-live-v2/report.json；captures/revalidation-20261020/expanded-capabilities/voice-header-v3/report.json'
                    source+='；captures/revalidation-20261020/voice-properties-acceptance/live-v1/report.json；captures/revalidation-20261020/voice-properties-acceptance/failure-replay-v1.json'
                    source+='；captures/revalidation-20261020/voice-properties-acceptance/offline-source-static-v1/index.json；captures/revalidation-20261020/voice-properties-acceptance/offline-source-static-v2/index.json；captures/revalidation-20261020/voice-properties-acceptance/offline-flags-live-v1.json'
                    source+='；captures/revalidation-20261020/voice-properties-acceptance/signed-in-live-v1/report.json；captures/revalidation-20261020/voice-properties-acceptance/signed-in-replay-v1/report.json'
                    gap='仅登录后的同一客户端当前注册会话；三个描述语言japanese，Mai2音域B3 - B4，其余空。非有效phoneme/硬音域、其它声库或自动离线冷启动证明；历史SDK-5/API401保留'
                    done='实际worker C/RPC匹配独立冻结描述；容量1拒绝输出保持、8/16/64成功3项并保持尾部；完整原/loaded bytes及匹配build-v1复算，模型/history/文件不变，无probe或pending；未重启'
                if name in ('SV_VA_CATALOGUE_RESPONSE_INVOKE_SLOT','SV_VA_CATALOGUE_RESPONSE_INVOKE','SvHostCatalogueResponseFn'):
                    status='静态及限定诊断实机通过'
                    source+='；captures/revalidation-20261020/voice-properties-acceptance/response-static-v1/index.json；captures/revalidation-20261019/inventory-source/response-observer-live-20261020/report.json'
                    gap='仅phase0/空catalogue的正常请求；GUI临时交换响应slot，借用String仅观测长度/JSON有效/API状态并原样转交；非HTTP状态、只读库存或通用并发hook合同'
                    done='完整3函数/原表与loaded bytes核对；API401、一次completion、refs0/barrier和原slot恢复后卸载；不记录响应原文/凭据，不改模型或缓存'
                if name in ('sv_list_installed_singers','sv_singers_get_installed_count','sv_singers_scan_installed'):
                    status='真实库存及新增描述字段C/RPC通过'
                    source+='；captures/revalidation-20261020/expanded-capabilities/voice-header-v3/report.json；captures/revalidation-20261020/voice-properties-acceptance/failure-replay-v1.json'
                    source+='；captures/revalidation-20261020/voice-properties-acceptance/offline-flags-live-v1.json'
                    source+='；captures/revalidation-20261020/voice-properties-acceptance/signed-in-live-v1/report.json；captures/revalidation-20261020/voice-properties-acceptance/signed-in-replay-v1/report.json'
                    gap+='；新增描述字段现有独立正向实机：登录后同一进程三库，非自动离线冷启动、有效phoneme或硬音域保证；旧SDK-5/API401仅历史诊断'
                    done+='；新增字段实际worker C/RPC、独立描述oracle、容量拒绝/尾部保持及完整清理已核，范围同SV_DB_ENTRY_FIELD_LANGUAGES/PITCH_RANGE两行'
                if kind == 'Generated closure catalogue' and name in ('SV.create','Track.addGroupReference'):
                    source += '；captures/revalidation-20261020/scalar-boundaries/live-v1/report.json；captures/revalidation-20261020/scalar-boundaries/replay-v1/report.json'
                    status = '限定通过；既有工厂及普通库组引用组合'
                    gap += '；新增实机限NoteGroupReference以现有library组为参数创建，挂接到已有Track，核实际返回的一基索引及目标UUID/音符；不改变legacy main_ref的attached拒绝，也不扩称任意Ref拓扑或失效对象安全'
                    done += '；先释放全部已发布token，再native undo/redo/undo，完整捕获模型/TimeAxis/current/history与源/副本恢复；普通新Ref其它默认字段无独立通用oracle'
                if name in {'sv_singers_get_installed_database','sv_get_installed_database','sv_bind_installed_singer',
                            'SV_VA_DB_VERSION_POPULATE_DESC','SvHostVersionDatabaseFn'}:
                    source += '；captures/revalidation-20261020/installed-database-descriptor/static-verification.json；sdk/tests/test_installed_database.c；sdk/tests/test_rpc_installed_database.c；captures/revalidation-20261020/installed-database-descriptor/live-v1/report.json；captures/revalidation-20261020/installed-database-descriptor/replay-v1/report.json'
                    status = '限定实机通过；就绪三库七字段、绑定及F0' if name.startswith('sv_') else '静态及限定三库实机通过'
                    gap = '用户登录注册后的同一会话Teto201／AVER200／Mai201；准确name／opaque version唯一选择，manager锁内七String构造／producer／复制／逐槽释放及锁外原setter。不是fresh license validation、自动离线冷启动、全部版本、PCM／render质量或任意并发寿命保证。旧NOT_READY准入／完整输出保持仍作为独立拒绝证据，不推断授权失败'
                    done = '原始preferred key及版本name／language／phoneset、具体backend／空override静态链独立构成七字段oracle，实际worker C完整256B／guards与raw RPC匹配。三库各自无donor绑定Track6，额外Ref保留mandarin／xsampa与local version-1，声学参数不变；C与RPC交叉等值no-op保持完整history，一事务实际undo／redo／undo前释放owners。每库17真实C voiced与3 VOID匹配官方Ref结果，原生重开后完整模型／TimeAxis／current／history0/0/clean／session／文件恢复，首次独立raw复算通过；没有重启或重建产品'
                    source += '；tools/exercise_installed_database_ready.py；tools/installed_database_ready_oracle.py；tools/verify_installed_database_ready.py；captures/revalidation-20261020/installed-database-ready/preparation-v1/report.json；captures/revalidation-20261020/installed-database-ready/live-v1/report.json；captures/revalidation-20261020/installed-database-ready/replay-v1/report.json；captures/revalidation-20261020/installed-database-ready/host-after-live-v1.json'
                if name in {'sv_singers_get_installed_count','sv_singers_scan_installed','sv_list_installed_singers',
                            'sv_singers_get_installed_database','sv_get_installed_database','sv_bind_installed_singer',
                            'SV_VA_DB_VERSION_POPULATE_DESC','SvHostVersionDatabaseFn'}:
                    source += '；captures/revalidation-20261020/installed-database-readiness/current-v1/report.json；captures/revalidation-20261020/installed-database-readiness/header-v1/report.json；captures/revalidation-20261020/installed-database-readiness/header-replay-v1/report.json；captures/revalidation-20261020/installed-database-readiness/host-after-header.json'
                    gap += '；此前PID39716未就绪时单次RPC为-5，GUI持锁原始完整manager头为count0／全零16B，静态对应共享准入header.count<=0，发生在版本选择和descriptor producer之前。此历史状态不覆盖本次登录注册后的三库正向，不推断物理未安装、购买或离线授权失效。header脚本收尾误用currentTrack字段的KeyError保留，原始读取／卸载成功，按actual current离线补验及终态通过，未重跑宿主业务'
                if name in {'sv_singers_get_installed_count','sv_singers_scan_installed','sv_list_installed_singers',
                            'sv_singers_get_installed_database','sv_get_installed_database','sv_bind_installed_singer',
                            'SV_VA_DB_VERSION_POPULATE_DESC','SvHostVersionDatabaseFn',
                            'SV_VA_APPLICATION','SV_TAG_PRODUCT_REGISTRY','SV_APP_FIELD_PRODUCTS','SV_APP_FIELD_CATALOGUE'}:
                    source += '；captures/revalidation-20261020/registry-headers/static-v1/checkpoint.json；captures/revalidation-20261020/registry-headers/live-v1/report.json；captures/revalidation-20261020/registry-headers/replay-v2/report.json'
                    gap += '；此前39716一次纯读注册表及products／catalogue两个完整16B头，均全零且各GUI内即时复读相同。只证明当时合并源无原始记录，不证明未安装或账户／授权原因；未读manager、record、credential或cache，无registry锁／并发一致性主张。该历史输入未再次轮询，本次登录注册后由独立版本／C scan准入并完成三库正向'
                    done += '；新诊断严格编译、完整原／loaded相关函数及两个头的raw解码独立复算通过，模型／TimeAxis markers／current／inactive与RPC commits保持、已卸载且文件不变；本次非extended快照没有native history采样。replay-v1误取history字段的失败保留，修复验证范围后仅离线v2复算，无宿主重跑'
                if name in {'Note.getPitch','NoteGroup.addNote','NoteGroup.removeNote','SV_VA_BINDING_UNWRAP'}:
                    source += '；captures/revalidation-20261020/note-weak-lifetime/live-v1/report.json；captures/revalidation-20261020/note-weak-lifetime/replay-v1/report.json'
                    status += '；Note weak组合实机通过'
                    gap += '；新增限一个现有Note：delete后旧token receiver／参数-32005，undo重新取新对象而旧token不复活，redo使替代token失效，拒绝后正常getter及模型/history保持；非其它对象族或C裸指针失效后安全'
                    done += '；全部wire owner释放及原生重开恢复完整捕获模型／TimeAxis／current／history0/0/clean和源／副本字节，独立raw重放通过'
                if name in {'Project.removeTrack','Track.getMixer','Track.getGroupReference','Track.getName',
                            'TrackMixer.getPan','NoteGroupReference.getTimeOffset',
                            'SV_VA_PROJECT_REMOVE_TRACK','SV_VA_PROJ_REMOVE_TRACK_NATIVE',
                            'SV_TRACK_FIELD_MIXER','SV_TRACK_FIELD_MAIN_REF',
                            'SV_VA_BINDING_UNWRAP','SvHostBindingUnwrapFn','SV_VA_HANDLE_VTABLE',
                            'SV_THUNK_HANDLE_FIELD_CELL','SV_THUNK_HANDLE_FIELD_TOKEN'}:
                    source += '；captures/revalidation-20261020/track-weak-lifetime/static-v1/index.json；captures/revalidation-20261020/track-weak-lifetime/static-v1/annotations.json；captures/revalidation-20261020/track-weak-lifetime/live-v1/report.json；captures/revalidation-20261020/track-weak-lifetime/replay-v1/report.json'
                    status += '；Track及嵌入子对象weak组合实机通过'
                    gap += '；新增限样例最后非current空Track及其TrackMixer／mainRef：官方remove后三个旧receiver均-32005，undo重建不使旧Track复活，redo后替代Mixer拒绝；非populated Track／其它子对象／并发寿命或C裸指针删除后调用保证'
                    done += '；五次拒绝后正常Project getter可用且模型/history保持，undo仅新生mainGroup UUID可变并由官方getUUID独立核对；三代wrapper清理、两次undo／一次redo、原生重开后完整模型／TimeAxis／current／history0/0/clean及源／副本保持，raw独立复算通过，同进程同DLL无重启'
                if name in {'sv_session_begin','sv_session_finish','sv_session_end','sv_session_is_active',
                            'sv_track_set_name','sv_set_track_name','sv_note_set_pitch',
                            'Track.setName','Track.getName','Note.setPitch','Project.getTrack','SV.setTimeout'} or (
                            kind == 'Required wire capability' and name in {'bridge.callback.create','bridge.callback.poll'}):
                    source += '；captures/revalidation-20261020/mixed-session/live-v2/report.json；captures/revalidation-20261020/mixed-session/replay-v1/report.json'
                    status += '；C／bridge／legacy混合session限定实机通过'
                    gap += '；新增限显式caller中的实际C轨名、bridge Note.setPitch与legacy轨名组合：保留既有两笔事务合同，官方无效Track索引后继续可用；finish／实际C end使旧callback失效，新环境timer仅交付一次。非所有入口混用、任意嵌套／模型callback参数／非空队列重载／复杂返回或并发生命期保证'
                    if name == 'sv_note_set_pitch':
                        gap += '；本组合pitch调用的是官方bridge closure，不是该C导出的新增独立调用证据，原C setter验收范围保持'
                    done += '；实际C即时active与end环境销毁状态、完整捕获模型／TimeAxis／current、两笔history逐级undo／redo／undo、旧callback两次拒绝和fresh timer原始调用独立复算；所有owner／session及原生重开clean恢复，同进程同DLL无产品重编或重启。live-v1仅helper漏end准入返回terminal20，未执行end且完整恢复；helpers-v2补准入后live-v2通过'
                if name in {'TrackMixer.getFxParams','TrackMixer.setFxParams','NoteGroup.getScale','NoteGroup.setScale'}:
                    source += '；captures/revalidation-20261020/structured-writes/live-v1/report.json；captures/revalidation-20261020/structured-writes/replay-v2/report.json'
                    status = '限定通过；bridge FX／scale真实改值'
                    gap = '新增限样例的普通bridge稀疏嵌套FX改值与一个现有库组scale：setter使用eq／编号filter字典／整数type／dryWet，getter使用postRoomEq／filter数组／type名称／dryWetRatio，不能原样往返视为完整写入。FX只改首filter gain及reverb enabled／type／dryWet，其余完整字段保持；Dorian／F#作用于同UUID全部引用。非任意FX字典、非法原生根类型、全部coercion、音频DSP或其它业务族保证'
                    done = '一个FX事务完成undo／redo／undo；官方非undo scale不新增history且不随FX撤销回退，随后显式恢复。嵌套无效token在host调用前-32602，正常getter及模型/history保持；文件独立FX float32／scale枚举、实际wire／官方读回、完整捕获模型／TimeAxis／current与clean重开恢复及全部owner释放经raw独立复算，同进程同DLL无产品重编或重启'
                if name in {'sv_mixer_get_fx_params_v2','sv_mixer_set_fx_params_v2'}:
                    source += '；captures/revalidation-20261020/structured-writes/live-v1/report.json；captures/revalidation-20261020/structured-writes/replay-v2/report.json'
                    gap += '；新增phase5仅为普通bridge FX真实改值／读回及非undo scale组合，复用原v2 schema／history合同；不是这两个C导出的新增独立调用证据，原C验收范围保持'
                if name in {'SV.setTimeout','Note.getParent','Note.getIndexInParent',
                            'SV_ENV_SLOT_EVALUATE_VALUE','SV_ENV_SLOT_RELEASE',
                            'SV_VA_LUA_VALUE_WRAPPER_TABLE','SV_LUA_VALUE_FIELD_STATE','SV_LUA_VALUE_FIELD_KIND',
                            'SV_LUA_VALUE_ACCESS_BYTES','SvHostLuaEvaluateValueFn',
                            'SV_VA_VALUE_DICTIONARY_INSERT','SV_VA_VALUE_ARRAY_APPEND',
                            'SvHostDictionaryInsertFn','SvHostValueArrayAppendFn',
                            'SV_VA_BINDING_UNWRAP','SvHostBindingUnwrapFn','SV_VA_HANDLE_VTABLE',
                            'SV_THUNK_HANDLE_FIELD_CELL','SV_THUNK_HANDLE_FIELD_TOKEN','SV_THUNK_TOKEN_FIELD_ALIVE'} or (
                            kind == 'Required wire capability' and name in {'bridge.callback.create','bridge.callback.poll'}):
                    source += '；captures/revalidation-20261020/callback-lifetime/static-v1/luaDynamicObjectToTable.json；captures/revalidation-20261020/callback-lifetime/static-v1/annotations.json；captures/revalidation-20261020/callback-lifetime/live-v2/report.json；captures/revalidation-20261020/callback-lifetime/replay-v2/report.json'
                    status += '；嵌套callback持有／重载限定实机通过'
                    callback_scope = '固定collector传嵌套容器、两个Note wrapper及Track，队列ack和collector free后模型owner仍可读；同Lua Note可产生不同外层wrapper／wire token，分别按saved pitch、index1、parent UUID核身份及释放。非空队列与2500ms timer在同GUI原生重开78ms后，旧模型及callback token均-32004；host时钟跨5797ms确认到期后fresh collector仅一个argc0事件且后续empty。非物理取消timer、所有async／任意yield／复杂返回或普遍模型寿命保证'
                    if name == 'SV.setTimeout' or (kind == 'Required wire capability' and name.startswith('bridge.callback.')):
                        gap = callback_scope
                    else:
                        gap += '；新增限定：' + callback_scope
                    done += '；完整原／loaded字节、固定源及实际raw wire独立复算，所有发布owner／session和完整捕获模型／TimeAxis／current／history及文件恢复；同产品同进程无重启。live-v1错误alias假设、replay-v1错误要求finish无额外commits字段的工具失败均保留，修工具未改产品'
                if kind == 'Generated closure catalogue' and name in {
                        'NoteGroup.getNumPitchControls','NoteGroup.getPitchControl',
                        'PitchControlCurve.setPoints','PitchControlCurve.getPoints'}:
                    source += '；captures/revalidation-20261020/retake-core/fixed-curve-live-v1/report.json；captures/revalidation-20261020/retake-core/fixed-curve-replay-v1/report.json；captures/revalidation-20261020/retake-core/cached-id-static-v1/index.json'
                    status += '；普通bridge曲线数组限定实机通过'
                    if name == 'PitchControlCurve.setPoints':
                        gap = gap.replace('或新增bridge结构化array支持', '')
                    gap += '；新增仅样例唯一既有Curve的普通bridge接线：四个无序／重复嵌套点对经setPoints规范为三点，getNumPitchControls及typed getPitchControl按文件定位，getPoints实际返回三点数组；原208点由完整native官方getPoints与原始树／文件核对，不宣称原208点可越过既有wire预算。非新增公开Control C接口、任意coercion／malformed原子性、插值、weak wrapper寿命或其它Control方法族保证'
                    done += '；一笔真实事务完成undo／redo／undo，原208点完整恢复；嵌套非法模型token在native前-32602，正常getter及完整模型/history保持；redo后重新取得当前Curve wrapper读回，不依赖旧token跨撤销存活。全部owner释放、通知收尾和native重开后完整捕获模型／TimeAxis／current／history0/0/clean及源／副本字节恢复经独立raw复算；既有512元素／2048字节wire合同保持。旧curve-wire/live-v1及replay-v1保留raw功能证据，但其cleanup验收撤回：build_automation_probe组合automation与pitch-controls时两处清理重复释放同一cached Identifier；现由单一共享诊断清理释放并清零，fixed-curve实机及独立复算通过，未改产品。此前独立Control历史构建不因该新增组合缺陷被改判'
                if name in {'SV_NOTE_PROBE_FIELD_RETAKES','SV_RETAKES_PROBE_FIELD_COLLECTION',
                            'SV_RETAKES_PROBE_FIELD_ACTIVE','SV_RETAKES_PROBE_MAX_COUNT',
                            'SvProbeRetakesCollection','SvProbeRetakeRecord'}:
                    source += '；captures/revalidation-20261020/remaining-catalogue/static-v1/functions/Note_getRetakes_body.json；captures/revalidation-20261020/retake-core/static-v1/index.json；captures/revalidation-20261020/retake-core/static-v2/index.json；captures/revalidation-20261020/retake-core/static-v3/index.json；captures/revalidation-20261020/retake-core/live-v2/report.json；captures/revalidation-20261020/retake-core/replay-v2/report.json'
                    status = '静态及限定实机通过；仅guarded诊断布局'
                    gap = '仅SV_PROBE_RETAKES诊断guard启用，产品未定义该macro；不是新增公开C接口或生产调用ABI。GUI同步只读每个Note内嵌列表与独立24B记录，count／active／id／liked／三项uint32 seed按文件完整核对；非序列化aux仅原始观测及本次生成预期。最大count256是reader拒绝策略，不是宿主容量上限；不保证并发／删除后的生命周期'
                    done = '完整原／loaded字节及Note typed指针到内嵌列表路径已核；无新增host调用或模型原始写入。全部文件持久化字段与同UUID引用、aux原值及生成变化经独立raw复算；移除完整guard块后layout与冻结产品头相同，未启用guard的C／C++预处理输出相同，产品源码及输出保持'
                if kind == 'Generated closure catalogue' and name in {
                        'Note.getRetakes','RetakeList.getNumTakes','RetakeList.generateTake',
                        'RetakeList.setActiveTake','RetakeList.deleteTake'}:
                    source += '；captures/revalidation-20261020/retake-core/static-v1/index.json；captures/revalidation-20261020/retake-core/static-v2/index.json；captures/revalidation-20261020/retake-core/static-v3/index.json；captures/revalidation-20261020/retake-core/live-v2/report.json；captures/revalidation-20261020/retake-core/replay-v2/report.json'
                    status = '限定通过；既有attached Note的Retake业务与history'
                    gap = '仅样例一个既有attached Note，经getNumNotes确认后getNote／getRetakes；保留base0，只生成／激活／删除ID1。generateTake(true,false,true)返回实际ID1，duration／pitch／timbre seeds为1／0／1，liked=false，aux按原始记录独立推算为1；不存在的active ID为官方VOID无变化。不覆盖空列表生成、删除base0／任意旧记录、音频生成完成、所有flag／coercion／失效wrapper或新增公开Retake C导出保证'
                    done = '普通bridge与每个Note的实际raw列表／独立记录按源文件及完整静态core／action链复算，共享UUID全部引用一致；生成、激活、删除各一笔事务，活动ID1删除先回到0再移除。静态core记录两项直接Retake动作，实机证明两项变化在同一事务undo／redo，不是实际action节点计数或无观察者附加动作证明。三笔history逐级undo／redo／undo至原模型，显式session／owner清理与native重开后完整模型／TimeAxis／current／history0/0/clean及文件字节恢复通过；同产品，live-v1在任何Retake写入前的堆损坏检测失败保留，不冒称该失败已完成业务'
                if kind == 'Generated closure catalogue' and name in {'Note.setTimeRange', 'Note.getEnd'}:
                    source += '；captures/revalidation-20261020/note-time-range/live-v1/report.json；captures/revalidation-20261020/note-time-range/replay-v1/report.json'
                    status = '限定通过；attached Note复合时间写入与history'
                    gap = '仅样例既有Note的两个实际INT64参数：onset加1、duration减2，getEnd按文件独立求和；duration0以不同onset输入仍在prepare及写入前原生拒绝。不外推溢出、转换、pending／detached／stale或Ref裁剪区间，也未新增公开复合时间C接口'
                    done = '七段完整原／loaded方法及prepare／commit／dirty函数相符；两个字段及同UUID所有引用、完整模型／TimeAxis／current由实际C快照独立核对，拒绝后正常三个getter可用。一笔事务undo／redo／undo，每阶段重新取得Note再读onset／duration／end；全部owner释放、通知完成、原生重开后history0/0/clean与源／副本恢复，独立raw复算和同owner终态通过；产品未重编或重启'
                if name in {'SV_DB_VERSION_PROBE_FIELD_LANGUAGE', 'SV_DB_VERSION_PROBE_FIELD_PHONESET'}:
                    source += '；captures/revalidation-20261020/installed-database-descriptor/static-v1/index.json；captures/revalidation-20261020/installed-database-ready/preparation-v1/report.json'
                    source += '；captures/revalidation-20261020/installed-database-ready/live-v1/report.json；captures/revalidation-20261020/installed-database-ready/replay-v1/report.json'
                    status = '静态及限定实机通过；仅guarded诊断布局'
                    gap = '仅SV_PROBE_INSTALLED_SINGERS启用；版本owned String指针与条目描述语言分开。GUI持manager锁复制，三库默认japanese／romaji按原始指针及完整UTF8副本核对，不增加产品ABI、全部版本或授权有效性结论'
                    done = '完整producer／getter与具体vtable原字节保持；实际raw七字段oracle与C／RPC匹配、绑定与F0／history恢复经独立复算。四guard移除后的完整产品头及普通／启用guard的C／C++预处理与对应冻结头等价；仅更新旁注，未重建或重跑宿主业务'
                if name in {'SV_REF_PROBE_FIELD_RANGE_BEGIN', 'SV_REF_PROBE_FIELD_RANGE_END'}:
                    source += '；captures/revalidation-20261020/ref-time-range/live-v1/report.json；captures/revalidation-20261020/ref-time-range/replay-v1/report.json；captures/revalidation-20261020/ref-time-range/comment-applicability.json'
                    status = '静态及限定实机通过；仅guarded诊断布局'
                    gap = '仅SV_PROBE_REF_RANGES启用的GUI只读signed64 raw bounds，42对与样例持久化字段相同，含20个负end默认值；非新增公开C接口、effective负end计算或任意对象寿命保证'
                    done = '与timeOffset分开；选中extra Ref两界实际改变，duration0拒绝、单笔history及全部原始pair恢复由独立raw复算通过。两个诊断块移除后与冻结产品头相同，正常C／C++预处理相同；验收后仅旁注更新，启用该guard的C／C++预处理也与实际helper冻结头相同，四产品产物保持'
                if kind == 'Generated closure catalogue' and name in {
                        'NoteGroupReference.setTimeRange', 'NoteGroupReference.getOnset',
                        'NoteGroupReference.getDuration', 'NoteGroupReference.getEnd'}:
                    source += '；captures/revalidation-20261020/ref-time-range/live-v1/report.json；captures/revalidation-20261020/ref-time-range/replay-v1/report.json'
                    status = '限定通过；extra Ref裁剪区间与history'
                    gap = '仅样例track6／ref5的显式正区间，非零timeOffset；setter输入onset／duration，原始begin／end分别变化，四getter核end及offset。不外推负end作为setter输入、overflow、coercion、pending／detached／stale或其它Ref业务'
                    done = '16完整original／loaded方法与Track事务／range读取函数相符，独立文件预期及GUI raw两字段证明确实裁剪，所有Note、offset及其它捕获字段保持。duration0以不同onset输入原生-32005且完整模型/history保持；一笔undo／redo／undo及四次重新取得Ref读回，全部owner／通知和原生重开恢复42对raw值、模型／TimeAxis／current／history0/0/clean及文件，独立复算和同owner终态通过；产品未重编或重启'
                if kind == 'Generated closure catalogue' and name in {
                        'NoteGroup.clone','Project.addNoteGroup',
                        'Project.getNumNoteGroupsInLibrary','Project.getNoteGroup'}:
                    source += '；captures/revalidation-20261020/group-clone/static-v1/index.json；captures/revalidation-20261020/group-clone/history-link-static-v1/index.json；captures/revalidation-20261020/group-clone/live-v1/report.json；captures/revalidation-20261020/group-clone/replay-v1/report.json'
                    status = '限定通过；非空Group复制／库所有权与两笔history'
                    gap = '样例23音符库组clone后default append到末尾29，Group UUID新生、23个Note模型地址与源分别独立；七个Note字段和名称按独立文件比对。仅无Ref副本、同文档同库索引／Note索引的添加与音高修改，不外推任意重排／失效路径、完整attributes／Automation暂态／任意metadata递归复制或音频；Note UUID保留及其它子对象复制仅静态结论，未新增公开clone C接口'
                    done = 'attached原组add原生-32005且模型/history保持；释放初始clone wrapper后完整raw库与地址保持，重新取得副本将首Note pitch59改60、原28组及全部Note地址／七字段保持。两笔实际C undo／redo／undo中重新取得当前模型，redo添加保持clone UUID、后续Note动作按index/type路径重新解析而非旧raw或UUID查找。完整原／loaded关键函数与表、独立raw复算及owner／通知／原生重开恢复模型、TimeAxis、current、history0/0/clean和源／副本字节通过；产品无重编或重启'
                if kind == 'Generated closure catalogue' and name in {
                        'NoteGroupReference.clone','Track.addGroupReference'}:
                    source += '；captures/revalidation-20261020/ref-clone/static-v1/index.json；captures/revalidation-20261020/ref-clone/static-v1/root-review.json；captures/revalidation-20261020/ref-clone/live-v1/report.json；captures/revalidation-20261020/ref-clone/replay-v1/report.json'
                    status = '限定通过；跨Track引用复制／共享目标与两笔history'
                    gap = '样例非main歌声Ref从track6/ref5复制到track0，按唯一裁剪区间键插入C3／Lua4；共享原target Group及9个Note，复制非零timeOffset、正raw bounds、local database及捕获voice字段。effective database按目的Track继承Natalie 2并保留spanish/xsampa覆盖；仅副本pitchOffset0→1。不外推等键排序、main／instrumental clone、任意metadata／Retake复制、失效索引或声库激活／合成；新Ref UUID仅静态结论'
                    done = '已附着原Ref重复add原生-32005且完整状态/history保持，正常getter继续；释放初始clone owner后完整raw快照保持，重取副本修改pitchOffset而原引用、28库组及全部原Note模型保持。两笔真实C undo／undo／redo／redo／undo／undo，每次history前由实际RPC cursor核副本与getTarget owners已释放，再取当前Ref读回；redo添加重建Ref，后续动作按Track路径和Ref索引重新解析。完整静态／loaded关键路径、独立文件与raw复算、原生重开后捕获模型／TimeAxis／current／history0/0/clean及文件恢复通过；同产品同进程，无重编或重启'
                if kind == 'Generated closure catalogue' and name in {
                        'Track.clone','Project.addTrack','Track.getDisplayOrder','TrackMixer.setPan'}:
                    source += '；captures/revalidation-20261020/track-clone/static-v1/index.json；captures/revalidation-20261020/track-clone/static-v1/root-review.json；captures/revalidation-20261020/track-clone/live-v1/report.json；captures/revalidation-20261020/track-clone/replay-v1/report.json'
                    if name in {'Track.clone','Track.getDisplayOrder'}:
                        status = '限定通过'
                        gap = '普通bridge沿已核官方closure调用；仅同文档、同库索引及轨道索引的复制和两笔事务'
                        done = '完整注册／closure调用ABI与原字节保持'
                    status += '；Track复制组合限定通过'
                    gap += '；新增样例track6的空main组与10个extra Ref复制，默认追加C11／Lua12，保留captured Mixer／FX、local database／voice及原始裁剪区间，extra目标共享原库组。main组UUID每次构造新生；不外推非空main Notes、任意metadata递归独立、外库目标、失效路径或音频'
                    done += '；已附着原Track重复add原生-32005且状态/history保持；释放初始wrapper后重新取得副本，将pan0改0.375、原Mixer及28库组全部原Note模型保持。添加与pan两笔C undo／undo／redo／redo／undo／undo，每次history前释放副本owner，redo后pan动作解析当前重建Mixer。官方getDisplayOrder按文件序号及base1独立核添加时推移、撤销时恢复；current由官方/C一致核对，副本存在时选C11，移除后允许有效survivor。主组UUID由官方getTarget/getUUID与C核对、redo再次新生。完整静态／loaded关键路径及独立raw复算、owner／通知／原生重开后模型、TimeAxis、current、history0/0/clean及源／副本恢复通过；同产品同宿主，无重编或重启'
                if kind == 'Generated closure catalogue' and name in {
                        'SV.create','NoteGroupReference.setTarget','Track.addGroupReference'}:
                    source += '；captures/revalidation-20261020/ref-target/static-v1/index.json；captures/revalidation-20261020/ref-target/static-v1/root-review.json；captures/revalidation-20261020/ref-target/live-v1/report.json；captures/revalidation-20261020/ref-target/replay-v2/report.json'
                    if name == 'NoteGroupReference.setTarget':
                        status = '限定通过'
                        gap = '仅新建空target的普通歌声Ref，首次绑定同Project既有23Note库组；setTarget本身无undo'
                        done = '完整注册／closure／binding core与原字节保持'
                    status += '；空Ref首次绑定与挂接实机通过'
                    gap += '；default offset／pitch0、raw clip[0,-1]、local database六空String／version-2和local voice默认值由完整构造独立核定，附着后effective database继承目的Track的Natalie 2。只测样例库组0→Track0唯一首extra位置C1／Lua2，不外推其它factory类、外库／main／instrumental目标、环境销毁、失效对象或音频'
                    done = done.replace('；普通新Ref其它默认字段无独立通用oracle','')
                    done += '；factory token以qualified Ref方法首次setTarget，原target wrapper立即释放；native detached快照及其前后public session inactive、同token继续读回，Project模型/history保持。挂接后一笔history，释放初始Ref owner后重取；向另一真实库组再次setTarget原生-32005，旧UUID／23Note及完整模型/history保持。实际C undo／redo／undo前释放临时Ref／Group owners，redo fresh读回；42／43对raw bounds、28库及原Note模型、全部捕获字段／TimeAxis／current和原生重开history0/0/clean及文件恢复经独立复算通过。replay-v1的强制session.finish假设失败保留，修为真实inactive状态后仅离线v2复算；不声称本轮结束或销毁了IScriptEnvironment，同产品同helper同进程'
                if kind == 'Generated closure catalogue' and name in {
                        'PitchControlPoint.clone','NoteGroup.addPitchControl','PitchControlPoint.setPitch'}:
                    source += '；captures/revalidation-20261020/point-clone/static-v1/index.json；captures/revalidation-20261020/point-clone/static-v1/root-review.json；captures/revalidation-20261020/point-clone/live-v1/report.json；captures/revalidation-20261020/point-clone/replay-v1/report.json'
                    if name == 'PitchControlPoint.clone':
                        status = '限定通过'
                        gap = '仅样例track6/ref9的既有Point复制到track0/ref1的空库组，源／目的各只有一个Ref'
                        done = '完整注册／复制构造／正常释放与原字节保持'
                    status += '；Point复制与独立修改组合通过'
                    gap += '；复制position3369238934及float32 pitch56.05696487426758，副本pitch改为57.05696487426758。Control ID构造新生、redo再次新生仅静态结论，当前reader没有ID；不外推Curve clone、任意metadata递归独立、多Ref实际覆盖、失效路径或音频'
                    done += '；attached源Point再add原生-32005且模型/history保持，正常getter继续；addPitchControl实际返回INT32一基索引1。副本初始object与全部存活原Control不同，释放初始owner后raw快照保持；重新取得副本只改其pitch，源Point和全部原Control地址／数据保持。添加与修改两笔C undo／undo／redo／redo／undo／undo，每次history前释放副本／临时reader owners，重取当前对象；redo允许allocator复用旧地址。完整Point／Curve及原208曲线点由文件／raw／owned官方getter核对；同产品、最小新helper、完整loaded路径与独立raw复算及owner／通知／原生重开后模型／TimeAxis／current／history0/0/clean和文件恢复通过，未重编或重启产品'
                if kind == 'Generated closure catalogue' and name in {
                        'PitchControlCurve.clone','NoteGroup.addPitchControl','PitchControlCurve.setPoints'}:
                    source += '；captures/revalidation-20261020/curve-clone/static-v1/index.json；captures/revalidation-20261020/curve-clone/static-v1/root-review.json；captures/revalidation-20261020/curve-clone/live-v1/report.json；captures/revalidation-20261020/curve-clone/replay-v1/report.json'
                    if name == 'PitchControlCurve.clone':
                        status = '限定通过'
                        gap = '仅样例track9/ref1/control1的208点Curve复制到track0/ref1空库组，两个组各只有一个Ref'
                        done = '完整注册／复制／正常释放及history内容赋值与原字节保持；静态核独立sentinel及逐节点分配，赋值清目的树后复制并保留当前ID／parent'
                    gap = gap.replace('不外推Curve clone、', '不外推')
                    status += '；非空Curve复制及独立改点组合通过'
                    gap += '；复制position120715483122、pitch55.8701171875及全部208点，副本setPoints仅保留原索引0／5／207的三个float32点，源Curve保持。完整208点仅由native raw树及owned官方getter核对，普通bridge只读三点结果。Control ID新生仅静态；不外推多Ref实测、任意metadata递归独立、tree地址实测、听感对齐或音频'
                    done += '；add返回INT32一基索引1、setPoints返回VOID；释放初始clone owner后raw快照保持，fresh wrapper只改副本点集，全部原Control地址／数据保持。添加与改点两笔C undo／undo／redo／redo／undo／undo，每次history前释放副本／reader owners并重新取得当前Curve读回；完整文件预期、原／loaded关键字节与raw独立复算、全部owner／通知和原生重开后模型／TimeAxis／current／history0/0/clean及文件恢复通过。复用适用Point挂接拒绝及fixed-curve数组边界证据；同产品同helper同进程，无重编或重启'
                if kind == 'Generated closure catalogue' and name in {
                        'SV.getArrangement','ArrangementView.getSelection',
                        'ArrangementSelectionState.selectGroup','ArrangementSelectionState.unselectGroup',
                        'ArrangementSelectionState.clearGroups','ArrangementSelectionState.getSelectedGroups',
                        'ArrangementSelectionState.hasSelectedGroups','ArrangementSelectionState.hasUnfinishedEdits',
                        'GroupSelection.selectGroup','GroupSelection.unselectGroup','GroupSelection.clearGroups',
                        'GroupSelection.getSelectedGroups','GroupSelection.hasSelectedGroups'}:
                    source += '；captures/revalidation-20261020/arrangement-selection/static-v1/index.json；captures/revalidation-20261020/arrangement-selection/static-v1/root-review.json；captures/revalidation-20261020/arrangement-selection/live-v2/report.json；captures/revalidation-20261020/arrangement-selection/replay-v1/report.json'
                    status = '限定通过；Arrangement片段选集实际业务'
                    gap = '仅ArrangementSelectionState接收者的干净状态、两个既有extra Ref跨轨道多选；GroupSelection别名复用相同closure／core接线，不扩称TrackInner选集实机。初始空选集、current Track0／Group Ref1保持；不外推非空原选集恢复、pending提交、通用listener上下文不变、回调注册／解除或像素刷新'
                    done = '实际选择track0/ref1和track6/ref1，嵌套结果为仅含__handle__的模型owner，逐个用qualified Ref父Track／索引／目标UUID与文件核身份并释放；取消一个再清空，干净unselect／clear均返回BOOL false但集合确实改变。歌声main Ref在core前原生-32005、选集保持。恢复原空选集后完整捕获模型／TimeAxis／current／history0/0/clean和文件保持，无undo或重开；同产品同helper同进程，完整原／loaded字节及独立raw复算通过。v1误要求嵌套__type__的工具失败保留，两个漏登记owner由failure-cleanup-v1显式释放，修工具后v2全部owner清理通过。静态manifest的official_ref_index错标由root-review明确否定，真实Lua1 main／2首extra按完整导航函数及独立文件核定'
                if kind == 'Public C' and name in {'sv_playback_play','sv_playback_pause','sv_playback_seek'}:
                    source += '；captures/revalidation-20261020/audio-acquisition/process-live-v4/report.json；captures/revalidation-20261020/audio-acquisition/process-replay-v1/report.json；captures/revalidation-20261020/audio-acquisition/process-identity-rejection-v1/report.json'
                    status += '；已知伴奏输出限定通过'
                    gap = gap.replace('非逐callback或像素/波形证明','非逐callback或像素证明')
                    gap += '；新增仅独立已知伴奏fixture的实际worker C play／pause／零定位与exact-PID Windows process-loopback观察；48000Hz／stereo16是采集格式，非宿主设备格式或新增音频C接口。三库声学合成、离线render完成／取消／释放、任意seek波形对齐或回调quiescence仍未证明'
                    done += '；实际采集左997Hz／右1499Hz及独立原WAV频谱相符，paused及末尾50ms仅量化底噪；实际Stop／COM／进程handle清理通过，错误creation FILETIME在音频激活前拒绝。原样例及副本未改，临时fixture无歌声Note，原生重开后完整模型／TimeAxis／current／history0/0/clean、inactive与无探针经独立复算和终态核对；产品未重编或重启'
                callback_evidence = '；captures/revalidation-20261020/selection-callback/static-v1/index.json；captures/revalidation-20261020/selection-callback/static-v1/root-review.json；captures/revalidation-20261020/selection-callback/live-v1/report.json；captures/revalidation-20261020/selection-callback/replay-v2/report.json'
                if name.startswith(('SV_SELECTION_CB_', 'SvProbeSelectionCallback')):
                    source += callback_evidence
                    status = '限定通过；GUI诊断读取真实listener登记'
                    gap = '仅SV_PROBE_SELECTION_CALLBACKS启用，不增加产品调用或公开C接口；按当前manager所有桶／节点／记录观测，旧env／函数地址仅作数值身份，未解引用已释放对象。MAX常量为诊断拒绝策略，非宿主容量'
                    done = '完整原字节和当前IDA边界、实际loaded门禁一致；GUI内读取注册前后和真实C end前后逻辑集合，finish保留、end按env删除、外来记录保持及新回调实际触发通过。三guard移除后完整产品头及C／C++预处理相同，产品四产物和其它源保持'
                if kind == 'Generated closure catalogue' and name in {
                        'ArrangementSelectionState.registerSelectionCallback',
                        'SelectionStateBase.registerSelectionCallback',
                        'TrackInnerSelectionState.registerSelectionCallback'}:
                    source += callback_evidence
                    status = ('限定通过；Arrangement选择回调实际注册／触发／解除'
                              if name.startswith('ArrangementSelectionState.') else
                              '静态通过；共用核心有Arrangement实机证据')
                    gap = '实际接收者仅ArrangementSelectionState，样例初始空选集且当前编辑上下文非空；不扩称TrackInner／clear callback、重复注册实测、任意回调返回或并发生命期。注册只接受函数、返回VOID；重复注册静态为追加，nil不是解除。bridge.free只关collector，无session.end RPC，明确移除须真实C sv_session_end或已验证环境重载'
                    done = '同PID普通bridge两代collector均实际收到argc2的group／true；finish后原生登记和env仍在，且无Lua求值介入，C end即时env为NULL并从宿主表移除旧登记；新collector触发正常后再次end。全部owner、原空选集／MainEditor上下文、完整捕获模型／TimeAxis／history0/0/clean与文件恢复，无undo、重开、产品重编或重启。Lua析构先close、再使保留wrapper失效、最后base unregister，未颠倒该顺序'
                if kind == 'Generated closure catalogue' and name in {
                        'ArrangementSelectionState.registerClearCallback',
                        'SelectionStateBase.registerClearCallback',
                        'TrackInnerSelectionState.registerClearCallback'}:
                    source += '；captures/revalidation-20261020/clear-callback/static-v1/index.json；captures/revalidation-20261020/clear-callback/static-v1/root-review.json；captures/revalidation-20261020/clear-callback/live-v1/report.json；captures/revalidation-20261020/clear-callback/replay-v1/report.json'
                    status = ('限定通过；Arrangement清空回调实际事件'
                              if name.startswith('ArrangementSelectionState.') else
                              '静态通过；共用clear核心有Arrangement实机证据')
                    gap = '实际仅Arrangement选集中一个既有extra Ref的干净清空，初始空选集／当前上下文非空；不扩称TrackInner、空集重复clear、pending提交、任意返回或并发。nil不解除、重复注册追加和env寿命沿用共用完整静态／已验selection证据，不重复finish／fresh矩阵'
                    done = 'flag1独立登记数组、完整清空event表／RTTI→分类flags[5]→单String参数groups的静态链及loaded字节一致；同选集selection collector实际group,true证明AsyncUpdater已推进，此后clear collector仍为空。官方clearGroups返回false而成员清空，实际收到argc1/groups且ack一次。真实C end移除clear／selection两条登记，全部owner、原UI／完整捕获模型／TimeAxis／history0/0/clean与文件恢复，独立raw复算和同owner终态通过；同产品／header／helper，无构建、部署、重启、undo或重开'
                if (kind == 'Public C' and name in {'sv_session_finish', 'sv_session_end'}) or (
                        kind == 'Required wire capability' and name.startswith('bridge.callback.')):
                    source += callback_evidence
                    gap += '；持久selection listener的finish仅暂停且保留登记，后续Lua求值会清暂停位；free collector不解除native listener。明确结束环境使用C end，未新增end RPC或逐任务取消'
                    done += '；本轮以真实原生登记集合区分finish保留与C end移除，旧／fresh实际选择事件、全部owner和原UI／完整模型恢复经独立raw复算通过'
                # Native result cursors extend result transport only; historical
                # event collectors retain their existing scoped conclusions.
                if kind == 'Required wire capability' and name in {'bridge.result.read', 'bridge.result.free'}:
                    source += '；sdk/backend/live/sv_bridge_results.h；sdk/tests/test_bridge_json.c；sdk/tests/test_bridge_nonui_live.py；sdk/tests/test_bridge_paging_live.py'
                    source += '；captures/revalidation-20261021/native-bridge-coverage/build-v1/report.json；captures/revalidation-20261021/native-bridge-coverage/static-v1/index.json；captures/revalidation-20261021/native-bridge-coverage/nonui-live-v2/report.json；captures/revalidation-20261021/native-bridge-coverage/paging-live-v2/report.json；captures/revalidation-20261021/native-bridge-coverage/native-before-v1/report.json；captures/revalidation-20261021/native-bridge-coverage/native-after-v1/report.json；captures/revalidation-20261021/native-bridge-coverage/replay-v1/report.json；captures/revalidation-20261021/native-bridge-coverage/coverage-v1/inventory.json'
                    status = '限定通过；原生结果分页代表性实机通过'
                    gap = '仅native generic调用的owned返回值游标与路径分页，不新增外部Lua执行、callback返回函数或coroutine接口。369个目录项中275个非UI方法具通用路由，94个UI／剪贴板项排除；路由及类型边界审计不等于275项业务逐一实测。computed两方法本次均返回官方允许的空数组，不声称非空声学值或独立computed-value oracle；既有UI／声库证据保持历史范围'
                    done = 'native调用一次后保留完整Var owner，read按array切片或字典路径读取且不重调宿主方法；实际208点Curve逐点与文件位置／float32值独立一致，普通结果超限-32006后可用游标完整读取。字典字段／路径拒绝、scalar、空尾页、非法offset／limit／path拒绝且游标继续可用、free后-32004及重复free false通过；发布的Project模型owner在游标释放后仍可读取，session.finish使旧游标到期。精确signed64、文件TimeAxis查询／转换及两个computed空结果的代表性读取通过；全部结果／模型owner释放，exact PID／FILETIME／DLL与文件保持、进程存活，外层真实C end和完整native tracks／TimeAxis／current／history前后核对通过'
                if kind == 'Generated closure catalogue' and name in nonui_catalogue:
                    source += '；sdk/tests/test_bridge_catalogue_live.py；tools/finish_bridge_catalogue.py；captures/revalidation-20261021/native-275-sweep/live-v1/report.json；captures/revalidation-20261021/native-275-sweep/finalize-v1/report.json；captures/revalidation-20261021/native-275-sweep/native-before-v1/report.json；captures/revalidation-20261021/native-275-sweep/native-after-v1/report.json；captures/revalidation-20261021/native-275-sweep/replay-v1/report.json'
                    status += '；本轮正常请求通过'
                    gap += '；新增仅该方法至少一个真实合法请求返回成功及场景内代表性读回；不替代本行已有领域限界，不外推全部参数／拒绝边界、每个setter的undo／通知或所有权寿命。UI／剪贴板排除，未新增外部Lua执行或coroutine'
                    done += '；本轮同PID、不重启，275个非UI目录方法均有实际成功raw RPC，六阶段共1248条RPC／496条native generic方法请求、无失败check，全部model／result owners释放且进程存活。实际C undo／redo／undo核history cursor，redo完整tracks／TimeAxis／current／history回到首次undo前状态；随后同PID内部重开原样例副本，native终态与初始tracks／TimeAxis／current及history0/0/clean一致，真实C end即时env／active均false，最终inactive／commits10、无helper、10秒存活及源／副本文件保持。单次请求覆盖与此前更强的专项验收分别保留；所列replay从原始请求、owner记录与native终态独立复算15786项通过，未新增宿主调用'
                lines.append('| ' + ' | '.join(f'`{name}`；{consumer}' if i == 0 else value.replace('|', '\\|')
                             for i, value in enumerate(('', source + ('；' + '；'.join(refs) if refs else ''), status, gap, done))) + ' |')
            lines.append('')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    content = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding='utf-8') != content:
            raise SystemExit('Acceptance inventory is stale; regenerate it')
    else:
        OUTPUT.write_text(content, encoding='utf-8', newline='\n')
    print('Acceptance inventory matches current headers and consumers')


if __name__ == '__main__':
    main()
