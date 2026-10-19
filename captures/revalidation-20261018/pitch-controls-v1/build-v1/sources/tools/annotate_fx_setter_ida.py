"""Append partial static FX setter facts; no catalogue edits or host calls."""
import hashlib
import json
from pathlib import Path
import textwrap

from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/fx-setters-v1'


def annotate_contract_gap(db, output):
    gate = json.loads((BATCH/'contract-gap-replay-v1/report.json').read_bytes())
    assert gate['status'] == 'passed_fx_registration_and_private_contract_gap' and all(c['passed'] for c in gate['checks'])
    for row in gate['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
    facts = {
        'static-v1/mixerRegistration.json':
            'STATIC TOOL CORRECTION build131585 registrations-v2/contract-gap-replay-v1 (337 checks): '
            'bounded straight-line entry scan (<=256B/96 instructions, stop call/branch) now '
            'captures the long FX prologue argc MOV/CMP1/JE at BA42EF/F3/F6. '
            'Independent raw numeric decode verifies all10 Mixer arities, preserving the other9 '
            'and every original table/invoker/body/name/factory identity. '
            'Earlier registrations-v1 arity:null remains a retained extractor limitation. '
            'catalogue-candidate-v1 contains one reviewed static addition, not promoted to '
            'the maintained catalogue or public setter support.',
        'static-v2/fxSetterClosure.json':
            'PRIVATE SIGNATURE OWNER build131585 contract-gap-replay-v1: slot2 caller type '
            'SvHostClosureInvokeFn now lives in sv_layout.h: '
            'SvThunkVar*(SvThunkClosure*,SvThunkVar*,SvThunkContext*), Win64 RCX/RDX/R8. '
            'Static closure returns original out in RAX; previous6 normal live calls observe '
            'arguments/VOID result but not RAX identity. All10 current SDK objects rebuild '
            'byte-identically to deployed archive, full native regressions/public guard pass. '
            'No deployment or new host ABI execution follows from this type relocation.',
        'static-v1/legacyFxSetterCandidate.json':
            'PUBLIC CONTRACT GAP build131585 contract-gap-replay-v1 replays prior raw endpoint '
            'reads: native preDelay input double0.2 produces getter double0.20000000298023224; '
            'filter q/decay0.1 produce0.10000000149011612. A future complete C writer must '
            'state its valid stored endpoints and roundtrip/rejection policy, not blindly apply '
            'decimal bounds to the full getter. Legacy C model lacks3 filters/q/reverb.type '
            'and contains unverified release/gain/damping/normalized-size mappings; stays '
            'UNSUPPORTED. Setter eq/dryWet/numeric-key object differ from getter schema. '
            'No new public writer, generic dictionary ownership or invalid-input host calls.'}
    return append_notes(db, output, batch=BATCH, facts={path: textwrap.fill(fact, 150) for path, fact in facts.items()})


def annotate_fixed_live(db, output):
    gate = json.loads((BATCH/'tree-setter-replay-v1/report.json').read_bytes())
    assert gate['status'] == 'passed_raw_scoped_native_fx_setter_matrix' and all(c['passed'] for c in gate['checks'])
    for row in gate['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
    common = ('SCOPED LIVE build131585 tree-setter-live-v2/tree-setter-replay-v1: '
              '27 native load/run/unload steps,339 RPCs,378752 independent raw replay checks. '
              '6 official arity1/VOID FX closure calls: full26-field change, all lower/upper endpoints, '
              'equal full, explicit sparse(room size/filter2gain/reverb type), empty root. '
              'Exported C v2 and official getters match exact float32 projection; caller tree unchanged, '
              'own35/8/0 Identifier keys released and tree poisoned, Mixer pending+C8h zero before/after. '
              '18 actual exported C undo/redo/undo calls restore captured11-track content and exact '
              'history/dirty stamps; equal and empty still record actions. Native reopen restores '
              'full captured baseline and empty history. SDK counter includes newUndo bookkeeping '
              'as well as owned finish: implicit2/explicit1; v1 tool assertion failure and recovery retained. '
              'Fixed diagnostic inputs only; public legacy C setter remains unsupported(-6/no effects). '
              'No arbitrary escape/global exact refcount, invalid ARRAY/pending/stale, individual '
              'observer callback/painting or audible DSP proof. ')
    facts = {
        'static-v1/legacyFxSetterCandidate.json': common+'Effective BODY signature remains(env-cell,Var*out,CallContext*)->out, not legacy C struct.',
        'static-v2/fxSetterClosure.json': common+'Actual entry through14159B5D8 slot2 B8ED20 and closure+8; generated catalogue unchanged.',
        '../mixer-setters-v1/static-v3/actionUndo.json': common+'INDIRECT execution through C history, not a standalone direct action ABI call.',
        '../mixer-setters-v1/static-v3/actionRedo.json': common+'INDIRECT execution through C history, not a standalone direct action ABI call.'}
    return append_notes(db, output, batch=BATCH, facts={path: textwrap.fill(fact, 150) for path, fact in facts.items()})


def annotate_tree_admission(db, output):
    gate = json.loads((BATCH/'tree-admission-replay-v1/report.json').read_bytes())
    assert gate['status'] == 'passed_raw_fixed_fx_tree_admission' and all(c['passed'] for c in gate['checks'])
    for row in gate['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
    fact = ('SCOPED LIVE INPUT ADMISSION build131585 tree-admission-live-v1 and tree-admission-replay-v1, '
            '7 native load/run/unload steps and97345 independent raw replay checks. '
            'Full26-leaf/10-node/35-key borrowed tree, sparse room/filter/reverb and empty root pass actual '
            'DynamicObject RTTI;32B raw headers/canonical1/2/3 child pointers/Var bits checked. '
            'Own Identifier release operations and caller tree poison complete; captured11-track '
            'model/history unchanged. This batch NEVER calls the FX setter or opens a mutation session. '
            'Not whole input escape/global exact refcount, invalid input safety, observer/audio or public legacy setter support.')
    return append_notes(db, output, batch=BATCH, facts={
        'static-v1/legacyFxSetterCandidate.json': textwrap.fill(fact, 150),
        '../fx-sdk-v1/static-v3/cast.json': textwrap.fill(fact, 150)})


def annotate(db, output):
    report = json.loads((BATCH/'static-replay-v2/report.json').read_bytes())
    assert report['status'] == 'passed_static_fx_setter_binding_partial'
    assert len(report['checks']) == 55 and all(row['passed'] for row in report['checks'])
    for row in report['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
    common = ('PARTIAL STATIC build131585 fx-setters-v1/static-v1/static-v2/registrations-v1 '
              'and static-replay-v2,55 independent original-byte/numeric checks. '
              'No live setter calls, generated catalogue changes or new public implementation. ')
    facts = {
        'static-v1/legacyFxSetterCandidate.json': common+
            'Effective BODY(env-cell,Var*out,CallContext*)->out, not(Mixer*,C FX struct*). '
            'BA42EF loads nargs from R8+10h, BA42F3 compares1. Self unwrap and '
            'typed Mixer TD1418B6660, input DynamicObject guard precede C11CF0 prepare. '
            'Sparse nested dictionary writes then BA681D DL1/C11B30 commit; VOID1415C0CC0. '
            'Writes selected fields through+C0h; snapshot+C8h can be overwritten by prepare, '
            'so future consumer needs pending/session/argument-ownership admission. '
            'Full schema/bounds/NaN/nested-invalid behavior, real undo and audio remain unproved. '
            'Legacy sv_mixer_set_fx_params remains UNSUPPORTED.',
        'static-v2/fxSetterClosure.json': common+
            'Closure14159B5D8 slot2 B8ED20 adds8 to RCX, callsBA42A0 once, '
            'returns caller result pointer. This env-cell adjustment is not a Mixer this-adjustment. '
            'Do not call the BODY with a public legacy struct or synthesize live args yet.',
        'static-v1/mixerRegistration.json': common+
            'BA8345 RIP LEA14159B5D8, BA837E literal setFxParams, BA83AF factoryF360E0 '
            'establish static method registration. Generic extractor reported arity:null because '
            'its20-instruction window ends before this long prologue reaches nargs check. '
            'Actual instructions establish1; missing catalogue entry/arity-null does not mean '
            'native method absent. Catalogue untouched until complete invocation admission.'
    }
    return append_notes(db, output, batch=BATCH,
                        facts={path: textwrap.fill(fact, 150) for path, fact in facts.items()})


def annotate_schema(db, output):
    report = json.loads((BATCH/'static-replay-v3/report.json').read_bytes())
    assert report['status'] == 'passed_static_fx_setter_binding_partial'
    assert len(report['checks']) == 69 and all(row['passed'] for row in report['checks'])
    for row in report['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
    common = ('PARTIAL STATIC build131585 fx-setters-v1/static-replay-v3,69 independent '
              'raw-byte/numeric checks incl retained whole getter C56AA0 verified against authority. '
              'No host calls or new public implementation. ')
    facts = {
        'static-v1/legacyFxSetterCandidate.json': common+
            'Setter/getter schemas are asymmetric: setter uses eq while getter uses postRoomEq; '
            'setter uses dryWet while getter uses dryWetRatio. Setter reverb.type obtains Var '
            'integer-conversion slot+10h then storesEAX at+B0h; getter emits clean/hall/room strings. '
            'Do not pass getter JSON back unchanged. Finite room.size selects raw bounds5/30 '
            'then converts to float+64h, contradicting old public legacy0..1 label. '
            'No unit inference, full bound/NaN coverage or safe legacy-field translation established.',
        '../fx-sdk-v1/static-v1/fx_builder.json': common+
            'Getter JSON keys postRoomEq/dryWetRatio and string reverb type are read snapshot '
            'semantics only. Official setter BA42A0 instead uses eq/dryWet and integer-conversion '
            'type input. A successful getter readback does not prove direct setter roundtrip. '
            'Full public v2 getter remains read-only; legacy C setter unsupported.'
    }
    return append_notes(db, output, batch=BATCH,
                        facts={path: textwrap.fill(fact, 150) for path, fact in facts.items()})


def annotate_inputs(db, output):
    report=json.loads((BATCH/'input-replay-v3/report.json').read_bytes())
    assert report['status']=='passed_static_fx_input_and_offline_math_partial'
    assert len(report['checks'])==418 and all(row['passed'] for row in report['checks'])
    for row in report['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    common=('PARTIAL STATIC + OFFLINE arithmetic build131585 fx-setters-v1/input-static-v1/v2, '
            'input-tag-static-v1,input-replay-v3 (418 independent checks), '
            'numeric-fragments-v2 (15 original arithmetic slices,343 cases,745 checks). '
            'Arithmetic runs in disposable own child with synthetic frame/constants and appendedRET; '
            'MXCSR1F80 nearest/masked. No DAW/whole-BODY call, invalid table probe, '
            'actual input ownership/observer/history/audio proof. ')
    facts={
        'static-v1/legacyFxSetterCandidate.json':common+
            'Nested filters must be DynamicObject: Var->F3D2F0 returns typed object, '
            'BA4E84 savesRBX then BA4EAA reads[RBX+10h] without returned-pointer NULL guard. '
            'ARRAY getObject returnsNULL and RTTI(NULL) returnsNULL: feeding getter array '
            'is statically unsafe after C11CF0 prepare, not a proven recoverable validation error. '
            'Keys are narrow strings converted by A287D0 then unsigned(key-1)<=2. '
            'Arithmetic scopes: room.size5..30/reflection-15..15; filter freq25..19500/gain-24..24/q.1..18; '
            'shelf freq20..20000/gain-24..24; compressor attack0...5/ratio1..40/threshold-70..12; '
            'reverb preDelay0...2/decay.1..10/dryWet0..1. PositionX/Y only float conversion. '
            'Bounded Inf clamps, quietNaN staysNaN under recorded mode; units not inferred.',
        'input-static-v1/filterKeyToInt.json':common+
            'Effective int32(const char* text), RCX/EAX. Builds local CRT context/char-pointer cell, '
            'sets R8D10 and R9B1 before A179FC. Incoming RDX/R8/R9 are overwritten, '
            'not four independent inputs despite inherited pseudocode. CRT locale/errno effects '
            'possible; not a pure host-state read or standalone SDK method. Canonical1/2/3 only '
            'proposed for future inputs; arbitrary key syntax/overflow not executed.',
        'input-static-v2/decimalParser.json':common+
            'Called by A287D0 with(local CRT context*,char-pointer cell*,radix10,signed flag1). '
            'Original digit/sign/locale/error paths retained. No independent call or arbitrary '
            'locale/overflow admission; this is a dependency, not a public parameter validator.',
        'input-static-v1/varToDynamicObject.json':common+
            'Effective borrowed DynamicObject*(const Var*), RCX/RAX. Calls tag+38h with '
            '&Var.value, then RTTI1418C5708->1418B4B80 with throw flag0. No retain/copy '
            'or NULL-result guard inside this helper. ARRAY getObject=709A90 returns0; '
            'RTTI entry returns0 onNULL. Callers must admit nested object type before dereference.',
        'input-static-v1/objectPropertyLookup.json':common+
            'Effective borrowed const Var*(DynamicObject*,const Identifier*), RCX/RDX/RAX. '
            'Reads entries+10h/count+1Ch, scans24B strides by Identifier pointer identity; '
            'found result=entry+8. Missing returns F2DE90 singleton, no owning Var copy.',
        'input-static-v1/emptyVar.json':common+
            'Effective const Var*(void), return singleton1418ADD70 with CRT thread-safe '
            'initialization/atexit path. Borrowed result; not a caller-owned allocation or '
            'permission to free it. No standalone live initializer call.',
        'input-tag-static-v1/arrayGetObject.json':common+
            'Exact XOR EAX,EAX;RET. ARRAY tag1415C0E50+38h points here, so object '
            'conversion returnsNULL even when array contents are valid FX getter results. '
            'This is a tag conversion failure, not an empty DynamicObject.',
        'input-tag-static-v1/objectGetObject.json':common+
            'Exact MOV RAX,[RCX];RET. OBJECT tag1415C38B0+38h receives &Var.value '
            'and returns the stored object pointer without retain. This does not make a '
            'borrowed synthetic dictionary suitable for arbitrary copying/escaping APIs.'
    }
    return append_notes(db,output,batch=BATCH,
                        facts={path:textwrap.fill(fact,150) for path,fact in facts.items()})


def annotate_scalar_inputs(db,output):
    report=json.loads((BATCH/'input-replay-v4/report.json').read_bytes())
    assert report['status']=='passed_static_fx_input_and_offline_math_partial'
    assert len(report['checks'])==459 and all(row['passed'] for row in report['checks'])
    for row in report['inputs']:
        assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    common=('PARTIAL STATIC build131585 fx-setters-v1/input-scalar-static-v1/input-replay-v4, '
            '459 independent checks incl prior343 offline arithmetic cases. No new host calls. ')
    facts={
        'input-scalar-static-v1/boolScalarConversion.json':common+
            'BOOL tag1415C3930+30h, effective uint8(const value-slot*) RCX/AL; '
            'MOVZX EAX,BYTE[RCX];RET. Read-only low-byte conversion, no retain/copy.',
        'input-scalar-static-v1/doubleScalarConversion.json':common+
            'DOUBLE tag1415C1000+20h, effective double(const value-slot*) RCX/XMM0; '
            'MOVSD XMM0,QWORD[RCX];RET. Read-only raw IEEE64 load, no clamp/retain/copy.',
        'input-scalar-static-v1/numberScalarConversion.json':common+
            'NUMBER tag1415C0F80+10h, effective int32(const value-slot*) RCX/EAX; '
            'MOV EAX,DWORD[RCX];RET. Read-only low32-bit conversion, not an int64 load.',
        'static-v1/legacyFxSetterCandidate.json':common+
            'Every register-indirect BODY call has an immediately preceding conversion-slot '
            'load:23 sites use10h once,20h15 times,30h4 times,38h3 times. '
            'Two additional [vtable+38h] calls are env error callbacks, not input conversion. '
            'No input Var owning copy+60h/cleanup+58h dispatch in this set. Nested conversion '
            'and property lookup borrow values, but this is not yet a complete input-tree '
            'escape/lifetime admission or live setter/session/undo proof.'
    }
    return append_notes(db,output,batch=BATCH,
                        facts={path:textwrap.fill(fact,150) for path,fact in facts.items()})
