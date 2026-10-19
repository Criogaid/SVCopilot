"""Persist byte-checked Playback facts and scoped retained live evidence; no host calls."""
import json
from pathlib import Path
import textwrap
from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/playback-v1'


def annotate_control_live(db, output):
    """Append current scoped conclusions while preserving older staged notes."""
    import hashlib
    import struct
    replay_specs = (
        ('init-read-replay-v1', 'passed_transport_dependency_raw_read_gate', 502),
        ('control-read-replay-v1', 'passed_raw_playback_read_replay', 41694),
        ('control-live-replay-v1', 'passed_actual_c_control_raw_replay', 1252),
        ('head-bracket-replay-v1', 'passed_actual_c_head_counter_brackets', 579),
    )
    for directory, status, count in replay_specs:
        replay = json.loads((BATCH/directory/'report.json').read_bytes())
        assert replay['status'] == status and len(replay['checks']) == count
        assert all(row['passed'] for row in replay['checks'])
        for row in replay['inputs']:
            assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest() == row['sha256'], row['path']
    live = json.loads((BATCH/'control-live-v1/report.json').read_bytes())
    bracket = json.loads((BATCH/'head-bracket-live-v1/report.json').read_bytes())
    assert live['restored'] and bracket['restored']
    assert live['pending_remote_completion'] is False and bracket['pending_remote_completion'] is False
    assert len(live['steps']) == 18 and len(bracket['steps']) == 7
    step = next(row for row in live['steps'] if row['label'] == 'cold-new-wrapper')
    raw = json.loads(Path(step['output']).read_bytes())['after']['playbackTransport']
    bits = lambda number: struct.unpack('<Q', struct.pack('<d', number))[0]
    assert raw['wrapperRatioBits'] == bits(48000/44100) == 4607580696318084187
    assert raw['init']['sourceInitRateBits'] == bits((48000/44100)*44100) == 4676829883349860353
    common = ('SCOPED LIVE build131585 supersedes earlier no-live stage for exercised branches only. '
              'control-deployment-v1 exact-owned PID60736/FILETIME134368610581586621; '
              'control-read-replay-v1 41694 independent file/official/C checks, '
              'control-live-v1 18 terminal native steps/control-live-replay-v1 1252 checks, '
              'head-bracket-live-v1 7 terminal steps/head-bracket-replay-v1 579 checks. '
              'Only exported C play/pause and getters invoked; audio dependencies not called independently. '
              'Both matrices restore complete captured model/history by internal project reopen; '
              'source and test-copy SHA577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098. '
              'No hooks, per-function entry trace, waveform or every callback/paint completion proof. ')
    facts = {
        'control-implementation-static-v1/playCore.json': common+
            'Main matrix11 C controls:4play/7pause,4refusals/3no-ops/4changes. '
            'Cold play creates wrapper, active head advances, explicit play reuses same pointer. '
            'Seeded Note action and nextTransaction0 survive; actual undo/redo/undo retains its meaning. '
            'Focused bracket matrix adds one play/pause pair. DL0, loop0, selector20000011h only. '
            'CORRECTION Project+CC is canonical TRACK_COUNT (raw0b000000/file11), '
            'not a second AUDIO_CHANNELS field; switch currently selects fixed2.',
        'control-implementation-static-v1/pauseCore.json': common+
            'Main7 C pauses:2refusals/3paused no-ops/2active flag95h0 stop-to-start; '
            'focused matrix adds1active pause. Native state4/C stopped and head0 observed; '
            'implicit finish and explicit retention verified without model undo boundary. '
            'Flag95h1 and loop1 active branches remain live-unverified.',
        'control-implementation-static-v1/pauseFallback.json': common+
            'Actual C pause reaches statically established flag95h0 path and restores start/head0. '
            'Counter/cache state effects observed, no direct fallback entry instrumentation '
            'or asynchronous audio-stop/waveform-completion evidence.',
        'static-v1/PLAYBACK_HEAD_NATIVE.json': common+
            '8 active GUI observations bracket actual exported C getter with raw int64 samples '
            'before/after. Every finite C head is within[samplesBefore/48000,samplesAfter/48000]. '
            'An earlier raw counter0 then C0.01 was a moving480-sample block, not atomic mismatch '
            'or reason to invent epsilon. Override/NULL-stream/loop/zero-rate live branches unproved.',
        'control-sample-static-v1/samplePositionGet.json': common+
            'Concrete AB7200 raw16B loaded prefix equals original; actual C head branch '
            'is bounded by this interface int64+10h before/after interval at48000Hz. '
            'No standalone slot5 invocation, lifetime or atomic multi-field snapshot claim.',
        'transport-dependencies-static-v1/audioWrapperCtor.json': common+
            'Indirect state transition NULL->table1415B7E70/source==sample/channels2 after C play; '
            'explicit play reuses identical wrapper pointer. Ctor effective signature remains '
            'instruction evidence RCX/RDX/R8B/R9D, not direct-call trace. '
            'Replacement/destructor exact-count and general ownership lifetime unproved.',
        'transport-dependencies-static-v1/audioWrapperPrepare.json': common+
            'After C play ratio+18h bits4607580696318084187 exactly equals binary64(48000/44100). '
            'Not output rate48000, not unary setup. Actual path indirect only; no standalone ratio setter.',
        'transport-dependencies-static-v3/audioWrapperInit.json': common+
            'Indirect actual C play source-init rate bits4676829883349860353 equals '
            'binary64(48000/44100)*44100=48000.00000000001, oneULP above48000. '
            'Preserve this native floating result. EDXframes/XMM2rate signature and frame scaling '
            'remain instruction evidence, no standalone wrapper init or allocation-count trace.',
        'init-dependencies-static-v1/sampleInit.json': common+
            'Readonly init-read-replay-v1 502 checks first confirmed sample.source==stream and '
            'AB71C0/B52C20 slot1 identities. Actual C play then indirectly establishes downstream '
            'init-state change, consistent with preserved EDX/XMM2 tail-forwarding; no standalone call.',
        'init-dependencies-static-v1/streamInit.json': common+
            'Both embedded slot1 identities/spans and context+1D8 admitted read-only before deploy; '
            'actual C play indirectly changes embedded source-init rate through official path. '
            'Context source stays opaque, never inventory/activation/license identity proof; '
            'queue/container/lifetime invariants not comprehensively observed.',
        'init-dependencies-static-v1/sourceInit.json': common+
            'Embedded source+20h observed bits4676829883349860353 after actual C play, exactly '
            'binary64(48000/44100)*44100. This is indirect init-effect evidence; '
            'not a standalone call, exact downstream callback or per-track initialization trace.',
    }
    return append_notes(db, output, batch=BATCH,
                        facts={path: textwrap.fill(fact, 150) for path, fact in facts.items()})


def annotate(db, output):
    replay = json.loads((BATCH/'static-replay-v2/report.json').read_bytes())
    assert replay['status'] == 'passed_playback_static_admission_consumers_unfixed'
    common = ('STATIC build131585, real B956F0 registration, whole instructions/tables and flat-RVA bytes checked; '
              'evidence static-v1/static-v2/registrations-v1/static-replay-v2. '
              'Existing IDA types/names/historical live claims are not signature or current live proof. ')
    facts = {
        'static-v1/getStatusBody.json': 'Official arity0 BODY(env-cell,Var*out,CallContext*)->out; typed Playback, int32+90h maps0 playing/3 looping/all other stopped. Returns owned String Var, not C enum. Current public C reads on caller thread with only initial pointer check; GUI adjusted/full span admission UNFIXED.',
        'static-v1/getPlayheadBody.json': 'Official arity0 BODY returns NUMBER XMM0 from AB7910 after typed Playback RTTI. Current public C dispatches head but lacks GUI type/adjustment and sufficient span/interface checks; no new live read proof.',
        'static-v1/playBody.json': 'Official arity0/VOID BODY supplies typed Playback RCX and zero EDX to AB6D20. Return ignored. No inferred double or four-argument contract from inherited decompiler types. C GUI type/span path UNFIXED.',
        'static-v1/pauseBody.json': 'Official arity0/VOID BODY calls AB7370(typed Playback*), ignores result. This is not play(mode1). Current C consumer GUI type/span checks missing; no new live playback.',
        'static-v1/seekBody.json': 'Official arity1/VOID BODY, Var slot20h double, MAXSD with0 before sample-position int64 conversion. Writes pair+60h/+68h, clears+78h;40B descriptor14158F898 payload+18h seconds/op256+20h posted viaD9B120. No direct newUndo call in this BODY. Current C rejects negative/NaN but accepts+Inf; generic session/history/span applicability requires separate admission, no new live call.',
        'static-v1/PLAYBACK_HEAD_NATIVE.json': 'Effective double(typed Playback*) RCX/XMM0. byte+78h ->double+70h override; NULL stream+98h ->0; status+90h==4 ->double+68h; else interface+A0 slot5 int64 samples divided by int32 stream+14h rate. Status94h readable extent is insufficient: need at least A8h and dependent interface/lifetime checks. Current C consumer UNFIXED.',
        'static-v1/PLAYBACK_PLAY_NATIVE.json': 'Effective ignored-return(typed Playback*,uint8 mode), RCX/DL. Entry R9B spill atAB6D2A is never read; do not invent an effective fourth input. Native follows stream+98h, document/project and audio interfaces, sets status0/3 or mode!=0 status2 and notifications. Official play supplies DL0. C type/adjusted/span admission UNFIXED; no new live start/loop proof.',
        'static-v1/PLAYBACK_PAUSE_NATIVE.json': 'Effective ignored-return(typed Playback*) RCX. byte+95h==0 tail-jumps AB7260 fallback, not a CALL; otherwise non4 status snapshots AB7910 into+68h, stops stream if present, sets state4 and tail-posts32B status descriptor. Inherited return double is not a defined C result. No new live state/pause proof.',
        'static-v2/pauseFallback.json': 'Called by tail JMP from AB7370 when byte+95h==0; distinct from start AB6D20. Captured whole function only; do not infer full stop/reset behavior or standalone public call support until its branches are reviewed.'
    }
    return append_notes(db, output, batch=BATCH, facts={path:textwrap.fill(common+fact,160) for path,fact in facts.items()})


def annotate_read_repair(db, output):
    replay=json.loads((BATCH/'static-replay-v3/report.json').read_bytes())
    green=json.loads((BATCH/'read-boundaries-after-v3/report.json').read_bytes())
    fault=json.loads((BATCH/'read-boundaries-after-v2/report.json').read_bytes())
    assert replay['status']=='passed_playback_static_admission_consumers_unfixed' and green['status']=='passed'
    assert fault['exit_code']==0xc0000005
    facts={
      'static-v1/PLAYBACK_HEAD_NATIVE.json':
        'CORRECTION to earlier state4 dependency description: AB7944 eagerly loads int32 stream+14h BEFORE AB794D '
        'branches to the cached state4 result atAB794F. The decompiler moved that read after the branch and led to '
        'an incorrect paused guard; read-boundaries-after-v2 original-byte test child faulted on deliberately invalid '
        'stream=1. Failed exact source/read result retained. Repaired guard admits override/NULL stream early, but '
        'all other branches require stream18h readable; state4 then skips only sample interface. New typed GUI '
        'getter/full adjustedA8h and executable slot5 admission passes isolated after-v3,45 casts/5 stub calls plus '
        '11 original113B native-byte cases (override/signed zero/NULL/paused/positive-negative/large int64 samples '
        'and zero-rate IEEE). These are test-child cases, not host pending/audio/lifetime proof or new live reads. '
        'Evidence static-replay-v3,read-boundaries-before-v1,after-v2,after-v3,read-guard-failed-inputs-v1; build131585.',
      'static-v1/getPlayheadBody.json':
        'OFFLINE C read repair uses the existing native leaf double(typed Playback*) after one GUI RTTI/adjustedA8h '
        'and branch-specific dependency guard; status similarly moves to typed GUI read. It opens no session or '
        'history. Old50 boundary failures/0casts retained. Eager stream rate read before state4 was corrected using '
        'original native bytes after an isolated test-child fault; after-v3 passes11 original-byte cases. '
        'No new host live read/control proof yet; SDK full build pending at this checkpoint. Build131585.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_read_live(db, output):
    replay=json.loads((BATCH/'read-live-replay-v1/report.json').read_bytes())
    live=json.loads((BATCH/'read-live-v2/report.json').read_bytes())
    assert replay['status']=='passed_raw_playback_read_replay' and not replay['pending']
    assert live['status']=='passed' and not live['pending_remote_completion']
    assert len(live['steps'])==3
    for step in live['steps']:
        value=json.loads(Path(step['output']).read_bytes())
        for side in ('before','after'):
            head=value[side]['playbackRead']
            assert head['rawStatus']==4 and head['rate']==48000 and head['pausedBits']==head['sdkHeadBits']==0
    common=('SCOPED LIVE build131585 C read repair, evidence read-live-v2/read-live-replay-v1 '
            '(41557 independent raw replay checks), read-deployment-v1. Three ordinary/explicit/cold '
            'rounds actual exported worker and GUI getters; official full Class.method getters agree. '
            '15 whole loaded host functions match authoritative bytes. File 11 tracks/42refs/518 Note '
            'occurrences and captured mixer/26FX/local-effective DB preserved; raw voice/history retained. '
            'NULL/known wrong Project safely return STOPPED/head0; explicit session retained, cold getter '
            'does not create env. Original short bridge-name failure retained in read-live-v1; fixed '
            'controller only, no product rebuild. ')
    facts={
        'static-v1/getStatusBody.json': common+
            'Observed raw status4 maps C STOPPED0/official stopped; raw0/raw3 and arbitrary adjusted '
            'receivers remain isolated-test evidence, not new host playing/looping proof.',
        'static-v1/getPlayheadBody.json': common+
            'Head is exactly raw paused cache+68h bits0, stream rate48000 readable. No new live '
            'override/NULL-stream/sample-count/zero-rate/pending/stale/lifetime or play/pause/seek proof.',
        'static-v1/PLAYBACK_HEAD_NATIVE.json':
            'SCOPED LIVE read-live-v2/read-live-replay-v1: three exported worker/GUI C reads and official '
            'getPlayhead equal raw state4 cache+68h bits0; stream nonNULL/rate48000 readable. Eager '
            'stream+14h load before state4 branch remains required (corrective ida-notes-v2). Other '
            'branches only original-byte isolated-child evidence; no new host sample-count or control '
            'proof. Build131585, 15 loaded whole functions match source image; no hooks/model writes.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_position_pipeline(db, output):
    live=json.loads((BATCH/'control-stream-live-v1/report.json').read_bytes())
    replay=json.loads((BATCH/'control-stream-live-replay-v1/report.json').read_bytes())
    assert live['status']=='passed' and not live['pending_remote_completion']
    assert replay['status']=='passed_raw_playback_read_replay' and len(live['steps'])==3
    common=('STATIC + read-only object identity build131585. control-stream-live-v1 observed '
            'three ordinary/explicit/cold rounds and31 loaded function/table ranges, independent '
            'control-stream-live-replay-v1 41687 checks. Stream blockSize24000/rate48000, positions0, '
            'sample.source==stream. No setter/ctor/reset/setup/dtor execution, no playing/seek proof. ')
    facts={
      'control-source-static-v1/sampleInterfaceCtor.json':
        common+'Effective constructor(interface*,source*) RCX/RDX -> this RAX; stores table14158F778, '
        'source+8 and int64 position+10h=0. Source ownership not established by this store.',
      'control-source-static-v1/playbackAudioSetup.json':
        common+'MUTATING setup(Playback*,source*): under Playback+BCh spinlock, disposes old+A8h, '
        'stores source+98h, allocates24B wrapper(table14158F778,source+8,position+10h0), '
        'replaces+A0h/disposes old wrapper, calls F50660(this+38h,33), unlocks. Not a getter.',
      'control-sample-static-v1/samplePositionSet.json':
        common+'CORRECTION to inherited one-argument source call type: AB721D saves RDX inRDI, '
        'AB7220 changes RCX only; RDX is still incoming int64 position at AB7227 source.slot4 call. '
        'After return XCHG RDI,[wrapper+10h]. Actual source.slot4 B52DD0 also consumes RDX. '
        'Effective ignored-return(wrapper*,int64), not raw cache setter.',
      'control-stream-static-v1/streamSetPosition.json':
        common+'Effective ignored-return(stream*,int64 position), RCX/RDX. Saves inputRBP. '
        'First call atB52DEA uses embedded stream+74190h/table141595860/slot4 B3F120, '
        'RDX still contains input; second atB52DFA uses embedded+E8490h/table141595A48/slot4 '
        'B455B0 with restored RDX. Both precede comparison stream+58h. Changed path locks+78h, '
        'gates+50h, XCHG position+58h, signed IDIV by int32+10h(blockSize), exchanges quotient+60h, '
        'callsB51F90(queue drain), restores gate, clears+68h and unlocks. No standalone call admitted.',
      'control-stream-static-v2/streamCtor.json':
        common+'Field evidence only, not complete ctor ABI: initializes stream int32+10h from config+1A4h '
        'and rate+14h from config+1A8h; installs primary141595D00 and constructs embedded+74190h '
        'viaB3F740, embedded+E8490h viaB456B0. Registration/allocation/ownership side effects; never read probe.',
      'control-stream-static-v2/streamPrepareBuffer.json':
        common+'B51F90 spinlocks stream+74h, drains two linked ring queues rooted+80h/+D0h, '
        'destroys/frees nonNULL entries via746CC0/9E598C; copies+60h to+64h and unlocks. '
        'Mutating queue cleanup, not a model getter or a harmless cache reset.',
      'control-embedded-static-v2/sourceReset.json':
        common+'Effective ignored-return(embeddedSource*,int64 samplePosition) RCX/RDX. First '
        'XCHG RDX,[this+18h] proves RDX effective; visits source-entry array+742E8h/count+742F4h, '
        'recomputes per-track offsets/ranges with TimeAxisC07D00, forwards relative position '
        'through each active audio source slot4, may invokeE77380. Pseudocode one-arg type at '
        'B52DD0 first call is incomplete; do not invent an absent input.',
      'control-embedded-static-v2/positionReset.json':
        common+'Effective ignored-return(embeddedPosition*,int64) RCX/RDX. Entire13B function '
        'XCHG RDX,[this+8]; XOR EAX,EAX; XCHG EAX,[this+A0h]; RET. Called through table141595A48 '
        'slot4 from stream setter; no standalone live call or raw-write substitute.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_seek_offline(db, output):
    replay=json.loads((BATCH/'seek-implementation-replay-v1/report.json').read_bytes())
    assert replay['status']=='passed_seek_build_archive_contract_provenance'
    for phase in ('seek-sdk-build-v1','seek-adapter-build-v1'):
        row=json.loads((BATCH/phase/'report.json').read_bytes())
        assert row['status']=='passed' and row['exit_code']==0
    fact=('OFFLINE SDK seek repair build131585, NOT new live seek proof. '
          'seek-boundaries-before-v1 preserves17 failures/9stub invocations and exact seek-red-inputs-v1. '
          'Public C now rejects nonfinite/negative input without caller model inspection; shared typed '
          'GUI HostSetter admits adjustedA8h, stream/rate, executable position slot4 and positive int64 '
          'conversion domain (<2^63 samples). Known AB7210/B52DD0 path validates source identity, '
          'stream span/blockSize and embedded position slots before session creation. Actual mutation '
          'still uses official arity1/VOID closure and existing session/finish owner, skips SDK model '
          'newUndo boundary; explicit session retained. No raw-field mutation added. Mock also rejects '
          'nonfinite. SDK full required regressions/HTTP6 and adapter build terminal0; production seek '
          '0failures/5 invocations, including known wrapper/stream dependency branches and adjacent '
          'int64 conversion boundary. Initial after-v1 old fixture lacked stream/interface (2 failures), '
          'retained and repaired in tests without weakening guard. Frozen implementation replay430 '
          'checks: only sv_live.o/sv_ref_offsets.o differ, all10 archive members recompile byte-identical; '
          'public signatures/PE imports/exports preserved. Evidence seek-build-inputs-v1, '
          'seek-product-sources-v1,seek-implementation-replay-v1. New DLL not deployed; actual seek '
          'readback, notifications, history/dirty/nextTransaction and restore remain pending.')
    return append_notes(db,output,batch=BATCH,facts={'static-v1/seekBody.json':textwrap.fill(fact,160)})


def annotate_seek_live(db, output):
    live=json.loads((BATCH/'seek-live-v2/report.json').read_bytes())
    replay=json.loads((BATCH/'seek-live-replay-v1/report.json').read_bytes())
    assert live['status']=='passed_seek_scoped_live_callback_observation_pending'
    assert live['restored'] and live['pending_remote_completion'] is False
    assert len(live['steps'])==22 and all(check['passed'] for check in live['checks'])
    assert replay['status']=='passed_seek_raw_replay_callback_observation_pending'
    assert all(check['passed'] for check in replay['checks'])
    assert [replay[key] for key in ('seeks','changes','equals','refusals','history_steps')]==[16,6,2,8,3]
    assert replay['notification_callbacks_verified'] is False
    common=('SCOPED LIVE build131585 playback-v1/seek-live-v2 and seek-live-replay-v1, '
            '270781 independent raw checks. 22 terminal load/run/unload steps,16 exported C seeks '
            '(6 changed/2 equal/8 refusals);32 loaded function/table ranges equal authoritative bytes. '
            'Actual C worker -> GUI typed closure; exact double caches+60h/+68h and C/official heads, '
            'four int64 positions equal trunc(seconds*48000). Explicit session retained; cold '
            'successful seek creates env, rejected cold inputs do not. Note seed makes '
            'nextTransaction0; seeks retain it, same history action, dirty and captured model. '
            'Native Note undo/redo/undo and reopen restore captured data/head, clear history. '
            'Paused sample only. Actual notification callback entry/exit and painting unobserved; '
            'no active-playing/audio/loop/pending/stale/foreign-handle/extreme-range proof. ')
    facts={
        'static-v1/seekBody.json':common+
            'Supersedes earlier OFFLINE-only deployment status. Official arity1/VOID closure '
            'still owns mutation/typed-event dispatch; no SDK raw counter writes or added model boundary. '
            'History preservation does not prove notification delivery.',
        'static-v1/getPlayheadBody.json':common+
            'Additional live nonzero paused-cache observations include4.25,0.123456789,8.5,3.125 '
            'and signed-zero normalization; active-playing sample-getter branch remains unobserved.',
        'control-sample-static-v1/samplePositionSet.json':common+
            'Official seek indirectly exercises known wrapper/table14158F778 slot4 AB7210 '
            'path; wrapper+10h readback equals independent int64 expected. No standalone call '
            'or actual source-call entry/exit observation.',
        'control-stream-static-v1/streamSetPosition.json':common+
            'Known stream table141595D00/slot4 B52DD0 and source identity retained. Stream+58h '
            'and embedded counters change together as independently expected; queue cleanup, '
            'locks and per-track audio reset remain static-only internal behavior evidence.',
        'control-embedded-static-v2/sourceReset.json':common+
            'Embedded source stream+74190h/table141595860/slot4 B3F120, int64+18h actual '
            'readback equals requested sample position. No per-track audio-reset observation.',
        'control-embedded-static-v2/positionReset.json':common+
            'Embedded position source stream+E8490h/table141595A48/slot4 B455B0, int64+8 '
            'actual readback equals expected. Internal+A0h clearing not directly observed.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_notification_static(db, output):
    replay=json.loads((BATCH/'notification-replay-v2/report.json').read_bytes())
    assert replay['status']=='passed_seek_notification_static_boundaries_callbacks_unobserved'
    assert all(row['passed'] for row in replay['checks']) and replay['notification_callbacks_verified'] is False
    common=('STATIC build131585 notification-static-v3, notification-static-v2, '
            'notification-event-fields-v1 and notification-replay-v2 (185 checks/17 whole '
            'functions). Original bytes, numeric Capstone branch/data targets and RTTI '
            'checked independently. No new host calls or actual listener entry/exit, '
            'repaint-completion/audio proof. UI update methods are MUTATING, never read probes. ')
    facts={
        'notification-static-v3/seekBody.json':common+
            'CORRECTION to earlier op256 terminology: typed40B event table14158F898, '
            'COL1415F7A78 -> TD1418AEA90, double+18h seconds and WORD+20h=0100h. '
            'A7AE30 separately tests BYTE+21h as a flag. Literal256 is not proof of an opcode. '
            'B9511F zeros R8D before D9B120, requesting synchronous dispatch.',
        'notification-static-v3/notifyNested.json':common+
            'Effective ignored-return(source*,owned event*,uint8 async), RCX/RDX/R8B. '
            'D9A550 constructs owned path. Invalid-path branch destroys event with flags1; '
            'otherwise transfers path/event to D99CE0 with original async byte. '
            'A valid receiver or changed playback cache alone does not prove path/listener delivery.',
        'notification-static-v3/dispatchOperation.json':common+
            'Effective ignored-return(owned path*,owned event*,uint8 async). async0 visits '
            'three lists14191DB58/14191DB40/14191DB88; each callback slot1 gets '
            '(listener*,owning path copy*,borrowed same event*) inRCX/RDX/R8. '
            'Event destruction follows all synchronous callbacks. async!=0 takes separate '
            'message scheduling path. Current seek actual listener identities/delivery unobserved.',
        'notification-static-v3/eventConsumer_140ccdda0.json':common+
            'CORRECT entryCCDDA0..CCDED2 from independent runtime-function/unwind root. '
            'Inherited CCDC30..CCDF75 merge was wrong and hid this branch in pseudocode; '
            'notification-boundaries-v1 retains old comments/type/bytes and five roots. '
            'Effective ignored-return(component*,borrowed event*) RCX/RDX; '
            'seek TD1418AEA90 RTTI success tail-jumpsCCDA90 with original component.',
        'notification-static-v2/consumerUpdateCCDA90.json':common+
            'Reads component+138h Playback* viaAB7910, resolves Project/TimeAxis, '
            'updates time/tempo/meter display cache at+1FA0h/+1FA8h/+1FC0h and '
            'calls108D080 repaint request. This is static update-path evidence; '
            'displayed pixels, actual callback execution and time-cache runtime values unobserved.',
        'notification-static-v2/consumerUpdateC67040.json':common+
            'Reads playback head via owner+100h -> embedded+E8h, converts seconds through '
            'C07E30, conditionally changes cursor-component visibility/bounds at this+20A0h '
            'and refreshes dependent views. Chained unwind regions belong to same function; '
            'do not split every pdata entry into a new function.',
        'notification-static-v2/consumerUpdateCFAEF0.json':common+
            'Reads owner playback head and TimeAxis; conditionally changes cursor-component '
            'visibility/bounds at this+1B10h and refreshes dependent views. '
            'No standalone invocation or new actual cursor-position observation.',
        'notification-event-fields-v1/seekScrollConsumer.json':common+
            'Effective ignored-return(editor*,borrowed seekEvent*,view*) RCX/RDX/R8. '
            'A7AE4F saves eventRDX inRBP; A7AF75 tests BYTE[RBP+21h] independently. '
            'If true, stores blick position at editor+2778h and schedules a view update. '
            'This disproves treating WORD+20h literal0100h as established opcode256; '
            'byte+20h meaning and complete event flag semantics remain unproved.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_notification_live(db, output):
    live=json.loads((BATCH/'notification-seek-live-v1/report.json').read_bytes())
    replay=json.loads((BATCH/'notification-seek-replay-v1/report.json').read_bytes())
    reads=json.loads((BATCH/'notification-read-replay-v1/report.json').read_bytes())
    assert live['status']=='passed_seek_consumer_state_live_callbacks_unobserved'
    assert live['restored'] and live['pending_remote_completion'] is False and len(live['steps'])==7
    assert replay['status']=='passed_seek_consumer_state_raw_replay_callbacks_unobserved'
    assert reads['status']=='passed_seek_observer_raw_read_gate'
    assert all(row['passed'] for row in replay['checks']+reads['checks'])
    assert replay['callback_entry_exit_verified'] is False and replay['paint_verified'] is False
    common=('SCOPED INDIRECT LIVE build131585 notification-read-live-v1 (3 native rounds), '
            'notification-read-replay-v1 (391 checks), notification-seek-live-v1 (7 terminal '
            'load/run/unload rounds) and notification-seek-replay-v1 (746 independent raw checks). '
            '26 whole function/table/COL ranges equal original bytes. Actual GUI registry lists '
            'contain1/2/1 stable receivers; firstCOL offset40h completes to SDK document; '
            'late UI COL offset278h and panel+138h point to same Playback. Five actual exported '
            'C seeks cover4.25/equal/explicit8.5/reject-1/restore0; full captured model/history '
            'and raw observer cache restore. No hooks, standalone UI-update calls or raw model writes. '
            'Consumer state observed; callback entry/exit and painting completion UNOBSERVED. ')
    facts={
        'notification-static-v3/seekBody.json':common+
            'Document+2778h becomes7996800000/15993600000 blicks from independent file160BPM '
            'integration; display clock deltas4250/8500ms match requests. Explicit-session '
            'snapshot observes both effects while session remains active, before finish. '
            'Equal and rejection preserve values. Not full observer/audio/playback parity.',
        'notification-static-v3/dispatchOperation.json':common+
            'Actual snapshots establish registered listener identity and downstream state, '
            'not per-listener entry/exit or whether all intermediate static branches executed. '
            'Ownership/path and synchronous order remain instruction evidence, not new traces.',
        'notification-static-v3/eventConsumer_140a80b10.json':common+
            'Actual first receiver=SDK document+40h/table14158DC40/callbackA80B10. '
            'Document last-seek blick agrees with requested head/file tempo after C seek. '
            'No direct A80B10 entry/exit or per-view loop iteration observation.',
        'notification-static-v3/eventConsumer_140dab1f0.json':common+
            'Actual late UI table1415B6E78/callbackDAB1F0, receiver+50h panel nonNULL. '
            'Panel+138h same Playback; raw56B time/tempo/meter cache readbacks match file '
            'and requested millisecond differences. Direct callback entry/exit remains unobserved.',
        'notification-static-v2/consumerUpdateCCDA90.json':common+
            'Actual panel cache raw clock increments4250ms/8500ms, tempo160BPM and4/4 meter '
            'match saved file; absolute epoch and opaque padding meaning not asserted. '
            'Full56B cache returns byte-for-byte to baseline. Cache effects do not prove pixels '
            'or direct entry into this updater; never invoke this mutating function as a read probe.',
        'notification-event-fields-v1/seekScrollConsumer.json':common+
            'Actual document+2778h int64 becomes7996800000 at4.25s and15993600000 at8.5s, '
            'matching independent rational file-tempo math; equal/rejected unchanged, restore0. '
            'Static eventBYTE+21h condition and this field store are consistent with observed '
            'consumer effects. No direct entry, per-view iteration or complete event-flag semantics.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_transport_dependencies(db, output):
    replay=json.loads((BATCH/'transport-static-replay-v1/report.json').read_bytes())
    reads=json.loads((BATCH/'transport-read-replay-v1/report.json').read_bytes())
    assert replay['status']=='passed_transport_static_readonly_red_gate_consumers_unfixed'
    assert reads['status']=='passed_transport_dependency_raw_read_gate'
    assert all(row['passed'] for row in replay['checks']+reads['checks'])
    common=('STATIC + READONLY LIVE build131585 transport-dependencies-static-v1/v3, '
            'transport-static-replay-v1 (98 checks), transport-read-live-v1 (3 terminal '
            'native rounds/29 loaded ranges), transport-read-replay-v1 (427 independent checks). '
            'Current source48000/output44100, block441/channels2, layout selector20000011h, '
            'wrapperNULL, loop/pauseBehavior0, state4; root chain Playback->SDK document. '
            'No host play/pause/root/wrapper/stream-control method execution. '
            'Current production C play/pause UNFIXED: own-child mapped-stub red '
            'control-boundaries-before-v2 preserves9 failures,0 casts,5 bad receivers. ')
    facts={
        'static-v1/PLAYBACK_PLAY_NATIVE.json':common+
            'Effective ignored-return(Playback*,uint8 mode), RCX/DL, official supplies0. '
            'Reads/writes through int32+B8h. Root D9A920 then ParentObject->TD1418C78F0, '
            'root+2718h Project* and root+22F8h selector. Paused path stream.slot9; existing wrapper '
            'reuse if channels match, else alloc488B/ctorE6BCA0, ratioE6BC20, slot1 '
            'E5EE60 with EDX=+B0h and XMM2=double+B4h. Current live inputs require '
            'new-wrapper resampling; not proof of executing that branch. No added SDK history.',
        'static-v1/PLAYBACK_PAUSE_NATIVE.json':common+
            'Effective ignored-return(Playback*). byte+95h0 tail-callsAB7260; '
            'state4 no-op. Active stop-to-start fallback stops stream.slot10 and sets '
            'sample position from start+60h, then posts status/head typed events. '
            'Nonzero95h active path instead caches current head and stops stream. '
            'No play(mode1) equivalence or pending/audio-lifetime proof.',
        'transport-dependencies-static-v1/nativeRootLookup.json':common+
            'Effective borrowed root*(input*) inRCX/RAX; repeatedly follows pointer+28h '
            'untilNULL, then returns current. Unbounded/cyclic or unreadable chain unsafe; '
            'current native snapshots confirm only this two-object chain, not function execution.',
        'transport-dependencies-static-v1/audioWrapperCtor.json':common+
            'Effective wrapper*(memory*,source*,uint8 mode,int32 channels) '
            'RCX/RDX/R8B/R9D ->RAX. Caller alloc488B, table1415B7E70, source+8, '
            'ratio+18h=1 and channel count+1C8h. Initialization/ownership side effects; '
            'current wrapperNULL does not prove allocation, ownership transfer or destructor.',
        'transport-dependencies-static-v1/audioWrapperPrepare.json':common+
            'Effective ignored-return(wrapper*,double ratio), RCX/XMM1. E6BC32 saves '
            'XMM1 inXMM6; lock+190h then max(ratio,0) store+18h. Actual caller sets '
            'ratio=stream.int32+14h / Playback.int32+B4h, currently48000/44100. '
            'Not a unary function or harmless read. No live invocation.',
        'transport-dependencies-static-v3/audioWrapperInit.json':common+
            'CORRECTION to inherited decompiler arity: effective ignored-return(wrapper*, '
            'int32 frames,double rate), RCX/EDX/XMM2. E5EE79 saves inputXMM2 inXMM6; '
            'E5EEE5 multiplies ratio+18h by it into downstream source.slot1 XMM2. '
            'Frames similarly scale/round and allocate channel buffers. Current441 frames '
            'and44100 output imply a distinct source preparation domain, not equal-rate assumption.',
        'transport-dependencies-static-v3/streamSuspend.json':common+
            'Bounded table141595D00 slot9=746770. Writes byte+2Ch1, reads incomingEDX '
            'into int32+28h/+741A0h. Caller EDX meaning is unresolved; do not infer unary '
            'signature or admit a standalone call from the historical streamSuspend label.',
        'transport-dependencies-static-v3/streamStop.json':common+
            'Bounded table141595D00 slot10=746700. Reads old byte+2Dh toAL then sets it1; '
            'playback callers ignore result. Mutating control request, not getter. '
            'Read-only address identity does not prove asynchronous stop completion.',
        'transport-dependencies-static-v3/streamResume.json':common+
            'Bounded table141595D00 slot11=B52D50. Locks+78h, if+2Dh sets+2Eh1, '
            'clears+2Dh, callsB51F90 queue drain, unlocks. Effective receiverRCX and ignored '
            'return at caller; lifetime/queue/concurrent worker behavior unproved.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,160) for path,fact in facts.items()})


def annotate_control_repair(db, output):
    """Mark the isolated production repair; never promote it to LIVE."""
    replay=json.loads((BATCH/'control-boundaries-after-v6/report.json').read_bytes())
    assert replay['status']=='passed' and replay['exit_code']==0
    import hashlib
    for row in replay['sources']:
        assert hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    common=('STATIC + ISOLATED C++ CONSUMER REPAIR build131585; evidence '
            'control-implementation-static-v1, control-audio-init-static-v1, '
            'control-boundaries-after-v6 (472 checks,3 original-byte no-op cases). '
            'Native active control/audio remains runtime-unverified; test stubs are not live ABI proof. ')
    facts={
        'control-implementation-static-v1/playCore.json':common+
            'Public C delegates to typed GUI owner: adjusted Playback, BC span, branch/root cycle '
            'and stream/sample/wrapper admission; preserved NULL-stream no-op confirmed using '
            'original core bytes in child. Direct SvHostPlaybackPlayFn(RCX,DL0), native owns '
            'wrapper/rate/init/events. Shared SessionFinish only for active operations; no model '
            'newUndoRecord. Real creation/reuse/disposal/resampling/notifications not executed.',
        'control-implementation-static-v1/pauseCore.json':common+
            'Typed GUI owner preserves state4 no-op for both flag95h values, confirmed with '
            'original AB7370 plus AB7260 child bytes. Active flag0 stop-to-start and nonzero '
            'cache-head branches have isolated dependency admission and session/first-error tests; '
            'native pause ignored-return RCX only. No live active pause or audio-stop proof.',
        'control-implementation-static-v1/pauseFallback.json':common+
            'State4 early return has original-byte child proof. Active branch calls stream.slot10 '
            'if present, then unconditionally needs stream.int32+14h and sample.slot4 for '
            'CVTTSD2SI(startHead*rate), before cache/state and two synchronous typed events. '
            'NULL stream is not valid for this active fallback; typed C owner rejects before session.',
        'control-audio-init-static-v1/sampleInit.json':common+
            'Three instructions load RCX=[RCX+8], load vtable, tail-JMP slot1. Incoming '
            'EDX frames and XMM2 rate survive; inherited unary decompiler type is incomplete. '
            'New-wrapper admission validates sample source identity and downstream init method; '
            'this is not permission for standalone init or a live init execution claim.',
        'control-audio-init-static-v1/streamInit.json':common+
            'Table141595D00 slot1 B52C20 calls embedded+74190h and+E8490h slot1, reads '
            'source context[this+8]+1D8h, prepares queues and tail-resumes stream.slot11. '
            'Admission validates known spans/methods/context before official play. Full '
            'queue/container invariants and concurrent audio lifetimes remain outside isolated proof.',
        'static-v1/PLAYBACK_HEAD_NATIVE.json':common+
            'Getter and transport now share layout private read-only dependency admission, '
            'preserving override/NULL-stream/eager rate/state4 order. Concrete sample.slot5 '
            'AB7200 additionally requires readable24B for int64+10h; guard-page case rejects. '
            'Existing11 original head-byte child cases still pass; no new playing live read proof.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,150) for path,fact in facts.items()})


def annotate_control_override_repair(db, output):
    import hashlib
    red=json.loads((BATCH/'control-boundaries-after-v7/report.json').read_bytes())
    green=json.loads((BATCH/'control-boundaries-after-v8/report.json').read_bytes())
    assert red['exit_code']==1 and red['status']=='failed_boundary_expectations'
    assert green['exit_code']==0 and green['status']=='passed'
    for row in green['sources']:
        assert hashlib.sha256((ROOT/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
    common=('CORRECTION/ISOLATED REPAIR build131585 control-boundaries-after-v7/v8: '
            'v7 retained two failed assertions: active play with incoming override1 and '
            'nonexecutable sample.slot5 incorrectly reached the stub core/session. '
            'v8 rejects before session/native entry,479 assertions pass incl3 original-byte no-ops. '
            'No new real-host control/audio proof; first build artifacts are superseded. ')
    facts={
        'control-implementation-static-v1/playCore.json':common+
            'Active/non4 branch AB6F58 clears byte+78h before final AB7910 call. '
            'Preflight must validate sample getter regardless of the incoming override flag. '
            'State4 path retains ordinary override/paused head admission. Shared layout '
            'sample-getter guard owns slot5 executable and concrete AB7200 int64+10h span.',
        'static-v1/PLAYBACK_HEAD_NATIVE.json':common+
            'Read getter itself still honors incoming override. Active play has different '
            'preconditions because the caller clears override before entering this getter. '
            'Do not reuse incoming-state head admission when the caller changes that state.'
    }
    return append_notes(db,output,batch=BATCH,facts={path:textwrap.fill(fact,150) for path,fact in facts.items()})
