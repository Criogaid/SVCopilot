"""Persist byte-checked Automation static contracts and scoped getter proof."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/automation-setters-v1'
FACTS = {
    'static-v1/addBody.json':
    'STATIC add BODY arity2: arg0 Var+18->signed INT64; arg1 Var+20->DOUBLE, '
    'CVTSD2SS XMM2 then BE40C0 RCX=Automation,RDX=blick,R9B=1. Output BOOL '
    '1415C3930 with canonical AL. False means no NEW key, also a changed '
    'existing value; not a mutation-failure indication. Closure14159AAF8 '
    'slot2 B8B830 adjusts closure+8. Public C legacy direct caller-thread '
    'path remains unfixed/unexecuted, no new live add/history proof.',
    'static-v1/removeBody.json':
    'STATIC CORRECTION remove accepts1..2 args, not point objects. One Var+18 '
    'signed INT64 blick ->BE2F30. Two signed bounds form [begin,max(begin,end)) '
    '->BE3D80 with record byte1. Both output BOOL1415C3930. Catalogue arity1 '
    'is a subset, not proof that BODY rejects2. Public remove(index) needs '
    'official point-list index-to-blick resolution within one GUI callback; '
    'currently UNSUPPORTED. No new live removal/history test.',
    'static-v1/addOneCore.json':
    'STATIC effective uint8(Automation*,int64 blick,float value,uint8 record): '
    'RCX,RDX,XMM2,R9B. Builds owned Array<16B{int64,float,pad}> with one point, '
    'calls BE1900, frees temporary buffer, returns canonical AL from EAX!=0. '
    'BE1900 returns new-key count; existing updates can record and still '
    'return false. Consumer inherited void/uint64/thread use is defective. '
    'Layout SvHostAutomationAddFn records type; no new live direct call.',
    'static-v1/addPointsCore.json':
    'STATIC BASE+50 tree only, signed int64 keys. Converts bounds from '
    '706CD0 definition: COMISS lower/input; MINSS upper/input; no NaN rejection. '
    'Existing float equality skips, unordered updates. R13D increments only '
    'new keys, returned EAX; changed existing values collect old snapshots. '
    'Any changes emit64B event D9B120 then optional104B C17830 point action '
    'through Automation virtual+38; equal no-op skips both. SDK must preflight '
    'domain and pending/overlay, use GUI/session owner. No new live setter proof.',
    'static-v1/removeOneCore.json':
    'STATIC effective uint8(Automation*,int64 blick),RCX/RDX. Builds one '
    'INT64 key Array, calls BE1540 with R8B=1, frees input buffer and returns '
    'canonical AL from removed-count!=0. No point-object or index argument, '
    'no call through BE3D80. Public index contract cannot reinterpret index '
    'as blick. No new live removal/history test.',
    'static-v1/removeKeysCore.json':
    'STATIC borrowed Array<int64> keys, record R8B. Empty input/base returns0. '
    'Collects existing BASE points, erases them, posts64B event D9B120; '
    'record byte constructs104B action C17830(new empty,old removed) via vt+38. '
    'Return EAX is removed-point count. Missing keys yield0/no event/action. '
    'Overlay/working trees untouched. No new live removal/overlay proof.',
    'static-v1/getDefinitionBody.json':
    'STATIC zero-arg typed Automation BODY, constructs owned plain OBJECT '
    'displayName/typeName/range[DOUBLE lower,DOUBLE upper]/defaultValue. '
    '706CD0 copies definition by curve ID+40/suffix+48, output lower+18 '
    'upper+1C default+34. LIVE definitions-live-v1:351 curves,9 sample types '
    'match independent RPM table rows,84 points match file;20 whole loaded '
    'functions match image. RPC1951,session inactive commits25 unchanged. '
    'No vocalMode/rapIntonation getter or setter domain/history live proof.',
    'static-v2/definitionCtor.json':
    'STATIC effective out*(56B uninitialized out,owned16B{uint32 ID,String suffix}). '
    'Search11x56B global rows14191D7F0..14191DA58 by ID; unknown falls back '
    'first row. Retains output String fields+8/+10/+20/+28; consumes input '
    'suffix owner even ID!=9. ID9 display=suffix/typeName=vocalMode_+suffix. '
    'Output float lower+18 upper+1C default+34. LIVE table11 rows RPM,9 '
    'sample types351 official definitions agree; no direct ctor call or '
    'ownership atomics/input-fallback live proof.',
    'static-v2/clearCore.json':
    'STATIC effective ignored-return(Automation*,uint8 record),RCX/DL. '
    'Empty BASE+58 returns without action/event. Nonempty record snapshots '
    'BASE to C17830(new empty,old all), registers via vt+38 BEFORE base clear, '
    'then emits64B eventD9B120. Does not clear selected/original/working '
    'trees. Official removeAll BODY passes1 and emits VOID; inherited double '
    'return is not a contract. No new live removeAll/history/overlay proof.',
    'static-v2/pointsActionCtor.json':
    'STATIC effective action*(104B out,Automation*,owned new point Array*, '
    'owned old point Array*). Table14159DEE8,first-skip byte+40=1, '
    'copies new points to tree+48,old points to+58,consumes both input arrays. '
    'Slot1 D9A530 skip-first then slot6 C13750 redo;slot2 C139D0 undo. '
    'No new live action ownership/history proof.',
    'static-v3/pointsActionRedo.json':
    'STATIC14159DEE8 slot6 redo: resolves path/RTTI Automation, builds key '
    'Array from OLD tree+58 then point Array from NEW+48;BE1540 removes old '
    'keys and BE1900 applies new, both record byte0. Frees arrays. '
    'Slot1 D9A530 skips initial perform because original core already '
    'changes BASE. No new live public setter/history proof.',
    'static-v3/pointsActionUndo.json':
    'STATIC14159DEE8 slot2 undo: resolves path/RTTI Automation, builds keys '
    'from NEW tree+48 then points from OLD+58;BE1540 removes new keys then '
    'BE1900 restores old, both record byte0. Frees arrays. Direction '
    'derived from constructor stores, not inherited names. No new live '
    'public setter/history proof.'
}


def annotate(db, output):
    report = json.loads((BATCH/'static-replay-v2/report.json').read_bytes())
    assert report['status'] == 'passed_static_and_sample_reads_with_unfixed_setters'
    assert all(len('RV20261018 build131585 '+BATCH.name+': '+fact+' Evidence '+path+'.') < 1000
               for path, fact in FACTS.items())
    return append_notes(db, output, batch=BATCH, facts=FACTS)
