"""Render the per-method delivery index from frozen, verified evidence only.

This is an offline document renderer, not another host test or semantic verifier.
"""
import argparse
from collections import defaultdict
from pathlib import Path

from verify_bridge_business_evidence import equal, load, sha


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EVIDENCE = ROOT / 'captures/revalidation-20261021/native-business-contracts/business-evidence-v4/report.json'
DEFAULT_OUT = ROOT / 'docs/BRIDGE_BUSINESS_ACCEPTANCE.md'


def render(evidence_path):
    proof = load(evidence_path)
    if (proof['status'] != 'passed_bridge_business_evidence'
            or not proof['checks'] or not all(row['passed'] for row in proof['checks'])
            or proof['chosen_cases']['remaining']):
        raise ValueError('Evidence is not a completed chosen-case verification')
    manifest_path = ROOT / 'sdk/contracts/native_methods.json'
    if sha(manifest_path) != proof['files'][str(manifest_path)]:
        raise ValueError('Manifest differs from verified evidence')
    methods = load(manifest_path)['methods']
    if len(methods) != 275 or set(methods) != set(proof['chosen_cases']['successful_native_methods']):
        raise ValueError('Canonical method coverage differs')
    runs = []
    for name in proof['business_input_order']:
        path = Path(name)
        if sha(path) != proof['files'][str(path)]:
            raise ValueError('Business evidence changed: ' + name)
        runs.append(load(path))
    grouped = defaultdict(lambda: defaultdict(list))
    for attribution in proof['assertion_integrity_attribution']:
        index, row_index = attribution['business_input'], attribution['row']
        row = runs[index]['business_assertions'][row_index]
        if (row['method'] != attribution['method'] or row['dimension'] != attribution['dimension']
                or not row['passed'] or not equal(row['actual'], row['expected'])):
            raise ValueError('Attributed assertion differs: ' + str(attribution))
        grouped[row['method']][index].append(row)

    def link(path):
        return '../' + Path(path).resolve().relative_to(ROOT).as_posix()

    lines = [
        '# 原生桥接业务验收：275项', '',
        '当前补测状态见[两客户端实机状态](CLIENT_HOST_ACCEPTANCE.md)：后续运行发生宿主退出，TS逐项补测与Mock全量对齐尚未完成；本页保留此前批次的有限结论。', '',
        '2026-10-21：275/275项选定业务场景通过，返回值已逐项与保存的预期值对照；写入场景还检查实际效果。',
        'TypeScript和Python客户端已实机运行；7,131条真实响应经所交付的TypeScript编解码器往返，并由Python逐树精确对照，包含signed64整数。', '',
        f'最终[离线证据汇总]({link(evidence_path)})共{len(proof["checks"]):,}项检查、0失败；SHA256 `{sha(evidence_path)}`。',
        '它核验原始帧、断言归属、源码及输入哈希，并对下述指定场景另行计算预期；不构成全部275方法的独立模拟器。', '',
        '## 客户端与使用', '',
        '- [TypeScript客户端](../sdk/clients/typescript/README.md)：Node.js 20+，生成全部275项签名。超出安全整数范围的signed64值使用`bigint`；使用提供的JSON编解码器保持精度。',
        '- [Python客户端](../sdk/clients/python/README.md)：Python 3.11+，标准库运行时，整数保持signed64精度。',
        '- 两者均一次调用原生方法，再读取缓存分页；分别管理模型和结果游标，释放作用域内owner。超时或未知完成后阻止自动重试及后续清理。',
        '- [业务场景定义](BRIDGE_BUSINESS_CASES.md)和[机器可读签名](../sdk/contracts/native_methods.json)描述合同；其中设计状态不是实机完成状态，本页及冻结报告提供完成证据。', '',
        '## 验证记录与适用范围', '',
        '- [完整帧复验](../captures/revalidation-20261021/native-business-contracts/typescript-frames-replay-v2/report.json)：7,131/7,131条响应通过，无额外宿主请求。',
        '- [TypeScript实机](../captures/revalidation-20261021/native-business-contracts/typescript-live-v4/report.json)：308次RPC、89条业务断言；这是一组客户端集成场景，275项逐方法业务证据来自下表。',
        '- [最终离线检查](../captures/revalidation-20261021/native-business-contracts/final-offline-v1/report.json)：Python 14项、TypeScript 28项测试，签名／场景生成检查和public/core边界检查全部通过。',
        '- [最终原生状态](../captures/revalidation-20261021/native-business-contracts/native-final-v2/report.json)：同一PID 56664／FILETIME 134370513462293157，四域恢复至本轮基线，session inactive、commits 43，无pending／遗留probe，源工程和测试副本字节不变。产品未重新编译、部署或重启。', '',
        '额外独立核对覆盖完整208点Curve及float32投影、非空computed缓存和C采样、console实际UTF16文本／游标、finish即时环境与提交状态、loop原生区间、HostInfo来源及递归metadata成员变化。',
        '具体范围和证据保存在汇总报告的`secondary_semantic_oracles`。未穷举全部参数、错误、撤销、并发与对象寿命。UI／剪贴板扩展、调用者Lua函数体／yield及声库可用性复验不在本轮范围。', '',
        '首轮完整报告中的失败原样保留：客户端重复finish拒绝已修复，并完成独立恢复及新实机回归；旧Note断言有11条预期值快照被后续对象修改污染，已用冻结预期的新运行替代。',
        '汇总报告明确列出这些历史失配，下表只引用汇总认可且actual／expected精确相符的断言，不把首轮失败报告整体标为成功。', '',
        '## 逐项证据', '',
        '每行选择一个已验证报告，列出该方法在该报告中认可的断言数量。返回类型来自签名合同；断言的实际值、预期值和oracle见报告的`business_assertions`。',
        '行号及更完整的跨报告归属见汇总报告的`assertion_integrity_attribution`。', '',
        '| 方法 | 返回类型 | 业务证据 |',
        '| --- | --- | --- |',
    ]
    for name, method in sorted(methods.items()):
        required = {'return_value'}
        if method['cases'][0].get('effects') is not None:
            required.add('effect')
        choices = [(index, rows) for index, rows in grouped[name].items()
                   if required <= {row['dimension'] for row in rows}]
        if not choices:
            raise ValueError('No complete accepted assertion set: ' + name)
        index, rows = max(choices, key=lambda choice: choice[0])
        path = Path(proof['business_input_order'][index])
        returns = method['returns'].replace('|', '\\|')
        lines.append(f'| `{name}` | `{returns}` | [{path.parent.name}：{len(rows)}条]({link(path)}) |')
    lines += ['', '由`tools/render_bridge_business_acceptance.py`从冻结证据生成；`--check`仅检查本页，无宿主调用。', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=DEFAULT_EVIDENCE)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    text = render(args.evidence.resolve())
    if args.check:
        if args.out.read_text('utf-8') != text:
            raise SystemExit('Business acceptance document is stale')
    else:
        args.out.write_text(text, encoding='utf-8')
    print('275 accepted business methods; document ' + ('current' if args.check else 'written'))


if __name__ == '__main__':
    main()
