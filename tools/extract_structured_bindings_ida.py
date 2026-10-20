"""Extract selected registrations from addressed IDA instructions, not names.

Call capture(db, new_output_directory) through IDA MCP. The bounded registration
routine was independently located from getFxParams table references. This is a
supplement to the inherited catalogue, not a claim of exhaustive registration.
"""
from pathlib import Path
import hashlib
import json
import re


def extract_entry_arity(instructions):
    """Recognize argc equality or the observed signed lower/upper guard.

    Long register-save prologues can exceed20 instructions. Do not search
    arbitrary later blocks where R8 may no longer be the original context.
    A call also ends this conservative window because R8 is volatile.
    """
    if not instructions:
        return None, []
    start = int(instructions[0]['ea'], 16)
    for i, row in enumerate(instructions[:96]):
        if int(row['ea'], 16)-start >= 256:
            break
        text = row['text'].split(';', 1)[0].strip()
        mnemonic = text.split(None, 1)[0].lower() if text else ''
        if mnemonic.startswith(('j', 'ret', 'loop')) or mnemonic in ('call', 'int', 'int3', 'syscall'):
            break
        match = re.fullmatch(r'(mov|movsxd)\s+([a-z][a-z0-9]*),\s*(?:dword ptr\s+)?\[r8\+10h\]', text)
        if not match or i+2 >= len(instructions):
            continue
        register = match[2]
        if match[1] == 'movsxd':
            # showInputBoxAsync sign-extends the signed argc to RBX, then
            # compares its unchanged low DWORD (EBX) against3/4.
            register = {'rax':'eax','rbx':'ebx','rcx':'ecx','rdx':'edx',
                        'rsi':'esi','rdi':'edi','rbp':'ebp','rsp':'esp'}.get(register,
                        register+'d' if re.fullmatch(r'r(?:[89]|1[0-5])',register) else register)
        guard = i+1
        # Clipboard invokers insert one address-only result-local LEA before
        # the compare. Do not skip calls, branches or argc-clobbering code.
        if re.fullmatch(r'lea\s+rcx,\s*\[rsp[^\]]*\]',instructions[guard]['text'].split(';',1)[0].strip()):
            guard += 1
        if guard+1 >= len(instructions):continue
        compare = instructions[guard]['text'].split(';', 1)[0].strip()
        branch = instructions[guard+1]['text'].split(None, 1)[0].lower()
        if branch in ('jge', 'jnl'):
            # Automation.remove: argc >= min jumps directly to cmp argc,max;
            # argc <= max jumps to the body. Do not scan an error block where
            # volatile context registers have already been overwritten.
            lower = re.fullmatch(r'cmp\s+'+register+r',\s*([0-9]+)', compare)
            jump = re.fullmatch(r'j(?:ge|nl)\s+(?:short\s+)?loc_([0-9A-Fa-f]+)',
                               instructions[guard+1]['text'].split(';', 1)[0].strip())
            if not lower or not jump:
                continue
            target = int(jump[1], 16)
            upper_index = next((j for j, item in enumerate(instructions)
                                if int(item['ea'], 16) == target), None)
            if upper_index is None or upper_index+1 >= len(instructions):
                continue
            upper = re.fullmatch(r'cmp\s+'+register+r',\s*([0-9]+)',
                                 instructions[upper_index]['text'].split(';', 1)[0].strip())
            accepted = re.fullmatch(r'j(?:le|ng)\s+(?:short\s+)?loc_([0-9A-Fa-f]+)',
                                    instructions[upper_index+1]['text'].split(';', 1)[0].strip())
            if upper and accepted and 0 <= int(lower[1]) <= int(upper[1]) <= 64:
                return {'min': int(lower[1]), 'max': int(upper[1])}, instructions[i:guard+2]+instructions[upper_index:upper_index+2]
            continue
        if branch not in ('je', 'jz', 'jne', 'jnz'):
            continue
        if re.fullmatch(r'test\s+'+register+r',\s*'+register, compare):
            return 0, instructions[i:guard+2]
        count = re.fullmatch(r'cmp\s+'+register+r',\s*([0-9]+)', compare)
        if count and int(count[1]) <= 64:
            return int(count[1]), instructions[i:guard+2]
    return None, []


def capture(db, output, registrations=None, include=None):
    import ida_bytes
    import ida_funcs
    import ida_lines
    import ida_loader
    import ida_nalt
    import idautils
    import idc

    root = Path(__file__).resolve().parents[1]
    image = root / "captures/synthv-unpacked-fixed.exe"
    raw = image.read_bytes()
    out = Path(output).resolve()
    if (out.exists() or not out.is_relative_to(root / "captures") or Path(db.path).resolve() != image.resolve()
            or hashlib.sha256(raw).hexdigest() != db.sha256 or ida_nalt.get_imagebase() != 0x140000000):
        raise RuntimeError("Wrong image identity or output not new below captures")
    out.mkdir(parents=True)
    report = {"input_sha256": db.sha256, "idb_path": ida_loader.get_path(ida_loader.PATH_TYPE_IDB),
              "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "methods": {},
              "limits": ["Bounded static registrations, not exhaustive catalogue or live registration proof.",
                         "Arity requires an explicit load/test or load/compare branch; types still require separate review."]}
    for class_name, address in (registrations if registrations is not None else {"TrackMixer": 0x140BA7DD0}).items():
        function = ida_funcs.get_func(address)
        if not function or function.start_ea != address:
            raise ValueError("Registration address is not a function entry")
        table = name = None
        table_site = name_site = None
        for site in idautils.FuncItems(address):
            mnemonic = idc.print_insn_mnem(site)
            if mnemonic == "lea":
                target = idc.get_operand_value(site, 1)
                words = [ida_bytes.get_qword(target + i * 8) for i in range(3)] if ida_bytes.is_loaded(target + 23) else []
                if words and all(ida_funcs.get_func(v) and ida_funcs.get_func(v).start_ea == v for v in words):
                    table, table_site = target, site
                    name = name_site = None
                else:
                    value = db.bytes.get_cstring_at(target, 96) if ida_bytes.is_loaded(target) else None
                    if value and re.fullmatch(r"[a-z][A-Za-z0-9_]{1,70}", value):
                        name, name_site = value, site
            if mnemonic != "call" or idc.get_operand_value(site, 0) != 0x140F360E0 or table is None or name is None:
                continue
            if include is not None and class_name+'.'+name not in include:
                table=name=None
                continue
            invoker = ida_bytes.get_qword(table + 16)
            # A sole virtual call (e.g. refreshSidePanel's [rax+40h]) is not a
            # direct BODY at VA0x40. Preserve the full inline invoker instead.
            calls = [idc.get_operand_value(ea, 0) for ea in idautils.FuncItems(invoker)
                     if idc.print_insn_mnem(ea) == "call" and idc.get_operand_type(ea, 0) == idc.o_near]
            body = calls[0] if len(calls) == 1 else invoker
            body_func = ida_funcs.get_func(body)
            body_bytes = ida_bytes.get_bytes(body, body_func.end_ea-body)
            if body_bytes != raw[body-0x140000000:body_func.end_ea-0x140000000]:
                raise RuntimeError("Body bytes differ from flat image")
            instructions = [{"ea": hex(ea), "text": ida_lines.tag_remove(ida_lines.generate_disasm_line(ea, 0) or "")}
                            for ea in idautils.FuncItems(body)]
            arity, arity_evidence = extract_entry_arity(instructions)
            table_bytes = ida_bytes.get_bytes(table, 24)
            if table_bytes != raw[table-0x140000000:table-0x140000000+24]:
                raise RuntimeError("Method-table bytes differ")
            full = class_name + "." + name
            report["methods"][full] = {"table": hex(table), "invoker": hex(invoker), "body": hex(body),
                "table_site": hex(table_site), "name_site": hex(name_site), "factory_call": hex(site),
                "body_is_invoker": body == invoker,
                "arity": arity, "arity_evidence": arity_evidence, "table_hex": table_bytes.hex(),
                "body_hex": body_bytes.hex(), "body_end": hex(body_func.end_ea), "bytes_equal_flat_rva": True}
            table = name = None
    (out / "registrations.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"out": str(out), "methods": {k: {"table": v["table"], "arity": v["arity"]} for k, v in report["methods"].items()}}
