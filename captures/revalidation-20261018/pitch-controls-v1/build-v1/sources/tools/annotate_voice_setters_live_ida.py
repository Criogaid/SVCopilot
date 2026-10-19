"""Append scoped acoustic implementation evidence; no live host calls/type edits."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-setters-v1'
FACTS={
    'static-v1/refSetVoiceInvoker.json':
    'LIVE corrected SDK calls actual closure B8DB40 through generated table; '
    'BAB510 remains BODY, not void(Ref*,voice*). GUI typed parent/actual index, '
    'sparse scalar dictionary; no SDK model writes. live-v2:14 C writes across '
    'Track/main and extra Ref,13 refusals,42 history steps,14 official reads. '
    'sdk-replay-v2 independently passed; restored-voices-v1 reads all42 voices '
    'and mode dictionaries. Old UNFIXED note describes archived implementation. '
    'Not arbitrary pending/stale/foreign, generic dictionaries or audible synthesis.',
    'input-static-v1/poolIntern.json':
    'STATIC effective Identifier*(out*,pool,const char**); RAX=out. Found and '
    'new branches supply independent owned String reference; pool owns another. '
    'Corrected layout type SvHostIdentifierInternFn. SDK scalar dictionary owns '
    'each selected fixed key until synchronous closure completes, releases in '
    'reverse order including partial failure. live-v2 accepts this input path; '
    'no per-atomic live retain/release trace or generic dictionary proof.',
    'input-static-v2/objectGetPointer.json':
    'STATIC Object-tag1415C38B0 slot+38 ->701470: mov rax,[rcx];ret. '
    'Loads dictionary pointer without retaining. BAB510 scalar-only path '
    'searches Identifier/Var entries synchronously with no shell/key escape. '
    'SDK uses call-local32B shell and24B entries, owning interned keys. '
    'live-v2 validates fixed scalar input only; nested objects and other '
    'consumers may copy/retain and are outside this proof.',
    'input-static-v3/numberInputConversion.json':
    'STATIC Number-tag1415C0F80 slot+10 ->7FD550: mov eax,[rcx];ret, '
    'integer value slot, no ownership transition. SDK uses this for singers, '
    'declared1..16 rejection before call; native BODY also has manager-dependent '
    'forced-one logic. live-v2 samples singers2 and full/masked writes; '
    'isolated tests cover all255 masks. Not all manager/inventory states.',
    'input-static-v3/doubleInputConversion.json':
    'STATIC Double-tag1415C1000 slot+20 ->7FD810: movsd xmm0,[rcx];ret. '
    'SDK promotes caller float to double input, BODY converts back to float. '
    'First-five fields have no inherited UI-slider bounds. SDK rejects ordered '
    'spacing outside0.5..2/consonant outside0..2, including infinities; NaN '
    'passes native conversion. live-v2 includes breathiness finite-to-NaN, '
    'spacing endpoints and values beyond old UI limits, not all NaN payloads/Inf.'
}


def annotate(db,output):
    replay=json.loads((BATCH/'sdk-replay-v2/report.json').read_bytes())
    assert replay['status']=='passed_sample_setters'
    assert replay['counts']=={'successful_writes':14,'rejections':13,'history_steps':42,
                              'official_reads':14,'final_official_voices':42}
    assert all(len('RV20261018 build131585 '+BATCH.name+': '+fact+' Evidence '+path+'.')<1000
               for path,fact in FACTS.items())
    return append_notes(db,output,batch=BATCH,facts=FACTS)
