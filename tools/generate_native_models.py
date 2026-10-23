"""Generate the 275-method native data model inventory; never calls the host.

This audits scope, evidence paths and referenced models. A generated inventory
does not prove its annotations complete: unresolved facts and absent models are
reported explicitly, and semantic completion requires a separate review.
"""
from collections import Counter
import hashlib
import importlib
import json
from pathlib import Path
import re

from report_bridge_coverage import catalogue, UI_CLASSES, UI_GLOBALS

ROOT = Path(__file__).resolve().parents[1]
MODULES = ('shared', 'notes', 'curves', 'project', 'computed', 'notifications')
OUTPUT = ROOT / 'docs/NATIVE_DATA_MODELS.json'
MARKDOWN = ROOT / 'docs/NATIVE_DATA_MODELS.md'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def references(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == 'evidence' or isinstance(key, str) and key.endswith('_evidence'):
                yield from ([child] if isinstance(child, str) else child)
            else:
                yield from references(child)
    elif isinstance(value, list):
        for child in value:
            yield from references(child)


def direct_error_paths(native_path):
    """Evidence for error constructors called by this invoker/direct targets.

    This bounded observation is not a claim to have followed every virtual or
    indirect error path. In particular it does not assign deleted-object errors
    indiscriminately to scalar SV methods or the variadic print method.
    """
    constructors = {'0x140bcb9e0': 'NativeArityError',
                    '0x140bcb7e0': 'NativeDeletedModelError',
                    '0x140bcb490': 'NativeTypeError',
                    '0x140bce7b0': 'NativeScriptError'}
    found = []
    for address in dict.fromkeys([native_path['invoker_va'], *native_path['direct_target_candidates']]):
        path = ROOT/f'captures/model-inventory-20261023/functions/{address}.json'
        if not path.is_file():
            continue
        function = json.loads(path.read_text(encoding='utf-8'))
        for call in function['direct_callees']:
            if call['target'] in constructors:
                found.append({'model': constructors[call['target']], 'caller': address,
                              'callsite': call['site'], 'constructor': call['target'],
                              'evidence': [path.relative_to(ROOT).as_posix()]})
    return found


def model_annotations(item, key):
    """Preserve annotations from both supported source metadata shapes."""
    containers = [item]
    if isinstance(item.get('native_identity'), dict):
        containers.append(item['native_identity'])
    values = []
    for container in containers:
        value = container.get(key, [])
        for entry in value if isinstance(value, list) else [value]:
            if entry and entry not in values:
                values.append(entry)
    return values


def attach_reviewed_bindings(methods):
    """Link affirmative reviews without changing the raw extraction record.

    A report can contain older foreign-domain snapshots. Only its declared
    source domain is accepted, and every input/result is compared separately.
    This checks applicability; it does not manufacture semantic conclusions.
    """
    folder = 'captures/model-inventory-20261023/'
    specs = [
        ('shared-33-method-affirmative-ledger.json', 'shared'),
        ('notes-computed-100-method-completion-ledger.json', 'notes'),
        ('curves-notifications-affirmative-completion-ledger.json', 'curves'),
        ('project-positive-completion-matrix.json', 'project'),
    ]
    reports = []
    for filename, domain in specs:
        relative = folder + filename
        path = ROOT / relative
        report = json.loads(path.read_text(encoding='utf-8'))
        if domain == 'shared':
            reviewed_sources = report['sources']
        elif domain == 'notes':
            reviewed_sources = report['source_sha256']
        elif domain == 'curves':
            reviewed_sources = {row['path']: row['sha256'] for row in report['frozen_sources']
                                if Path(row['path']).stem in ('curves', 'notifications')}
        else:
            reviewed_sources = {report['source']['path']: report['source']['sha256']}
        for source, expected in reviewed_sources.items():
            assert digest(ROOT / source) == expected, ('stale semantic review', relative, source)
        rows = report['methods']
        rows = rows.items() if isinstance(rows, dict) else ((row['method'], row) for row in rows)
        count = 0
        for name, row in rows:
            assert name in methods, ('out-of-scope semantic review', name)
            if domain == 'shared':
                proof = row['native_binding_review']
                arguments, result = row['input_contract'], row['result_contract']
                invoker, body = proof['invoker'], proof['body']
                receiver = proof['receiver_contract']
                contract = row['affirmative_contract']
            elif domain == 'notes':
                proof = row['invoker_to_body']
                arguments, result = row['arguments'], row['result']
                invoker, body = proof['invoker'], proof['body']
                receiver = proof['abi']
                contract = row['affirmative_contract']
            elif domain == 'curves':
                proof = row['semantic_binding_review']
                arguments, result = row['input_schema']['arguments'], row['result_schema']
                invoker, body = proof['invoker'], proof['body']
                receiver = proof['closure_receiver_adjustment']
                contract = row['affirmed_scope']
            else:
                proof = row['confirmed_review']
                arguments, result = row['actual_arguments'], row['actual_result']
                invoker, body = proof['invoker_va'], proof['body_va']
                receiver = proof['invoker_adjustment']
                contract = proof['success_contract']
            method = methods[name]
            assert arguments == method['arguments'] and result == method['result'], (
                'reviewed input/result drift', name, relative)
            assert invoker == method['native_path']['invoker_va'], ('reviewed invoker drift', name)
            binding = method.setdefault('reviewed_native_binding', {
                'invoker': invoker, 'body': body, 'inline': invoker == body,
                'status': 'affirmative_static_review', 'reviews': [],
            })
            assert (binding['invoker'], binding['body']) == (invoker, body), (
                'conflicting reviewed bodies', name)
            binding['reviews'].append({'report': relative, 'receiver_abi': receiver,
                                       'contract': contract})
            count += 1
        reports.append({'path': relative, 'sha256': digest(path), 'methods': count,
                        'applicable_source_sha256': reviewed_sources})
    assert all('reviewed_native_binding' in item for item in methods.values()), 'missing method review'
    return reports


def collect():
    scope = [row for row in catalogue() if row['method'].split('.')[0] not in UI_CLASSES
             and row['method'] not in UI_GLOBALS]
    assert len(scope) == 275 and len({r['method'] for r in scope}) == 275
    models, methods, sources = {}, {}, []
    for name in MODULES:
        module = importlib.import_module('model_inventory.' + name)
        path = Path(module.__file__)
        sources.append({'path': path.relative_to(ROOT).as_posix(), 'sha256': digest(path)})
        for item in module.MODELS:
            assert item['id'] not in models, ('duplicate model', item['id'])
            models[item['id']] = dict(item, annotation_source=path.relative_to(ROOT).as_posix())
        for name, item in module.METHODS.items():
            assert name not in methods, ('duplicate method', name)
            methods[name] = dict(item, annotation_source=path.relative_to(ROOT).as_posix())
    names = {r['method'] for r in scope}
    assert not (set(methods)-names), ('out-of-scope methods', set(methods)-names)
    missing_methods = sorted(names-set(methods))
    missing_models = []
    for name, value in methods.items():
        for target in value.get('models', []):
            if target not in models:
                missing_models.append({'source': name, 'target': target, 'kind': 'method_model'})
    for name, value in models.items():
        for edge in value.get('relationships', []):
            if edge['target'] not in models:
                missing_models.append({'source': name, 'target': edge['target'], 'kind': 'model_relationship'})
    native_paths = ROOT / 'captures/model-inventory-20261023/method-paths.json'
    paths = {row['method']: row for row in json.loads(native_paths.read_text(encoding='utf-8'))['methods']}
    assert names == set(paths)
    for row in scope:
        name = row['method']
        if name in methods:
            methods[name]['catalogue'] = row
            methods[name]['native_path'] = paths[name]
            methods[name]['call_boundary_models'] = [
                'Var', 'VarOperations', 'CallContext', 'MethodClosure', 'ScriptEnvironment',
                'SVNamespace' if name.startswith('SV.') else 'ModelWrapper',
            ]
            methods[name]['direct_error_paths'] = direct_error_paths(paths[name])
    method_reviews = attach_reviewed_bindings(methods)
    referenced = sorted(set(references(list(models.values()))) | set(references(list(methods.values()))))
    evidence, missing_evidence = [], []
    for ref in referenced:
        relative = re.sub(r'(?::\d+|#.*)$', '', ref)
        path = ROOT / relative
        if not path.is_file():
            missing_evidence.append(ref)
        else:
            evidence.append({'reference': ref, 'path': relative, 'sha256': digest(path)})
    unresolved = []
    for kind, entries in [('model', models), ('method', methods)]:
        for name, item in entries.items():
            for problem in item.get('unresolved', []):
                unresolved.append({'kind': kind, 'id': name, 'question': problem})
    counts = {'methods_in_scope': len(scope), 'methods_mapped': len(methods),
              'methods_with_affirmative_review': sum('reviewed_native_binding' in x for x in methods.values()),
              'classes': dict(sorted(Counter(r['method'].split('.')[0] for r in scope).items())),
              'models': len(models), 'fields': sum(len(x.get('fields', [])) for x in models.values()),
              'unresolved_records': len(unresolved),
              'semantic_unknown_records': sum(len(model_annotations(x, 'semantic_unknowns')) for x in models.values()),
              'missing_model_links': len(missing_models),
              'missing_evidence_files': len(missing_evidence)}
    return {'status': 'static_data_model_scope_reviewed', 'build': 131585,
            'scope': 'All data models used by the selected275 non-UI methods; includes native inputs/results, containers, ownership, undo, events and callbacks.',
            'scope_source': 'tools/report_bridge_coverage.py', 'host_calls': False,
            'completion_proven': False,
            'static_scope_review': {
                'status': 'complete_with_recorded_interface_boundaries',
                'review': 'docs/NATIVE_DATA_MODELS_REVIEW.md',
                'meaning': 'Affirmative review of selected-method data layouts, input/results and lifetime dependencies. The legacy completion_proven flag remains false: neither this generator nor structural validation proves exhaustive binary semantics or runtime correctness.',
            },
            'counts': counts, 'sources': sources,
            'models': models, 'methods': methods, 'method_reviews': method_reviews, 'evidence': evidence,
            'missing_methods': missing_methods, 'missing_models': missing_models,
            'missing_evidence': missing_evidence, 'unresolved': unresolved,
            'limits': [
                'Names/arity/header declarations alone are not proof of native field semantics or lifetime.',
                'A full static function byte match is not runtime acceptance.',
                'Direct call targets are recorded without automatically labelling each as a method BODY.',
                'Unlisted allocation bytes are not declared padding or safe fields.',
                'Owning wrapper references and raw model lifetime are separate.',
                'Absence of an unresolved annotation does not establish semantic completeness.',
            ]}


def cell(value):
    return str(value).replace('|', '\\|').replace('\n', ' ')


def render(data):
    c = data['counts']
    lines = ['# 275 项原生方法的数据模型', '',
             '**状态：275 项所用数据模型的静态提取与逐项审查已收口；适用边界和语义未定项保留。**', '',
             f"build131585；方法映射 {c['methods_mapped']}/{c['methods_in_scope']}；"
             f"当前 {c['models']} 个模型、{c['fields']} 个字段记录。"
             f"显式待查 {c['unresolved_records']} 项，缺模型关联 {c['missing_model_links']} 项，"
             f"缺证据文件 {c['missing_evidence_files']} 项，语义未定 {c['semantic_unknown_records']} 项。", '',
             '由 `python -X utf8 tools/generate_native_models.py` 生成。'
             '[机器可读清单](NATIVE_DATA_MODELS.json)保存逐字段证据、所有权、生命周期和待查项。'
             '[收口审查](NATIVE_DATA_MODELS_REVIEW.md)逐项说明完成依据、外部接口边界及限制。'
             '完整机器可读方法记录另有 `reviewed_native_binding`；原始提取中的候选主体标记保持原样。'
             '这份静态成果不代表产品崩溃修复或双客户端实机验收通过。', '',
             '```mermaid', 'flowchart LR',
             '  C[外部客户端] --> V[Var 参数与结果]',
             '  V --> X[CallContext / MethodClosure]',
             '  X --> N[宿主模型与集合]',
             '  N --> U[撤销动作 / NativeObjectPath]',
             '  X --> E[ScriptEnvironment]',
             '  E --> T[定时器 / 回调 / 弱引用]',
             '```', '', '## 方法与模型', '',
             '| 方法 | 输入 | 返回 | 涉及模型 | 主体与合同核查 |',
             '| --- | --- | --- | --- | --- |']
    for name, item in sorted(data['methods'].items()):
        args = ', '.join(a['name']+': '+a['type'] for a in item.get('arguments', [])) or '无'
        binding = item['reviewed_native_binding']
        review = '['+binding['body']+'](../'+binding['reviews'][0]['report']+')'
        lines.append('| '+' | '.join(map(cell, [name, args, item['result']['type'],
            ', '.join(item['models']), review]))+' |')
    for name, item in sorted(data['models'].items()):
        lines += ['', '## '+name, '', cell(item['kind'])+'；'+cell(item.get('native_identity', {})), '',
                  '| 字段 | 偏移 | 类型 | 所有权 | 证据 |', '| --- | --- | --- | --- | --- |']
        for f in item.get('fields', []):
            offset = f.get('offset')
            offset = hex(offset) if isinstance(offset, int) else ('结构化值键／未定偏移' if offset is None else offset)
            lines.append('| '+' | '.join(map(cell, [f['name'], offset, f['type'], f['ownership'],
                                                   '; '.join(f.get('evidence', []))]))+' |')
        lines += ['', '**生命周期：** '+cell(item.get('lifetime', {})), '']
        for edge in item.get('relationships', []):
            lines.append('- '+cell(edge['target'])+'：'+cell(edge['relation']))
        if item.get('unresolved'):
            lines += ['', '**待查：**', '']+['- '+cell(q) for q in item['unresolved']]
        semantic_unknowns = model_annotations(item, 'semantic_unknowns')
        if semantic_unknowns:
            lines += ['', '**语义未定：**', '']+['- '+cell(q) for q in semantic_unknowns]
        limits = model_annotations(item, 'scope') + model_annotations(item, 'limitations')
        if limits:
            lines += ['', '**范围与限制：**', '']+['- '+cell(q) for q in limits]
    lines += ['', '## 完整性缺口', '',
              '缺失的方法：'+cell(data['missing_methods']), '',
              '缺失的模型关联：'+cell(data['missing_models']), '',
              '缺失的证据文件：'+cell(data['missing_evidence']), '']
    return '\n'.join(lines)


def main():
    data = collect()
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    MARKDOWN.write_text(render(data), encoding='utf-8')
    print(json.dumps(data['counts'], ensure_ascii=False))


if __name__ == '__main__':
    main()
