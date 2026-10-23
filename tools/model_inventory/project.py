"""Build131585 Project/Track/Mixer/Playback models, offline evidence only.

Offsets describe observed fields, not a complete allocation declaration.
An owned Var result owns its wrapper/value, not necessarily the raw model.
"""

_H = 'sdk/backend/live/sv_layout.h'
_R = 'captures/revalidation-20261020/remaining-catalogue/static-v1/functions/'
_N = 'captures/revalidation-20261020/nested-bindings/static-v1/functions/'
_O = 'captures/revalidation-20261018/object-creation-v1/'
_P = 'captures/revalidation-20261018/playback-v1/'
_F = 'captures/revalidation-20261018/fx-sdk-v1/'
_ROOT = 'captures/revalidation-20261018/root-reads-v1/static-v1/'
_NAV = 'captures/revalidation-20261018/navigation-v1/static-v2/'
_S = 'captures/revalidation-20261018/mixer-setters-v1/static-v1/'
_E = 'captures/revalidation-20261023/model-reconstruction/project-v1/evidence.json'
_NEW = 'captures/model-inventory-20261023/functions/'
_L = 'captures/revalidation-20261020/layout-remainder/static-v1/functions/'


def _field(name, offset, type_, ownership, evidence, symbol=None):
    result = dict(name=name, offset=offset, type=type_, ownership=ownership,
                  evidence=[evidence])
    if symbol:
        result['layout_symbol'] = symbol
    return result


def _model(id_, identity, fields, relationships, lifetime, evidence, unresolved=(), kind='native_class'):
    return dict(id=id_, kind=kind, native_identity=identity, fields=fields,
                relationships=[dict(target=t, relation=r, evidence=[e]) for t, r, e in relationships],
                lifetime=dict(construct=lifetime[0], retain=lifetime[1], release=lifetime[2],
                              invalidation=lifetime[3], evidence=evidence),
                evidence=evidence, unresolved=list(unresolved))


MODELS = [
    _model('Project', 'RTTI .?AVPH1P4Ui@@; TD0x1418C6A80; primary vt0x14158D768', [
        _field('script_data', 0x40, 'ScriptDataStore', 'owned metadata slot in yuUM... base', _N+'getScriptData_body.json'),
        _field('undo_manager', 0x38, 'UndoManager*', 'borrowed; Document owns storage', _H+':1821', 'SV_PROJECT_FIELD_UNDO_MANAGER'),
        _field('time_axis', 0x48, 'TimeAxis', 'embedded', _H+':2388', 'SV_PROJECT_FIELD_TIMEAXIS'),
        _field('library', 0xB0, 'ProjectLibraryArray', 'owned NoteGroup pointer array', _O+'c-getters-static-v2/libraryGroupBody.json'),
        _field('tracks', 0xC0, 'ProjectTrackArray', 'owned Track pointer array', _NAV+'track.json', 'SV_PROJECT_FIELD_TRACK_ARRAY'),
        _field('track_count', 0xCC, 'int32', 'scalar', _NAV+'trackCount.json', 'SV_PROJECT_FIELD_TRACK_COUNT'),
        _field('aux_text_state_D0',0xD0,'ProjectTextState','embedded; destroyed through70AAF0',_NEW+'0x14070aaf0.json'),
        _field('aux_nested_128',0x128,'ProjectAuxiliaryState','embedded; weak target destruction709990',_NEW+'0x14070a900.json'),
        _field('aux_owned_168',0x168,'polymorphic object pointer','owned; virtual deleting destructor',_NEW+'0x14070a900.json'),
        _field('flag170',0x170,'uint8; default constructor1','scalar; meaning unresolved',_NEW+'0x140bf0830.json'),
        _field('file_name', 0x178, 'JuceString', 'reference-counted text', _ROOT+'fileName.json', 'SV_PROJECT_FIELD_FILE_NAME'),
        _field('aux_string_180',0x180,'JuceString','owned reference-counted text; semantic meaning unresolved',_NEW+'0x14070a900.json'),
    ], [('Document','borrowed Project pointer at Document+0x2718',_ROOT+'projectRoot.json'),
        ('ScriptableNestedObject','yuUM... base at+0; raw RTTI hierarchy',_E),
        ('TimeAxis','embeds',_NAV+'axis.json'), ('Track','owns collection',_NAV+'track.json'),
        ('NoteGroup','owns library collection',_O+'c-getters-static-v2/libraryGroupBody.json'),
        ('UndoManager','forwards perform/newUndoRecord',_H+':1811')],
        ['BF0830 default ctor; BF0B80 deep copy ctor; both callD9AC20 base and initialize embedded state; default creates one Track and tempo120/meter4/4','raw Project is borrowed; wrapper retains its own owner',
         '70A900 destroys owned strings/pointers/metadata, Track/library collections and TimeAxis, then D9AAA0 base;70AA30 optional deallocates', 'document replacement/deletion'],
        [_ROOT+'projectRoot.json', _ROOT+'durationCore.json',_NEW+'0x14070a900.json',_NEW+'0x14070aa30.json',_E],
        ['Project allocation size not established from constructor access extent.',
         'Auxiliary subobject field semantics, base registration and project-copy variant behavior need continued reconstruction.']),
    _model('Track', 'RTTI .?AVowjtM@@; TD0x1418AF0D8; primary vt0x14159D918; clone allocation1568 bytes', [
        _field('script_data',0x30,'ScriptDataStore','owned slot',_O+'destructors-static-v1/track_dtor.json'),
        _field('name',0x38,'JuceString','reference-counted text',_O+'constructors-static-v1/track_ctor.json','SV_TRACK_FIELD_NAME'),
        _field('display_color',0x40,'uint32 packed color','scalar',_R+'Track_getDisplayColor_body.json'),
        _field('display_order',0x44,'int32 (environment index-base added by getter)','scalar',_R+'Track_getDisplayOrder_body.json'),
        _field('bounced',0x48,'uint8 boolean','scalar; setter officially nonundoable',_S+'bouncedBody.json','SV_TRACK_FIELD_BOUNCED'),
        _field('mixer',0x50,'TrackMixer','embedded; parent set to Track',_O+'constructors-static-v1/track_ctor.json','SV_TRACK_FIELD_MIXER'),
        _field('main_group',0x120,'NoteGroup','embedded',_O+'constructors-static-v1/track_ctor.json'),
        _field('main_reference',0x3F0,'NoteGroupReference','embedded; target main_group',_O+'constructors-static-v1/track_ctor.json','SV_TRACK_FIELD_MAIN_REF'),
        _field('extra_references',0x608,'TrackReferenceArray','owned collection',_O+'destructors-static-v1/track_dtor.json','SV_TRACK_FIELD_REF_ARRAY'),
        _field('extra_reference_count',0x614,'int32','scalar; getNumGroups adds1',_NAV+'refCount.json','SV_TRACK_FIELD_REF_COUNT'),
        _field('unfinished_edits',0x618,'int32','scalar',_H+':1045','SV_TRACK_FIELD_UNFINISHED_EDITS'),
        _field('flag61C',0x61C,'uint8','scalar; constructor0; semantic meaning unresolved',_O+'constructors-static-v1/track_ctor.json'),
    ], [('ScriptableNestedObject','tQm... base at+0; raw RTTI hierarchy',_E),
        ('TrackMixer','embeds at+0x50',_O+'constructors-static-v1/track_ctor.json'),
        ('NoteGroup','embeds main at+0x120',_O+'constructors-static-v1/track_ctor.json'),
        ('NoteGroupReference','embeds main and owns extras',_O+'constructors-static-v1/track_ctor.json'),
        ('Project','collection owner; parent virtual dispatch',_NAV+'track.json')],
        ['C12050 initializes; C12250 copy constructor; clone allocates1568',
         'native wrapper owner retains detached model until transfer/discard',
         '76E060 destroys extras/main-ref/main-group/mixer/name/metadata; scalar deleting destructor frees allocation',
         'removeTrack/history replacement may destroy and reconstruct Track; raw addresses not generation tokens'],
        [_O+'constructors-static-v1/track_ctor.json',_O+'destructors-static-v1/track_dtor.json',_R+'Track_clone_body.json',_E],
        ['Exact inherited base field meanings at+8..+0x28 require base-model reconstruction.',
         'Copy constructor full transitive lifetime graph and display-color parsing bounds not exhaustively recorded.']),
    _model('TrackMixer','RTTI .?AVMMA46GeUC9@@; TD0x1418B6660; embedded Track+0x50; snapshot allocation208 bytes',[
        _field('script_data',0x30,'ScriptDataStore','owned metadata slot',_N+'getScriptData_body.json'),
        _field('gain_decibel',0x38,'double','scalar',_S+'gainBody.json','SV_MIXER_FIELD_GAIN'),
        _field('pan',0x40,'double','scalar',_S+'panBody.json','SV_MIXER_FIELD_PAN'),
        _field('muted',0x48,'uint8 boolean','scalar',_S+'muteBody.json','SV_MIXER_FIELD_MUTED'),
        _field('solo',0x49,'uint8 boolean','scalar',_S+'soloBody.json','SV_MIXER_FIELD_SOLO'),
        _field('flag4A',0x4A,'uint8; ctor initializes1; copied with state','scalar; semantic meaning unresolved',_NEW+'0x140c0e8d0.json'),
        _field('preset',0x50,'JuceString','owned reference-counted text; assignment retain/exchange/release',_NEW+'0x140c0be50.json'),
        _field('fx',0x58,'FxParameters','embedded',_F+'static-v1/fx_body.json'),
        _field('undo_snapshot',0xC8,'TrackMixer*','owned208-byte snapshot; prepare replaces, commit clears/deletes',_H+':1373','SV_MIXER_FIELD_UNDO_STATE'),
    ], [('Track','embedded subobject parent',_O+'constructors-static-v1/track_ctor.json'),
        ('ScriptableNestedObject','tQm... base at+0; raw RTTI hierarchy',_E),
        ('FxParameters','embeds at+0x58',_F+'static-v1/fx_body.json'),
        ('MixerUndoAction','commit creates488-byte undo action',_H+':1361')],
        ['C0E8D0 constructs embedded Mixer; C0BE50 copies scalar/FX state',
         'raw embedded pointer borrowed from Track; wrapper weak target invalidated by base destruction',
         '76DC30 deletes+C8 snapshot, releases preset+50/metadata+30, ends in709990 weak-target invalidation',
         'Track deletion/replacement; snapshot lifetime ends on commit'],
        [_O+'constructors-static-v1/track_ctor.json',_NEW+'0x140c0e8d0.json',_NEW+'0x14076dc30.json',_NEW+'0x140c0be50.json',_S+'gainBody.json',_F+'static-v1/fx_body.json',_E],
        ['Ctor initializes inherited slots+8..+28 zero; exact base meanings delegated to shared base model.',
         'Flag+4A semantic meaning unresolved; complete snapshot constructor/commit action ownership still to analyze.']),
    _model('PlaybackControl','RTTI .?AVmpMrtjD49ThVl@@; TD0x1418AE9E0; embedded Document+0xE8',[
        _field('observer_state',0x38,'PlaybackObserverState','embedded; F50A90 destroys registration/shared control block',_NEW+'0x140f50a90.json'),
        _field('start_head',0x60,'double seconds','scalar',_P+'static-v1/seekBody.json','SV_PLAYBACK_FIELD_START_HEAD'),
        _field('paused_head',0x68,'double seconds','scalar',_P+'static-v1/seekBody.json','SV_PLAYBACK_FIELD_PAUSED_HEAD'),
        _field('override_head',0x70,'double seconds','scalar',_P+'static-v1/PLAYBACK_HEAD_NATIVE.json','SV_PLAYBACK_FIELD_OVERRIDE_HEAD'),
        _field('head_override',0x78,'uint8 boolean','scalar',_P+'static-v1/PLAYBACK_HEAD_NATIVE.json','SV_PLAYBACK_FIELD_HEAD_OVERRIDE'),
        _field('loop_start',0x80,'int64 blick','scalar',_R+'PlaybackControl_loop_body.json','SV_PLAYBACK_FIELD_LOOP_START'),
        _field('loop_end',0x88,'int64 blick','scalar; at least loop_start+QUARTER',_R+'PlaybackControl_loop_body.json'),
        _field('status',0x90,'int32;0 playing,3 looping,otherwise stopped','scalar',_P+'static-v1/getStatusBody.json','SV_PLAYBACK_FIELD_STATUS'),
        _field('loop_enabled',0x94,'uint8 boolean','scalar',_R+'PlaybackControl_loop_body.json','SV_PLAYBACK_FIELD_LOOP_ENABLED'),
        _field('pause_behavior',0x95,'uint8 mode','scalar',_H+':3069','SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR'),
        _field('stream',0x98,'AudioOutputStream*','borrowed runtime dependency; ownership not fully reconstructed',_P+'static-v1/PLAYBACK_HEAD_NATIVE.json','SV_PLAYBACK_FIELD_STREAM'),
        _field('sample_interface',0xA0,'SamplePositionInterface*','owned; Playback destructor invokes virtual deleting destructor',_NEW+'0x140722580.json','SV_PLAYBACK_FIELD_SAMPLE_INTERFACE'),
        _field('audio_wrapper',0xA8,'polymorphic audio wrapper*','owned; Playback destructor invokes virtual deleting destructor',_NEW+'0x140722580.json','SV_PLAYBACK_FIELD_AUDIO_WRAPPER'),
        _field('output_block_size',0xB0,'int32','scalar',_H+':3072','SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE'),
        _field('output_rate',0xB4,'int32 sample rate; MOVD then CVTDQ2PD','scalar',_P+'control-implementation-static-v1/playCore.json','SV_PLAYBACK_FIELD_OUTPUT_RATE'),
        _field('output_channels',0xB8,'int32','scalar',_H+':3074','SV_PLAYBACK_FIELD_OUTPUT_CHANNELS'),
    ], [('Document','embedded at+0xE8',_ROOT+'playbackRoot.json'),
        ('NestedObject','DnV.../r7... base at+0; extra RTTI bases at+0x30/+0x38',_E),
        ('PlaybackOperation','constructs32-byte operation objects for notification',_R+'PlaybackControl_loop_body.json'),
        ('TimeAxis','converts loop seconds to blick through env Document Project',_R+'PlaybackControl_loop_body.json')],
        ['AB7810 constructor; also inlined in Document A89620 at+E8. status4,loop0,pauseBehavior1,heads0,stream/interface/wrapperNULL,block512,rate44100,channels2','raw pointer borrowed with Document',
         '722580 deletes+A8/+A0, destroys embedded+38 throughF50A90, base709990 and optionally frees','Document replacement, audio stream/interface replacement'],
        [_ROOT+'playbackRoot.json',_P+'static-v1/PLAYBACK_HEAD_NATIVE.json',_NEW+'0x140722580.json',_E],
        ['Exact stream ownership and embedded observer+38 scheduler/controlblock identity unresolved.',
         '0x94/0xA8 are read access spans, never allocation sizes.']),
]

# Domain containers have observed Array storage, not inferred std::vector
# padding. The count/capacity are int32 and elements are8-byte pointers.
for _id,_element,_ev in (
    ('ProjectTrackArray','Track*',_NAV+'track.json'),
    ('ProjectLibraryArray','NoteGroup*',_O+'c-getters-static-v2/libraryGroupBody.json'),
    ('TrackReferenceArray','NoteGroupReference*',_NAV+'refCount.json'),
):
    MODELS.append(_model(_id,'JUCE-style pointer Array header; element stride8',[
        _field('data',0,'pointer to '+_element,'owned storage; element deletion governed by host owner',_ev),
        _field('capacity',8,'int32','scalar; insertion grows storage',_NEW+'0x140bf0200.json' if _id=='ProjectLibraryArray' else _NEW+'0x140c08820.json' if _id=='TrackReferenceArray' else _H+':2404'),
        _field('count',12,'int32','scalar',_ev),
    ],[],['initialized empty by containing owner','no standalone refcount',
          'owner frees storage and owned elements through class-specific deletion path','owner deletion or container reallocation'],
          [_ev],['Full insertion/removal allocation growth, exception rollback and element ownership transfer require core analysis.'],kind='container'))

MODELS.extend([
    _model('Document','host Document; Project slot+0x2718 and embedded Playback+0xE8; exact RTTI unresolved',[
        _field('undo_storage',0x58,'UndoManager','embedded',_H+':1839','SV_DOC_FIELD_UNDO_STORAGE'),
        _field('playback',0xE8,'PlaybackControl','embedded',_ROOT+'playbackRoot.json','SV_DOC_FIELD_PLAYBACK'),
        _field('project',0x2718,'Project*','document-owned pointer; constructor/destructor chain unresolved',_ROOT+'projectRoot.json','SV_DOC_FIELD_PROJECT'),
        _field('saved_transaction_stamp',0x2770,'int64 timestamp token','scalar',_H+':1851','SV_DOC_FIELD_SAVED_TRANSACTION_STAMP'),
        _field('last_seek_blick',0x2778,'int64 blick','scalar',_H+':3258','SV_DOC_FIELD_LAST_SEEK_BLICK'),
    ], [('Project','owns through pointer slot',_ROOT+'projectRoot.json'),('PlaybackControl','embeds',_ROOT+'playbackRoot.json'),
        ('UndoManager','embeds; Project borrows pointer',_H+':1839')],
        ['A89620 constructor initializes base, embedded UndoManager+58 and inlined Playback+E8; full remaining document model not reconstructed','borrowed by session environment','not reconstructed','project replacement/document closure'],
        [_ROOT+'projectRoot.json',_ROOT+'playbackRoot.json',_NEW+'0x140a89620.json'],['Complete Document destructor, all embedded models and allocation size remain unresolved.']),
    _model('UndoManager','Project+0x38 borrowed pointer to Document+0x58 embedded storage; native perform F48F30',[
        _field('transactions',0x50,'pointer to UndoTransaction* array','owned collection',_H+':1840','SV_UNDO_FIELD_TRANSACTIONS'),
        _field('transaction_capacity',0x58,'int32','scalar',_H+':1840'),
        _field('transaction_count',0x5C,'int32','scalar',_H+':1841','SV_UNDO_FIELD_TRANSACTION_COUNT'),
        _field('cursor',0x84,'int32','scalar',_H+':1842','SV_UNDO_FIELD_CURSOR'),
        _field('next_transaction',0x88,'uint8 boolean','scalar',_H+':1849','SV_UNDO_FIELD_NEXT_TRANSACTION'),
        _field('inside_undo_redo',0x89,'uint8 boolean','scalar; saved/restored by undo/redo',_H+':1822'),
    ], [('UndoTransaction','owns array of transaction records',_H+':1830'),('Document','embedded owner',_H+':1839')],
        ['constructor not reconstructed','raw borrowed; no independent SDK retain','Document disposal/history clear disposes transactions; full dtor unresolved','document closure/history replacement'],
        [_H+':1819',_H+':1830'],['Full perform/clear/constructor/destructor action ownership and rollback remain to reconstruct.']),
    _model('UndoTransaction','32-byte record allocated by F48F30; stamp at+0x18',[
        _field('stamp',0x18,'int64 milliseconds timestamp token','scalar; not Track pointer or UUID',_H+':1850','SV_UNDO_TRANSACTION_FIELD_STAMP'),
    ],[],['F48F30 allocates32 bytes','owned by UndoManager','history destruction; exact core unresolved','history clear/branch replacement'],
        [_H+':1830'],['Fields0..0x17 and action collection implementation not reconstructed.']),
    _model('MixerUndoAction','488-byte history action; vtable0x14159DE38',[
        _field('new_mixer',0x48,'TrackMixer snapshot','embedded208-byte copy',_H+':1361'),
        _field('old_mixer',0x118,'TrackMixer snapshot','embedded208-byte copy',_H+':1361'),
    ], [('TrackMixer','retains old/new copied state; target identity not reconstructed',_H+':1361')],
        ['Mixer commit C11B30 builds488-byte action','UndoManager owns transferred action','native action destructor unresolved','history clear/branch replacement'],
        [_H+':1361'],['Action target wrapper/reference fields and destructor body need direct analysis.']),
    _model('FxParameters','embedded native FX state at TrackMixer+0x58; builder0x140C56AA0; getters convert float32 to double',[
        *[_field(n,o,t,'scalar',_F+'static-v1/fx_builder.json') for n,o,t in (
            ('room.enabled',0,'uint8 boolean'),('room.positionX',4,'float32'),('room.positionY',8,'float32'),
            ('room.size',12,'float32'),('room.reflectionGain',16,'float32'),('eq.enabled',20,'uint8 boolean'),
            ('eq.lowShelf.freq',24,'float32'),('eq.lowShelf.gain',28,'float32'),
            ('compressor.enabled',72,'uint8 boolean'),('compressor.attack',76,'float32'),
            ('compressor.ratio',80,'float32'),('compressor.threshold',84,'float32'),
            ('reverb.type',88,'int32 enum0 clean,1 hall,2 room'),('reverb.enabled',92,'uint8 boolean'),
            ('reverb.preDelay',96,'float32'),('reverb.decay',100,'float32'),('reverb.dryWetRatio',104,'float32'))],
        _field('eq.lowShelf.internal32',32,'float32 bits','scalar; constructor initializes bits1060487823 (0.7099999785423279); getter does not expose this field',_NEW+'0x140c0e8d0.json'),
        _field('eq.filters',36,'FxFilter[3]; stride12','embedded',_F+'static-v1/fx_builder.json'),
    ], [('TrackMixer','embedded owner',_F+'static-v1/fx_body.json'),('FxFilter','three embedded filters',_F+'static-v1/fx_builder.json'),
        ('DynamicObject','getter creates independent tree; setter accepts differently keyed tree',_F+'static-v1/fx_builder.json')],
        ['Mixer ctor initializes; full initialization not reconstructed','plain copied state; getter tree independently reference-counted',
         'embedded; no per-leaf owners','Mixer lifetime; getter result independent after copying'],
        [_F+'static-v1/fx_builder.json',_F+'static-v2/fx_filter.json'],
        ['Native aggregate allocation/extent not inferred from last accessed leaf108.',
         'Internal field32 semantic purpose and any unobserved tail unspecified; all setter coercion paths not reconstructed.'],kind='embedded_value'),
    _model('FxFilter','12-byte three-float element traversed at FX+36..72 stride12',[
        _field('freq',0,'float32','scalar',_F+'static-v2/fx_filter.json'),
        _field('gain',4,'float32','scalar',_F+'static-v2/fx_filter.json'),
        _field('q',8,'float32','scalar',_F+'static-v2/fx_filter.json'),
    ],[],['embedded initialization in Mixer ctor; defaults unresolved','value copy','embedded, no independent destructor','Mixer lifetime'],
        [_F+'static-v2/fx_filter.json'],['All native filter validation bounds/defaults require setter/constructor analysis.'],kind='embedded_value'),
    _model('PlaybackOperation','32-byte operation descriptor; loop uses vtable0x14158F8B0',[
        _field('vtable',0,'function table pointer','borrowed static table',_R+'PlaybackControl_loop_body.json'),
        _field('link8',8,'zero-initialized pointer-sized field','ownership unresolved',_R+'PlaybackControl_loop_body.json'),
        _field('link16',16,'zero-initialized pointer-sized field','ownership unresolved',_R+'PlaybackControl_loop_body.json'),
        _field('opcode',24,'int32; loop sends0 then2','scalar',_R+'PlaybackControl_loop_body.json'),
        _field('flags28',28,'uint8','scalar; initialized0',_R+'PlaybackControl_loop_body.json'),
        _field('flags29',29,'uint16','scalar; initialized0',_R+'PlaybackControl_loop_body.json'),
        _field('flags31',31,'uint8','scalar; initialized0',_R+'PlaybackControl_loop_body.json'),
    ], [('PlaybackControl','D9B120 receives descriptor with historyflag0',_R+'PlaybackControl_loop_body.json')],
        ['native operator_new32 and inlined initialization','dispatch/queue ownership unresolved','descriptor virtual destructor unresolved','dispatch completion/queue lifetime unresolved'],
        [_R+'PlaybackControl_loop_body.json'],['Meaning of pointer fields/opcodes, exact dispatch transfer and destructor must be reconstructed.'],kind='operation'),
    _model('AudioOutputStream','Playback+0x98 runtime stream; observed concrete vtable141595D00',[
        _field('source_rate',0x14,'int32 sample rate; MOVD then CVTDQ2PD','scalar',_P+'static-v1/PLAYBACK_HEAD_NATIVE.json','SV_PLAYBACK_STREAM_FIELD_SAMPLE_RATE'),
        _field('position',0x58,'int64 samples','scalar',_H+':3024'),
        _field('lock',0x78,'native lock structure; exact type unresolved','embedded',_H+':3024'),
    ], [('SamplePositionInterface','source field points to stream',_H+':3007')],
        ['runtime audio setup; full ctor unresolved','borrowed dependency','full destructor/ownership unresolved','audio reinitialization/document disposal'],
        [_P+'static-v1/PLAYBACK_HEAD_NATIVE.json',_H+':3020'],['Stream allocation, queue/reset/embedded sources and complete interfaces unresolved.']),
    _model('SamplePositionInterface','24-byte allocation created by AB7720/AB7240; observed vtable14158F778',[
        _field('vtable',0,'function table pointer','static borrowed',_H+':2988'),
        _field('source',8,'AudioOutputStream*','borrowed source dependency',_H+':3007','SV_PLAYBACK_SAMPLE_FIELD_SOURCE'),
        _field('position',16,'int64 sample counter','atomic/exchanged by slot4; read by slot5',_H+':3008','SV_PLAYBACK_SAMPLE_FIELD_POSITION'),
    ], [('AudioOutputStream','source slot4 called before own counter exchange',_H+':3000')],
        ['AB7240(this,source) stores source and clears counter; AB7720 allocates24',
         'owned by Playback+A0; source pointer borrowed','Playback destructor calls interface virtual deleting destructor; target body unresolved','stream/interface replacement'],
        [_H+':2988',_H+':3000',_NEW+'0x140722580.json'],['Complete class table beyond six observed slots, exact virtual destructor and synchronization/lifetime unresolved.']),
])


def _method(cls, name, arguments, result_type, ownership, evidence, models=(), unresolved=()):
    METHODS[cls+'.'+name] = dict(receiver=cls,
        arguments=[dict(name=n,type=t,ownership=o) for n,t,o in arguments],
        result=dict(type=result_type,ownership=ownership), models=list(dict.fromkeys([cls,*models])),
        evidence=evidence,unresolved=list(unresolved))


METHODS = {}
_borrow = 'borrowed Var input for synchronous call; converter may retain its own temporary'
_owned = 'owned native Var result; release with tag cleanup; raw model remains subject to host lifetime'
_scalar = 'value; no reference owner'

# Shared bindings are proven by complete per-class registration captures, not
# inferred from class names. The two metadata-layout branches are in each BODY.
for _cls in ('Project','Track','TrackMixer'):
    for _name,_args,_ret,_own in (
        ('clearScriptData',[],'void',_scalar),
        ('getScriptData',[('key','String-convertible Var',_borrow)],'Var or NULL',_owned),
        ('getScriptDataKeys',[],'Array<String>',_owned),
        ('hasScriptData',[('key','String-convertible Var',_borrow)],'bool',_scalar),
        ('removeScriptData',[('key','String-convertible Var',_borrow)],'void',_scalar),
        ('setScriptData',[('key','nonempty String-convertible Var',_borrow),('value','Var',_borrow)],'void',_scalar),
    ):
        _method(_cls,_name,_args,_ret,_own,[_N+_name+'_body.json',_N+'register_'+_cls+'.json'],
                ['ScriptDataStore','ScriptableNestedObject','Var','JuceString'],
                ['Transitive ScriptDataStore implementation/value serialization limits require core reconstruction.'])
for _cls in ('Project','Track','TrackMixer','PlaybackControl'):
    _method(_cls,'getParent',[],'NestedObject wrapper or NULL',_owned,
            [_N+'getParent_body.json',_N+'register_'+_cls+'.json'],['NestedObject'])
    _method(_cls,'isMemoryManaged',[],'bool',_scalar,
            [_N+'isMemoryManaged_body.json',_N+'register_'+_cls+'.json'],['NestedObject'],
            ['Dispatches managed-object virtual slot1; per-concrete-type return implementations need reconstruction.'])
for _cls in ('Track','TrackMixer'):
    _method(_cls,'getIndexInParent',[],'int32 environment-base-adjusted index',_scalar,
            [_N+'getIndexInParent_body.json',_N+'register_'+_cls+'.json'],['NestedObject','IndexProvider'])

_method('Project','addNoteGroup',[('group','NoteGroup owned wrapper',_borrow),('index','optional int-convertible Var; default-1',_borrow)],'int32 environment-base-adjusted insertion index',_scalar,
        [_R+'Project_addNoteGroup_body.json'],['NoteGroup','ProjectLibraryArray'],['BF0200 insertion, UUID handling and history action internals require full reconstruction.'])
_method('Project','addTrack',[('track','Track owned wrapper',_borrow)],'int32 environment-base-adjusted insertion index',_scalar,
        [_O+'entry-static-v1/project_add_track_body.json'],['Track','ProjectTrackArray'],['Raw ownership transfer and action constructor must be traced through insertion core.'])
_method('Project','getDuration',[],'int64 blick',_scalar,[_ROOT+'duration.json',_ROOT+'durationCore.json'],['Track','NoteGroupReference'])
_method('Project','getFileName',[],'String',_owned,[_ROOT+'fileName.json'],['JuceString'])
_method('Project','getNoteGroup',[('index_or_UUID','numeric Var or String-convertible Var',_borrow)],'NoteGroup wrapper or NULL',_owned,
        [_O+'c-getters-static-v2/libraryGroupBody.json'],['NoteGroup','ProjectLibraryArray','JuceString'])
_method('Project','getNumNoteGroupsInLibrary',[],'int32',_scalar,[_O+'c-getters-static-v2/libraryCountBody.json'],['ProjectLibraryArray'])
_method('Project','getNumTracks',[],'int32',_scalar,[_NAV+'trackCount.json'],['ProjectTrackArray'])
_method('Project','getTimeAxis',[],'TimeAxis wrapper',_owned,[_NAV+'axis.json'],['TimeAxis'])
_method('Project','getTrack',[('index','int-convertible Var; checked against track count',_borrow)],'Track wrapper',_owned,[_NAV+'track.json'],['Track','ProjectTrackArray'])
_method('Project','newUndoRecord',[],'void',_scalar,[_R+'Project_newUndoRecord_body.json'],['UndoManager'])
_method('Project','removeNoteGroup',[('index','int-convertible Var; checked against library count',_borrow)],'void',_scalar,[_R+'Project_removeNoteGroup_body.json'],['NoteGroup','ProjectLibraryArray'],['BEF590 removal and action lifetime need full reconstruction.'])
_method('Project','removeTrack',[('index','int-convertible Var; checked against track count',_borrow)],'void',_scalar,
        ['captures/revalidation-20261018/track-removal-v1/static-v1/removeBody.json'],['Track','UndoManager','ProjectTrackArray'],['Transitive action76DF60 snapshot/restore graph not fully enumerated here.'])

_method('Track','addGroupReference',[('reference','NoteGroupReference owned wrapper',_borrow)],'int32 environment-base-adjusted insertion index',_scalar,
        [_O+'entry-static-v1/track_add_ref_body.json'],['NoteGroupReference','TrackReferenceArray'],['Sorted insertion/action lifetime requires transitive core mapping.'])
_method('Track','clone',[],'Track wrapper owning detached1568-byte copy',_owned,[_R+'Track_clone_body.json'],['NoteGroup','NoteGroupReference','TrackMixer'],['C12250 deep-copy internal graph requires transitive constructor analysis.'])
_method('Track','getDisplayColor',[],'String hexadecimal packed color',_owned,[_R+'Track_getDisplayColor_body.json'],['JuceString'])
_method('Track','getDisplayOrder',[],'int32 environment-base-adjusted order',_scalar,[_R+'Track_getDisplayOrder_body.json'])
_method('Track','getDuration',[],'int64 blick',_scalar,[_R+'Track_getDuration_body.json'],['NoteGroupReference'],['C0DAC0 full duration core must be checked for all reference paths.'])
_method('Track','getGroupReference',[('index','int-convertible Var; main index0 internally, extras1..N',_borrow)],'NoteGroupReference wrapper',_owned,
        [_O+'c-getters-static-v2/mainRefBody.json'],['NoteGroupReference','TrackReferenceArray'])
_method('Track','getMixer',[],'TrackMixer wrapper',_owned,[_NAV+'mixer.json'],['TrackMixer'])
_method('Track','getName',[],'String',_owned,['captures/revalidation-20261018/model-text-v1/static-v1/trackName.json'],['JuceString'])
_method('Track','getNumGroups',[],'int32; extra count+1',_scalar,[_NAV+'refCount.json'],['TrackReferenceArray'])
_method('Track','isBounced',[],'bool',_scalar,['captures/revalidation-20261018/model-scalars-v1/static-v1/trackBounced.json'])
_method('Track','removeGroupReference',[('index','int-convertible Var; main index refused',_borrow)],'void',_scalar,[_R+'Track_removeGroupReference_body.json'],['NoteGroupReference','TrackReferenceArray'],['C0D740 deletion/action internals require reconstruction.'])
_method('Track','setBounced',[('bounced','bool-convertible Var',_borrow)],'void',_scalar,[_S+'bouncedBody.json'])
_method('Track','setDisplayColor',[('color','String-convertible Var parsed as hexadecimal',_borrow)],'void',_scalar,[_R+'Track_setDisplayColor_body.json'],['JuceString'],['Color parser acceptance/default rules and C0D860 transaction action fields unresolved.'])
_method('Track','setName',[('name','String-convertible Var',_borrow)],'void',_scalar,
        ['captures/revalidation-20261018/name-setters-v1/static-v1/trackBody.json'],['JuceString','UndoManager'])

for _name,_ret,_capture in [('getGainDecibel','double dB','mixerGain'),('getPan','double','mixerPan'),('isMuted','bool','mixerMute'),('isSolo','bool','mixerSolo')]:
    _method('TrackMixer',_name,[],_ret,_scalar,['captures/revalidation-20261018/model-scalars-v1/static-v1/'+_capture+'.json'])
for _name,_type,_capture in [('setGainDecibel','double-convertible Var; native finite clamp[-24,24]','gain'),('setPan','double-convertible Var; native finite clamp[-1,1]','pan'),('setMuted','bool-convertible Var','mute'),('setSolo','bool-convertible Var','solo')]:
    _method('TrackMixer',_name,[('value',_type,_borrow)],'void',_scalar,[_S+_capture+'Body.json'],['MixerUndoAction','UndoManager'])
_method('TrackMixer','getFxParams',[],'owned DynamicObject tree: room/postRoomEq/compressor/reverb; filters Array',_owned,
        [_F+'static-v1/fx_body.json',_F+'static-v1/fx_builder.json',_F+'static-v2/fx_filter.json'],['FxParameters','FxFilter','DynamicObject','VarArray'])
_method('TrackMixer','setFxParams',[('parameters','sparse DynamicObject tree; eq.filters uses DynamicObject numeric-string keys, reverb.type int, dryWet key',_borrow)],'void',_scalar,
        ['captures/revalidation-20261019/fx-public/static/setter.json','sdk/backend/live/sv_fx_input.h:35'],
        ['FxParameters','FxFilter','DynamicObject','MixerUndoAction','UndoManager'],
        ['Not interchangeable with getter schema; invalid ARRAY path is statically unsafe. Full arbitrary input coercion/NaN/lifetime behavior is not established.'])

_method('PlaybackControl','getPlayhead',[],'double seconds',_scalar,[_P+'static-v1/getPlayheadBody.json',_P+'static-v1/PLAYBACK_HEAD_NATIVE.json'],['AudioOutputStream','SamplePositionInterface'])
_method('PlaybackControl','getStatus',[],'String: playing/looping/stopped',_owned,[_P+'static-v1/getStatusBody.json'],['JuceString'])
_method('PlaybackControl','loop',[('begin','double-convertible seconds',_borrow),('end','double-convertible seconds',_borrow)],'void',_scalar,[_R+'PlaybackControl_loop_body.json'],['TimeAxis','Document','Project','PlaybackOperation'])
for _name,_capture in [('pause',_P+'static-v1/pauseBody.json'),('play',_P+'static-v1/playBody.json'),('stop',_R+'PlaybackControl_stop_body.json')]:
    _method('PlaybackControl',_name,[],'void',_scalar,[_capture],['PlaybackOperation','Document'],['Transitive stream/operation/observer lifetime requires dependency-core reconstruction.'])
_method('PlaybackControl','seek',[('position','double-convertible seconds',_borrow)],'void',_scalar,[_P+'static-v1/seekBody.json'],['PlaybackOperation','Document','TimeAxis'],['Transitive notification operation and stream lifetime not fully reconstructed.'])

# Complete constructor/mutation cores recovered through the root's shared IDA
# instance, with per-chunk PE comparison in the referenced JSON captures.
MODELS.extend([
    _model('ProjectTextState','embedded Project+0xD0; destructor70AAF0; exact semantic identity unresolved',[
        _field('container8',8,'opaque container copied by71BC30','copy semantics observed; ownership unresolved',_NEW+'0x140bf0b80.json'),
        _field('container18',0x18,'opaque container copied by71BC30','copy semantics observed; ownership unresolved',_NEW+'0x140bf0b80.json'),
        _field('value28',0x28,'uint64 bits','scalar; meaning unresolved',_NEW+'0x140bf0b80.json'),
        _field('text30',0x30,'JuceString','owned reference-counted text',_NEW+'0x14070aaf0.json'),
        _field('text38',0x38,'JuceString','owned reference-counted text',_NEW+'0x14070aaf0.json'),
        *[_field('value'+hex(o)[2:],o,'int32 bits','scalar; meaning unresolved',_NEW+'0x140bf0b80.json') for o in (0x40,0x44,0x48,0x4C)],
        *[_field('flag'+hex(o)[2:],o,'uint8','scalar; meaning unresolved',_NEW+'0x140bf0b80.json') for o in (0x50,0x51,0x52,0x53,0x54)],
    ], [('NestedObject','destructor ends in709990(this), invalidating weak target',_NEW+'0x14070aaf0.json')],
        ['Project constructor initializes; pending recovery','no independent raw-pointer ownership',
         '70AAF0 releases both text owners then709990','Project disposal'],
        [_NEW+'0x14070aaf0.json'],['Full RTTI identity, field semantics and constructor remain unresolved.']),
    _model('ProjectAuxiliaryState','Project+0x128; primary vt14159D148; COL141616A78; RTTI .?AUEKZXhRTeZ3an@@',[
        _field('script_data',0x30,'ScriptDataStore','owned; contents destroyed710EE0 then allocation freed',_NEW+'0x14070a900.json'),
        _field('flag38',0x38,'uint8','scalar; constructor1',_NEW+'0x140bf0830.json'),
    ], [('NestedObject','embedded base fields initialized0; ctor parents it to Project; destructor709990',_NEW+'0x140bf0830.json')],
        ['inlined in Project constructor BF0830','borrowed embedded subobject',
         'Project70A900 releases metadata then709990','Project disposal'],
        [_NEW+'0x140bf0830.json',_NEW+'0x14070a900.json'],['Semantic purpose of RTTI type and flag38 unresolved; unobserved fields left unspecified.']),
    _model('PlaybackObserverState','embedded Playback+0x38; destructor F50A90; exact listener/timer identity unresolved',[
        _field('vtable',0,'function table pointer; destructor writes1415C7A58','static borrowed',_NEW+'0x140f50a90.json'),
        _field('control_block',0x20,'shared-ownership control-block pointer','strong ref at block+8 decremented; last strong destroys, last weak at+12 deallocates',_NEW+'0x140f50a90.json'),
    ],[],['Playback constructor initializes; pending recovery','native shared control-block ownership',
           'F50A90 invokes F504B0 registration cleanup then decrements control block strong/weak refs','Playback disposal'],
        [_NEW+'0x140f50a90.json'],['Other member fields, constructor, F504B0 registration cleanup and control-block concrete type unresolved.']),
    _model('LibraryGroupUndoAction','808-byte library insertion/removal action; vt14159CFA8',[
        _field('target_path',8,'NativeObjectPath','owned copied target path',_NEW+'0x14076dcb0.json'),
        _field('first_perform',64,'uint8 boolean','scalar; initial1',_NEW+'0x14076dcb0.json'),
        _field('index',72,'int32','scalar',_NEW+'0x14076dcb0.json'),
        _field('removal',76,'uint8 boolean','scalar',_NEW+'0x14076dcb0.json'),
        _field('group_copy',80,'NoteGroup snapshot','embedded copy constructed through C12F20',_NEW+'0x14076dcb0.json'),
        _field('original_UUID',800,'JuceString','retained source group UUID',_NEW+'0x14076dcb0.json'),
    ], [('NativeObjectPath','constructed by D9A550',_NEW+'0x14076dcb0.json'),('NoteGroup','embedded snapshot',_NEW+'0x14076dcb0.json')],
        ['76DCB0(project,index,isRemoval)','Project virtual slot7 transfers to history',
         'action destructor not yet traced','history clear/branch replacement'],
        [_NEW+'0x14076dcb0.json',_NEW+'0x140bf0200.json',_NEW+'0x140bef590.json'],
        ['Exact group snapshot extent follows next observed UUID offset, not a standalone allocation proof.',
         'Action undo/redo reconstruction, UUID rebinding and destructor not reconstructed.']),
    _model('TrackReferenceUndoAction','616-byte reference insertion/removal action; vt14159DBD8',[
        _field('target_path',8,'NativeObjectPath','owned copied Track path',_NEW+'0x140773e10.json'),
        _field('first_perform',64,'uint8 boolean','scalar; initial1',_NEW+'0x140773e10.json'),
        _field('index',72,'int32; main0/extras1..N','scalar',_NEW+'0x140773e10.json'),
        _field('removal',76,'uint8 boolean','scalar',_NEW+'0x140773e10.json'),
        _field('reference_copy',80,'NoteGroupReference snapshot','embedded536-byte copy',_NEW+'0x140773e10.json'),
    ], [('NativeObjectPath','constructed by D9A550',_NEW+'0x140773e10.json'),
        ('NoteGroupReference','C0D4B0 copies then retained UUID replaces snapshot+64',_NEW+'0x140773e10.json')],
        ['773E10(track,index,isRemoval)','Track virtual slot7 transfers to history',
         'action destructor not yet traced','history clear/branch replacement'],
        [_NEW+'0x140773e10.json',_NEW+'0x140c11f40.json'],['Undo/redo reconstruction and destructor graph not reconstructed.']),
    _model('ModelCollectionOperation','40-byte collection notification; library vt14159CF88, Track refs vt14159DE08',[
        _field('vtable',0,'function table pointer','static borrowed',_NEW+'0x140bf0200.json'),
        _field('refs',8,'int32 initialized0','native reference-count role requires consumer trace',_NEW+'0x140bf0200.json'),
        _field('link16',16,'pointer-sized initialized0','ownership unresolved',_NEW+'0x140bf0200.json'),
        _field('index',24,'int32','scalar',_NEW+'0x140bf0200.json'),
        _field('removal',28,'uint8 boolean','scalar',_NEW+'0x140bef590.json'),
        _field('removed_object',32,'NestedObject* or NULL','removal core deletes after dispatch; consumer ownership unresolved',_NEW+'0x140bef590.json'),
    ], [('Project','library mutation dispatches D9B120 with history0',_NEW+'0x140bf0200.json'),
        ('Track','reference mutation dispatches D9B120 with history0',_NEW+'0x140c11f40.json')],
        ['inlined native allocation40','dispatch ownership unresolved','native destructor unresolved','notification dispatch/queue lifetime'],
        [_NEW+'0x140bf0200.json',_NEW+'0x140bef590.json',_NEW+'0x140c11f40.json'],
        ['Padding/uninitialized bytes are deliberately unspecified; queue transfer and descriptor destructor unresolved.'],kind='operation'),
])
_by_id = {m['id']:m for m in MODELS}

_by_id['Project']['evidence'] += [_NEW+'0x140bf0830.json',_NEW+'0x140bf0b80.json',_NEW+'0x140bf2360.json',_NEW+'0x140d9aaa0.json']
_by_id['Project']['lifetime']['invalidation'] += '; D9AAA0 removes Project from global nonowning pointer registry then709990 invalidates weak target'
_by_id['PlaybackControl']['evidence'] += [_NEW+'0x140ab7810.json',_NEW+'0x140a89620.json']
_by_id['PlaybackControl']['native_identity'] += '; primary vt14158F848, secondary vt14158F8C8 at+30,14158F830 at+38; ctorAB7810'
_by_id['PlaybackObserverState']['native_identity'] += '; primary observer RTTI .?AVPzlb9d7maS@@ (COL141645F38)'
_by_id['PlaybackObserverState']['fields'] += [
    _field('scheduler_index',8,'uint64','scalar; index updated when entries shift',_NEW+'0x140f504b0.json'),
    _field('active_state',16,'int32','scalar; cleanup only when>0, then clears0',_NEW+'0x140f504b0.json'),
    _field('scheduler',24,'native scheduler pointer','borrowed from shared controlblock; registration guarded by lock scheduler+220',_NEW+'0x140f504b0.json'),
]
_by_id['PlaybackObserverState']['evidence'] += [_NEW+'0x140f504b0.json',_NEW+'0x140ab7810.json']
_by_id['PlaybackObserverState']['lifetime']['construct'] = 'AB7810 inlines observer initialization: basevt1415C7A58, index-1, state0,813DF0/813C40 initializes shared scheduler owner at observer+18/+20'
_by_id['PlaybackObserverState']['unresolved'] = ['Scheduler concrete type,16-byte registration entry fields, scheduler ctor/destructor and control-block concrete type remain unresolved.']
_by_id['Project']['fields'] += [
    _field('registry_instance_id',0x30,'uint32','scalar; assigned from incrementing global14192F3D0',_NEW+'0x140d9ac20.json'),
    _field('base_flag34',0x34,'uint8','scalar; constructor0; semantics unresolved',_NEW+'0x140d9ac20.json'),
]
_by_id['Project']['evidence'] += [_NEW+'0x140d9ac20.json']
_by_id['Project']['lifetime']['construct'] += '; D9AC20 assigns registry id+30 and registers nonowning Project pointer in global vector14191DB70/DB78/DB80'
_by_id['ProjectTextState']['native_identity'] = 'Project+0xD0; vt14159D0A8; RTTI .?AUSrdsZE1g9SJnRzxnVA5OxuZ9OaE@@; ctor76E2B0/dtor70AAF0'
_by_id['ProjectTextState']['evidence'] += [_NEW+'0x14076e2b0.json']
_by_id['ProjectTextState']['lifetime']['construct'] = '76E2B0 initializes base slots0, text30 empty, text38 untitled, QWORD40=1,DWORD48=16,DWORD4C=44100,DWORD50=1,byte54=0'
_by_id['ProjectTextState']['unresolved'] = ['Semantic names/units for fields+40..54 and base-container copy implementation71BC30 not reconstructed; constructor does not establish semantic meaning.']
for _action,_dtor,_description in (
    ('MixerUndoAction','140773da0','destroys old Mixer+118 and new Mixer+48 through76DC30, destroys NativeObjectPath vectors at+20 and+8 via7035C0, optionally frees action'),
    ('LibraryGroupUndoAction','14076dd80','releases UUID+320, destroys embedded Group+50 via76DE10, destroys NativeObjectPath vectors+20/+8, optionally frees action'),
    ('TrackReferenceUndoAction','140773f20','destroys embedded Ref+50 via76B3E0, destroys NativeObjectPath vectors+20/+8, optionally frees action'),
):
    _by_id[_action]['lifetime']['release'] = _description
    _by_id[_action]['evidence'].append(_NEW+'0x'+_dtor+'.json')
_by_id['MixerUndoAction']['unresolved'] = ['Transitive embedded Mixer metadata/base disposal follows shared ScriptDataStore/NestedObject model.']
_by_id['LibraryGroupUndoAction']['unresolved'] = ['Concrete insert/remove slot7/8 methods C171A0/C170F0 not yet traced here; transitive Group deep-copy fields delegated to NoteGroup.']
_by_id['TrackReferenceUndoAction']['unresolved'] = ['Concrete insert/remove slot7/8 methods C14E00/C14CE0 not yet traced here; transitive Ref deep-copy fields delegated to NoteGroupReference.']
for _action in ('LibraryGroupUndoAction','TrackReferenceUndoAction'):
    _by_id[_action]['evidence'] += [_NEW+'0x14076dbf0.json',_NEW+'0x14076dc10.json']
    _by_id[_action]['lifetime']['retain'] += '; shared undo76DBF0 calls insert(slot7) whenremoval1 else remove(slot8); redo76DC10 inverse; initial performD9A530 clearsfirstperform without mutating twice'
for _operation,_dtor in [('PlaybackOperation','14070c290'),('ModelCollectionOperation','140722510')]:
    for _field_item in _by_id[_operation]['fields']:
        if _field_item['offset']==16:
            _field_item.update(name='retained_link',type='optional native reference-counted object*',
                               ownership='owned reference if nonNULL; destructor decrements link+8 and virtual deletes on last',
                               evidence=[_NEW+'0x'+_dtor+'.json'])
    _by_id[_operation]['evidence'] += [_NEW+'0x'+_dtor+'.json',_L+'native_140d9b120.json',_L+'native_140d99ce0.json']
    _by_id[_operation]['lifetime']['retain'] = 'D9B120 consumes descriptor. Invalid NativeObjectPath deletes immediately; valid synchronous flag0 passes toD99CE0, which dispatches three observer lists then deletes'
    _by_id[_operation]['lifetime']['release'] = 'virtual destructor '+_dtor+' decrements retained_link if nonNULL then optionally frees descriptor'
    _by_id[_operation]['lifetime']['invalidation'] = 'synchronous consumed descriptor deleted after observer rounds; caller must not reuse'
    _by_id[_operation]['unresolved'] = ['Concrete meaning/possible nonNULL producers of retained_link not reconstructed; current builders initializeNULL.',
                                       'Async flag1 dispatch wraps path+descriptor into88-byte queued event; full event queue implementation outside current synchronous cores.']
_by_id['SamplePositionInterface']['evidence'].append(_NEW+'0x1407100c0.json')
_by_id['SamplePositionInterface']['lifetime']['release'] = '7100C0 optionally frees(this); does not release borrowed source+8'
_by_id['SamplePositionInterface']['unresolved'] = ['Complete interface behavior beyond audited init/get/set-position slots and audio synchronization remain unmodeled.']
_by_id['AudioOutputStream']['evidence'] += [_NEW+'0x140746920.json',_L+'native_140b52ea0.json']
_by_id['AudioOutputStream']['lifetime']['release'] = '746920 invokesB52EA0 then optionally frees. B52EA0 deregisters listener+30, clearsactive, drainsqueues, destroys embedded objects/buffers, frees cyclic queue buffers, invalidates weak registration+40/+48'
_by_id['AudioOutputStream']['unresolved'] = ['Huge stream internal queues/128-slot object arrays/embedded source types remain partly opaque; all destructor-accessed members must be separately typed before declaring complete.']
_by_id['Document']['native_identity'] = 'Document root RTTI TD1418C78F0; ctorA89620; semantic ownership established through root getters'
_by_id['Document']['fields'].append(_field('audio_layout',0x22F8,'int32 selector; distinct from derived channel count','scalar',_H+':3126','SV_DOC_FIELD_AUDIO_LAYOUT'))
_by_id['PlaybackControl']['fields'] = [dict(f,type='PlaybackAudioWrapper*') if f['name']=='audio_wrapper' else f for f in _by_id['PlaybackControl']['fields']]
_by_id['PlaybackControl']['relationships'] += [dict(target='PlaybackAudioWrapper',relation='owns pointer+A8; wrapper source is sample interface',evidence=[_P+'control-implementation-static-v1/playCore.json'])]
_by_id['AudioOutputStream']['native_identity'] += '; RTTI .?AVokQ6kv2GG9I6B4aP1JZ0Ni@@'
_by_id['AudioOutputStream']['fields'] += [
    _field('init_context',8,'AudioInitContext*','borrowed; transitive owner unresolved',_L+'native_140b52c20.json','SV_PLAYBACK_STREAM_FIELD_INIT_CONTEXT'),
    _field('block_size',0x10,'int32','scalar',_L+'native_140b52dd0.json','SV_PLAYBACK_STREAM_FIELD_BLOCK_SIZE'),
    _field('control_mode',0x18,'int32','scalar',_H+':3108','SV_PLAYBACK_STREAM_FIELD_CONTROL_MODE'),
    _field('audio_layout',0x28,'int32 selector','scalar',_L+'native_140746770.json'),
    _field('prepared',0x2C,'uint8 flag','scalar',_L+'native_140746770.json'),
    _field('stop_requested',0x2D,'uint8 flag','scalar',_L+'native_140746700.json'),
    _field('active',0x50,'uint8 flag','scalar; temporarily cleared while seeking',_L+'native_140b52dd0.json'),
    _field('block_index',0x60,'int32 quotient(position/blocksize)','scalar; interlocked exchange',_L+'native_140b52dd0.json'),
    _field('reset_token',0x68,'uint64','scalar; init/seek clear0; semantic purpose unresolved',_L+'native_140b52dd0.json'),
    _field('source_reset',0x74190,'AudioSourceReset','embedded',_L+'native_140b52dd0.json','SV_PLAYBACK_STREAM_FIELD_SOURCE_RESET'),
    _field('position_reset',0xE8490,'AudioPositionReset','embedded',_L+'native_140b52dd0.json','SV_PLAYBACK_STREAM_FIELD_POSITION_RESET'),
]
_by_id['AudioOutputStream']['evidence'] += [_L+'native_140b52c20.json',_L+'native_140b52dd0.json',_L+'native_140746770.json',_L+'native_140746700.json']
_by_id['SamplePositionInterface']['native_identity'] += '; RTTI .?AVPeqLnyHrLIA2fXd3aDz@@'
MODELS.extend([
    _model('PlaybackAudioWrapper','488-byte native allocation; vt1415B7E70; ctorE6BCA0',[
        _field('source',8,'SamplePositionInterface*','borrowed; constructor stores raw pointer',_L+'native_140e6bca0.json','SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE'),
        _field('mode',16,'uint8','scalar; ctor R8B',_L+'native_140e6bca0.json'),
        _field('ratio',24,'double','scalar; ctor1.0, E6BC20 stores max(input,0)',_L+'native_140e6bca0.json','SV_PLAYBACK_AUDIO_WRAPPER_FIELD_RATIO'),
        _field('secondary_ratio',32,'double','scalar; ctor1.0; semantic role unresolved',_L+'native_140e6bca0.json'),
        _field('buffer_pointer',56,'pointer to inline wrapper+72','self-relative pointer; exact buffer type unresolved',_L+'native_140e6bca0.json'),
        _field('lock',0x190,'native lock state','embedded; constructor clearsDWORD+190 and initializes lock at+198',_L+'native_140e6bca0.json'),
        _field('channels',0x1C8,'int32','scalar; ctor R9D',_L+'native_140e6bca0.json','SV_PLAYBACK_AUDIO_WRAPPER_FIELD_CHANNELS'),
        _field('tail1D0',0x1D0,'pointer-sized initialized0','ownership/meaning unresolved',_L+'native_140e6bca0.json'),
        _field('tail1D8',0x1D8,'pointer-sized initialized0','ownership/meaning unresolved',_L+'native_140e6bca0.json'),
        _field('tail1E0',0x1E0,'pointer-sized initialized0','ownership/meaning unresolved',_L+'native_140e6bca0.json'),
    ], [('PlaybackControl','owns wrapper pointer+A8',_NEW+'0x140722580.json'),
        ('SamplePositionInterface','borrows source and forwards slot1 initialization',_L+'native_140e5ee60.json')],
        ['play core allocates488 then E6BCA0(this,source,mode,channels)','owned by Playback; source raw pointer is borrowed',
         'Playback destructor invokes virtual deleting destructor; exact wrapper destructor unresolved','Playback replacement/disposal'],
        [_L+'native_140e6bca0.json',_L+'native_140e6bc20.json',_L+'native_140e5ee60.json'],
        ['All internal resampling buffer/container fields and exact destructor remain unresolved; no invented padding.']),
    _model('AudioSourceReset','stream+0x74190 embedded audio interface; vtable141595860',[
        _field('position',0x18,'int64 samples','scalar; seek consumes RDX',_L+'native_140b3f120.json','SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION'),
        _field('init_rate',0x20,'double','scalar; init consumes XMM2',_L+'native_140b3eee0.json','SV_PLAYBACK_SOURCE_RESET_FIELD_INIT_RATE'),
    ],[],['stream constructor; unresolved','borrowed embedded interface','stream destructor; unresolved','stream disposal'],
        [_L+'native_140b3f120.json',_L+'native_140b3eee0.json'],['Per-track source arrays, reset traversal, exact extent and ctor/destructor not reconstructed.']),
    _model('AudioPositionReset','stream+0xE8490 embedded audio interface; vtable141595A48',[
        _field('position',8,'int64 samples','scalar; seek interlocked exchange',_L+'native_140b455b0.json','SV_PLAYBACK_POSITION_RESET_FIELD_POSITION'),
        _field('reset_counter',0xA0,'int32','scalar; seek clears0',_L+'native_140b455b0.json'),
    ],[],['stream constructor; unresolved','borrowed embedded interface','stream destructor; unresolved','stream disposal'],
        [_L+'native_140b455b0.json',_L+'native_140b45500.json'],['Other native buffer fields, exact extent and ctor/destructor not reconstructed.']),
    _model('AudioInitContext','opaque context reached from AudioOutputStream+8',[
        _field('source',0x1D8,'opaque native audio source pointer','borrowed to queue preparation; owner unresolved',_L+'native_140b52c20.json','SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE'),
    ],[],['not reconstructed','borrowed stream dependency','not reconstructed','owning audio subsystem lifetime unresolved'],
        [_L+'native_140b52c20.json'],['Concrete RTTI, constructor/destructor, ownership and other fields unresolved.']),
    _model('NativePlaybackScheduler','native scheduler reached from PlaybackObserverState+18',[
        _field('lock',0x220,'native lock object','embedded; import calls bracket removal',_NEW+'0x140f504b0.json'),
        _field('entries_begin',0x250,'PlaybackSchedulerEntry*','native container storage',_NEW+'0x140f504b0.json'),
        _field('entries_end',0x258,'PlaybackSchedulerEntry*','one-past-end; cleanup decrements16',_NEW+'0x140f504b0.json'),
    ], [('PlaybackObserverState','contains registration; removed under lock',_NEW+'0x140f504b0.json')],
        ['813DF0 obtains scheduler;813C40 creates shared reference','observer owns shared controlblock; concrete scheduler ownership unresolved',
         'registration cleanup F504B0; scheduler deletion unresolved','shared scheduler shutdown'],
        [_NEW+'0x140f504b0.json',_NEW+'0x140ab7810.json'],['Concrete RTTI, scheduler ctor/destructor, entry metadata and thread-lifetime model unresolved.']),
    _model('PlaybackSchedulerEntry','16-byte element; removal shifts OWORD records',[
        _field('observer',0,'PlaybackObserverState*','borrowed registration; shifted entry updates observer index+8',_NEW+'0x140f504b0.json'),
        _field('metadata',8,'uint64 bits','scalar; semantics unresolved',_NEW+'0x140f504b0.json'),
    ],[],['registration insertion unresolved','borrowed observer pointer','registration erase shifts16-byte records','observer unregistration'],
        [_NEW+'0x140f504b0.json'],['Scheduling metadata interpretation and registration-insertion validation not reconstructed.'],kind='container_element'),
])
for _method_name in ('PlaybackControl.play','PlaybackControl.pause','PlaybackControl.stop','PlaybackControl.seek','PlaybackControl.loop','PlaybackControl.getPlayhead'):
    METHODS[_method_name]['models'] += ['AudioOutputStream','SamplePositionInterface']
METHODS['PlaybackControl.play']['models'] += ['PlaybackAudioWrapper','AudioSourceReset','AudioPositionReset','AudioInitContext']
METHODS['PlaybackControl.seek']['models'] += ['AudioSourceReset','AudioPositionReset']

_by_id = {m['id']:m for m in MODELS}
_by_id['AudioOutputStream']['fields'] += [
    _field('queue_drain_lock',0x74,'int32 atomic spin lock','embedded synchronization scalar',_L+'native_140b51f90.json'),
    _field('queueA_head',0x80,'AudioQueueNode*','native cyclic queue owner',_L+'native_140b51f90.json'),
    _field('queueA_tail',0xC0,'AudioQueueNode*','borrowed node in owned queue',_L+'native_140b51f90.json'),
    _field('queueB_head',0xD0,'AudioQueueNode*','native cyclic queue owner',_L+'native_140b51f90.json'),
    _field('queueB_tail',0x110,'AudioQueueNode*','borrowed node in owned queue',_L+'native_140b51f90.json'),
    _field('drained_block_index',0x64,'int32','interlocked copy of block_index+60 after drain',_L+'native_140b51f90.json'),
]
_by_id['AudioOutputStream']['evidence'].append(_L+'native_140b51f90.json')
_by_id['AudioSourceReset']['fields'] += [
    _field('project',8,'Project*','borrowed; init reads project track_count',_L+'native_140b3eee0.json'),
    _field('audio_layout',0x10,'int32 selector','scalar; written by stream prepare',_L+'native_140746770.json'),
    _field('flag29',0x29,'uint8','scalar; init clears0; meaning unresolved',_L+'native_140b3eee0.json'),
    _field('track_buffer',0x30,'AudioSampleBuffer','embedded; channels=2*trackcount, frames=2*inputframes',_L+'native_140b3eee0.json'),
    _field('stereo_buffer',0x158,'AudioSampleBuffer','embedded; channels2, frames=2*inputframes',_L+'native_140b3eee0.json'),
    _field('track_sources',0x742E8,'pointer array of opaque per-track audio source records*','native container ownership unresolved',_L+'native_140b3eee0.json'),
    _field('track_source_count',0x742F4,'int32','scalar',_L+'native_140b3eee0.json'),
]
_by_id['AudioSourceReset']['relationships'] += [dict(target='Project',relation='borrows Project at+8 for channelcount',evidence=[_L+'native_140b3eee0.json']),
    dict(target='AudioSampleBuffer',relation='embeds track and stereo buffers',evidence=[_L+'native_140b3eee0.json'])]
_by_id['AudioPositionReset']['fields'] += [
    *[_field('state'+hex(o)[2:],o,'uint64 bits','scalar; initialization clears0',_L+'native_140b45500.json') for o in (0xC0,0xC8,0xD0)],
    *[_field('coefficient'+hex(o)[2:],o,'double bits','result ofA33F10(base,48000/inputrate), bases0.98/0.99/0.94; callee semantics not inferred',_L+'native_140b45500.json') for o in (0xD8,0xE0,0xE8)],
]
MODELS.extend([
    _model('AudioSampleBuffer','embedded native float32 multichannel buffer; observed SourceReset+30/+158',[
        _field('channels',0,'int32','scalar',_L+'native_140b3eee0.json'),
        _field('frames',4,'int32','scalar',_L+'native_140b3eee0.json'),
        _field('allocation_bytes',8,'uint64','scalar; pointertable aligned16 plus planar float32 storage',_L+'native_140b3eee0.json'),
        _field('channel_pointers',16,'float**; terminal NULL','points inside own storage',_L+'native_140b3eee0.json'),
        _field('storage',24,'native heap/inline storage pointer','reallocated by741170; freed by containing destructor',_L+'native_140b3eee0.json'),
        _field('inline_storage_flag',0x120,'uint8','scalar consumed by reallocation; precise heap/inline semantics unresolved',_L+'native_140b3eee0.json'),
    ],[],['source initB3EEE0 computes channel table and float32 planes; ctor unresolved','embedded owner, no separate refcount',
           'stream dtorB52EA0 frees recorded storage; precise standalone destructor unresolved','source buffer reallocation or stream disposal'],
        [_L+'native_140b3eee0.json',_L+'native_140b52ea0.json'],['Other buffer members and complete ctor/destructor unresolved; no extent inferred from observed inline flag.'],kind='buffer'),
    _model('AudioQueueNode','cyclic queue node consumed byB51F90 and freed-buffer traversalB52EA0',[
        _field('read_index',0,'uint64','scalar',_L+'native_140b51f90.json'),
        _field('cached_write_index',8,'uint64','scalar',_L+'native_140b51f90.json'),
        _field('published_write_index',0x40,'uint64','scalar',_L+'native_140b51f90.json'),
        _field('next',0x80,'AudioQueueNode*','cyclic ring link; node memory ownership unresolved',_L+'native_140b51f90.json'),
        _field('items',0x88,'AudioRenderPacket**','owned pointer slots; popped packets are destroyed then freed',_L+'native_140b51f90.json'),
        _field('mask',0x90,'uint64','scalar; wraps read_index via AND',_L+'native_140b51f90.json'),
        _field('allocation',0x98,'void*','owned heap allocation freed by stream destructor',_L+'native_140b52ea0.json'),
    ], [('AudioRenderPacket','owns queued packet until popped',_L+'native_140b51f90.json')],
        ['queue constructor not reconstructed','stream owns ring nodes/buffer; exact node allocation strategy unresolved',
         'B51F90 drains packets through746CC0/free;B52EA0 traverses cyclicnext and frees node allocations',
         'queue drain/rebuild/stream disposal'],[_L+'native_140b51f90.json',_L+'native_140b52ea0.json'],
        ['Producer indices, concurrency protocol, allocation/constructor and exact node-memory disposal not reconstructed.'],kind='container'),
    _model('AudioRenderPacket','native packet popped from stream queues',[],[],
        ['producer allocation not reconstructed','owned by queue until pop','B51F90 calls746CC0 then nativefree','queue drain'],
        [_L+'native_140b51f90.json'],['Packet fields, allocation size and transitive746CC0 destructor graph unresolved.']),
])

_by_id = {m['id']:m for m in MODELS}
_by_id['PlaybackAudioWrapper']['fields'] = [
    dict(f,ownership='mode+10!=0 owns and deletes source; current Playback play constructs mode0 and borrows source',evidence=[_NEW+'0x1407acfe0.json'])
    if f['name']=='source' else dict(f,type='uint8 own-source flag') if f['name']=='mode' else f
    for f in _by_id['PlaybackAudioWrapper']['fields']]
_by_id['PlaybackAudioWrapper']['fields'].append(_field('storage40',0x40,'void*','owned allocation freed by destructor',_NEW+'0x1407acfe0.json'))
_by_id['PlaybackAudioWrapper']['evidence'].append(_NEW+'0x1407acfe0.json')
_by_id['PlaybackAudioWrapper']['lifetime']['release'] = '7ACFE0 frees heap buffers+1E0/+1D8/+1D0 and+40, destroys native lock+198, conditionally virtual-deletes source when own-source+10!=0, clears source and optionally frees488-byte wrapper'
_by_id['PlaybackAudioWrapper']['unresolved'] = ['Internal resampling state/inline buffer fields not fully reconstructed; native lock implementation not typed beyond observed initialization/destruction.']
_by_id['LibraryGroupUndoAction']['evidence'] += [_NEW+'0x140c171a0.json',_NEW+'0x140c170f0.json']
_by_id['LibraryGroupUndoAction']['lifetime']['retain'] += '; insertC171A0 resolves current typed Project via path, allocates720-byte Group copy, restores retained UUID+320 to newGroup+40, consumes intoBF0200(savedindex,history0); removeC170F0 callsBEF590(history0)'
_by_id['LibraryGroupUndoAction']['unresolved'] = ['Transitive720-byte Group deep-copy fields/lifetime delegated to NoteGroup; saved-index and object-path consistency are native action preconditions.']
_by_id['TrackReferenceUndoAction']['evidence'] += [_NEW+'0x140c14e00.json',_NEW+'0x140c14ce0.json']
_by_id['TrackReferenceUndoAction']['lifetime']['retain'] += '; insertC14E00 resolves typed Track/current Project, allocates536-byte Ref copy, restores ownUUID(action+90), finds targetUUID in library viaBF0760, binds throughC11830 thenC11F40(savedindex,history0). removeC14CE0 extracts extraRef(index-1), posts borrowed removed object synchronously, deletes removedRef'
_by_id['TrackReferenceUndoAction']['unresolved'] = ['Transitive536-byte Reference copy and binding fields/lifetime delegated to NoteGroupReference; native action assumes current targetUUID and saved index remain consistent.']
_T = 'captures/revalidation-20261018/track-retention-v1/action-static-v1/'
_TR = 'captures/revalidation-20261018/track-removal-v1/static-v1/'
MODELS.extend([
    _model('TrackUndoAction','1648-byte Track collection action; vt14159D0F8',[
        _field('target_path',8,'NativeObjectPath','owned copied Project path',_T+'trackActionCtor.json'),
        _field('first_perform',64,'uint8 boolean','scalar; initial1',_T+'trackActionCtor.json'),
        _field('index',72,'int32','scalar',_T+'trackActionCtor.json'),
        _field('removal',76,'uint8 boolean','scalar',_T+'trackActionCtor.json'),
        _field('track_copy',80,'Track','embedded1568-byte owned snapshot',_T+'trackActionCtor.json'),
    ], [('NativeObjectPath','constructed from Project throughD9A550',_T+'trackActionCtor.json'),
        ('Track','C12050 fresh snapshot thenC08820 copies graph',_T+'trackActionCtor.json')],
        ['76DF60 ctor; allocation1648 inBEF3E0/BEFBD0','UndoManager owns action through Project virtualslot7; shared firstperform/undo/redo dispatch',
         'virtual deleting destructor76E000; full body pending capture','history clear/branch replacement'],
        [_T+'trackActionCtor.json',_T+'trackActionReinsert.json',_TR+'actionRemove.json',_TR+'removeCore.json',_L+'native_140befbd0.json'],
        ['Destructor76E000 transitive lifetime pending capture; Track deep-copy fields shared with Track model.']),
    _model('TrackCollectionOperation','48-byte Track insert/remove notification; vt14159D010',[
        _field('vtable',0,'function table pointer','static borrowed',_TR+'removeCore.json'),
        _field('refs',8,'int32 initialized0','native refcount field',_TR+'removeCore.json'),
        _field('retained_link',16,'optional native reference-counted object*','initializedNULL; destructor role follows common descriptor base',_TR+'removeCore.json'),
        _field('index',24,'int32','scalar',_TR+'removeCore.json'),
        _field('display_order',28,'int32','scalar; removed Track+44 captured before deletion',_TR+'removeCore.json'),
        _field('removal',32,'uint8 boolean','scalar',_TR+'removeCore.json'),
        _field('removed_track',40,'Track* or NULL','borrowed during synchronous notification; caller deletes after dispatch',_TR+'removeCore.json'),
    ], [('Track','borrowed removed object',_TR+'removeCore.json'),('NativeObjectPath','D9B120 constructs current Project path',_L+'native_140d9b120.json')],
        ['nativeoperator_new48 in insertion/removal core','D9B120 consumes, synchronousD99CE0 dispatches observer lists',
         'dispatch virtual-deletes after observer rounds; exact slot0 not yet captured','after notification dispatch'],
        [_TR+'removeCore.json',_L+'native_140befbd0.json',_L+'native_140d9b120.json'],
        ['Exact derived notification destructor and semantics of second24-byte display-order-change notification need reconstruction.'],kind='operation'),
])
for _name in ('Project.addTrack','Project.removeTrack'):
    METHODS[_name]['models'] += ['TrackUndoAction','TrackCollectionOperation']
    METHODS[_name]['evidence'] += [_T+'trackActionCtor.json',_T+'trackActionReinsert.json',_TR+'removeCore.json',_L+'native_140befbd0.json']
    METHODS[_name]['unresolved'] = ['Exact action/derived operation destructor and additional display-order-change notification graph pending capture.']
for _name in ('Project.addNoteGroup','Project.removeNoteGroup','Track.addGroupReference'):
    METHODS[_name]['unresolved'] = ['Transitive model copies delegated to Group/Reference models; method-specific UUID/index ownership preconditions are established by referenced bodies.']

_NC = 'captures/revalidation-20261018/name-setters-v1/'
MODELS.append(_model('TrackNameColorUndoAction','96-byte combined Track name/color history action; vt14159DB58; ctor7740C0',[
    _field('target_path',8,'NativeObjectPath','owned copied Track path',_NC+'static-v2/trackActionCtor.json'),
    _field('first_perform',64,'uint8 boolean','scalar; initial1',_NC+'static-v2/trackActionCtor.json'),
    _field('old_name',72,'JuceString','owned reference-counted text',_NC+'static-v2/trackActionCtor.json'),
    _field('new_name',80,'JuceString','owned reference-counted text',_NC+'static-v2/trackActionCtor.json'),
    _field('old_color',88,'uint32 packed color','scalar',_NC+'static-v2/trackActionCtor.json'),
    _field('new_color',92,'uint32 packed color','scalar',_NC+'static-v2/trackActionCtor.json'),
], [('Track','name setter captures same old/newcolor; color setter captures same old/newname',_NC+'static-v1/trackCore.json'),
    ('NativeObjectPath','owned action target',_NC+'static-v2/trackActionCtor.json')],
    ['C0D960/C0D860 allocate96 and7740C0 retains old/newstrings; constructor consumes its string argumentrefs',
     'Track virtualslot7 transfers to history when historyflag1, otherwise setterdeletes action',
     'derived destructor774190 pendingcapture','history clear/branch replacement'],
    [_NC+'static-v1/trackCore.json',_NC+'static-v4/trackColorCore.json',_NC+'static-v2/trackActionCtor.json'],
    ['Exact destructor774190/undoC14930/redoC14850 require fullbody capture.']))
for _id,_vt,_allocation,_ev,_extra in (
    ('TrackAppearanceOperation','0x14159D980',24,_NC+'static-v1/trackCore.json',[]),
    ('TrackOrderOperation','0x14159CF70',24,_L+'native_140befbd0.json',[]),
    ('MixerGainFxOperation','0x14159DB40',32,'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json',
     [_field('changed',24,'uint8','scalar; set1 for gain/pan/FX change','captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json')]),
    ('MixerMuteSoloOperation','0x14159DDC0',24,'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json',[]),
    ('MixerPresetOperation','0x14159D998',24,'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json',[]),
):
    MODELS.append(_model(_id,str(_allocation)+'-byte notification descriptor; vtable'+_vt,[
        _field('vtable',0,'function table pointer','static borrowed',_ev),
        _field('refs',8,'int32 initialized0','native reference-count field',_ev),
        _field('retained_link',16,'optional native refcounted object*','initializedNULL; common destructor releases if nonNULL',_ev),
        *_extra,
    ], [('NativeObjectPath','D9B120 constructs receiverpath',_L+'native_140d9b120.json')],
        ['native inline allocation/zero initialization by setter/commit','D9B120 consumes; synchronous observerdispatch viaD99CE0',
         'virtual deleting destructor afterdispatch; derivedslot0 needs exactconfirmation','after observerdispatch'],
        [_ev,_L+'native_140d9b120.json',_L+'native_140d99ce0.json'],
        ['Derived virtual destructor needs exactcapture; no unobserved payload or padding inferred.'],kind='operation'))
for _name in ('Track.setName','Track.setDisplayColor'):
    METHODS[_name]['models'] += ['TrackNameColorUndoAction','TrackAppearanceOperation']
    METHODS[_name]['evidence'] += [_NC+'static-v1/trackCore.json',_NC+'static-v4/trackColorCore.json',_NC+'static-v2/trackActionCtor.json']
    METHODS[_name]['unresolved'] = ['Track name/color action destructor/undo/redo pending complete capture; color parsing coercion rules remain permethod-body evidence, not a new public SDK contract.']
METHODS['Track.setBounced']['models'].append('TrackAppearanceOperation')
for _name in ('TrackMixer.setGainDecibel','TrackMixer.setPan','TrackMixer.setMuted','TrackMixer.setSolo','TrackMixer.setFxParams'):
    METHODS[_name]['models'] += ['MixerGainFxOperation','MixerMuteSoloOperation','MixerPresetOperation']
for _name in ('Project.addTrack','Project.removeTrack'):
    METHODS[_name]['models'].append('TrackOrderOperation')

_by_id = {m['id']:m for m in MODELS}
_by_id['TrackCollectionOperation']['evidence'].append(_NEW+'0x14070c350.json')
_by_id['TrackCollectionOperation']['lifetime']['release'] = '70C350 decrements optional retained_link+10 objectrefs+8, virtual-deletes if last, optionally frees descriptor; removed_track+28 stays borrowed'
_by_id['TrackCollectionOperation']['unresolved'] = ['Meaning/producers of optional retained_link beyond NULL initialization not reconstructed.']

_by_id['TrackUndoAction']['evidence'].append(_NEW+'0x14076e000.json')
_by_id['TrackUndoAction']['lifetime']['release'] = '76E000 destroys embedded Track+50 via76E060, frees both NativeObjectPath vectors+20/+8, optionally frees action'
_by_id['TrackUndoAction']['unresolved'] = ['Track snapshot transitive field ownership follows Track/Group/Reference/Mixer models; base action target path follows NativeObjectPath.']
_by_id['TrackNameColorUndoAction']['evidence'] += [_NEW+'0x140774190.json',_NEW+'0x140c14930.json',_NEW+'0x140c14850.json']
_by_id['TrackNameColorUndoAction']['lifetime']['release'] = '774190 releases newString+50 thenoldString+48, destroys both NativeObjectPath vectors+20/+8, optionally frees96-byte action'
_by_id['TrackNameColorUndoAction']['lifetime']['retain'] += '; undoC14930 resolves typedTrack thenC0D860(oldcolor,history0) andC0D960(retainedoldname,history0); redoC14850 usesnewcolor/newname; firstperformD9A530 skips duplicate initial edit'
_by_id['TrackNameColorUndoAction']['unresolved'] = ['Resolved path and saved-index/type consistency are native action preconditions; transitive shared path/String ownership handled by shared models.']
for _operation in ('TrackAppearanceOperation','TrackOrderOperation','MixerMuteSoloOperation','MixerPresetOperation'):
    _by_id[_operation]['evidence'].append(_NEW+'0x14070cc70.json')
    _by_id[_operation]['lifetime']['release'] = '70CC70 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor'
    _by_id[_operation]['unresolved'] = ['NonNULL retained_link producers beyond currentNULL initializer not reconstructed.']
_by_id['MixerGainFxOperation']['evidence'].append(_NEW+'0x14070c290.json')
_by_id['MixerGainFxOperation']['lifetime']['release'] = '70C290 releases optional refcounted link+10 then optionally frees descriptor; dispatch consumes descriptor'
_by_id['MixerGainFxOperation']['unresolved'] = ['NonNULL retained_link producers beyond currentNULL initializer not reconstructed.']
for _name in ('Project.addTrack','Project.removeTrack','Track.setName','Track.setDisplayColor'):
    METHODS[_name]['unresolved'] = ['Transitive field/path ownership follows referenced model records; native action assumes current saved target path is valid.']

_by_id['AudioRenderPacket']['fields'] += [
    _field('entries_begin',0,'AudioRenderEntry*','owned vector storage; element stride400',_NEW+'0x140746cc0.json'),
    _field('entries_end',8,'AudioRenderEntry*','one-past used element',_NEW+'0x140746cc0.json'),
    _field('entries_capacity',16,'AudioRenderEntry*','one-past capacity; deallocation computes400*((cap-begin)/400)',_NEW+'0x140746cc0.json'),
]
_by_id['AudioRenderPacket']['relationships'].append(dict(target='AudioRenderEntry',relation='owns400-byte vector elements',evidence=[_NEW+'0x140746cc0.json']))
_by_id['AudioRenderPacket']['evidence'].append(_NEW+'0x140746cc0.json')
_by_id['AudioRenderPacket']['lifetime']['release'] = '746CC0 destroys entries through747320(begin,end), frees vector storage and zeroes all3vectorpointers; callerB51F90 separately frees outerpacket'
_by_id['AudioRenderPacket']['unresolved'] = ['Producer constructor/allocation and any field after24-byte vector header not yet reconstructed.']
MODELS.extend([
    _model('AudioRenderEntry','400-byte element in AudioRenderPacket vector',[],[],
        ['producer constructor unresolved','owned by packet vector','747320 dispatches element destruction; complete capture pending','packet drain/disposal'],
        [_NEW+'0x140746cc0.json'],['Concrete pointer/scalar fields, producer constructor and element destructor require747320 downstream analysis.'],kind='container_element'),
    _model('AudioRenderSlot','3200-byte native record; stream embeds128 per streamside; destructor7498F0',[
        _field('object40',0x40,'native object pointer','owned; destructor1DD1D0 thennativefree',_NEW+'0x1407498f0.json'),
        _field('object48',0x48,'native object pointer','owned; destructor1DD1D0 thennativefree',_NEW+'0x1407498f0.json'),
        *[_field('vector'+hex(o)[2:],o,'24-byte native vector header','owned backing allocation;7035C0 destroys storage',_NEW+'0x1407498f0.json')
          for o in (0x920,0x938,0x958,0x970,0x988,0x9A0,0x9B8,0x9D0)],
        _field('shared_control',0x9F8,'shared control-block pointer','owned strong reference; strong+8/weak+12 decremented on destruction',_NEW+'0x1407498f0.json'),
    ],[],['native streamarray constructor unresolved','owned inline record; native sharedcontrolblock for lastfield',
           '7498F0 releases strong/weak controlblock, vectorstorage and bothownedobjects','stream disposal/reinitialization'],
        [_NEW+'0x1407498f0.json',_L+'native_140b52ea0.json'],
        ['Producer initialization/constructor and methods must type unused fields, vector element types and ownedobject40/48 concrete types.'],kind='container_element'),
])
_by_id['AudioOutputStream']['fields'] += [
    _field('render_slots_A',0x130,'AudioRenderSlot[128]; stride3200','embedded fixed array; destructor ehvec_dtor(base,3200,128,7498F0)',_L+'native_140b52ea0.json'),
    _field('render_slots_B',0x74418,'AudioRenderSlot[128]; stride3200','embedded fixed array; destructor ehvec_dtor(base,3200,128,7498F0)',_L+'native_140b52ea0.json'),
]
_by_id['AudioOutputStream']['relationships'] += [dict(target='AudioRenderSlot',relation='two embedded128-element arrays',evidence=[_L+'native_140b52ea0.json']),
    dict(target='AudioQueueNode',relation='owns two cyclic packet queues',evidence=[_L+'native_140b51f90.json'])]

for _cls in ('Project','Track','TrackMixer','PlaybackControl'):
    METHODS[_cls+'.isMemoryManaged']['evidence'].append(_E)
    METHODS[_cls+'.isMemoryManaged']['unresolved'] = []
_by_id['Project']['fields'] = [dict(f,name='is_memory_managed',type='uint8 boolean; primary slot1 70A620 returns this value',
                                   ownership='scalar; base constructor initializes0',evidence=[_NEW+'0x140d9ac20.json',_E])
                              if f['name']=='base_flag34' else f for f in _by_id['Project']['fields']]

_AUDIO = 'captures/revalidation-20261020/audio-acquisition/'
_by_id = {m['id']:m for m in MODELS}
_by_id['AudioSampleBuffer']['fields'] = [dict(f,name='is_clear',type='uint8 boolean',ownership='scalar; fullclear sets1, partialclear sets0;flag1 skipszeroing',
                                           evidence=[_AUDIO+'static-v1/audioBufferClearRange.json'])
                                      if f['name']=='inline_storage_flag' else f for f in _by_id['AudioSampleBuffer']['fields']]
_by_id['AudioSampleBuffer']['fields'].append(_field('inline_channel_pointers',0x20,'float*[32]','self-relative inlinecache chosen whenchannels<32; otherwise usesheap pointertable',_AUDIO+'static-v2/buildOwnedAudioBlock.json'))
_by_id['AudioSampleBuffer']['evidence'] += [_AUDIO+'static-v1/audioBufferClearRange.json',_AUDIO+'static-v2/buildOwnedAudioBlock.json']
_by_id['AudioSampleBuffer']['unresolved'] = ['Complete default/copy constructor and exact resizing allocation policy remain to reconstruct; observed rawlayout covers0..288 without inventedpadding.']
_by_id['AudioRenderPacket']['native_identity'] = '32-byte native owned audio block; constructor B53360; vector elementstride400'
_by_id['AudioRenderPacket']['fields'] += [
    _field('block_index',24,'int32','scalar; constructor incomingblockindex',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('field1C',28,'int32 initialized0','scalar; semantic use not reconstructed',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
]
_by_id['AudioRenderPacket']['evidence'] += [_AUDIO+'static-v2/buildOwnedAudioBlock.json',_AUDIO+'static-v2/streamProducePublish.json',_AUDIO+'static-v1/streamMixQueuedBlock.json']
_by_id['AudioRenderPacket']['lifetime']['construct'] = 'B53360 allocates32-byte header, initializesvectorNULL, index+18 frominput,+1C0, builds400-byte entries from render sources'
_by_id['AudioRenderPacket']['lifetime']['retain'] = 'B52290 produces and transfers block pointer to activequeueA via746D60; failed/stale production or discardedqueueB blocks are destroyed/free; synchronous pull owns cachepointer'
_by_id['AudioRenderPacket']['unresolved'] = ['Meaning/use of field1C afterinitial0 unresolved; complete400-byte element ownership follows AudioRenderEntry.']
_by_id['AudioRenderEntry']['fields'] += [
    _field('key_bits',0,'uint64 bits fromsourceEntry+16','scalar/pointer identity unresolved',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('samples',8,'AudioSampleBuffer','embedded; takes planardata ownership from generatedbuffer',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('events_begin',304,'native16-byte elementvector begin*','owned vectorstorage; exactelement type unresolved',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('events_end',312,'native16-byte elementvector end*','one-pastused',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('events_capacity',320,'native16-byte elementvector capacity*','one-pastcapacity',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('mode148',328,'int32 initialized0','scalar; meaning unresolved',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('value150',336,'uint64 bits initialized0','scalar; meaning unresolved',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('text158',344,'JuceString','owned retained text; initializedempty, copied fromsource metadata',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('data160',352,'16-byte nativearray header','owned storage; element/destructor type unresolved',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('value170',368,'uint32 bits; default1060320051','scalar; source metadataDWORD+24; arithmetic type not yet proven',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('value174',372,'int32','scalar; source metadataDWORD+28',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('value178',376,'int32','scalar; source metadataDWORD+32',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    _field('data180',384,'16-byte nativearray header','owned storage; copiesmetadata+40 withcount+52',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
]
_by_id['AudioRenderEntry']['relationships'] += [dict(target='AudioSampleBuffer',relation='embeds planarbuffer at+8',evidence=[_AUDIO+'static-v2/buildOwnedAudioBlock.json'])]
_by_id['AudioRenderEntry']['evidence'] += [_AUDIO+'static-v2/buildOwnedAudioBlock.json',_AUDIO+'static-v1/streamMixQueuedBlock.json']
_by_id['AudioRenderEntry']['lifetime']['construct'] = 'B53360 creates400-byte stack value with owned samples/events/metadata; vector insertion7473E0 or growth746FA0 clones/transfers into ownedpacket'
_by_id['AudioRenderEntry']['unresolved'] = ['Exact7473E0 copy/747320 destruction musttypeevents andmetadataarray elements; sourcekeybits and metadatasemantics remain unresolved.']

_by_id['AudioOutputStream']['evidence'].append(_NEW+'0x140b53080.json')
_by_id['AudioOutputStream']['lifetime']['construct'] = 'B53080(this,config) stores borrowed config+8, blocksize fromconfig+1A4, sample rate from+1A8; constructs bothcyclicqueues via746B00, mainrenderpoolB62A00, embeddedsourceB3F740 andpositionB456B0; registers listener+30'
_by_id['AudioOutputStream']['fields'] += [
    _field('listener30',0x30,'native secondary listener subobject; vt141595C50','embedded; registeredwith14191D0F0 viaF43C60, removedF43BA0',_NEW+'0x140b53080.json'),
    _field('registration40',0x40,'native listener subobject','embedded; constructedF50C10 thenvt141595CD0',_NEW+'0x140b53080.json'),
    _field('flag70',0x70,'uint8','scalar; ctor1',_NEW+'0x140b53080.json'),
    _field('lookahead_blocks',0x120,'int32','ctor4 thenmax(preference,2)',_NEW+'0x140b53080.json'),
]
_by_id['AudioInitContext']['fields'] += [
    _field('configuration1A0',0x1A0,'uint64 bits','borrowed configuration; lowerDWORD semantics unresolved; upperDWORD blocksize separatelytyped',_NEW+'0x140b53080.json'),
    _field('block_size',0x1A4,'int32','scalar copied intoStream+10',_NEW+'0x140b53080.json'),
    _field('sample_rate',0x1A8,'int32','scalar copied intoStream+14',_NEW+'0x140b53080.json'),
    _field('text1B0',0x1B0,'JuceString','borrowedcontextfield; retainedtemporarily bystreamctor',_NEW+'0x140b53080.json'),
    _field('text1B8',0x1B8,'JuceString','borrowedcontextfield; retainedtemporarily bystreamctor',_NEW+'0x140b53080.json'),
]
_by_id['AudioInitContext']['fields'] = [dict(f,type='Project*',ownership='borrowed Project passed toboth embeddedsource constructors',evidence=[_NEW+'0x140b53080.json',_L+'native_140b3f740.json'])
                                     if f['name']=='source' else f for f in _by_id['AudioInitContext']['fields']]
_by_id['AudioInitContext']['evidence'].append(_NEW+'0x140b53080.json')
_by_id['AudioSourceReset']['evidence'].append(_L+'native_140b3f740.json')
_by_id['AudioSourceReset']['fields'] += [
    _field('mode28',0x28,'uint8','constructor fourtharg; meaning unresolved',_L+'native_140b3f740.json'),
    _field('render_pool',0x280,'AudioRenderPool','embedded; constructorB62A00(mode1)',_L+'native_140b3f740.json'),
    _field('flag742F8',0x742F8,'int32','constructor0; meaning unresolved',_L+'native_140b3f740.json'),
]
_by_id['AudioSourceReset']['fields'] = [dict(f,type='AudioSourceTrackRecord**',ownership='ownedarray of independently allocated56-byte pertrackrecords',evidence=[_L+'native_140b3f740.json'])
                                     if f['name']=='track_sources' else f for f in _by_id['AudioSourceReset']['fields']]
_by_id['AudioSourceReset']['lifetime']['construct'] = 'B3F740 storesProject+8,mode/position/rate, initializesbothAudioSampleBuffers andrenderpoolB62A00; createsone56-byte record perProjectTrack and initializesviaB3E630'
_by_id['AudioPositionReset']['fields'] += [
    _field('enabled10',0x10,'uint8','ctor1',_L+'native_140b456b0.json'),
    _field('value14',0x14,'int32','ctor0; semantics unresolved',_L+'native_140b456b0.json'),
    _field('project',0x18,'Project*','borrowed',_L+'native_140b456b0.json'),
    _field('time_axis_copy',0x20,'TimeAxis','embedded ownedcopy fromProject+48',_L+'native_140b456b0.json'),
    _field('channel_states_begin',0x88,'AudioPositionChannelState*','ownedvectorstorage; elementstride24; ctorensures8elements',_L+'native_140b456b0.json'),
    _field('channel_states_end',0x90,'AudioPositionChannelState*','onepastused',_L+'native_140b456b0.json'),
    _field('channel_states_capacity',0x98,'AudioPositionChannelState*','onepastcapacity',_L+'native_140b456b0.json'),
    _field('init_rate',0xA8,'double','constructorinput; native sourceinit inputs not certifiedas publicABI',_L+'native_140b456b0.json'),
]
_by_id['AudioPositionReset']['evidence'].append(_L+'native_140b456b0.json')
_by_id['AudioPositionReset']['lifetime']['construct'] = 'B456B0 initializesposition/flags, borrowsProject, copiesembeddedTimeAxis, creates8zero24-byte channelstate elements, initializeshistory/coefficient fields thenB44F30'
_by_id['Project']['native_identity'] += '; nativefactory allocation392 bytes'
_by_id['Project']['evidence'].append(_L+'native_140bca890.json')
_by_id['Project']['lifetime']['construct'] += '; factoryBCA890 Projectbranch allocates392, invokesBF0830, setsmanagedflag+34=1'
_by_id['Project']['unresolved'] = ['Auxiliary subobject field semantics and Project-copy variant behavior need continued reconstruction; exact constructor/destructor/allocation392 and global registration are now traced.']
MODELS.extend([
    _model('AudioSourceTrackRecord','56-byte pertrackrecord allocated byB3F740',[
        _field('track',0,'Track*','borrowed currentProjecttrack',_L+'native_140b3f740.json'),
        *[_field('object'+hex(o)[2:],o,'nativepointer initializedNULL','ownership/concrete typependingB3E630/741F90',_L+'native_140b3f740.json') for o in (8,16,24,32,40,48)],
    ], [('Track','borrowed',_L+'native_140b3f740.json')],
        ['B3F740 allocates56/initpointers thenB3E630(source,index)','owned in SourceResettrackarray',
         '741F90 array destructor pendingcapture','source tracklist update/stream disposal'],
        [_L+'native_140b3f740.json',_L+'native_140b3eee0.json'],['B3E630 and741F90 musttypeall6pointers and their ownedobject lifetimes.']),
    _model('AudioRenderPool','embedded renderpool; ctorB62A00;128inline3200-byte records',[
        _field('records',8,'AudioRenderSlot[128]; stride3200','embeddedfixedarray',_L+'native_140b52ea0.json'),
    ], [('AudioRenderSlot','embeds128',_L+'native_140b52ea0.json')],
        ['B62A00(mode1); completeconstructorpending','ownedembeddedpool','containingStream/Source destructor invokes128-record ehvector destructor7498F0','stream/source disposal'],
        [_NEW+'0x140b53080.json',_L+'native_140b3f740.json',_L+'native_140b52ea0.json'],['Poolheader and all trailingqueue/vector state requireB62A00 fullbody.']),
    _model('AudioPositionChannelState','24-byte zero-initialized native element;8entries inposition source vector',[
        _field('value0',0,'uint64 bits initialized0','scalar; semanticsnotyettraced',_L+'native_140b456b0.json'),
        _field('value8',8,'uint64 bits initialized0','scalar; semanticsnotyettraced',_L+'native_140b456b0.json'),
        _field('value10',16,'uint64 bits initialized0','scalar; semanticsnotyettraced',_L+'native_140b456b0.json'),
    ],[],['B456B0 zeros8elements','ownedbyvector','vectorbacking freed byposition destructor via7035C0','position reset/disposal'],
        [_L+'native_140b456b0.json'],['B44F30/init/audio processing mustestablish numerical types and meanings.'],kind='container_element'),
])

_by_id = {m['id']:m for m in MODELS}
_by_id['AudioRenderEntry']['evidence'] += [_NEW+'0x1407473e0.json',_NEW+'0x140747320.json',_NEW+'0x140718ce0.json',_NEW+'0x140707770.json']
_by_id['AudioRenderEntry']['lifetime']['construct'] = 'B53360 creates400-byte stackvalue;7473E0 moveconstructs entry:747520 moves AudioSampleBuffer, consumes vector+130, metadataString+158 and bothnativearray headers, clears all sourceowners'
_by_id['AudioRenderEntry']['lifetime']['retain'] = 'owned by packetvector; elementmove transfers reference owners, does not retain/copy sourcebuffers'
_by_id['AudioRenderEntry']['lifetime']['release'] = '747320(begin,end) iteratesstride400:718CE0(entry+158) destroys metadata,707770(entry+130) frees16-byteelement vectorstorage, nativefree(entry.samples.storage+20)'
_by_id['AudioRenderEntry']['unresolved'] = ['Need747520 tofinish samplesmove; event16-byteelements andmetadatafirstarray elementsemantics unresolved; sourcekeybits and scalarsemantic names remain unknown.']
_by_id['AudioRenderEntry']['relationships'].append(dict(target='AudioRenderMetadata',relation='embeds metadata at+158',evidence=[_NEW+'0x140718ce0.json']))
_by_id['AudioRenderPool']['evidence'].append(_NEW+'0x140b62a00.json')
_by_id['AudioRenderPool']['fields'] += [
    _field('mode0',0,'uint8','constructorarg2',_NEW+'0x140b62a00.json'),
    _field('value64008',409608,'uint64 bits','ctor0; semantics unresolved',_NEW+'0x140b62a00.json'),
    _field('value64018',409624,'uint64 bits','ctor8192; semantics unresolved',_NEW+'0x140b62a00.json'),
    _field('value64020',409632,'int32','ctor0; semantics unresolved',_NEW+'0x140b62a00.json'),
    _field('aligned64K_begin',409640,'pointer to32-byte-aligned64KB storage','ownednativevectorallocation; storesoriginalallocation atpointer-8',_NEW+'0x140b62a00.json'),
    _field('aligned64K_end',409648,'pointer','begin+65536 afterzero-initialization',_NEW+'0x140b62a00.json'),
    _field('aligned64K_capacity',409656,'pointer','begin+65536',_NEW+'0x140b62a00.json'),
    _field('aligned32K_begin',409664,'pointer to32-byte-aligned32KB storage','ownednativevectorallocation; storesoriginalallocation atpointer-8',_NEW+'0x140b62a00.json'),
    _field('aligned32K_end',409672,'pointer','begin+32768 afterzero-initialization',_NEW+'0x140b62a00.json'),
    _field('aligned32K_capacity',409680,'pointer','begin+32768',_NEW+'0x140b62a00.json'),
    _field('value64058',409688,'uint64 bits','ctor0; semantics unresolved',_NEW+'0x140b62a00.json'),
    _field('flag74060',475232,'uint8','ctor0; semantics unresolved',_NEW+'0x140b62a00.json'),
]
_by_id['AudioRenderPool']['lifetime']['construct'] = 'B62A00(this,mode,slotflag) calls ehvec_ctor(records+8,size3200,count128,B60990,7498F0), allocateszeroed64KB/32KB alignedvectors, assigns eachslot byte+9=slotflag and DWORD+50=ordinal0..127'
_by_id['AudioRenderPool']['unresolved'] = ['B60990 required for full3200-byte slot initialization; poolnumeric field/vector elementsemantics and unobserved range0x64060..0x7405F remain unknown rather than padding.']
_by_id['AudioSourceTrackRecord']['fields'] = [dict(f,type='native64-bit bits initialized0',ownership='no release in observed arraydestructor; semantics unresolved')
                                          if f['offset'] in (8,16,24,32) else f for f in _by_id['AudioSourceTrackRecord']['fields']]
_by_id['AudioSourceTrackRecord']['fields'] = [dict(f,name='reader',type='AudioReaderWrapper*',ownership='owned; replaced/deleted inB3E630 and741F90',evidence=[_NEW+'0x140b3e630.json',_NEW+'0x140741f90.json'])
                                          if f['offset']==40 else dict(f,name='transport',type='NativeAudioTransport*',ownership='owned; replaced/deleted inB3E630 and741F90',evidence=[_NEW+'0x140b3e630.json',_NEW+'0x140741f90.json'])
                                          if f['offset']==48 else f for f in _by_id['AudioSourceTrackRecord']['fields']]
_by_id['AudioSourceTrackRecord']['evidence'] += [_NEW+'0x140b3e630.json',_NEW+'0x140741f90.json']
_by_id['AudioSourceTrackRecord']['lifetime']['release'] = '741F90 removes eachpointer, deletes transport+30 thenreader+28 thennativefrees56-byte record; finally freesowningarray backingallocation'
_by_id['AudioSourceTrackRecord']['unresolved'] = ['Fields+8/+10/+18/+20 remain initialized0 without knownuse in captured constructor/consumer/destructor; concrete reader/transport transitive ownership pendingmodel captures.']
MODELS.extend([
    _model('AudioRenderMetadata','56-byte metadata aggregate atAudioRenderEntry+158; destructor718CE0',[
        _field('text',0,'JuceString','owned retainedtext; move replaces sourcewithempty',_NEW+'0x1407473e0.json'),
        _field('array8_data',8,'nativearray pointer','owned; elementcleanup71D730 thennativefree',_NEW+'0x140718ce0.json'),
        _field('array8_capacity',16,'int32','scalar; moved',_NEW+'0x1407473e0.json'),
        _field('array8_count',20,'int32','scalar; moved',_NEW+'0x1407473e0.json'),
        _field('value18',24,'uint32 bits','default1060320051; arithmetic/semantics unresolved',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
        _field('value1C',28,'int32','used aschannelcount whenpositive',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
        _field('value20',32,'int32','scalar; semantics unresolved',_NEW+'0x1407473e0.json'),
        _field('array28_data',40,'nativearray pointer','ownedtrivialelement storage; destructor clearscount andnativefree',_NEW+'0x140718ce0.json'),
        _field('array28_capacity',48,'int32','scalar',_NEW+'0x1407473e0.json'),
        _field('array28_count',52,'int32','scalar; determines2*channels whenvalue1C<=0',_AUDIO+'static-v2/buildOwnedAudioBlock.json'),
    ],[],['B53360 initializes/copiesmetadata;7473E0 moveconsumes all3owners','owned asentryvalue',
           '718CE0 freesarray28, destroysarray8elements71D730/freesstorage, releasesString','entry destruction/move'],
        [_NEW+'0x140718ce0.json',_NEW+'0x1407473e0.json',_AUDIO+'static-v2/buildOwnedAudioBlock.json'],
        ['Firstarray concreteelement layout/destructor and secondarray POD elementtype unresolved; scalarvalue18/value20 semantic names unresolved.'],kind='embedded_value'),
    _model('AudioReaderWrapper','40-byte polymorphic readerwrapper; vt1415B9798',[
        _field('reader',8,'native reader handle*','constructor storesEC5E10 result; conditionalownership rolependingdestructor',_NEW+'0x140b3e630.json'),
        _field('own_reader',16,'uint8 flag','ctor1; ownership interpretationpendingdestructor',_NEW+'0x140b3e630.json'),
        _field('position',24,'int64 bits','ctor0; position meaningnotyetproven',_NEW+'0x140b3e630.json'),
        _field('flag20',32,'uint8','ctor0; meaning unresolved',_NEW+'0x140b3e630.json'),
    ],[],['B3E630 allocates40/nativeinline initialization afteraudioassetlookupEC5E10','owned bySourceTrackRecord+28',
           '741F90 invokes virtualdeletingdestructor; specificslot0pending','sourcefile/track change orstreamdisposal'],
        [_NEW+'0x140b3e630.json',_NEW+'0x140741f90.json'],['Concrete readerhandle class/refownership and wrapper virtualdestructor pending.']),
    _model('NativeAudioTransport','224-byte polymorphic transport allocatedB3E630; ctorE77870',[],[],
        ['B3E630 allocates224, E77870, configuresE77510(readerwrapper,readAhead65536-or0,thread-orNULL,sourceRate)',
         'owned bySourceTrackRecord+30; readerwrapper separatelyowned at+28',
         '741F90 invokes transport virtualdeletingdestructor before readerwrapper','track source replacement/streamdisposal'],
        [_NEW+'0x140b3e630.json',_NEW+'0x140741f90.json'],['E77870/E77510 concretefields/borrowing andvirtualdestructor require fullfunction captures.']),
])
_by_id['Track']['evidence'] += [_NEW+'0x140c12250.json',_NEW+'0x140c08820.json',_NEW+'0x140c0dac0.json']
_by_id['Track']['lifetime']['construct'] += '; copy ctor C12250 calls fresh ctor then C08820 assignment: copies name/color/order/bounced, Mixer, main Group and main Ref; clones every extra Ref into fresh536-byte allocation and parents it to destination'
_by_id['Track']['unresolved'] = ['Base-field meanings delegated to shared NestedObject; Track weak-target/base destruction must be included there.',
                               'Main Group/Ref deep-copy details delegated to those models; Track clone retains fresh main-group UUID and constructor target binding.']
_by_id['TrackMixer']['evidence'] += [_NEW+'0x140c0e9e0.json','captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerPrepare.json',
                                  'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json']
_by_id['TrackMixer']['lifetime']['construct'] += '; copy ctor C0E9E0 initializes208-byte layout with snapshotNULL then C0BE50 copies metadata/name/scalars/FX, never source snapshot'
_by_id['MixerUndoAction']['fields'].insert(0,_field('target_path',8,'NativeObjectPath','owned copied target path',
                                                 'captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json'))
_by_id['MixerUndoAction']['fields'].insert(1,_field('first_perform',64,'uint8 boolean','initial1; first perform clears without redo',
                                                 'captures/revalidation-20261018/mixer-setters-v1/static-v3/actionFirstPerform.json'))
_by_id['MixerUndoAction']['evidence'] += ['captures/revalidation-20261018/mixer-setters-v1/static-v2/mixerCommit.json',
    'captures/revalidation-20261018/mixer-setters-v1/static-v3/actionUndo.json','captures/revalidation-20261018/mixer-setters-v1/static-v3/actionRedo.json']
_by_id['MixerUndoAction']['lifetime']['retain'] += '; actionRedo C14670 resolves NativeObjectPath/D9A2E0 to typed Mixer, snapshots current, assigns action+48; actionUndo C14760 uses action+118; both commit(history0)'
_by_id['MixerUndoAction']['unresolved'] = ['Action destructor lifetime graph remains to reconstruct; NativeObjectPath shared owner handles exact identity/path layout.']
for _name,_vas,_models,_remaining in (
    ('Project.addNoteGroup',['140bf0200','14076dcb0'],['LibraryGroupUndoAction','ModelCollectionOperation'],
     ['Insertion core consumes holder and sets parent, negative index appends; explicit index at/after count appends. Undo/redo/destructor graph still incomplete.']),
    ('Project.removeNoteGroup',['140bef590','14076dcb0'],['LibraryGroupUndoAction','ModelCollectionOperation','Track','NoteGroupReference'],
     ['Removes every extra reference whose target matches group before library deletion. Action undo/redo and operation lifetime remain incomplete.']),
    ('Track.addGroupReference',['140c11f40','140773e10'],['TrackReferenceUndoAction','ModelCollectionOperation'],
     ['Core consumes holder and sets parent; insertion<=0 sorted, >0 explicit extras insertion-1. Dispatch and action destructor graph incomplete.']),
    ('Track.clone',['140c12250','140c08820'],[],
     ['Complete transitive NoteGroup/Reference clone fields delegated to corresponding models; allocation-failure unwind not reconstructed.']),
    ('Track.getDuration',['140c0dac0'],[],[]),
):
    METHODS[_name]['evidence'] += [_NEW+'0x'+v+'.json' for v in _vas]
    METHODS[_name]['models'] += _models
    METHODS[_name]['unresolved'] = _remaining

# Final reconciliation: later capture reviews supersede provisional gaps above.
_by_id = {m['id']: m for m in MODELS}
_by_id['AudioRenderSlot']['fields'] += [
    _field('slot_flag', 9, 'uint8', 'set from pool constructor slotflag argument', _NEW+'0x140b62a00.json'),
    _field('ordinal', 0x50, 'int32', 'assigned 0..127 by pool constructor', _NEW+'0x140b62a00.json'),
]
_by_id['AudioRenderSlot']['evidence'].append(_NEW+'0x140b62a00.json')
_by_id['MixerUndoAction']['unresolved'] = []
for _name in ('Project.addNoteGroup', 'Project.removeNoteGroup', 'Track.addGroupReference'):
    METHODS[_name]['unresolved'] = []
METHODS['Track.clone']['unresolved'] = []
for _name in ('LibraryGroupUndoAction', 'TrackReferenceUndoAction', 'TrackUndoAction', 'TrackNameColorUndoAction'):
    _by_id[_name]['unresolved'] = []
for _name in ('Track.setName', 'Track.setDisplayColor'):
    if _name in METHODS:
        METHODS[_name]['unresolved'] = []

_by_id['AudioSampleBuffer']['evidence'].append(_NEW+'0x140747520.json')
_by_id['AudioSampleBuffer']['lifetime']['retain'] = '747520 move transfers allocation+18 and dimensions/allocationbytes/clearflag; >=32 channels transfers plane pointer, <32 rebuilds destination inline plane pointers; source dimensions/bytes/storage cleared'
_by_id['AudioRenderEntry']['unresolved'] = ['Event16-byte element semantics, sourcekey and metadata scalar/array element semantics remain unknown; samples move is established by747520.']
_by_id['AudioRenderEntry']['evidence'].append(_NEW+'0x140747520.json')
_by_id['AudioRenderMetadata']['fields'][1]['type'] = 'native array of16-byte owning element headers*'
_by_id['AudioRenderMetadata']['evidence'].append(_NEW+'0x14071d730.json')
_by_id['AudioRenderMetadata']['lifetime']['release'] += ';71D730 iterates16-byte elements, clears element count+12 and nativefrees element pointer+0, then clears outercount'
_by_id['AudioReaderWrapper']['fields'][0]['ownership'] = 'owned iff own_reader+10 !=0;7CA5A0 clears pointer then invokes reader virtual deleting destructor'
_by_id['AudioReaderWrapper']['fields'][1]['ownership'] = 'constructor1; controls ownership of reader+8'
_by_id['AudioReaderWrapper']['lifetime']['release'] = '7CA5A0 deletes reader+8 iff flag+10, clears pointer, optionally frees wrapper; nonowning mode only clears pointer'
_by_id['AudioReaderWrapper']['evidence'].append(_NEW+'0x1407ca5a0.json')
_by_id['AudioReaderWrapper']['unresolved'] = ['Concrete readerhandle class and its transitive fields/lifetime remain unresolved.']
_by_id['AudioRenderSlot']['native_identity'] += '; ctorB60990, vt141596058'
_by_id['AudioRenderSlot']['evidence'].append(_NEW+'0x140b60990.json')
_slot_known = {f['offset'] for f in _by_id['AudioRenderSlot']['fields']}
for _offset,_type,_initial in [(8,'uint32 bits',256),(12,'uint64 bits',0),(20,'uint64 bits',0),(28,'uint64 bits',0),(36,'uint32 bits',8192),(40,'uint32 bits',0),(44,'uint32 bits',0),(48,'uint64 bits',0),(56,'uint32 bits',8192),(60,'uint16 bits',0),(84,'uint32 bits',0),(1112,'uint64 bits',0)]:
    if _offset not in _slot_known:
        _by_id['AudioRenderSlot']['fields'].append(_field('raw_'+hex(_offset),_offset,_type,'constructor bits '+str(_initial)+'; semantic type unresolved',_NEW+'0x140b60990.json'))
for _base in (1248,1400,1552,1704,1856,2008,2160,2312):
    for _delta,_type,_initial in ((0,'uint32 bits',0),(4,'int32',-1),(8,'uint64 bits',0),(16,'uint64 bits',0x8000000000000000)):
        _offset = _base+_delta
        _by_id['AudioRenderSlot']['fields'].append(_field('raw_'+hex(_offset),_offset,_type,'constructor bits '+str(_initial)+'; semantic type unresolved',_NEW+'0x140b60990.json'))
_by_id['AudioRenderSlot']['fields'] += [
    _field('shared_mixer',2544,'TrackMixer*','shared owner; points inside224-byte controlblock containing208-byte Mixer at+10',_NEW+'0x140b60990.json'),
    _field('zeroed_bytes_A',2560,'uint8[512]','embedded; ctor memset0',_NEW+'0x140b60990.json'),
    _field('zeroed_bytes_B',3072,'uint8[128]','embedded; ctor eight OWORD stores0',_NEW+'0x140b60990.json'),
]
_by_id['AudioRenderSlot']['lifetime']['construct'] = 'B60990 initializes3200-byte record and allocates224-byte shared controlblock vt1415960B8, strong/weak1 and embedded TrackMixer+10; pool then sets slotflag/ordinal'
_by_id['AudioRenderSlot']['relationships'].append(dict(target='TrackMixer',relation='shared owner of Mixer inside controlblock',evidence=[_NEW+'0x140b60990.json']))
_by_id['AudioRenderPool']['unresolved'] = ['Pool numeric fields/vector element semantics and unobserved range0x64060..0x7405F remain unknown rather than padding.']
_by_id['NativeAudioTransport']['native_identity'] += '; primaryvt1415B8650, secondary+8 vt1415B8E20'
for _offset,_name,_type,_ownership in (
    (88,'reader','AudioReaderWrapper*','borrowed; separately owned by SourceTrackRecord'),
    (96,'resampler','PlaybackAudioWrapper*','owned optional488-byte wrapper; source ownership flag0'),
    (104,'read_ahead','NativeAudioReadAhead*','owned optional656-byte object'),
    (112,'input','native audio interface*','alias to reader or read_ahead'),
    (120,'output','native audio interface*','alias to resampler or input'),
    (128,'lock','native lock storage','initialized by imported lock constructor'),
    (176,'valueB0','uint32 bits','ctor1065353216; numerical type unresolved'),
    (180,'valueB4','uint32 bits','ctor1065353216; numerical type unresolved'),
    (184,'flagB8','uint8','E77510 clears0'),(185,'flagB9','uint8','ctor1'),
    (192,'output_rate','double','ctor44100; resampler ratio source_rate/output_rate'),
    (200,'source_rate','double','configuration argument'),(208,'block_size','int32','ctor128'),
    (212,'read_ahead_size','int32','configuration argument'),(216,'prepared','uint8','ctor0; determines output init callback'),
):
    _by_id['NativeAudioTransport']['fields'].append(_field(_name,_offset,_type,_ownership,_NEW+'0x140e77510.json'))
_by_id['NativeAudioTransport']['evidence'] += [_NEW+'0x140e77870.json',_NEW+'0x140e77510.json']
_by_id['NativeAudioTransport']['lifetime']['retain'] = 'E77510 stores borrowed reader; optional read-ahead object and resampler owned separately. Reconfiguration releases old output via virtual slot2, then deletes old read-ahead and resampler; reader is not deleted here.'
_by_id['NativeAudioTransport']['unresolved'] = ['Concrete secondary observer base+8..57, lock extent, virtual destructor and NativeAudioReadAhead656-byte model require continued reconstruction.']
MODELS.append(_model('NativeAudioReadAhead','656-byte allocation initialized inline inE77510; primaryvt1415B81C0, secondary+8 vt1415B7FB0',[
    _field('source',24,'AudioReaderWrapper*','borrowed; constructorflag+20=0',_NEW+'0x140e77510.json'),
    _field('own_source',32,'uint8','ctor0; destructor interpretation pending',_NEW+'0x140e77510.json'),
    _field('worker',40,'native worker pointer','borrowed configuration argument',_NEW+'0x140e77510.json'),
    _field('buffer_frames',48,'int32','max(requested read-ahead,1024)',_NEW+'0x140e77510.json'),
    _field('buffer60',60,'uint32 bits','ctor0; exact buffer aggregate boundary unresolved',_NEW+'0x140e77510.json'),
    _field('buffer64',64,'uint64 bits','ctor0',_NEW+'0x140e77510.json'),
    _field('planes',72,'native pointer','ctor this+88; inline pointer storage shape, boundary unresolved',_NEW+'0x140e77510.json'),
    _field('buffer80',80,'native pointer','ctorNULL',_NEW+'0x140e77510.json'),
    _field('buffer344',344,'uint8','ctor0; exact aggregate boundary unresolved',_NEW+'0x140e77510.json'),
    _field('lock160',352,'native lock storage','imported initialization',_NEW+'0x140e77510.json'),
    _field('lock190',400,'native lock storage','imported initialization',_NEW+'0x140e77510.json'),
    *[_field('raw_'+hex(o),o,t,'constructor bits '+str(v)+'; semantic type unresolved',_NEW+'0x140e77510.json') for o,t,v in
      [(16,'uint64 bits',0),(52,'uint32 bits',2),(448,'uint8',0),(456,'int32',2),(528,'int32',-1),(532,'uint32 bits',0),(536,'uint64 bits',0),(544,'uint64 bits',0),(600,'uint64 bits',0),(608,'uint8',0),(616,'uint64 bits',0),(624,'uint64 bits',0),(632,'uint64 bits',0),(640,'uint64 bits',0),(648,'uint16 bits',0),(650,'uint8',1)]],
    _field('zeroed1D0',464,'uint8[64]','ctor four OWORD stores0',_NEW+'0x140e77510.json'),
    _field('zeroed228',552,'uint8[48]','ctor three OWORD stores0',_NEW+'0x140e77510.json'),
], [],
['E77510 inline initialization when requested read-ahead>0','owned by NativeAudioTransport+68','reconfiguration invokes virtual deleting destructor; body pending','transport reconfiguration/disposal'],
[_NEW+'0x140e77510.json'],['Virtual destructor, worker registration ownership and scalar semantic types remain unresolved.']))
_by_id['NativeAudioTransport']['relationships'].append(dict(target='NativeAudioReadAhead',relation='optional owned pointer+68',evidence=[_NEW+'0x140e77510.json']))

# Reconcile aggregate boundaries using complete initialization and move/cleanup
# instructions, rather than treating every initialized word as a new object.
_by_id = {m['id']: m for m in MODELS}
_by_id['NativeAudioReadAhead']['fields'] = [
    f for f in _by_id['NativeAudioReadAhead']['fields']
    if f['offset'] not in (60, 64, 72, 80, 344)
]
_by_id['NativeAudioReadAhead']['fields'].append(_field(
    'samples', 56, 'AudioSampleBuffer',
    'embedded296-byte buffer; channels0, frames0, allocationbytes0, '
    'planes=this+88, storageNULL, is_clear0', _NEW+'0x140e77510.json'))
_by_id['NativeAudioReadAhead']['relationships'].append(dict(
    target='AudioSampleBuffer', relation='embedded at+38; clear flag at+158',
    evidence=[_NEW+'0x140e77510.json', _NEW+'0x140747520.json']))
_by_id['AudioSourceTrackRecord']['relationships'] += [
    dict(target='AudioReaderWrapper', relation='owned pointer+28; deleted after transport',
         evidence=[_NEW+'0x140741f90.json']),
    dict(target='NativeAudioTransport', relation='owned pointer+30; deleted first',
         evidence=[_NEW+'0x140741f90.json']),
]
_by_id['AudioSourceTrackRecord']['unresolved'] = [
    'Fields+8/+10/+18/+20 remain zero-initialized with no use in captured bodies; '
    'transitive reader and transport gaps are listed on their models.']
_by_id['AudioRenderSlot']['unresolved'] = [
    'Constructor/destructor and shared Mixer ownership established; concrete '
    'object40/object48 types, vector element types and remaining scalar semantics unresolved.']
_by_id['AudioRenderMetadata']['unresolved'] = [
    'Array8 contains16-byte owning array headers with pointer+0/count+12; '
    'their element type and second array POD element type unresolved. '
    'Scalarvalue18/value20 semantic names unresolved.']
MODELS.append(_model('AudioMetadataArrayElement',
    '16-byte owning array header consumed by71D730', [
        _field('data', 0, 'native allocation pointer',
               'owned; cleanup calls A16150 once per header', _NEW+'0x14071d730.json'),
        _field('count', 12, 'int32',
               'cleared before freeing data; element semantics unresolved', _NEW+'0x14071d730.json'),
    ], [], ['producer initialization not reconstructed',
            'owned by AudioRenderMetadata array8; entry stride16',
            '71D730 clears count then frees data; enclosing718CE0 frees outer array',
            'metadata disposal/move'],
    [_NEW+'0x14071d730.json', _NEW+'0x140718ce0.json'],
    ['Header+8 and concrete data element type remain unresolved.'], kind='container_element'))
_by_id['AudioRenderMetadata']['relationships'].append(dict(
    target='AudioMetadataArrayElement', relation='owns array8 of16-byte headers',
    evidence=[_NEW+'0x14071d730.json']))
_by_id['NativeAudioTransport']['fields'] += [
    _field('observer_vtable', 8, 'secondary vtable pointer',
           'static table1415B8E20; observer base starts+8', _NEW+'0x140e77870.json'),
    _field('weak_master_vtable', 16, 'vtable pointer',
           'embedded weak-master; ctorF50C10 then table1415C79F0', _NEW+'0x140e77870.json'),
    _field('weak_reference', 24, '32-byte refcounted weak-reference block*',
           'F50C10 creates block with vtable1415C78A0, refs+8=1, '
           'target+16=this+16, flag+24=0', _NEW+'0x140f50c10.json'),
    _field('observer_self', 32, 'secondary observer pointer',
           'borrowed self=this+8', _NEW+'0x140e77870.json'),
    *[_field('observer_raw_'+hex(o), o, t,
             'constructor0; semantic role unresolved', _NEW+'0x140e77870.json')
      for o,t in ((40,'uint64 bits'),(48,'uint64 bits'),(56,'uint64 bits'),
                  (64,'uint64 bits'),(72,'uint32 bits'),(80,'uint8'))],
]
_by_id['NativeAudioTransport']['evidence'] += [
    _NEW+'0x140f50c10.json', _NEW+'0x1407c3b00.json']
_by_id['NativeAudioTransport']['lifetime']['release'] = (
    '7C3B00 calls actual destructorE6D3E0 then optionally deallocates224-byte object; '
    'actual destructor transitive cleanup pending capture')
_by_id['NativeAudioReadAhead']['evidence'].append(_NEW+'0x1407acde0.json')
_by_id['NativeAudioReadAhead']['lifetime']['release'] = (
    '7ACDE0 calls actual destructorE60CC0 then optionally deallocates656-byte object; '
    'actual destructor transitive cleanup pending capture')
_by_id['NativeAudioTransport']['evidence'].append(_NEW+'0x140e6d3e0.json')
_by_id['NativeAudioTransport']['lifetime']['release'] = (
    '7C3B00 invokesE6D3E0 then optionally frees224 bytes. E6D3E0 disconnects '
    'throughE77510(NULL), releases output under lock+80, clears prepared flag, '
    'destroys lock, cleans observer registration state+28 via813FE0 and '
    'weak master+10 via8104F0. Borrowed reader is never deleted here.')
_by_id['NativeAudioTransport']['unresolved'] = [
    'Observer cleanup813FE0 and weak-master cleanup8104F0 need full capture; '
    'observer collection field semantics and native lock extent unresolved.']
_by_id['NativeAudioReadAhead']['evidence'].append(_NEW+'0x140e60cc0.json')
_by_id['NativeAudioReadAhead']['fields'] = [
    dict(f, ownership='conditional owned source; E60CC0 virtual-deletes iff own_source+20!=0; current transport uses0')
    if f['name']=='source' else dict(f,ownership='ownership flag; constructor0')
    if f['name']=='own_source' else f for f in _by_id['NativeAudioReadAhead']['fields']]
_by_id['NativeAudioReadAhead']['lifetime']['release'] = (
    '7ACDE0 invokesE60CC0 then optionally frees656 bytes. E60CC0 clears byte+289, '
    'deregisters secondary receiver(this+8) from worker+28 viaF43BA0, '
    'resizes embedded samples to zero frames, calls source release-resources '
    'slot2, destroys locks+190/+160 and frees samples storage+50; deletes '
    'source only when own_source+20!=0, then clears source.')
_by_id['NativeAudioReadAhead']['unresolved'] = [
    'Worker registration/removalF43BA0 and concrete scheduler type, remaining '
    'scalar semantics and synchronization fields remain unresolved.']
_by_id['AudioRenderSlot']['evidence'] += [
    _NEW+'0x14074a060.json', _NEW+'0x14074a080.json']
_by_id['AudioRenderSlot']['lifetime']['release'] += (
    '; shared controlblock slot0=74A060 destroys embedded Mixer+10 via its '
    'virtual slot0 with deleteflag0; final weak release dispatches '
    'controlblock slot1=70F180 which forwards to slot2=74A080 with deleteflag1.')
MODELS.append(_model('AudioFormatRegistry',
    'EC5E10 receiver; audio-format pointer array, concrete registry type unresolved', [
        _field('formats', 0, 'polymorphic audio-format pointer array',
               'borrowed during EC5E10 selection; registry container lifetime unresolved', _NEW+'0x140ec5e10.json'),
        _field('format_count', 12, 'int32',
               'selection snapshots end=begin+8*count', _NEW+'0x140ec5e10.json'),
    ], [], ['registration/constructor not reconstructed',
            'EC5E10 reads registered formats without visible retain',
            'registry destruction not reconstructed',
            'registry rebuild/destruction'],
    [_NEW+'0x140ec5e10.json'],
    ['Concrete format/reader classes depend on file format; slot2 recognizes '
     'path, slot10 creates reader consuming opened stream with ownershipflag1. '
     'Registration/destruction and concrete codec ownership require further capture.'], kind='container'))
_by_id['AudioReaderWrapper']['evidence'].append(_NEW+'0x140ec5e10.json')
_by_id['AudioReaderWrapper']['relationships'].append(dict(
    target='AudioFormatRegistry', relation='EC5E10 selects format and creates polymorphic reader',
    evidence=[_NEW+'0x140ec5e10.json']))
_by_id['AudioReaderWrapper']['unresolved'] = [
    'Concrete reader depends on selected audio format; EC5E10 calls format '
    'virtualslot10 with opened stream and ownershipflag1. Codec-specific '
    'reader layout/destructor and stream factoryF34BF0 remain unresolved.']
_by_id['NativeAudioTransport']['evidence'] += [
    _NEW+'0x1408104f0.json', _NEW+'0x140813fe0.json']
_by_id['NativeAudioTransport']['fields'] = [
    dict(f,name='observer_owner_A',type='shared control-block pointer',
         ownership='owned strong reference;813FE0 decrements strong+8, '
                   'destroys on last, then releases weak+12',
         evidence=[_NEW+'0x140813fe0.json']) if f['offset']==48 else
    dict(f,name='observer_owner_B',type='shared control-block pointer',
         ownership='owned strong reference; same813FE0 strong/weak cleanup',
         evidence=[_NEW+'0x140813fe0.json']) if f['offset']==64 else f
    for f in _by_id['NativeAudioTransport']['fields']]
for _cls,_offset in (('Project',64),('Track',48),('TrackMixer',48)):
    for _f in _by_id[_cls]['fields']:
        if _f['name']=='script_data':
            _f.update(type='ScriptDataOwner',ownership='embedded8-byte optional-store owner; owns32-byte ScriptDataStore whennonNULL',
                      evidence=[_NEW+'0x1407a51c0.json',_N+'getScriptData_body.json'])
    _by_id[_cls]['relationships'].append(dict(target='ScriptDataOwner',relation='embedded8B metadata owner at+'+hex(_offset),evidence=[_NEW+'0x1407a51c0.json',_N+'getScriptData_body.json']))
    for _name in ('clearScriptData','getScriptData','getScriptDataKeys','hasScriptData','removeScriptData','setScriptData'):
        _method_item=METHODS[_cls+'.'+_name]
        _method_item['models'] = list(dict.fromkeys(_method_item['models']+['ScriptDataOwner','ScriptDataStore','ScriptDataNode','Var']))
        _method_item['evidence'] += [_NEW+'0x1407a51c0.json',_NEW+'0x140710ee0.json',_NEW+'0x14077b290.json']
        if _name in ('clearScriptData','removeScriptData','setScriptData'):
            _method_item['models'].append('ScriptDataUndoAction')
            _method_item['evidence'] += [_NEW+'0x1407a42b0.json',_NEW+'0x1407a5110.json',_NEW+'0x1407a5f30.json']
        _method_item['unresolved'] = []
for _operation in (m for m in MODELS if m['id'].endswith('Operation') and any(f['offset']==16 and f['name']=='retained_link' for f in m['fields'])):
    for _f in _operation['fields']:
        if _f['offset']==8:
            _f.update(name='refs',type='atomic int32',ownership='RefCountedNativeObject native ownercount; constructors initialize0',
                      evidence=[_NEW+'0x140d99ce0.json'])
        elif _f['offset']==16:
            _f.update(type='RefCountedTargetLink* or NULL',ownership='owns reference-counted recipient link; concrete NotificationTargetLink target is cleared by recipient disposal; descriptor dtor releases link',
                      evidence=[_NEW+'0x140f501e0.json',_NEW+'0x1407a4240.json',_NEW+'0x140f50cb0.json'])
    _operation['relationships'] += [
        dict(target='RefCountedNativeObject',relation='reference-counted header prefix',evidence=[_NEW+'0x140d99ce0.json']),
        dict(target='RefCountedTargetLink',relation='optional owned recipient link+10',evidence=[_NEW+'0x140f501e0.json',_NEW+'0x1407a4240.json']),
        dict(target='AsyncModelNotification',relation='asynchronous D9B120 path wraps descriptor/path; synchronous core consumes directly',evidence=[_NEW+'0x140d9b120.json',_NEW+'0x140d99ce0.json']),
    ]
    _operation['evidence'] += [_NEW+'0x140f501e0.json',_NEW+'0x1407a4240.json',_NEW+'0x140f50cb0.json']
    _operation['unresolved'] = []
for _name in ('Project.addTrack','Project.removeTrack'):
    METHODS[_name]['native_preconditions'] = ['Saved target NativeObjectPath must resolve to current typed Project; history reconstructs model copies.']
    METHODS[_name]['unresolved'] = []
for _name in ('pause','play','stop','seek'):
    METHODS['PlaybackControl.'+_name]['unresolved'] = []
MODELS.extend([
    _model('NativeAsyncUpdateState','16-byte async-update callback state; ctorF50C10; basevt1415C7648',[
        _field('vtable',0,'callback/deleting-destructor table*','derived owner supplies slot1 callback',_NEW+'0x140f50c10.json'),
        _field('message',8,'NativeAsyncUpdateMessage*','owns native reference; queue may independently retain message',_NEW+'0x140f50c10.json'),
    ], [('NativeAsyncUpdateMessage','owns message; message borrows state pointer',_NEW+'0x140f50c10.json')],
        ['F50C10 allocates32B message, stores state backpointer, retains native refs+8',
         'state owns1 native ref;F50920 queue post adds independent message ref',
         '8104F0/streaminlinedcleanup atomically cancel pending flag before '
         'releasing owned message ref; lastref destroys/freesmessage',
         'containing object disposal cancels queued callback; target pointer is not cleared'],
        [_NEW+'0x140f50c10.json',_NEW+'0x1408104f0.json',_NEW+'0x140810ee0.json'],
        ['Derived callbacks and unlocked listener producer require further capture; '
         'this is cancellation-by-pending-flag, not weak-pointer validity or a universal concurrent-destruction guarantee.'],kind='embedded_value'),
    _model('NativeAsyncUpdateMessage','32-byte refcounted async message; vt1415C78A0',[
        _field('base',0,'RefCountedNativeObject','native strong ref prefix, initialrefs1 after state assignment',_NEW+'0x140f50c10.json'),
        _field('target',16,'NativeAsyncUpdateState*','borrowed state pointer; callback accesses only if pending CAS1->0 succeeds',_NEW+'0x140810ee0.json'),
        _field('pending',24,'atomic int32','initial0; trigger CAS0->1, failed queuepost resets0, callback CAS1->0, state disposal resets0',_NEW+'0x140e77380.json'),
    ], [('RefCountedNativeObject','reference-counted base',_NEW+'0x140f50c10.json'),
        ('NativeAsyncUpdateState','borrowed target; callback invokes targetvirtualslot1',_NEW+'0x140810ee0.json'),
        ('NotificationMessageQueue','F50920 posts/retains same message',_NEW+'0x140f50920.json')],
        ['F50C10 allocates32, initializes vtable/refs/target/pending',
         'state and successful queue post independently retain native refs+8',
         '810F00 scalar deleting destructor frees allocation whenflags1; '
         'callback only consumes pending and invokes target, does not own target',
         'last message ref; target lifetime canceled separately by pending0'],
        [_NEW+'0x140f50c10.json',_NEW+'0x140e77380.json',_NEW+'0x140f50920.json',_NEW+'0x140810ee0.json',_NEW+'0x140810f00.json'],[],kind='message'),
])
for _f in _by_id['NativeAudioTransport']['fields']:
    if _f['offset']==16:
        _f.update(name='async_update_vtable',type='NativeAsyncUpdateState vtable',ownership='embedded async-update state at+10; derivedvt1415C79F0',evidence=[_NEW+'0x140e77870.json'])
    elif _f['offset']==24:
        _f.update(name='async_update_message',type='NativeAsyncUpdateMessage*',ownership='owns native message reference; pointer is not a weak-reference master',evidence=[_NEW+'0x140f50c10.json',_NEW+'0x140810ee0.json'])
    elif _f['offset'] in (80,184):
        _f['ownership']=_f['ownership'].replace('weak asyncnotification','pending-flag asyncnotification').replace('asyncweak notification','pending-flag asyncnotification')
_by_id['NativeAudioTransport']['relationships'].append(dict(target='NativeAsyncUpdateState',relation='embedded at+10; derivedcallbackvt1415C79F0',evidence=[_NEW+'0x140e77870.json',_NEW+'0x140e77380.json']))
_by_id['NativeAudioTransport']['lifetime']['release'] = (
    '7C3B00 invokesE6D3E0 then optionally frees224B. E6D3E0 disconnects '
    'throughE77510(NULL), releases output underlock+80, clears preparedflag, '
    'destroys lock, clears/disposes unlocked listenerstate+28 via813FE0, '
    'then8104F0 cancels async message pendingflag and releases its native ref. '
    'Borrowed reader is not deleted; shared listener payloads use strong/weak control counts.')
_by_id['AudioOutputStream']['fields'].append(_field('async_update',64,'NativeAsyncUpdateState','embedded; derivedcallbackvt141595CD0',_NEW+'0x140b53080.json'))
_by_id['AudioOutputStream']['relationships'].append(dict(target='NativeAsyncUpdateState',relation='embedded at+40; stream callbacktable141595CD0',evidence=[_NEW+'0x140b53080.json',_L+'native_140b52ea0.json']))
_by_id['AudioOutputStream']['lifetime']['release'] = _by_id['AudioOutputStream']['lifetime']['release'].replace('invalidates weak registration+40/+48','cancels async message pendingflag and releases message reference at+40/+48')
METHODS['Track.removeGroupReference']['evidence'].append(_NEW+'0x140c0d740.json')
METHODS['Track.removeGroupReference']['models'] += ['TrackReferenceUndoAction','ModelCollectionOperation']
METHODS['Track.removeGroupReference']['unresolved'] = []

# Native output writes reviewed independently of the public catalogue widths.
# In particular integer indices are DWORD payloads, whereas duration is QWORD.
for _tag,_width,_names in (
    ('0x1415C0F80',32,('Project.addNoteGroup','Project.addTrack','Project.getNumNoteGroupsInLibrary','Project.getNumTracks',
                       'Track.addGroupReference','Track.getDisplayOrder','Track.getIndexInParent','Track.getNumGroups','TrackMixer.getIndexInParent')),
    ('0x1415C39B0',64,('Project.getDuration','Track.getDuration')),
    ('0x1415C1000',64,('TrackMixer.getGainDecibel','TrackMixer.getPan','PlaybackControl.getPlayhead')),
    ('0x1415C3930',8,('Project.hasScriptData','Track.hasScriptData','TrackMixer.hasScriptData',
                      'Project.isMemoryManaged','Track.isMemoryManaged','TrackMixer.isMemoryManaged','PlaybackControl.isMemoryManaged',
                      'Track.isBounced','TrackMixer.isMuted','TrackMixer.isSolo')),
    ('0x1415C3A50',64,('Project.getFileName','Track.getDisplayColor','Track.getName','PlaybackControl.getStatus')),
    ('0x1415C0E50',64,('Project.getScriptDataKeys','Track.getScriptDataKeys','TrackMixer.getScriptDataKeys')),
):
    for _name in _names:
        METHODS[_name]['native_result'] = dict(tag_vtable=_tag,payload_offset=8,payload_width_bits=_width,
                                              scope='native success-path tag/payload write; failure propagation remains environment-owned')
for _name,_item in METHODS.items():
    if _item['result']['type']=='void':
        _item['native_result'] = dict(tag_vtable='0x1415C0CC0',payload_width_bits=0,
                                     scope='native VOID result; payload bytes are not an input/output value')
_by_id['NativeAudioTransport']['lifetime']['release'] += (
    ';813FE0 first calls813F70 then releases two shared owners at+30/+40; '
    '8104F0 clears weak-reference block flag+18 with interlocked exchange '
    'and releases its native refcount+8, freeing on last reference')
_by_id['NativeAudioTransport']['unresolved'] = [
    'Observer collection clearing813F70, two shared-owner concrete types, '
    'remaining observer field semantics and native lock extent unresolved.']
MODELS.append(_model('NativeAudioWorker',
    'F43BA0 audio worker/scheduler receiver; nonowning read-ahead client registration', [
        _field('callback_lock', 536, 'native lock storage',
               'held while removing currently executing client', _NEW+'0x140f43ba0.json'),
        _field('list_lock', 584, 'native lock storage',
               'guards client list and current client check', _NEW+'0x140f43ba0.json'),
        _field('clients', 632, 'native pointer collection',
               'nonowning client pointers;807FD0 removes requested secondary receiver', _NEW+'0x140f43ba0.json'),
        _field('current_client', 648, 'native client interface pointer',
               'borrowed; equality triggers callback lock fencing before removal', _NEW+'0x140f43ba0.json'),
    ], [], ['constructor/registration not reconstructed',
            'read-ahead borrows worker; worker list does not own client',
            'client destructor unregisters; worker destructor not reconstructed',
            'worker owner disposal; list removal fences active callback'],
    [_NEW+'0x140f43ba0.json'],
    ['Concrete worker class/allocation, constructor/destructor and remaining '
     'fields unresolved; lock wait has no timeout.']))
_by_id['NativeAudioReadAhead']['evidence'].append(_NEW+'0x140f43ba0.json')
_by_id['NativeAudioReadAhead']['relationships'].append(dict(
    target='NativeAudioWorker', relation='borrows worker; unregisters secondary receiver+8 on destruction',
    evidence=[_NEW+'0x140e60cc0.json', _NEW+'0x140f43ba0.json']))
_by_id['NativeAudioReadAhead']['unresolved'] = [
    'Worker constructor/registration and concrete scheduler identity delegated '
    'to NativeAudioWorker; remaining scalar semantics/synchronization fields unresolved.']
for _f in _by_id['AudioRenderSlot']['fields']:
    if _f['offset'] in (12, 20, 28):
        _f.update(name='initialization_bytes_'+hex(_f['offset']),
                  type='uint8[8]; initialization store span, not a uint64 member',
                  ownership='B60990 writes unaligned8-byte zero span; '
                            'later DWORD stores update subranges. Logical member boundaries unresolved.')
for _f in _by_id['PlaybackOperation']['fields']:
    if _f['offset']==29:
        _f.update(name='initialization_bytes_29',
                  type='uint8[2]; zero-store span, not a packed uint16 member',
                  ownership='constructor word store zeros bytes29..30; '
                            'logical flag/member boundaries unresolved')
_by_id['AudioRenderSlot']['evidence'].append(_NEW+'0x14070f180.json')
_by_id['AudioRenderSlot']['lifetime']['release'] += (
    ';70F180 confirms final-weak slot1 forwards to deleting-destructor '
    'slot2=74A080 with deleteflag1, freeing controlblock')
_by_id['NativeAudioTransport']['evidence'].append(_NEW+'0x140813f70.json')
for _f in _by_id['NativeAudioTransport']['fields']:
    if _f['offset']==40:
        _f.update(name='observer_array', type='native array payload pointer',
                  ownership='shared-owned via observer_owner_A; phase2 cleanup '
                            'clears count+12, conditionally frees data+0 when capacity+8!=0',
                  evidence=[_NEW+'0x140813f70.json'])
    elif _f['offset']==56:
        _f.update(name='observer_entries', type='native vector payload pointer',
                  ownership='shared-owned via observer_owner_B; phase2 cleanup '
                            'iterates8-byte pointers from payload begin/end, clears entry DWORD+4',
                  evidence=[_NEW+'0x140813f70.json'])
    elif _f['offset']==72:
        _f.update(name='observer_phase', type='int32',
                  ownership='constructor0;813F70 clears collection storage/entries only when2',
                  evidence=[_NEW+'0x140813f70.json'])
_by_id['NativeAudioTransport']['lifetime']['release'] += (
    ';813F70 when phase+48==2 clears observer array count/storage/capacity '
    'and clears DWORD+4 of each pointer-vector entry before owners release')
_by_id['NativeAudioTransport']['unresolved'] = [
    'Observer shared payload concrete types, entry semantics and native lock '
    'extent unresolved; observed array/vector storage cleanup is established.']

_by_id = {m['id']: m for m in MODELS}
_by_id['AudioSampleBuffer']['evidence'] += [
    _NEW+'0x1407409a0.json', _NEW+'0x140740c40.json', _NEW+'0x140741170.json']
_by_id['AudioSampleBuffer']['lifetime']['retain'] += (
    ';7409A0 copy assignment handles self assignment, resizes when dimensions '
    'differ, then clears destination if source is_clear, otherwise copies '
    'frames*4 bytes per channel and clears destination is_clear flag')
_by_id['AudioSampleBuffer']['lifetime']['invalidation'] += (
    ';740C40 resizing may replace allocation and all channel pointers. '
    '741170 frees old allocation before malloc/calloc replacement and throws '
    'on nonzero-size allocation failure; no retained alias survives replacement')
_by_id['AudioSampleBuffer']['unresolved'] = [
    'Default/copy constructor function identities not independently captured; '
    'observed inline initialization and copy assignment establish fields. '
    '740C40 resize has keep-content, clear-extra and avoid-reallocation '
    'branches; this internal ABI is not a public validation contract.']
_by_id['AudioSampleBuffer']['fields'] = [
    dict(f, ownership='owned native heap allocation;741170 frees then reallocates '
         'using calloc when clear flag input true, otherwise malloc; zero size yieldsNULL')
    if f['name']=='storage' else f for f in _by_id['AudioSampleBuffer']['fields']]
_by_id['AudioRenderSlot']['evidence'] += [
    _NEW+'0x140b60450.json', _NEW+'0x140b5efd0.json',
    _NEW+'0x140b5ef90.json', _NEW+'0x140b5ef70.json']
_by_id['AudioRenderSlot']['fields'] = [
    dict(f,type='AudioRenderProcessorHandle*', ownership='owned8-byte handle; '
         'B60450 replaces;1DD1D0 conditionally deletes inner processor then caller frees handle',
         evidence=[_NEW+'0x140b60450.json', _NEW+'0x1401dd1d0.json'])
    if f['offset'] in (64,72) else
    dict(f,type='native vector<int32 handle> header', ownership='owned backing '
         'allocation;B60450 appends3 processor-generated handles using4-byte stride',
         evidence=[_NEW+'0x140b60450.json', _NEW+'0x1407498f0.json'])
    if f['offset'] in (2336,2360) else f
    for f in _by_id['AudioRenderSlot']['fields']]
MODELS.append(_model('AudioRenderProcessorHandle',
    '8-byte handle allocated inB60450; initialized1ECAD0', [
        _field('processor',0,'polymorphic processor*',
               'conditional owned;1DD1D0 deletes inner iff processor+10 byte nonzero',
               _NEW+'0x1401dd1d0.json'),
    ], [], ['B60450 allocates8 bytes and calls1ECAD0',
            'owned separately at AudioRenderSlot+40/+48',
            '1DD1D0 conditionally virtual-deletes inner with flag1; caller frees handle',
            'slot initialization/replacement/disposal'],
    [_NEW+'0x140b60450.json', _NEW+'0x1401dd1d0.json', _NEW+'0x140749fa0.json'],
    ['Concrete processor initialization/layout and ownershipflag meaning beyond '
     'observed conditional deletion pending1ECAD0 capture.']))
_by_id['AudioRenderSlot']['relationships'].append(dict(
    target='AudioRenderProcessorHandle',relation='owns handles+40/+48',
    evidence=[_NEW+'0x140b60450.json', _NEW+'0x1407498f0.json']))
_by_id['NativeAudioWorker']['native_identity'] = (
    'in-place global object14191D0F0; primary vt1415C3B48; '
    'static initializer6F3730/destructor11F1B10; thread name _SVTH26')
_by_id['NativeAudioWorker']['fields'] += [
    _field('thread_name',8,'JuceString','owned reference-counted string; '
           'destructor releases',_NEW+'0x1411f1b10.json'),
    _field('thread_handle',16,'native thread handle bits','B53080 lazy start '
           'checks global worker+10 forNULL',_NEW+'0x140b53080.json'),
    _field('clients_capacity',640,'int32','native pointer-array capacity',_NEW+'0x1411f1b10.json'),
    _field('clients_count',644,'int32','destructor clears0 before freeing backingallocation',_NEW+'0x1411f1b10.json'),
]
_by_id['NativeAudioWorker']['lifetime']['construct'] = (
    '6F3730 calls F3C330(global,name=_SVTH26,flag0), installs derived '
    'vtable1415C3B48, initializes locks+218/+248 and empty client array/current pointer')
_by_id['NativeAudioWorker']['lifetime']['release'] = (
    '11F1B10 callsF3C130(worker,2000), clears count/frees clients storage, '
    'destroys both derived locks; installs basevt1415C55A8, optionally calls '
    'F3C130(timeout-1), destroys listener state+1F0/base lock+60, releases thread_name')
_by_id['NativeAudioWorker']['evidence'] += [_NEW+'0x1406f3730.json',_NEW+'0x1411f1b10.json']
_by_id['NativeAudioWorker']['unresolved'] = [
    'Thread-base F3C330/F3C130 fields and shutdown implementation need full '
    'capture; remaining worker state and callback dispatch semantics unresolved.']
_by_id['AudioRenderSlot']['fields'] = [
    dict(f,type='native vector<32-bit POD> header', ownership='owned backing '
         'storage;742310 resizes with4-byte stride, preserves prefix and zeros '
         'growth. B60450 sets elementcounts '+str({2392:1048576,2416:1048576,
         2440:8192,2464:8192,2488:16384,2512:16384}[f['offset']]),
         evidence=[_NEW+'0x140b60450.json', _NEW+'0x140742310.json'])
    if f['offset'] in (2392,2416,2440,2464,2488,2512) else f
    for f in _by_id['AudioRenderSlot']['fields']]
_by_id['AudioRenderSlot']['evidence'].append(_NEW+'0x140742310.json')
_by_id['AudioRenderSlot']['lifetime']['construct'] += (
    ';B60450 later replaces both processor handles, configures processor '
    'interfaces, creates3 int32 handles per side, sizes six4-byte POD '
    'vectors and sets initialized byte+3C=1')
_by_id['AudioRenderSlot']['unresolved'] = [
    'Concrete processor inner474360-byte layout pending1E85D0; six4-byte '
    'POD vector numerical types and remaining scalar semantics unresolved.']
_by_id['NativeAudioWorker']['evidence'] += [_NEW+'0x140f3c330.json',_NEW+'0x140f3c130.json']
_by_id['NativeAudioWorker']['fields'] += [
    _field('thread_id',24,'native thread ID bits','ctor0; stop interlocked clears',_NEW+'0x140f3c130.json'),
    _field('thread_lock',96,'native lock storage','initialized/destroyed by native lock imports',_NEW+'0x140f3c330.json'),
    _field('thread_configuration',480,'uint64 bits','constructor thirdargument; globalworker uses0',_NEW+'0x140f3c330.json'),
    _field('thread_exit_requested',493,'uint8','F3C130 sets1 before notification/wait',_NEW+'0x140f3c130.json'),
    _field('thread_listeners',496,'embedded native listener state','constructor zeros fourpointer slots/count; stop invokes809670',_NEW+'0x140f3c330.json'),
    _field('thread_base_zero_ranges',144,'initialization store ranges, not semantic field',
           'F3C330 initializes repeated synchronization regions144..304 and312..472; '
           'their complete concrete member types remain unresolved',_NEW+'0x140f3c330.json'),
]
_by_id['NativeAudioWorker']['lifetime']['release'] += (
    ';F3C130 under base lock+60 sets exit_requested+1ED, calls809670(listenerstate+1F0) '
    'and F3AE70(synchronizationstate+138), optionally waitsF39750; if handle remains '
    'it calls native force-termination import then clears threadhandle/id')
_by_id['NativeAudioWorker']['unresolved'] = [
    'Two repeated synchronization regions match JUCE7.0.12 WaitableEvent '
    'source declaration; exact linked version and native signal/cleanup '
    'implementations remain to verify. Listener state implementation, '
    'client registration and callback dispatch details need transitive typing; '
    'base and derived construction/destruction and client-list ownership are traced.']
_by_id = {m['id']: m for m in MODELS}
_by_id['AudioRenderProcessorHandle']['evidence'] += [
    _NEW+'0x1401ecad0.json', _NEW+'0x1401ecbf0.json',
    _NEW+'0x1401ecc00.json', _NEW+'0x1401ecc20.json']
_by_id['AudioRenderProcessorHandle']['lifetime']['construct'] = (
    '1ECAD0 allocates474360-byte processor, calls1E85D0(processor,flag1), '
    'stores pointer in separately allocated8-byte handle')
_by_id['AudioRenderProcessorHandle']['unresolved'] = [
    'Concrete processor constructor1E85D0 and transitive state need full capture; '
    '1ECBF0/1ECC00/1ECC20 return processor virtualslots18/20/24 subinterfaces '
    'whose concrete model types remain unresolved.']

# Shared Thread/WaitableEvent layouts are also used by the timer scheduler.
_thread_fields = [f for f in _by_id['NativeAudioWorker']['fields'] if f['offset']<536]
_thread_fields = [f for f in _thread_fields if f['name']!='thread_base_zero_ranges']
_thread_fields += [
    _field('start_suspension_event',144,'NativeWaitableEvent','embedded168-byte synchronization value',_NEW+'0x140f3c330.json'),
    _field('default_event',312,'NativeWaitableEvent','embedded168-byte synchronization value; F3C130 signalsF3AE70',_NEW+'0x140f3c130.json'),
    _field('affinity_mask',488,'uint32','constructor0',_NEW+'0x140f3c330.json'),
    _field('delete_on_thread_end',492,'uint8','constructor0; base disposal checks flag before waiting',_NEW+'0x1411f1b10.json'),
    _field('optional_configuration_present',88,'uint8','constructor0; payload+20..57 unspecified',_NEW+'0x140f3c330.json'),
]
MODELS.extend([
    _model('NativeWaitableEvent','168-byte embedded event; layout matches JUCE7.0.12 WaitableEvent; linked version not established',[
        _field('manual_reset',0,'uint8 boolean','F3C330 initializes0 for both Thread events',_NEW+'0x140f3c330.json'),
        _field('mutex',8,'native mutex storage; observed80-byte span','F3AE70 locks/unlocks; overflow guard accesses event+84',_NEW+'0x140f3ae70.json'),
        _field('condition',88,'native condition variable storage; observed72-byte span','F3AE70 invokes notify helper9E8720',_NEW+'0x140f3ae70.json'),
        _field('triggered',160,'uint8 boolean','constructor0; signal under mutex sets1',_NEW+'0x140f3ae70.json'),
    ],[],['F3C330 inlines both event initializations','embedded; no independent owner',
          'containing Thread lifetime; independent event destructor not captured','containing Thread disposal'],
        [_NEW+'0x140f3c330.json',_NEW+'0x140f3ae70.json'],
        ['Wait/reset methods and exact linked STL primitive ABI remain unresolved.'],kind='embedded_value'),
    _model('NativeThread','536-byte native Thread base; primaryvt1415C55A8; ctorF3C330',_thread_fields,
        [('NativeWaitableEvent','embeds at+90 and+138',_NEW+'0x140f3c330.json')],
        ['F3C330 retains name, initializes handle/id/lock/events/listeners and configuration',
         'owner supplies native thread lifetime; handle/id use interlocked state',
         'F3C130 stop sets exit flag, notifies listeners/default event and waits; '
         'global derived dtor11F1B10 inlines base listener/lock/name cleanup',
         'derived owner disposal; stop may force native thread termination after wait'],
        [_NEW+'0x140f3c330.json',_NEW+'0x140f3c130.json',_NEW+'0x1411f1b10.json',_NEW+'0x140809670.json'],
        ['Optional configuration payload, listener shared payload constructors and '
         'wait routineF39750 remain unresolved;536-byte extent is derived-member boundary.']),
])
_by_id['NativeAudioWorker']['fields'] = [f for f in _by_id['NativeAudioWorker']['fields'] if f['offset']>=536]
_by_id['NativeAudioWorker']['relationships'].append(dict(target='NativeThread',relation='inherits536-byte base at+0',evidence=[_NEW+'0x140f3c330.json',_NEW+'0x1406f3730.json']))
_by_id['NativeAudioWorker']['unresolved'] = ['NativeThread owns common thread/event/listener gaps; worker client registration and callback dispatch remain to type.']
MODELS.extend([
    _model('AudioRenderProcessor','474360-byte concrete processor; ctor1E85D0; primaryvt14122C088',[
        _field('tag',8,'int32 bits','ctor-268435456; semantics unresolved',_NEW+'0x1401e85d0.json'),
        _field('owns_allocation',16,'uint8','ctor1 for slot-created processor; handle cleanup tests this before virtual deletion',_NEW+'0x1401e85d0.json'),
        _field('embedded_interface',24,'polymorphic interface; vt14122C2C8','embedded standalone COLoffset0; not inherited secondary receiver',_NEW+'0x1401e85d0.json'),
        _field('index',40,'AudioProcessorIndex','embedded64-byte owning hash index; ctor1ECD70',_NEW+'0x1401e85d0.json'),
        _field('stage_A',136,'AudioProcessorStageA','embedded; ctor1D8ED0(flag0)',_NEW+'0x1401e85d0.json'),
        _field('stage_B1',704,'AudioProcessorStageB','embedded120-byte stage; ctor1E8A60(flag0,mode2,size64)',_NEW+'0x1401e85d0.json'),
        _field('stage_C1',824,'AudioProcessorStageC','embedded120-byte stage; ctor1DEE70(flag0,rate48000)',_NEW+'0x1401e85d0.json'),
        _field('zeroed_state_A',1032,'uint8[153616]','embedded bulk zeroed state; finer logical types unresolved',_NEW+'0x1401e85d0.json'),
        _field('embedded_interface_25C80',154752,'polymorphic interface; vt14122C3B8','embedded standalone COLoffset0',_NEW+'0x1401e85d0.json'),
        _field('zeroed_state_B',154840,'uint8[319036]','embedded bulk zeroed state; finer logical types unresolved',_NEW+'0x1401e85d0.json'),
        _field('stage_B2',473920,'AudioProcessorStageB','embedded120-byte stage',_NEW+'0x1401e85d0.json'),
        _field('stage_C2',474040,'AudioProcessorStageC','embedded120-byte stage',_NEW+'0x1401e85d0.json'),
        *[_field('interface_handle_'+str(i),474296+8*i,'pointer to embedded processor stage',
                 'borrowed self-relative handle; ctor stores processor+'+str(o),_NEW+'0x1401e85d0.json')
          for i,o in enumerate((136,704,824,984,154752,473920,474040,474196))],
    ], [('AudioProcessorIndex','embedded at+28',_NEW+'0x1401e85d0.json'),
        ('AudioProcessorStageA','embedded at+88',_NEW+'0x1401e85d0.json'),
        ('AudioProcessorStageB','two embedded stages',_NEW+'0x1401e85d0.json'),
        ('AudioProcessorStageC','two embedded stages',_NEW+'0x1401e85d0.json')],
        ['1ECAD0 allocates474360;1E85D0 initializes embedded graph and self-relative handles',
         'owning8-byte AudioRenderProcessorHandle; internal handles borrow contained stages',
         'virtual deleting destructor1ECD10 calls1ED680 then frees when flag!=0',
         'slot processor replacement/disposal'],
        [_NEW+'0x1401ecad0.json',_NEW+'0x1401e85d0.json',_NEW+'0x1401ecd10.json',
         _NEW+'0x1401e9f90.json',_NEW+'0x1401e9fa0.json',_NEW+'0x1401e9ff0.json'],
        ['Actual destructor1ED680, embedded interface/state semantics, constant '
         'fields and bulk DSP state logical members remain unresolved.']),
    _model('AudioProcessorIndex','64-byte hash-index header; ctor1ECD70; default sentinel80 bytes',[
        _field('max_load_factor',0,'float32','constructor bits1065353216=1.0',_NEW+'0x1401ecd70.json'),
        _field('sentinel',8,'80-byte doubly-linked sentinel node*','owned; first two pointers self; payload not initialized',_NEW+'0x1401ecd70.json'),
        _field('size',16,'uint64','constructor0',_NEW+'0x1401ecd70.json'),
        _field('bucket_begin',24,'native node pointer array*','owned128-byte allocation;16 pointers initiallysentinel',_NEW+'0x1401ecd70.json'),
        _field('bucket_end',32,'native node pointer array*','onepast16pointers',_NEW+'0x1401ecd70.json'),
        _field('bucket_capacity',40,'native node pointer array*','onepastallocated16pointers',_NEW+'0x1401ecd70.json'),
        _field('mask',48,'uint64','constructor7',_NEW+'0x1401ecd70.json'),
        _field('bucket_count',56,'uint64','constructor8;2pointer slots perbucket',_NEW+'0x1401ecd70.json'),
    ],[],['1ECD70 allocates linked sentinel and initial bucket vector',
          'owned by containing processor','destructor transitive chain pending1ED680',
          'rehash/mutation/disposal'],[_NEW+'0x1401ecd70.json'],
        ['Node key/value payload, insertion/removal/rehash and destructor remain unresolved.'],kind='container'),
    _model('AudioProcessorStageA','embedded processor+136; ctor1D8ED0; vt14122B708',[
        _field('owns_allocation',16,'uint8','ctor0 when embedded',_NEW+'0x1401d8ed0.json'),
        _field('index',376,'native64-byte owning index','ctor1DD460; concrete node type pending',_NEW+'0x1401d8ed0.json'),
        _field('zeroed_tail',456,'uint8[48]','constructor0; logical DSP state unresolved',_NEW+'0x1401d8ed0.json'),
    ],[],['1D8ED0 initializes constants/state and index; calls1D9180',
          'embedded, nonowning allocation flag0','containing processor destructor pending',
          'processor disposal'],[_NEW+'0x1401d8ed0.json'],
        ['Index constructor1DD460, state initialization1D9180, remaining constants '
         'and destructor require reconstruction.']),
    _model('AudioProcessorStageB','120-byte embedded stage; ctor1E8A60; no vtable observed',[
        _field('flag',0,'uint8','ctor0',_NEW+'0x1401e8a60.json'),
        _field('mode',1,'uint8','ctor2',_NEW+'0x1401e8a60.json'),
        _field('requested_size',4,'uint32','ctor64',_NEW+'0x1401e8a60.json'),
        _field('state8',8,'uint32','ctor0',_NEW+'0x1401e8a60.json'),
        _field('storage',16,'native4-byte-element allocation*','owned; allocates4*requested_size*table14122C500[mode], zeroes',_NEW+'0x1401e8a60.json'),
        _field('auxiliary_state',32,'uint8[88] initialization span','ctor zeroes then73E890 initializes substate+56 using self-relative pointers+32/+80',_NEW+'0x1401e8a60.json'),
    ],[],['1E8A60 allocates storage and builds auxiliary self-relative state',
          'embedded; owns storage','containing processor destructor pending',
          'processor disposal'],[_NEW+'0x1401e8a60.json'],
        ['Auxiliary state73E890, destructor, storage numerical type and mode multiplier table semantics unresolved.']),
    _model('AudioProcessorStageC','120-byte embedded stage; ctor1DEE70; vt14122BE68',[
        _field('flag',8,'uint8','ctor0 when embedded',_NEW+'0x1401dee70.json'),
        _field('sample_rate',16,'int32','ctor48000 in processor',_NEW+'0x1401dee70.json'),
        _field('flag14',20,'uint8','ctor1',_NEW+'0x1401dee70.json'),
        _field('value18',24,'int32','ctor1',_NEW+'0x1401dee70.json'),
        _field('index',32,'native64-byte owning index','ctor1E7820; concrete node type pending',_NEW+'0x1401dee70.json'),
        _field('vector60',96,'native vector header','ctor0 then02AC50 ensures at least128bytes; element type unresolved',_NEW+'0x1401dee70.json'),
    ],[],['1DEE70 initializes index/vector and fixed sample rate',
          'embedded; owns index/vector','containing processor destructor pending',
          'processor disposal'],[_NEW+'0x1401dee70.json'],
        ['Index constructor1E7820, vector element type and destructor remain unresolved.']),
])
_by_id['AudioRenderProcessorHandle']['relationships'].append(dict(target='AudioRenderProcessor',relation='owns processor allocated1ECAD0; allocationflag1',evidence=[_NEW+'0x1401ecad0.json']))
_by_id['AudioRenderProcessorHandle']['unresolved'] = ['Transitive processor state/ownership gaps delegated to AudioRenderProcessor; handle indirection and conditional deletion are established.']
_by_id = {m['id']: m for m in MODELS}
_by_id['NativeThread']['evidence'] += [_NEW+'0x140f3c2b0.json',_NEW+'0x140f3ae70.json']
_by_id['NativeThread']['lifetime']['release'] = (
    'F3C2B0 installs basevtable, callsF3C130(timeout-1) unless delete_on_thread_end, '
    'destroys listener state through8083A0, destroys startStopLock and releases '
    'thread_name. No explicit WaitableEvent destructor calls appear.')
_by_id['AudioRenderProcessor']['evidence'].append(_NEW+'0x1401ed680.json')
_by_id['AudioRenderProcessor']['fields'] += [
    _field('owned_vector_'+hex(o),o,'native24-byte vector header',
           'owned allocation;1ED680 frees begin, handles32-byte alignedallocation '
           'metadata for>=4096bytes, zeroes header; element type unresolved',_NEW+'0x1401ed680.json')
    for o in (640,664,944,154704,473880,474160)]
_by_id['AudioRenderProcessor']['lifetime']['release'] = (
    '1ECD10 invokes1ED680 then optionally deallocates474360B.1ED680 cleans '
    'eight self-relative handle wrappers, frees6owned vector allocations, '
    'destroys stageC via1E79E0 and stageB via1ED950 in reverse order, '
    'stageA via1DD260 and primaryembeddedinterface+18 via1ED120.')
_by_id['AudioRenderProcessor']['unresolved'] = [
    'Downstream stage/index destructor functions, constant field meanings, '
    'six vector element types, embedded interface fields and bulk DSP logical '
    'state remain unresolved; actual owner disposal order is established.']
_by_id['AudioProcessorIndex']['native_identity'] = (
    '64-byte native hash-index header family; ctor1ECD70 sentinel80B, '
    '1DD460 sentinel32B,1E7820 sentinel136B; payload type varies by specialization')
_by_id['AudioProcessorIndex']['fields'][1].update(
    type='native doubly-linked sentinel node*',
    ownership='owned specialization-specific allocation:80B(primaryprocessor), '
              '32B(stageA),136B(stageC); next/prev self; payload not initialized')
_by_id['AudioProcessorIndex']['evidence'] += [_NEW+'0x1401dd460.json',_NEW+'0x1401e7820.json']
_by_id['AudioProcessorStageA']['fields'][1].update(type='AudioProcessorIndex',
    ownership='embedded64-byte header;1DD460 allocates32B sentinel/128B buckets')
_by_id['AudioProcessorStageA']['relationships'].append(dict(target='AudioProcessorIndex',relation='embedded+178;32B-node specialization',evidence=[_NEW+'0x1401dd460.json']))
_by_id['AudioProcessorStageA']['evidence'].append(_NEW+'0x1401dd460.json')
_by_id['AudioProcessorStageC']['fields'][4].update(type='AudioProcessorIndex',
    ownership='embedded64-byte header;1E7820 allocates136B sentinel/128B buckets')
_by_id['AudioProcessorStageC']['relationships'].append(dict(target='AudioProcessorIndex',relation='embedded+20;136B-node specialization',evidence=[_NEW+'0x1401e7820.json']))
_by_id['AudioProcessorStageC']['evidence'].append(_NEW+'0x1401e7820.json')
_by_id['AudioProcessorStageA']['fields'] = [f for f in _by_id['AudioProcessorStageA']['fields'] if f['name']!='zeroed_tail']
_by_id['AudioProcessorStageA']['fields'] += [
    _field('owned_vector_'+str(o),o,'native24-byte POD vector header',
           'owned backing storage;1DD260 frees and clearsheader',_NEW+'0x1401dd260.json') for o in (456,480)]
_by_id['AudioProcessorStageA']['evidence'].append(_NEW+'0x1401dd260.json')
_by_id['AudioProcessorStageA']['lifetime']['release'] = (
    '1DD260 frees vector480 then456, hashbucket vector400, each linked32B '
    'indexnode and its ownedpointer+24, then sentinel384; embedded instance not deallocated')
_by_id['AudioProcessorStageA']['unresolved'] = [
    '1D9180 initialization, vector numerical element types,32B-node key '
    'semantics and ownedpointer+24 payload type remain unresolved.']
_by_id['AudioProcessorStageB']['fields'] = [f for f in _by_id['AudioProcessorStageB']['fields'] if f['name']!='auxiliary_state']
_by_id['AudioProcessorStageB']['fields'] += [
    _field('owned_vector_'+str(o),o,'native24-byte POD vector header',
           'owned backing storage;1ED950 frees/clearsheader',_NEW+'0x1401ed950.json') for o in (32,56,80)]
_by_id['AudioProcessorStageB']['evidence'].append(_NEW+'0x1401ed950.json')
_by_id['AudioProcessorStageB']['lifetime']['release'] = '1ED950 frees vector80/56/32 then storage16; embedded instance not deallocated'
_by_id['AudioProcessorStageB']['unresolved'] = ['Auxiliary initialization73E890, three vector numerical types, trailingfields104/112 and storage numerical/mode semantics unresolved.']
_by_id['AudioProcessorStageC']['evidence'].append(_NEW+'0x1401e79e0.json')
_by_id['AudioProcessorStageC']['lifetime']['release'] = (
    '1E79E0 frees/clears vector96 thenhashbucketvector56, iterates/free136B '
    'indexnodes without nestedpayload cleanup, frees sentinel40')
_by_id['AudioProcessorStageC']['unresolved'] = ['Vector96 numerical type and136B-node key/value logical fields unresolved; observed ownership is established.']
_by_id['AudioProcessorIndex']['evidence'] += [_NEW+'0x1401dd260.json',_NEW+'0x1401e79e0.json',_NEW+'0x1401ed120.json']
_by_id['AudioProcessorIndex']['lifetime']['release'] = (
    'Specialized containing destructors freebucket vector, break linkedlist '
    'at sentinel.previous.next, freeeachnode then sentinel;32Bvariant also '
    'frees node+24 payload,80B/136Bvariants have no nestedpayload cleanup')
_by_id['AudioProcessorIndex']['unresolved'] = ['Node key/value layout and insertion/rehash semantics remain unresolved; specialized owning destructors are established.']
_by_id['AudioRenderProcessor']['evidence'] += [_NEW+'0x1401ed120.json',_NEW+'0x1401de4e0.json',_NEW+'0x1401de920.json',_NEW+'0x1401edc70.json',_NEW+'0x1401ddf00.json']
_by_id['AudioRenderProcessor']['lifetime']['release'] += (
    ';handle cleanup is conditional: stageA flag+10, stagesB flag+0, '
    'polymorphic stageC/interface flag+8, flatstates flag+0. All embedded '
    'children initialize flags0, so these borrowed handles do not destroy '
    'children; subsequent explicit containing destructors own disposal.')
_by_id['AudioRenderProcessor']['unresolved'] = [
    'Constant field meanings, six vector element types, embedded flat-state '
    'layouts and bulk DSP logical state remain unresolved; all observed '
    'owner disposal branches and nested stage/index cleanup are traced.']
for _size,_ctor,_dtor in ((32,'1dd460','1dd260'),(80,'1ecd70','1ed120'),(136,'1e7820','1e79e0')):
    _fields = [
        _field('next',0,'same-specialization node*','linked nonowning edge; header owns nodes',_NEW+'0x140'+_dtor+'.json'),
        _field('previous',8,'same-specialization node*','linked nonowning edge; sentinel initializes self',_NEW+'0x140'+_ctor+'.json'),
    ]
    if _size==32:
        _fields.append(_field('payload',24,'native allocation pointer','owned; destructor nativefrees if nonNULL',_NEW+'0x1401dd260.json'))
    MODELS.append(_model('AudioProcessorIndexNode'+str(_size),
        str(_size)+'-byte linked hash-index node; specialization ctor'+_ctor.upper(),
        _fields,[],['specialized constructor allocates sentinel of exact'+str(_size)+'bytes; initializes next/previous self',
                    'index owns sentinel and linked value nodes',
                    'specialized containing destructor frees linked nodes then sentinel',
                    'hash erasure/rehash/index disposal'],
        [_NEW+'0x140'+_ctor+'.json',_NEW+'0x140'+_dtor+'.json'],
        ['Key/value payload layout and insertion paths remain unresolved; sentinel payload is uninitialized.'],kind='container_element'))
    _by_id['AudioProcessorIndex']['relationships'].append(dict(
        target='AudioProcessorIndexNode'+str(_size),relation='owns '+str(_size)+'B-node specialization',
        evidence=[_NEW+'0x140'+_ctor+'.json',_NEW+'0x140'+_dtor+'.json']))
_by_id['AudioProcessorStageB']['evidence'].append(_NEW+'0x14073e890.json')
for _f in _by_id['AudioProcessorStageB']['fields']:
    if _f['offset']==56:
        _f.update(type='native vector<4-byte POD> header',
                  ownership='73E890 reserves nextpowerof2(requested_size) elements, '
                            'preserves existing data/size;1ED950 frees allocation')
_by_id['AudioProcessorStageB']['unresolved'] = [
    'Vector32/vector80 element widths, numerical interpretation of4-byte '
    'vector56/storage16, trailingfields104/112 and mode multiplier semantics unresolved.']
_by_id['AudioProcessorStageC']['evidence'].append(_NEW+'0x14002ac50.json')
_by_id['AudioProcessorStageC']['fields'][-1].update(
    type='native vector<8-byte POD> header',
    ownership='02AC50 reserves16elements/128bytes with logicalsize0; '
              'allocations>=4096bytes use32-byte alignment;1E79E0 frees')
_by_id['AudioProcessorStageC']['unresolved'] = [
    'Vector96 numerical/pointer interpretation and136B-node key/value logical '
    'fields unresolved; element width and observed ownership are established.']
MODELS.append(_model('AudioProcessorCoefficientState',
    'embedded StageA+36;1D9180 uses adjusted receiver verified at1D8ED0 call',[
        _field('input_coefficients',0,'float32[15]','three5-float input sets read by1D9180',_NEW+'0x1401d9180.json'),
        *[_field('normalized_'+str(i),120+16*i,'float32[4]',
                 '1D9180 computes double-precision rational normalization then '
                 'converts/stores packedfloat32; output clears when denominator<=1e-5',
                 _NEW+'0x1401d9180.json') for i in range(3)],
    ],[],['StageA ctor fills constants at+36 and invokes1D9180(this+36)',
          'embedded scalar state; no allocations','no owner release in1D9180',
          'containing stage disposal/reinitialization'],
    [_NEW+'0x1401d9180.json',_NEW+'0x1401d8ed0.json'],
    ['Intervening fields60..119 and complete coefficient/state semantics remain unresolved.'],kind='embedded_value'))
_by_id['AudioProcessorStageA']['fields'].append(_field(
    'coefficient_state',36,'AudioProcessorCoefficientState','embedded; ctor passes adjustedreceiver+36',_NEW+'0x1401d8ed0.json'))
_by_id['AudioProcessorStageA']['relationships'].append(dict(
    target='AudioProcessorCoefficientState',relation='embedded at+24',
    evidence=[_NEW+'0x1401d8ed0.json',_NEW+'0x1401d9180.json']))
_by_id['AudioProcessorStageA']['evidence'].append(_NEW+'0x1401d9180.json')
_by_id['AudioProcessorStageA']['unresolved'] = [
    'Coefficient semantics, vector numerical element types,32B-node key '
    'semantics and ownedpointer+24 payload type remain unresolved; adjusted '
    'coefficient initializer and stage destructor are traced.']
_by_id['AudioOutputStream']['relationships'].append(dict(
    target='NativeAudioWorker',relation='borrows global14191D0F0 worker; registers secondarylistener+30',
    evidence=[_NEW+'0x140b53080.json']))
_by_id['NativeAudioReadAhead']['relationships'] = [
    dict(r,relation='borrows F43BA0-compatible worker; B3E630 supplies distinct '
         'global14191CE28, concrete vtable identity pending; unregisters secondaryreceiver+8')
    if r['target']=='NativeAudioWorker' else r for r in _by_id['NativeAudioReadAhead']['relationships']]
_by_id['NativeAudioReadAhead']['evidence'].append(_NEW+'0x140b3e630.json')
_by_id['NativeAudioReadAhead']['unresolved'] = [
    'Read-ahead uses global worker14191CE28, distinct from streamworker14191D0F0; '
    'shared F43BA0 layout is observed but concrete class identity pending. '
    'Remaining scalar/synchronization fields unresolved.']
MODELS.extend([
    _model('NativeListenerListState','40-byte listener-state family; locked Thread/unlocked audio-observer variants',[
        _field('listeners',0,'NativeSharedPtr','owns array payload; actual locked/unlocked specialization differs',_NEW+'0x140809670.json'),
        _field('active_iterations',16,'NativeSharedPtr','owns24-byte vector payload of borrowed iteration cursors',_NEW+'0x140809670.json'),
        _field('phase',32,'int32','zero-initialized; dispatch/clear only executes when2',_NEW+'0x140809670.json'),
    ], [('NativeSharedPtr','two embedded strong owner pairs',_NEW+'0x140809670.json'),
        ('NativeLockedListenerArray','Thread locked variant',_NEW+'0x140809670.json'),
        ('NativeUnlockedListenerArray','audio-observer unlocked variant',_NEW+'0x140813f70.json'),
        ('NativeListenerIterationVector','shared active-iteration storage',_NEW+'0x140809670.json')],
        ['containing Thread/observer ctor zeros pairs and phase; lazy activation pending addlistener capture',
         'dispatch retains both control blocks while native callbacks run',
         '813FE0 clears unlocked list/active cursors then releases both owner pairs; locked destructor pending8083A0',
         'containing observer/thread disposal'],
        [_NEW+'0x140809670.json',_NEW+'0x140813f70.json',_NEW+'0x140813fe0.json'],
        ['Concrete shared control-block constructors and locked/unlocked registration differences require full addlistener capture.'],kind='embedded_value'),
    _model('NativeLockedListenerArray','64-byte accessed locked listener-array payload in809670',[
        _field('lock',0,'native critical-section storage;48-byte prefix','dispatch locks payload before reading listener pointers/count',_NEW+'0x140809670.json'),
        _field('data',48,'native listener interface**','owns pointer storage; listeners borrowed during callback',_NEW+'0x140809670.json'),
        _field('count',60,'int32','dispatch snapshots count under payload lock',_NEW+'0x140809670.json'),
    ],[],['lazy shared payload construction pending','shared owner via NativeListenerListState.listeners',
          'concrete shared payload disposal pending','last shared owner release'],
        [_NEW+'0x140809670.json'],['Capacity+56 and exact allocation/lock construction/disposal need producer capture.'],kind='container'),
    _model('NativeUnlockedListenerArray','16-byte unlocked listener-array payload in813F70',[
        _field('data',0,'native listener interface**','owns pointer storage; clear frees when capacity!=0',_NEW+'0x140813f70.json'),
        _field('capacity',8,'int32','clear conditionally frees data then sets0',_NEW+'0x140813f70.json'),
        _field('count',12,'int32','clear sets0 before releasing storage',_NEW+'0x140813f70.json'),
    ],[],['lazy shared payload construction pending','shared owner via NativeListenerListState.listeners',
          '813F70 clears count, frees data, zeroes pointer/capacity; shared control later releases payload','last shared owner release'],
        [_NEW+'0x140813f70.json',_NEW+'0x140813fe0.json'],['Concrete producer/shared allocation and listener registration not yet captured.'],kind='container'),
    _model('NativeListenerIterationVector','24-byte vector of borrowed8-byte cursor pointers',[
        _field('begin',0,'NativeListenerIterationCursor**','owned vector allocation; entries borrow stack cursors',_NEW+'0x140809670.json'),
        _field('end',8,'NativeListenerIterationCursor**','dispatch appends cursor pointer and erases before return',_NEW+'0x140809670.json'),
        _field('capacity',16,'NativeListenerIterationCursor**','onepast allocated pointers',_NEW+'0x140809670.json'),
    ], [('NativeListenerIterationCursor','borrows during active callback iteration',_NEW+'0x140809670.json')],
        ['shared vector construction pending','NativeListenerListState active_iterations strong owner',
         'dispatch removes own cursor;813F70 clears limit on all active cursors; vector disposal pending',
         'callback scope ends or containing list disposal'],
        [_NEW+'0x140809670.json',_NEW+'0x140813f70.json'],['Vector shared-control allocation/disposal and mutation cursor updates need producer capture.'],kind='container'),
    _model('NativeListenerIterationCursor','8-byte stack cursor used by native listener iteration',[
        _field('index',0,'int32','initial0; dispatch advances between callbacks',_NEW+'0x140809670.json'),
        _field('limit',4,'int32','snapshot listener count; clear813F70 writes0 to cancel active iteration',_NEW+'0x140813f70.json'),
    ],[],['809670 stack initialization','vector borrows pointer during dispatch',
          'dispatch erases pointer before stack scope ends','dispatch return'],
        [_NEW+'0x140809670.json',_NEW+'0x140813f70.json'],[],kind='stack_value'),
])
_by_id['NativeThread']['fields'] = [dict(f,type='NativeListenerListState') if f['offset']==496 else f for f in _by_id['NativeThread']['fields']]
_by_id['NativeThread']['relationships'].append(dict(target='NativeListenerListState',relation='embedded locked-list variant at+1F0',evidence=[_NEW+'0x140809670.json',_NEW+'0x140f3c330.json']))
_by_id['NativeAudioTransport']['relationships'].append(dict(target='NativeListenerListState',relation='embedded unlocked-list variant at+28',evidence=[_NEW+'0x140813fe0.json',_NEW+'0x140e6d3e0.json']))
_by_id['AudioRenderSlot']['relationships'].append(dict(target='NativeSharedPtr',relation='shared Mixer owner pair at+9F0',evidence=[_NEW+'0x140b60990.json',_NEW+'0x1407498f0.json']))
_by_id = {m['id']: m for m in MODELS}
_by_id['NativeListenerListState']['evidence'] += [_NEW+'0x1408081b0.json',_NEW+'0x1408083a0.json']
_by_id['NativeListenerListState']['lifetime']['release'] = (
    'Unlocked813FE0/locked8083A0 clear pointer storage and active cursor '
    'limits, then release iterator-owner and listener-owner strongrefs; '
    'last strong destroys payload then drops weak token, lastweak dispatches controlslot1')
_by_id['NativeLockedListenerArray']['fields'].append(_field(
    'capacity',56,'int32','removal8081B0 may shrink capacity via73FEA0; clear8083A0 frees when nonzero',_NEW+'0x1408081b0.json'))
_by_id['NativeLockedListenerArray']['evidence'] += [_NEW+'0x1408081b0.json',_NEW+'0x1408083a0.json']
_by_id['NativeLockedListenerArray']['lifetime']['release'] = (
    '8083A0 clears count under recursive native lock, frees data whencapacity '
    'nonzero, clears data/capacity; containing list releases payload sharedowner')
_by_id['NativeLockedListenerArray']['unresolved'] = ['Exact shared control allocation and lock construction/disposal pending814810 producer capture.']
_by_id['NativeListenerIterationCursor']['evidence'].append(_NEW+'0x1408081b0.json')
_by_id['NativeListenerIterationCursor']['lifetime']['invalidation'] += (
    ';8081B0 removal decrements limit ifremovedindex<limit and index ifremovedindex<=index')
_by_id['NativeListenerIterationVector']['evidence'].append(_NEW+'0x1408083a0.json')
_by_id['AudioRenderProcessor']['evidence'] += [_NEW+'0x1401de940.json',_NEW+'0x1401de9c0.json',_NEW+'0x1401dd220.json',_NEW+'0x1401dd200.json']
_by_id['AudioRenderSlot']['semantic_unknowns'] = ['Processor/4-byte POD-vector algorithm names and remaining scalar meanings.']
_by_id['AudioRenderSlot']['unresolved'] = ['Processor transitive structural gaps delegated to AudioRenderProcessor; slot initializer/destructor, eight vector headers/element widths and owning processor handles are traced.']
_by_id['AudioProcessorStageC']['semantic_unknowns'] = ['8-byte POD-vector numerical/pointer interpretation and sample-rate-stage algorithm name.']
_by_id['AudioProcessorStageC']['unresolved'] = ['136-byte index-node key/value field boundaries remain unresolved.']
_by_id['AudioProcessorStageB']['semantic_unknowns'] = ['4-byte storage/vector56 numerical interpretation and mode multiplier algorithm name.']
_by_id['AudioProcessorStageB']['unresolved'] = ['Vector32/vector80 element widths and trailing fields104/112 remain unresolved.']
_by_id['AudioProcessorCoefficientState']['semantic_unknowns'] = ['Coefficient algorithm/friendly parameter names.']
_by_id['AudioProcessorCoefficientState']['unresolved'] = ['Intervening fields60..119 remain untyped.']
_by_id['AudioRenderProcessor']['semantic_unknowns'] = ['Friendly DSP-stage/constant parameter names and numerical meanings.']
_by_id['AudioRenderProcessor']['unresolved'] = ['Six POD-vector element widths, embedded flat-state field boundaries and bulk DSP-state logical members remain unresolved; owning allocation/disposal graph is traced.']
_by_id['NativeAudioWorker']['native_identity'] = (
    'native worker vt1415C3B48; two in-place instances:14191D0F0(_SVTH26) '
    'and14191CE28(_SVTH25); identical constructor/member layout')
_by_id['NativeAudioWorker']['evidence'] += [_NEW+'0x1406f3350.json',_NEW+'0x1411f1730.json']
_by_id['NativeAudioReadAhead']['relationships'] = [
    dict(r,relation='borrows distinct _SVTH25 global14191CE28 of verified same '
         'worker class; unregisters secondaryreceiver+8')
    if r['target']=='NativeAudioWorker' else r for r in _by_id['NativeAudioReadAhead']['relationships']]
_by_id['NativeAudioReadAhead']['evidence'].append(_NEW+'0x1406f3350.json')
_by_id['NativeAudioReadAhead']['unresolved'] = ['Remaining scalar and synchronization member boundaries remain unresolved; worker concrete type/instance and borrowed-source ownership are established.']
_by_id['AudioProcessorStageA']['fields'] += [
    _field('mode',24,'uint32','1D9850 stores min(input,2)',_NEW+'0x1401d9850.json'),
    _field('parameters_dirty',29,'uint8 boolean','1D9850/1D93C0 set1',_NEW+'0x1401d93c0.json'),
    _field('parameters',264,'float32[3]','1D93C0 copies12 bytes from supplied parameter triple',_NEW+'0x1401d93c0.json'),
]
_by_id['AudioProcessorStageA']['evidence'] += [_NEW+'0x1401d9850.json',_NEW+'0x1401d93c0.json']
_by_id['AudioProcessorStageC']['evidence'] += [_NEW+'0x1401e6490.json',_NEW+'0x1401e6df0.json']
_by_id['AudioProcessorIndexNode136']['fields'] += [
    _field('key',16,'uint32 handle','1E6490 returns key;1E6DF0 hashes/searches same4bytes',_NEW+'0x1401e6df0.json'),
    _field('input_value',24,'float32','1E6490 stores supplied firstscalar',_NEW+'0x1401e6490.json'),
    _field('type',28,'uint8','1E6490 stores supplied mode byte',_NEW+'0x1401e6490.json'),
    _field('enabled',29,'uint8','1E6DF0 stores supplied state and marks dirty on change',_NEW+'0x1401e6df0.json'),
    _field('normalized_input',32,'float32','clamped firstscalar/(0.5*stage.sample_rate), bounds0.001..0.999',_NEW+'0x1401e6490.json'),
    _field('second_parameter',36,'float32','1E6490 stores supplied secondscalar',_NEW+'0x1401e6490.json'),
    _field('third_parameter',40,'float32','1E6490 stores max(supplied thirdscalar,0.01)',_NEW+'0x1401e6490.json'),
    _field('dirty',44,'uint8 boolean','OR of changed mode/scalars/enabled',_NEW+'0x1401e6490.json'),
    _field('state128',128,'uint8','1E6DF0 rejects state1 before update; semantic role unresolved',_NEW+'0x1401e6df0.json'),
]
_by_id['AudioProcessorIndexNode136']['evidence'] += [_NEW+'0x1401e6490.json',_NEW+'0x1401e6df0.json']
_by_id['AudioProcessorIndexNode136']['unresolved'] = ['Insertion/default initializer and coefficient state fields45..127 remain unresolved; key and supplied parameter widths/offsets are established.']
MODELS.append(_model('AudioProcessorParameterTriple','12-byte StageA setup argument copied by1D93C0',[
    _field('values',0,'float32[3]','borrowed caller input; twelve bytes copied into stage+264',_NEW+'0x1401d93c0.json'),
],[],['B60450 builds stack12-byte argument; initial values -1,0,2',
      'callee borrows for synchronous copy; no reference retained','caller stack scope ends after helper call','helper return'],
    [_NEW+'0x140b60450.json',_NEW+'0x1401d93c0.json'],[],kind='input_value'))
_by_id['AudioProcessorStageA']['relationships'].append(dict(target='AudioProcessorParameterTriple',relation='copies synchronous12-byte setup argument',evidence=[_NEW+'0x1401d93c0.json']))
_by_id['NativeListenerListState']['evidence'].append(_NEW+'0x140814810.json')
_by_id['NativeListenerListState']['lifetime']['construct'] = (
    '814810 locked variant CASphase0->1, allocates80B listener block '
    'vt1415C7998/payload+16 and40B iterator blockvt1415C76F0/payload+16 '
    'with strong/weak1, assigns both owner pairs, interlocked phase=2; '
    'concurrent initializer waits untilphase2')
_by_id['NativeListenerListState']['unresolved'] = ['Unlocked variant producer and concrete controlblock disposal functions still pending.']
_by_id['NativeLockedListenerArray']['evidence'].append(_NEW+'0x140814810.json')
_by_id['NativeLockedListenerArray']['lifetime']['construct'] = '814810 allocates80B shared block; embedded64B payload+16 zeroed then native lock initialized atpayload+0; array empty'
_by_id['NativeListenerIterationVector']['evidence'].append(_NEW+'0x140814810.json')
_by_id['NativeListenerIterationVector']['lifetime']['construct'] = '814810 allocates40B shared block vt1415C76F0 with empty24B vector payload+16'
for _id,_size,_table,_payload,_dispose,_delete,_construct in (
    ('NativeLockedListenerControl',80,'1415C7998','NativeLockedListenerArray','80af70','8166e0','814810'),
    ('NativeListenerIterationControl',40,'1415C76F0','NativeListenerIterationVector','7206b0','816710','814810'),
    ('MixerSharedControlBlock',224,'1415960B8','TrackMixer','74a060','74a080','b60990'),
):
    MODELS.append(_model(_id,str(_size)+'-byte shared controlblock; vtable'+_table,[
        _field('control',0,'NativeSharedControlBlock','embedded strong/weak prefix; constructor counts1/1',_NEW+'0x140'+_construct+'.json'),
        _field('payload',16,_payload,'embedded owned value; slot0 disposal'+_dispose.upper()+' before control deallocation',_NEW+'0x140'+_dispose+'.json'),
    ], [('NativeSharedControlBlock','prefix at+0',_NEW+'0x140'+_construct+'.json'),
        (_payload,'owns embedded payload+10',_NEW+'0x140'+_dispose+'.json')],
        [_construct.upper()+' allocates'+str(_size)+' and initializes payload/counts',
         'NativeSharedPtr pair retains strong/weak prefix',
         'laststrong slot0='+_dispose.upper()+' disposes payload; lastweak '
         'slot1=70F180 forwards slot2='+_delete.upper()+'(deleteflag1) tofreecontrol',
         'payload ends with laststrong; block ends with lastweak'],
        [_NEW+'0x140'+v+'.json' for v in (_construct,_dispose,_delete,'70f180')],[],kind='control_block'))
_by_id['NativeListenerListState']['relationships'] += [
    dict(target='NativeLockedListenerControl',relation='locked listener owner control',evidence=[_NEW+'0x140814810.json']),
    dict(target='NativeListenerIterationControl',relation='active cursor vector owner control',evidence=[_NEW+'0x140814810.json']),
]
_by_id['NativeLockedListenerArray']['evidence'].append(_NEW+'0x14080af70.json')
_by_id['NativeLockedListenerArray']['lifetime']['release'] += ';laststrong80AF70 frees data and destroys native lock; no listener interface is deleted'
_by_id['NativeLockedListenerArray']['unresolved'] = []
_by_id['NativeListenerIterationVector']['evidence'].append(_NEW+'0x1407206b0.json')
_by_id['NativeListenerIterationVector']['lifetime']['release'] += ';laststrong7206B0 frees vector backing with alignedallocation metadata handling, clears header; does not delete cursor pointers'
_by_id['NativeListenerIterationVector']['unresolved'] = []
_by_id['NativeListenerListState']['unresolved'] = ['Unlocked variant producer/control specialization remains to capture; locked variant allocation and owner disposal are established.']
_by_id['AudioRenderSlot']['relationships'].append(dict(target='MixerSharedControlBlock',relation='owns sharedcontrol+9F8 with borrowedpayloadpointer+9F0',evidence=[_NEW+'0x140b60990.json',_NEW+'0x1407498f0.json']))
_by_id = {m['id']:m for m in MODELS}
MODELS.extend([
    _model('NativeListenerCallbackSlot','8-byte caller-stack native function-pointer slot; indirect adapter argument of814C20',[
        _field('callback',0,'void(*)(native listener interface*)','borrowed code pointer; caller supplies pointer-to-slot for synchronous invocation',_NEW+'0x140814c20.json'),
    ],[],['TimerShutdownProxy builds stackslot containing726CF8; passes slot address indirectly',
          '814C20 borrows slot and each current listener; no callback object/owner retained',
          'caller stack scope ends after synchronous dispatch','dispatch return'],
        [_NEW+'0x140814c20.json',_NEW+'0x140726cf8.json'],[],kind='input_value'),
    _model('AudioProcessorFilterState','node136 embedded+28; coefficient/process body1E7AF0',[
        _field('type',0,'uint8','selects coefficient formula branch0..3',_NEW+'0x1401e7af0.json'),
        _field('mode',1,'uint8','selects formula normalization branch1/2/3; not a boolean enable flag',_NEW+'0x1401e7af0.json'),
        _field('normalized_input',4,'float32','parameter consumed by coefficient calculation',_NEW+'0x1401e7af0.json'),
        _field('second_parameter',8,'float32','scalar input; formula compares with-60',_NEW+'0x1401e7af0.json'),
        _field('third_parameter',12,'float32','scalar input; formula clamps0.01..100',_NEW+'0x1401e7af0.json'),
        _field('dirty',16,'uint8 boolean','coefficient calculation whennonzero then clears0',_NEW+'0x1401e7af0.json'),
        _field('coefficient_pairs',20,'float32[12]','six interleaved computed/previous scalar pairs; ramps old->new whenframecountnonzero',_NEW+'0x1401e7af0.json'),
        _field('delay_state',68,'float32[8]','two4-float state blocks used for four-lane sample processing',_NEW+'0x1401e7af0.json'),
        _field('state100',100,'uint8','1E6DF0 checks1 before parameter change; initializer0',_NEW+'0x1401e6df0.json'),
    ],[],['1E82B0 initializes embedded filterstate;1E6490 sets supplied parameters',
          'embedded scalar-only state; no independent allocation/refcount',
          'node nativefree; processing1E7AF0 performs no allocation/release','hashnode removal/disposal'],
        [_NEW+'0x1401e7af0.json',_NEW+'0x1401e82b0.json',_NEW+'0x1401e6490.json'],
        ['Natural alignment gaps2..3/17..19 and finalnode allocation tail129..135 have no observed members; friendly parameter names remain unspecified.'],kind='embedded_value'),
    _model('AudioQueueState','80-byte stream queue root; ctor746B00',[
        _field('head',0,'AudioQueueNode*','owns cyclic node ring; ctor one16-slot node, nextself',_NEW+'0x140746b00.json'),
        _field('tail',64,'AudioQueueNode*','borrowed node in owned ring; ctor=head',_NEW+'0x140746b00.json'),
        _field('next_node_capacity',72,'uint64','constructor16; generic fallbackbranch caps512 wheninitialrequested>1024',_NEW+'0x140746b00.json'),
    ], [('AudioQueueNode','owns node ring and allocations',_NEW+'0x140746b00.json')],
        ['746B00 initializes head/tail/capacity and allocates node through746F20',
         'embedded queue state in stream; owns ring storage and queued packets',
         'stream drains packets viaB51F90, traverses ring/freeallocations inB52EA0',
         'stream disposal/reinitialization'],
        [_NEW+'0x140746b00.json',_L+'native_140b51f90.json',_L+'native_140b52ea0.json'],
        ['746F20 node allocation and producer growth/publication protocol require capture; rootbytes8..63 are unobserved, not assumed padding.'],kind='container'),
])
_by_id['NativeListenerListState']['evidence'].append(_NEW+'0x140814c20.json')
_by_id['NativeListenerListState']['relationships'].append(dict(target='NativeListenerCallbackSlot',relation='synchronously borrows indirect callback slot during814C20 dispatch',evidence=[_NEW+'0x140814c20.json']))
_by_id['NativeListenerIterationCursor']['evidence'].append(_NEW+'0x140814c20.json')
_by_id['NativeListenerIterationVector']['evidence'].append(_NEW+'0x140814c20.json')
_by_id['AudioProcessorIndexNode136']['fields'] = [dict(f,name='mode') if f['offset']==29 else f for f in _by_id['AudioProcessorIndexNode136']['fields']]
_by_id['AudioProcessorIndexNode136']['fields'] += [
    _field('identifier_copy',20,'uint32','insertion copies supplied uint32 candidateidentifier',_NEW+'0x1401e82b0.json'),
    _field('filter_state',28,'AudioProcessorFilterState','embedded scalar-only coefficients/delaystate',_NEW+'0x1401e82b0.json'),
]
_by_id['AudioProcessorIndexNode136']['relationships'].append(dict(target='AudioProcessorFilterState',relation='embedded at+1C',evidence=[_NEW+'0x1401e82b0.json',_NEW+'0x1401e7af0.json']))
_by_id['AudioProcessorIndexNode136']['evidence'] += [_NEW+'0x1401e82b0.json',_NEW+'0x1401e7af0.json']
_by_id['AudioProcessorIndexNode136']['lifetime']['construct'] = '1E82B0 allocates136B node, initializes uint32key/identifier andfilterstate, inserts inbucket/linkedlist; returns node+inserted flag via callerresult'
_by_id['AudioProcessorIndexNode136']['unresolved'] = ['Natural alignment gaps30..31/45..47 and allocationtail129..135 have no observed members; field consumers beyond selected setup/processing are not claimed.']
_by_id['AudioOutputStream']['fields'] += [
    _field('queue_A',128,'AudioQueueState','embedded80-byte queue root',_NEW+'0x140b53080.json'),
    _field('queue_B',208,'AudioQueueState','embedded80-byte queue root',_NEW+'0x140b53080.json'),
]
_by_id['AudioOutputStream']['relationships'].append(dict(target='AudioQueueState',relation='two embedded queue roots+80/+D0',evidence=[_NEW+'0x140b53080.json',_NEW+'0x140746b00.json']))
_by_id = {m['id']:m for m in MODELS}
_by_id['AudioQueueNode']['native_identity'] = (
    '160-byte accessed node header pluscapacity pointer slots in same rawallocation; '
    '746F20 allocates8*capacity+174 bytes, aligns node/items to8')
_by_id['AudioQueueNode']['fields'].append(_field(
    'index48',72,'uint64','constructor0; producer-side cache semantics not yet proven',_NEW+'0x140746f20.json'))
_by_id['AudioQueueNode']['fields'] = [
    dict(f,ownership='points inside same rawallocation atalign8(node+160); '
         'capacity=mask+1 slots; slots uninitialized until published',evidence=[_NEW+'0x140746f20.json'])
    if f['offset']==136 else
    dict(f,ownership='owns rawallocation containing node header and item slots; '
         'B52EA0 frees allocation once per ringnode',evidence=[_NEW+'0x140746f20.json',_L+'native_140b52ea0.json'])
    if f['offset']==152 else f for f in _by_id['AudioQueueNode']['fields']]
_by_id['AudioQueueNode']['evidence'].append(_NEW+'0x140746f20.json')
_by_id['AudioQueueNode']['lifetime']['construct'] = (
    '746F20 mallocs8*capacity+174 bytes; aligns node to8, zeros '
    'indices0/8/40/48 and next80; items=align8(node+A0),mask=capacity-1, '
    'allocation98=originalmallocpointer;746B00 closes initial next=self ring')
_by_id['AudioQueueNode']['lifetime']['retain'] = 'AudioQueueState owns entire cyclic ring; header/items share per-node rawallocation'
_by_id['AudioQueueNode']['lifetime']['release'] = 'B51F90 drains queued packets;B52EA0 traverses next pointers and frees eachoriginalallocation98, thereby freeing bothnode/items'
_by_id['AudioQueueNode']['unresolved'] = ['Producer publication/growth protocol and index72 meaning remain unresolved; exact allocation and single-owner disposal are established.']
_by_id['AudioQueueState']['evidence'].append(_NEW+'0x140746f20.json')
_by_id['AudioQueueState']['unresolved'] = ['Producer growth/publication protocol and rootbytes8..63 remain unobserved; ctor creates one16-slot ringnode and ownership is established.']
_by_id['NativeAudioTransport']['evidence'].append(_NEW+'0x140e77380.json')
_by_id['NativeAudioTransport']['fields'] = [
    dict(f,name='playing',ownership='E77380 underlock sets1 when outputnonNULL; triggers pending-flag async notification if observerflag80')
    if f['offset']==184 else
    dict(f,name='stopped',ownership='ctor1;E77380 clears0 underlock') if f['offset']==185 else
    dict(f,name='observer_notifications_enabled',ownership='ctor0;E77380 gates pending-flag async notification onnonzero') if f['offset']==80 else f
    for f in _by_id['NativeAudioTransport']['fields']]

# Playback's embedded observer is another native Timer, not a second scheduler.
MODELS.append(_model('NativeTimer','40-byte native Timer prefix; basevt1415C7A58; concrete timer ctor initialization inlined',[
    _field('vtable',0,'timer callback/deleting-destructor table*','concrete timer supplies callback slot1',_NEW+'0x140ab7810.json'),
    _field('scheduler_index',8,'int64','initial-1; scheduler reorder/remove updates indexed timer',_NEW+'0x140f504b0.json'),
    _field('interval_ms',16,'int32','initial0 for Playback timer;positive interval means registered',_NEW+'0x140f504b0.json'),
    _field('scheduler',24,'NativeSharedPtr<TimerScheduler>','strong owner;813DF0/813C40 promotes/creates sharedscheduler',_NEW+'0x140813c40.json'),
], [('NativeSharedPtr','embedded scheduler strong pair+18',_NEW+'0x140813c40.json'),
    ('TimerScheduler','shared scheduler, common to timeout/playback timers',_NEW+'0x140813df0.json'),
    ('TimerScheduleEntry','borrowed registration in common scheduler vector',_NEW+'0x140f504b0.json')],
    ['AB7810/811DD0 inline base initialization;813DF0/813C40 obtain strong scheduler pair',
     'timer owns scheduler control; scheduler borrows timer registration pointer',
     'F50A90 callsF504B0 to unregister under schedulerlock, then releases strong/weak shared control counts',
     'concrete timer disposal unregisters before allocation disappears'],
    [_NEW+'0x140ab7810.json',_NEW+'0x140811dd0.json',_NEW+'0x140813df0.json',_NEW+'0x140813c40.json',_NEW+'0x140f504b0.json',_NEW+'0x140f50a90.json'],[],kind='native_base'))
_by_id['PlaybackObserverState']['native_identity'] = '40-byte PlaybackControl+38 native Timer-derived subobject; finalcallbackvt14158F830; basevt1415C7A58'
_by_id['PlaybackObserverState']['fields'] = [_field('timer',0,'NativeTimer','embedded40-byte common timer prefix',_NEW+'0x140ab7810.json')]
_by_id['PlaybackObserverState']['relationships'] = [dict(target='NativeTimer',relation='common40-byte prefix; concrete Playback callback table',evidence=[_NEW+'0x140ab7810.json',_NEW+'0x140f50a90.json'])]
_by_id['PlaybackObserverState']['evidence'] += [_NEW+'0x140813df0.json',_NEW+'0x140813c40.json']
_by_id['PlaybackObserverState']['unresolved'] = []
_aliases = {'NativePlaybackScheduler':'TimerScheduler','PlaybackSchedulerEntry':'TimerScheduleEntry'}
MODELS[:] = [m for m in MODELS if m['id'] not in _aliases]
def _replace_scheduler_aliases(value):
    if isinstance(value,dict):
        return {k:_replace_scheduler_aliases(v) for k,v in value.items()}
    if isinstance(value,list):
        return [_replace_scheduler_aliases(v) for v in value]
    if isinstance(value,str):
        for old,new in _aliases.items():
            value=value.replace(old,new)
    return value
MODELS[:] = [_replace_scheduler_aliases(m) for m in MODELS]
METHODS = _replace_scheduler_aliases(METHODS)
_by_id = {m['id']:m for m in MODELS}
_by_id['PlaybackControl']['unresolved'] = ['External owner of borrowed stream+98 remains to establish; owned wrapper/sample-interface and embedded common Timer lifetimes are traced.']
_by_id['Track']['unresolved'] = []
_by_id['TrackMixer']['semantic_unknowns'] = ['Native scalar flag+4A meaning.']
_by_id['TrackMixer']['unresolved'] = []
_by_id['NativeThread']['unresolved'] = ['Optional configuration payload+20..57 and thread wait routineF39750 remain unresolved; listener owner construction/disposal is established viaNativeListenerListState.']
MODELS.extend([
    _model('NativeChangeBroadcaster','80-byte transport secondarybase+8; basevt1415C7718; JUCE ChangeBroadcaster declaration/layout match',[
        _field('vtable',0,'deleting-destructor table*','derivedtransport uses1415B8E20',_NEW+'0x140e77870.json'),
        _field('updater',8,'NativeChangeBroadcastUpdater','embedded24-byte callback owner',_NEW+'0x140e77870.json'),
        _field('listeners',32,'NativeListenerListState','embedded40-byte unlocked list specialization',_NEW+'0x140e77870.json'),
        _field('any_listeners',72,'atomic uint8 boolean','ctor0;triggerE77380 checks before pendingCAS/post',_NEW+'0x140e77380.json'),
    ], [('NativeChangeBroadcastUpdater','embedded at+8',_NEW+'0x140e77870.json'),
        ('NativeListenerListState','embedded unlocked specialization+20',_NEW+'0x140f4dc30.json')],
        ['E77870 inlines broadcaster initialization; updater.owner=this,list state empty,any_listeners0',
         'owns updater message and listener-state shared payloads; registered listeners borrowed',
         'E6D3E0 clears/disposes list via813FE0 then cancels/releases updater via8104F0',
         'containing native transport disposal'],
        [_NEW+'0x140e77870.json',_NEW+'0x140e77380.json',_NEW+'0x140e6d3e0.json',_NEW+'0x140f4dc30.json'],
        ['Unlocked listener lazy producer and registration method remain to capture.'],kind='native_base'),
    _model('NativeChangeBroadcastUpdater','24-byte embedded callback; vtable1415C79F0; callbackF4DC30',[
        _field('async_update',0,'NativeAsyncUpdateState','embedded16-byte async message owner',_NEW+'0x140e77870.json'),
        _field('owner',16,'NativeChangeBroadcaster*','borrowed containingowner;F4DC30 supplies it as sender to unlockedlistenerdispatch',_NEW+'0x140f4dc30.json'),
    ], [('NativeAsyncUpdateState','base at+0',_NEW+'0x140e77870.json'),
        ('NativeChangeBroadcaster','borrowed backpointer+10',_NEW+'0x140f4dc30.json')],
        ['E77870 callsF50C10 onupdater then stores ownerbackpointer',
         'embedded owner holds message; backpointer has no independent retain',
         '8104F0 cancels pending flag before releasing message reference',
         'containing broadcaster disposal'],
        [_NEW+'0x140e77870.json',_NEW+'0x140f4dc30.json',_NEW+'0x1408104f0.json'],[],kind='embedded_value'),
])
_by_id['NativeAudioTransport']['fields'] = [f for f in _by_id['NativeAudioTransport']['fields'] if not 8<=f['offset']<88]
_by_id['NativeAudioTransport']['fields'].append(_field('change_broadcaster',8,'NativeChangeBroadcaster','secondary80-byte base; independent owned listener/message state',_NEW+'0x140e77870.json'))
_by_id['NativeAudioTransport']['relationships'] = [r for r in _by_id['NativeAudioTransport']['relationships'] if r['target'] not in ('NativeListenerListState','NativeAsyncUpdateState')]
_by_id['NativeAudioTransport']['relationships'].append(dict(target='NativeChangeBroadcaster',relation='inherits secondary80-byte base at+8',evidence=[_NEW+'0x140e77870.json',_NEW+'0x140e6d3e0.json']))
_by_id['NativeAudioTransport']['evidence'] += [_NEW+'0x140f4dc30.json',_NEW+'0x140b52180.json']
_by_id['NativeAudioTransport']['unresolved'] = ['Native lock storage exact extent and broadcaster unlocked-list producer remain unresolved; secondarybase/async owner/state/reader-wrapper ownership are established.']
_by_id['NativeAsyncUpdateState']['evidence'] += [_NEW+'0x140f4dc30.json',_NEW+'0x140b52180.json']
_by_id['NativeAsyncUpdateState']['unresolved'] = []
_by_id['AudioOutputStream']['evidence'].append(_NEW+'0x140b52180.json')
MODELS.append(_model('NativeCriticalSection',
    dict(storage_extent_bytes=48,minimum_access_bytes=40,
         applicability='parent slots reserve48B; this is not standalone C++ sizeof proof',
         unassigned_tail='bytes40..47 unexplained; not asserted padding',
         source_comparison='JUCE7.0.12 CriticalSection uses aligned_storage<44,8>; linkedversion not established'),[
        _field('native_state',0,'Win32 CRITICAL_SECTION;40-byte platform storage',
               'native Initialize/Enter/Leave/Delete calls own OS synchronization resources; tailbytes40..47 not decoded',_H+':2493'),
    ],[],['native import initializes parent-provided storage; independent import identity recorded inlayout header',
          'inline parent storage; lock resource lifetime separate from native heap ownership',
          'matching native delete-critical-section import during parent cleanup',
          'parent disposal after callback/list synchronization'],
    [_H+':2493',_NEW+'0x140f3c330.json',_NEW+'0x140e77870.json',_NEW+'0x140e77510.json',_NEW+'0x14080af70.json'],
    ['Parent-reserved tailbytes40..47 have no independently proven role; no standalone wrapper allocation/sizeof evidence.'],kind='platform_storage'))
for _owner,_offsets in (
    ('NativeThread',(96,)),('NativeAudioWorker',(536,584)),
    ('NativeAudioReadAhead',(352,400)),('NativeAudioTransport',(128,)),
    ('NativeLockedListenerArray',(0,)),
):
    for _f in _by_id[_owner]['fields']:
        if _f['offset'] in _offsets:
            _f['type']='NativeCriticalSection'
            _f['ownership'] += '; parent reserves48-byte slot; known Win32access40B, tail8 unexplained'
    _by_id[_owner]['relationships'].append(dict(target='NativeCriticalSection',relation='inline synchronization storage at'+str(_offsets),evidence=_by_id[_owner]['evidence'][:1]))
_by_id['PlaybackAudioWrapper']['fields'] = [f for f in _by_id['PlaybackAudioWrapper']['fields'] if f['offset'] not in (56,64,400)]
_by_id['PlaybackAudioWrapper']['fields'] += [
    _field('samples',40,'AudioSampleBuffer','embedded296B buffer; planes56=self+72,storage64,is_clear328',_L+'native_140e6bca0.json'),
    _field('state190',400,'uint32 bits','ctor0; separate from lock408, meaning unresolved',_L+'native_140e6bca0.json'),
    _field('lock',408,'NativeCriticalSection','native init/delete at+198; parent reserves48B untilchannels456',_L+'native_140e6bca0.json'),
]
for _f in _by_id['PlaybackAudioWrapper']['fields']:
    if _f['offset']==8:
        _f['type']='polymorphic audio source interface*'
    elif _f['offset'] in (464,472,480):
        _f.update(type='native heap buffer*',ownership='owned allocation;7ACFE0 frees with A16150; numerical element type unresolved')
_by_id['PlaybackAudioWrapper']['relationships'] += [
    dict(target='AudioSampleBuffer',relation='embedded at+28',evidence=[_L+'native_140e6bca0.json']),
    dict(target='NativeCriticalSection',relation='lock storage at+198',evidence=[_L+'native_140e6bca0.json',_NEW+'0x1407acfe0.json']),
]
_by_id['PlaybackAudioWrapper']['unresolved'] = ['Resampling scalar/state fields336..407 and element types of owned heap buffers464/472/480 remain unresolved; sample-buffer boundary/lock408/conditional source ownership are established.']
_by_id['NativeAudioTransport']['unresolved'] = ['Broadcaster unlocked-list producer remains to capture; criticalsection known40Baccess/48Bparent storage gap is tracked onNativeCriticalSection.']
_by_id = {m['id']:m for m in MODELS}
for _f in _by_id['AudioSourceTrackRecord']['fields']:
    if _f['offset'] in (8,16,24,32):
        _f.update(name={8:'time_offset_samples',16:'delay_samples',24:'range_begin_samples',32:'range_end_samples'}[_f['offset']],
                  type='int64 sample count',
                  ownership={8:'scalar; TimeAxis seconds(track.main_reference.time_offset)*source_rate, truncated',
                             16:'scalar; max(time_offset_samples-source.position,0); transport seeks max(source.position-time_offset_samples,0)',
                             24:'scalar; time-interface onset converted throughTimeAxis*rate',
                             32:'scalar; max(time-interface onset,end) converted throughTimeAxis*rate'}[_f['offset']],
                  evidence=[_NEW+'0x140b3e800.json',_NEW+'0x140b52180.json'])
_by_id['AudioSourceTrackRecord']['evidence'] += [_NEW+'0x140b3e800.json',_NEW+'0x140b52180.json']
_by_id['AudioSourceTrackRecord']['unresolved'] = []
_by_id['AudioSourceReset']['fields'] = [
    dict(f,type='AudioSourceTrackRecord**',ownership='owns pointer array and56B records;741F90 destroys transport/reader thenfreesrecords')
    if f['name']=='track_sources' else f for f in _by_id['AudioSourceReset']['fields']]
_by_id['AudioSourceReset']['evidence'] += [_NEW+'0x140b3e800.json',_NEW+'0x140741f90.json']
_by_id['AudioSourceReset']['lifetime']['release'] = (
    'containingstream B52EA0 destroys per-track array through741F90, '
    'embedded renderpool slots/vectors and bothAudioSampleBuffer storage; '
    'rawProject/Track references are borrowed')
_by_id['AudioSourceReset']['unresolved'] = ['Unobserved internalstate between sample buffers/renderpool and some reset-processing scalar meanings remain unspecified; ctor/owned track-record graph/disposal are traced.']
for _f in _by_id['AudioRenderSlot']['fields']:
    if _f['offset']==2560:
        _f.update(name='reference_spacing_bits',type='atomic uint32[128] carryingfloat32 values',
                  ownership='embedded;B62510 loads effective VoiceParameters.spacing+CC and exchanges itsfloat32bits',
                  evidence=[_NEW+'0x140b62510.json'])
    elif _f['offset']==3072:
        _f.update(name='reference_muted',type='uint8[128]',ownership='embedded;B62510 copies NoteGroupReference.muted+78 byreferenceindex',evidence=[_NEW+'0x140b62510.json'])
_by_id['AudioRenderSlot']['evidence'].append(_NEW+'0x140b62510.json')
_by_id['AudioRenderSlot']['fields'] += [
    _field('pan_bits',12,'atomic uint32 carryingfloat32','B62510 narrows Mixer.pan double andexchangesbits',_NEW+'0x140b62510.json'),
    _field('gain_bits',16,'atomic uint32 carryingfloat32','B62510 narrows Mixer.gain double; muted path usesfloat32-120',_NEW+'0x140b62510.json'),
    _field('mix_flag_A',10,'uint8','B62510 assigns sixthinputflag',_NEW+'0x140b62510.json'),
    _field('mix_flag_B',11,'uint8','B62510 compares currentMixeraddress with pool409616 key',_NEW+'0x140b62510.json'),
]
_by_id['AudioRenderSlot']['relationships'] += [
    dict(target='VoiceParameters',relation='borrows effective208B snapshot viaC10B30, copiesfloat32spacingbits into128slotarray',evidence=[_NEW+'0x140b62510.json']),
    dict(target='NoteGroupReference',relation='copies muted flags and effective acoustic spacing perreference',evidence=[_NEW+'0x140b62510.json']),
]
_by_id['AudioRenderSlot']['lifetime']['retain'] += (
    ';B62510 constructs fresh224B MixerSharedControlBlock from currentTrackMixer '
    'copyC0E9E0, swaps shared pair under native synchronization and releases oldcontrol')
_by_id['AudioRenderPool']['fields'].append(_field(
    'mixer_address_key',409616,'TrackMixer address bits','nonowning address comparison key inB62510; producer notyetcaptured',_NEW+'0x140b62510.json'))
_by_id['AudioRenderPool']['evidence'].append(_NEW+'0x140b62510.json')
_by_id['NativeListenerListState']['evidence'].append(_NEW+'0x140814150.json')
_by_id['NativeUnlockedListenerArray']['evidence'].append(_NEW+'0x140814150.json')
_by_id['NativeChangeBroadcaster']['evidence'].append(_NEW+'0x140814150.json')
_by_id['AudioRenderSlot']['fields'] = [f for f in _by_id['AudioRenderSlot']['fields']
                                       if not (f['offset'] in (8,12) and f['name'].startswith(('raw_','initialization_bytes_')))]
_by_id['AudioRenderSlot']['fields'].append(_field('mix_flag_0',8,'uint8','B62510 clears0 after replacing shared Mixer snapshot; constructor0',_NEW+'0x140b62510.json'))
MODELS.extend([
    _model('NativeAudioSourceInterface',dict(minimum_access_bytes=8,
        virtual_contract={'0':'deleting destructor(this,flags)',
                          '1':'prepare(this,int32frames RDX,double rate XMM2)',
                          '2':'releaseResources(this)',
                          '3':'render(this,AudioSourceChannelInfo*)'}),[
        _field('vtable',0,'audio-source operation table*','borrowed concrete class table; abstract prefix only',_NEW+'0x140e77510.json'),
    ], [('AudioSourceChannelInfo','borrowed render input descriptor',_NEW+'0x140e5e4b0.json')],
        ['concrete source constructor installs primary virtual table','source holder ownershipflag determines concrete lifetime',
         'holder uses virtualslot0(flags1) only when it owns source','concrete owner disposal'],
        [_NEW+'0x140e77510.json',_NEW+'0x140e5e4b0.json',_NEW+'0x140e5ee60.json',_NEW+'0x140e5ed20.json'],[],kind='native_interface'),
    _model('AudioSourceChannelInfo','16-byte render descriptor passed to audio-source virtualslot3',[
        _field('buffer',0,'AudioSampleBuffer*','borrowed mutable output buffer; no refretain',_NEW+'0x140e5e4b0.json'),
        _field('start_frame',8,'int32','frame offset into each destination plane',_NEW+'0x140e5e4b0.json'),
        _field('frame_count',12,'int32','requested render frames',_NEW+'0x140e5e4b0.json'),
    ], [('AudioSampleBuffer','borrows object/planes for synchronous rendering',_NEW+'0x140e5e4b0.json')],
        ['source wrapper builds stack16-byte descriptor for downstream slot3',
         'render call borrows descriptor/buffer; owns neither','no cleanup beyond caller stack scope','render return; buffer reallocation invalidates plane aliases'],
        [_NEW+'0x140e5e4b0.json'],[],kind='input_value'),
    _model('ResamplerFilterState','32-byte per-channel resampling history; allocationstride32 inE5EE60',[
        _field('history',0,'double[4]','mutable per-channel numeric history read/written by E5E4B0',_NEW+'0x140e5e4b0.json'),
    ],[],['E5EE60 calloc(channels,32) creates zeroed array','PlaybackAudioWrapper owns entire filterstate array',
          'prepare replaces allocation;7ACFE0 frees backing once','wrapper reprepare/disposal'],
        [_NEW+'0x140e5ee60.json',_NEW+'0x140e5e4b0.json',_NEW+'0x1407acfe0.json'],[],kind='container_element'),
    _model('NativeUndoableActionInterface',dict(minimum_access_bytes=8,
        virtual_contract={'0':'deleting destructor(this,flags)',
                          '1':'perform(this)->bool','2':'undo(this)->bool',
                          '3':'getSizeInUnits(this)->int32',
                          '4':'createCoalescedAction(this,newAction*)->owned mergedAction orNULL'}),[
        _field('vtable',0,'native undo action operation table*','abstract interface prefix; selected model actions additionally use NativeUndoAction path prefix',_NEW+'0x140f48f30.json'),
    ],[],['concrete action constructor supplies payload/table',
          'UndoManager perform consumes passed action; success transfers to transaction, failure deletes it',
          'transaction/history cleanup invokes slot0(flags1); no shared reference count','history clear/eviction/coalescing'],
        [_NEW+'0x140f48f30.json'],[],kind='native_interface'),
])
_by_id['PlaybackAudioWrapper']['fields'] = [
    dict(f,name='last_ratio',ownership='E5E4B0 compares tocurrentratio, updates after recomputing coefficients') if f['offset']==32 else
    dict(f,name='prepare_spinlock',type='atomic int32',ownership='E5EE60/E5E4B0 acquire CAS0->1, release exchange0') if f['offset']==400 else
    dict(f,name='destination_pointers',type='float**',ownership='owns calloc(channels,8) pointer-array backing; entries borrow caller output planes/startframe') if f['offset']==464 else
    dict(f,name='source_pointers',type='float**',ownership='owns calloc(channels,8) backing; entries borrow embedded samplebuffer planes') if f['offset']==472 else
    dict(f,name='filter_states',type='ResamplerFilterState*',ownership='owns calloc(channels,32) per-channel double[4] history; prepare replaces/destructor frees') if f['offset']==480 else f
    for f in _by_id['PlaybackAudioWrapper']['fields']]
_by_id['PlaybackAudioWrapper']['fields'] += [
    _field('buffer_position',336,'int32','ring read position within embeddedbufferframes',_NEW+'0x140e5e4b0.json'),
    _field('buffered_frames',340,'int32','source frames buffered; downstream render adds, resampling consumption decrements',_NEW+'0x140e5e4b0.json'),
    _field('subsample_offset',344,'double','fractional source offset accumulated by ratio, reduced modulo1 as source frames consumed',_NEW+'0x140e5e4b0.json'),
]
_by_id['PlaybackAudioWrapper']['relationships'] += [
    dict(target='NativeAudioSourceInterface',relation='implements audio-source primary contract; source+8 borrows/owns another source byflag',evidence=[_NEW+'0x140e5e4b0.json',_NEW+'0x140e5ee60.json']),
    dict(target='AudioSourceChannelInfo',relation='borrows caller descriptor and creates downstream stack descriptor',evidence=[_NEW+'0x140e5e4b0.json']),
    dict(target='ResamplerFilterState',relation='owns channels-element historyarray+1E0',evidence=[_NEW+'0x140e5ee60.json']),
]
_by_id['PlaybackAudioWrapper']['evidence'] += [_NEW+'0x140e5e4b0.json',_NEW+'0x140e5ee60.json',_NEW+'0x140e5ed20.json']
_by_id['PlaybackAudioWrapper']['unresolved'] = ['Coefficient storage352..399 exact scalar subdivision and update/reset helpersE5E3D0/E5EDF0/E5DFD0 remain to capture; remaining owner fields/array widths/counts are established.']
_by_id['UndoManager']['native_identity'] = dict(storage_extent_bytes=144,minimum_access_bytes=138,
    applicability='Document embeds at+58 with nextPlayback+E8; no standalone sizeof assertion',vtable='0x1415C74F8')
_by_id['UndoManager']['fields'] = [
    _field('broadcaster',0,'NativeChangeBroadcaster','80-byte base owns updater/listeners',_NEW+'0x140f4a8b0.json'),
    _field('transactions',80,'JuceArrayHeader<UndoTransaction*>','owns transaction records',_NEW+'0x140f48f30.json'),
    _field('future_transactions',96,'JuceArrayHeader<UndoTransaction*>','owns stashed future transaction records',_NEW+'0x140f4a810.json'),
    _field('new_transaction_name',112,'JuceString','owned retained text copied into new transactions',_NEW+'0x140f48f30.json'),
    *[_field(n,o,'int32','constructor'+str(v)+'; UndoManager perform accounting/trimming',_NEW+'0x140f4a8b0.json')
      for n,o,v in [('total_units',120,0),('max_units',124,30000),('minimum_transactions',128,30),('cursor',132,0)]],
    _field('next_transaction',136,'uint8 boolean','ctor1; success clears0, record boundary sets1',_NEW+'0x140f48f30.json'),
    _field('inside_undo_redo',137,'uint8 boolean','ctor0; perform whiletrue deletes passed action and returnsfalse',_NEW+'0x140f48f30.json'),
]
_by_id['UndoManager']['relationships'] += [
    dict(target='NativeChangeBroadcaster',relation='inherits80-byte base',evidence=[_NEW+'0x140f4a8b0.json']),
    dict(target='NativeUndoableActionInterface',relation='consumes action; stores after successfulperform/coalescing',evidence=[_NEW+'0x140f48f30.json']),
]
_by_id['UndoManager']['evidence'] += [_NEW+'0x140f4a8b0.json',_NEW+'0x140f48f30.json',_NEW+'0x140f4a810.json']
_by_id['UndoManager']['lifetime']['construct'] = 'F4A8B0 initializes broadcaster, emptycurrent/future collections, emptyname,unitlimits30000/mintransactions30,cursor0,flags1/0'
_by_id['UndoManager']['lifetime']['retain'] = 'F48F30 consumes nonNULL action:perform first, coalesce/remove prior ifsupported, transfer to owned transaction; failed/reentrant perform deletes passedaction'
_by_id['UndoManager']['lifetime']['release'] = 'F4A810 releases newname, destroysfuture/current transactions through80F6E0 andfreesbotharraybackings, destroys broadcasterlisteners/updater'
_by_id['UndoManager']['unresolved'] = ['Transaction/action clearing80F6E0/80F970/70FA00 and redo-branch cleanupF468E0 require fullcapture; all storage headers/accounting fields are established.']
_by_id['UndoTransaction']['fields'] = [
    _field('actions',0,'JuceArrayHeader<NativeUndoableActionInterface*>','owns each polymorphic action and pointer backing',_NEW+'0x140f48f30.json'),
    _field('name',16,'JuceString','retained transaction name from manager',_NEW+'0x140f48f30.json'),
    _field('stamp',24,'int64 milliseconds timestamp token','Time conversion; not pointer/unique sequence guarantee',_NEW+'0x140f48f30.json'),
]
_by_id['UndoTransaction']['relationships'].append(dict(target='NativeUndoableActionInterface',relation='owns action collection',evidence=[_NEW+'0x140f48f30.json']))
_by_id['UndoTransaction']['evidence'].append(_NEW+'0x140f48f30.json')
_by_id['UndoTransaction']['unresolved'] = ['Concrete record/action destruction requires80F970/70FA00; constructor/complete32B fields are established.']
_by_id['PlaybackAudioWrapper']['fields'].append(_field(
    'filter_coefficients',352,'double[6]','E5E3D0 computes sixdouble coefficients;E5DFD0 uses b0/b1/b2 and feedbackterms',_NEW+'0x140e5e3d0.json'))
_by_id['PlaybackAudioWrapper']['evidence'] += [_NEW+'0x140e5e3d0.json',_NEW+'0x140e5edf0.json',_NEW+'0x140e5dfd0.json']
_by_id['PlaybackAudioWrapper']['lifetime']['construct'] += (
    ';E5EE60 prepare resizes embedded samples, callocallocates per-channel '
    'pointer arrays/history, computes double[6] coefficients;E5EDF0 clears '
    'samples,bufferposition/bufferedframes/subsampleoffset/history underlock')
_by_id['PlaybackAudioWrapper']['unresolved'] = []
_by_id['AudioPositionChannelState']['native_identity'] = '24-byte beat-event record;8-slot ownedvector; B44F30 populates quarter-note timing entries'
_by_id['AudioPositionChannelState']['fields'] = [
    _field('blick',0,'int64 blick','quarter-note grid705600000;B44F30 advances and records',_NEW+'0x140b44f30.json'),
    _field('sample_position',8,'int64 samples','TimeAxis seconds(blick)*source.init_rate truncated',_NEW+'0x140b44f30.json'),
    _field('bar_boundary',16,'uint8 boolean','TimeAxis measure-onset comparison for generated beat',_NEW+'0x140b44f30.json'),
]
_by_id['AudioPositionChannelState']['lifetime']['release'] = '70F4D0 frees outer24-byte-stride PODvector backing only; no per-event owner/destructor'
_by_id['AudioPositionChannelState']['evidence'] += [_NEW+'0x140b44f30.json',_NEW+'0x14070f4d0.json']
_by_id['AudioPositionChannelState']['unresolved'] = []
_by_id['AudioPositionReset']['fields'] = [
    dict(f,name='beat_events_'+f['name'].rsplit('_',1)[1]) if f['name'].startswith('channel_states_') else
    dict(f,name='beat_count',ownership='atomic populated-event count;B44F30 increments per generated timingevent') if f['offset']==160 else f
    for f in _by_id['AudioPositionReset']['fields']]
_by_id['AudioPositionReset']['evidence'] += [_NEW+'0x140b44f30.json',_NEW+'0x14070f4d0.json']
_by_id['AudioPositionReset']['lifetime']['release'] = (
    'streamB52EA0 frees beatvector backing through70F4D0 then destroys '
    'copiedTimeAxis through70AA70; borrowed Project not released')
_by_id['AudioPositionReset']['unresolved'] = ['Audio-state fields176..239 require rendererB45140; constructor/time-axis/beat-vector ownership and disposal are established.']
_aliases['AudioPositionChannelState']='AudioBeatEvent'
MODELS[:] = [_replace_scheduler_aliases(m) for m in MODELS]
METHODS = _replace_scheduler_aliases(METHODS)
_by_id = {m['id']:m for m in MODELS}
_by_id['AudioSampleBuffer']['native_identity'] = dict(storage_extent_bytes=296,minimum_access_bytes=289,
    source_comparison='JUCE7.0.12 AudioBuffer<float> declaration andmove match; linkedversion not established',
    applicability='selected embedded source/wrapper buffers; standalone allocation/constructor ABI not asserted')
_by_id['AudioSampleBuffer']['lifetime']['construct'] = (
    'Selected owners inline ctor: channels/frames/allocationbytes0, '
    'planes=self+20,storageNULL,is_clear0; no hidden allocation before prepare')
_by_id['AudioSampleBuffer']['fields'] = [
    dict(f,type='float**',ownership='points toinlinecache orowned pointertable; '
         'resize/build writes terminalNULL, inline move747520 copiesonlyactivechannels')
    if f['offset']==16 else f for f in _by_id['AudioSampleBuffer']['fields']]
_by_id['AudioSampleBuffer']['unresolved'] = []
_by_id['AudioSampleBuffer']['limitations'] = ['Standalone default/copy constructor entry ABI is notcertified; selected graph uses proveninline ctor/move/copyassignment/resize paths.']

# Full cleanup/render captures close ownership and replace initialization-only names.
for _ident in ('UndoManager', 'UndoTransaction'):
    _by_id[_ident]['evidence'] += [_NEW+'0x14080f970.json', _NEW+'0x14080f6e0.json',
                                 _NEW+'0x14070fa00.json', _NEW+'0x140f468e0.json']
    _by_id[_ident]['unresolved'] = []
_by_id['UndoTransaction']['lifetime']['release'] = (
    '80F970 releases retained name,70FA00 removes actions from last to first and '
    'calls each virtual deleting destructor(flags1), frees pointer backing, then record')
_by_id['UndoManager']['lifetime']['release'] += (
    ';80F6E0 removes and destroys each transaction;F468E0 first destroys previous '
    'stashed future, transfers transactions beyond cursor into future collection '
    'without destroying them, and subtracts their action units from current accounting')
_by_id['NativeChangeBroadcaster']['evidence'].append(_NEW+'0x140f50f00.json')
_by_id['NativeChangeBroadcaster']['lifetime']['retain'] += (
    ';F50F00 checks any_listeners, atomically sets message.pending0->1, posts '
    'throughF50920, and restores pending0 on failed post')
_position = _by_id['AudioPositionReset']
_position['fields'] = [f for f in _position['fields'] if f['offset'] not in
                       (20,176,184,192,200,208,216,224,232)] + [
    _field('event_spinlock',20,'atomic int32','CAS0->1 around beat generation; release exchange0',_NEW+'0x140b45140.json'),
    *[_field(n,o,'double',meaning,_NEW+'0x140b45140.json') for n,o,meaning in [
        ('target_frequency',176,'beat frequency selected by bar-boundary flag'),
        ('smoothed_frequency',184,'starts target*2.5; one-pole interpolation towards target'),
        ('attack_state',192,'beat resets0; recurrence coefficient*state+1-coefficient'),
        ('decay_state',200,'beat resets enabled?1.0:0.0; multiplied by decay coefficient per sample'),
        ('phase',208,'beat resets0; accumulates2*pi*frequency/sample_rate and wraps2*pi'),
        ('attack_coefficient',216,'per-sample attack recurrence multiplier'),
        ('decay_coefficient',224,'per-sample amplitude decay multiplier'),
        ('frequency_coefficient',232,'per-sample frequency interpolation multiplier')]],
]
_position['evidence'] += [_NEW+'0x140b45140.json',_NEW+'0x140744860.json']
_position['relationships'] += [
    dict(target='AudioBeatEvent',relation='owns8-slot POD event vector; renderer consumes front by24-byte compaction',evidence=[_NEW+'0x140b45140.json']),
    dict(target='AudioSourceChannelInfo',relation='borrows output descriptor and adds metronome signal to at most2channels',evidence=[_NEW+'0x140b45140.json']),
]
_position['lifetime']['construct'] = _position['lifetime']['construct'].replace('channelstate','beat-event')
_position['lifetime']['release'] += ';744860 independently confirms beat-vector/TimeAxis cleanup and optional delete(flags1)'
_position['unresolved'] = []
_by_id['AudioProcessorStageC']['unresolved'] = []
_by_id['AudioProcessorStageC']['semantic_unknowns'].append(
    '136-byte node parameter names remain descriptive; selected setup/insertion/processing establish key/value widths and storage.')
_by_id['AudioProcessorIndex']['unresolved'] = [
    '32/80-byte specializations still lack populated key/value boundaries; '
    '136-byte specialization insertion and selected processing are established.']
_by_id['AudioProcessorIndexNode136']['semantic_unknowns'] = [
    'Friendly filter parameter names beyond observed arithmetic and mode are unspecified.']
_by_id['AudioProcessorIndexNode136']['unresolved'] = []
_by_id['AudioProcessorIndexNode136']['limitations'] = [
    'No observed members in natural alignment gaps30..31/45..47 or '
    'allocation tail129..135; no padding semantics inferred.']
_by_id['AudioProcessorFilterState']['semantic_unknowns'] = [
    'Friendly parameter names remain unspecified; scalar widths and selected processing are established.']
_by_id['AudioProcessorFilterState']['limitations'] = [
    'No observed members in alignment gaps2..3/17..19 or node allocation tail129..135.']
_by_id['AudioProcessorFilterState']['unresolved'] = []

# Converter widths are native consumed values, independent of the Var payload tag.
for _method in ('Project.getTrack','Track.getGroupReference'):
    METHODS[_method]['arguments'][0]['native_conversion'] = dict(
        vtable_byte_offset=16, result_type='int32',
        index_adjustment='subtract environment virtualslot2 index base in32-bit arithmetic before bounds check',
        evidence=[METHODS[_method]['evidence'][0]])
METHODS['Track.setBounced']['arguments'][0]['native_conversion'] = dict(
    vtable_byte_offset=48,result_type='uint8 boolean',
    evidence=[METHODS['Track.setBounced']['evidence'][0]])
METHODS['TrackMixer.setGainDecibel']['arguments'][0]['native_conversion'] = dict(
    vtable_byte_offset=32,result_type='double',
    native_bounds='comparison with-24 followed byfmin(24,value); no independent finite-input rejection',
    evidence=[METHODS['TrackMixer.setGainDecibel']['evidence'][0]])
for _argument in METHODS['PlaybackControl.loop']['arguments']:
    _argument['native_conversion'] = dict(vtable_byte_offset=32,result_type='double seconds',
        evidence=[METHODS['PlaybackControl.loop']['evidence'][0]])

MODELS.append(_model('NativeAudioSession',dict(size_bytes=512,vtable='0x141595E48',
    allocation_evidence=_NEW+'0x140a85460.json'),[
    _field('timer',0,'NativeTimer','embedded common40-byte prefix',_NEW+'0x140b5e640.json'),
    _field('listener40',40,'polymorphic listener interface','borrowed registration to703B10()+200 list; vt141595E60',_NEW+'0x140b5e640.json'),
    _field('listener48',48,'polymorphic listener interface','borrowed registration to7069B0()+96 list; vt141595FA8',_NEW+'0x140b5e640.json'),
    _field('lock',56,'NativeCriticalSection','40B native access within48B parent-reserved storage',_NEW+'0x140b5e640.json'),
    _field('track_states',104,'JuceArrayHeader<native96B track-state*>','owns per-track objects produced byB57210',_NEW+'0x140b5e640.json'),
    _field('time_axis',128,'TimeAxis','embedded snapshot copied from Project+72',_NEW+'0x140b5e640.json'),
    *[_field(n,o,'int32','copied from constructor settings; observed default'+str(v),_NEW+'0x140a85460.json')
      for n,o,v in [('mode',416,0),('block_size',420,24000),('sample_rate',424,48000)]],
    _field('name432',432,'JuceString','owned retained; replaced with Project+384 name',_NEW+'0x140b5e640.json'),
    _field('name440',440,'JuceString','owned retained settings text',_NEW+'0x140b5e640.json'),
    _field('output_stream',448,'AudioOutputStream*','owns951680B B53080 object; PlaybackControl borrows this pointer',_NEW+'0x140b5e640.json'),
    _field('alternate_source',456,'native audio source*','owns951504B B55400 object',_NEW+'0x140b5e640.json'),
    _field('engine',464,'native engine*','borrowed constructor input; Document+9888 owns engine object',_NEW+'0x140a85460.json'),
    _field('project',472,'Project*','borrowed constructor input',_NEW+'0x140b5e640.json'),
], [('AudioOutputStream','owns primary stream at+448',_NEW+'0x140b5e640.json'),
    ('NativeTimer','inherits40-byte prefix; starts100ms timer',_NEW+'0x140b5e640.json')],
    ('A85460 allocates512B;B5E640 builds snapshots/per-track states and two owned audio sources',
     'Document+9880 owns session; playback borrows session.output_stream',
     'Document detaches playback withAB7720(NULL) before virtual-delete old session during rebuild/disposal; concrete session destructor pending',
     'Document audio-session replacement/destruction'),
    [_NEW+'0x140b5e640.json',_NEW+'0x140a85460.json',_NEW+'0x140a87a10.json'],
    ['Concrete destructor748350,96B per-track state,alternate sourceB55400 and remaining initialized session state require reconstruction.']))
_by_id = {m['id']:m for m in MODELS}
_by_id['Document']['fields'].append(_field('audio_session',9880,'NativeAudioSession*',
    'owned; detached from playback before replacement/destruction',_NEW+'0x140a85460.json'))
_by_id['Document']['relationships'].append(dict(target='NativeAudioSession',relation='owns at+9880',evidence=[_NEW+'0x140a85460.json',_NEW+'0x140a87a10.json']))
_by_id['PlaybackControl']['relationships'].append(dict(target='NativeAudioSession',relation='borrows session.output_stream; Document detaches before session disposal',evidence=[_NEW+'0x140a85460.json',_NEW+'0x140ab7720.json']))
_by_id['PlaybackControl']['unresolved'] = []
_by_id['PlaybackControl']['evidence'] += [_NEW+'0x140a85460.json',_NEW+'0x140ab7720.json',_NEW+'0x140a87a10.json']
_by_id['NativeThread']['evidence'].append(_NEW+'0x140f39750.json')
_by_id['NativeThread']['lifetime']['release'] += (
    ';F39750 polls handle+16 untilNULL, returningtrue; nonnegative timeout '
    'returnsfalse after32-bit clock deadline; negative timeout waits indefinitely '
    'with2ms waits. No join-resource ownership beyond handle field inferred')
_by_id['NativeThread']['unresolved'] = [
    'Optional configuration payload+32..87 remains untyped; selected wait and listener disposal paths are established.']
for _id in ('AudioReaderWrapper','AudioFormatRegistry'):
    _by_id[_id]['evidence'].append(_NEW+'0x140f34bf0.json')
_by_id['AudioReaderWrapper']['unresolved'] = [
    'Format-dependent reader follows virtualslot10 contract; concrete codec selection is dynamic. '
    'F34BF0 opens40-byte input stream viaF3D650, deleting on nonempty errorString+32; '
    'input-stream construction/resource ownership remains to capture.']
_session = _by_id['NativeAudioSession']
_session['evidence'].append(_NEW+'0x140748350.json')
_session['lifetime']['release'] = (
    '748350 removes secondary listeners40/48, deletes alternate source456 then '
    'stream448, releases settings Strings, copiedTimeAxis, ownedtrackstates via '
    '748600, destroys lock, stops/releases Timer; flags1 frees512-byte session')
_session['unresolved'] = [
    '96-byte per-track stateB57210/disposal748600, alternate sourceB55400 and remaining initialized session state require reconstruction.']
# The formerly opaque initialization context is this same allocation, not a second type.
_session['fields'] = [dict(f,layout_symbol='SV_PLAYBACK_INIT_CONTEXT_FIELD_SOURCE')
                      if f['offset']==472 else f for f in _session['fields']]
_aliases['AudioInitContext'] = 'NativeAudioSession'
MODELS[:] = [_replace_scheduler_aliases(m) for m in MODELS if m['id']!='AudioInitContext']
METHODS = _replace_scheduler_aliases(METHODS)
_by_id = {m['id']:m for m in MODELS}
MODELS.extend([
    _model('NativeAudioRenderTask',dict(size_bytes=951504,vtable='0x141595E18',
        allocation_evidence=_NEW+'0x140b5e640.json'),[
        _field('scheduler_state',8,'uint64 bits','ctor0; callback state semantics not established',_NEW+'0x140b55400.json'),
        _field('session',16,'NativeAudioSession*','borrowed constructor argument',_NEW+'0x140b55400.json'),
        _field('source',24,'NativeSynchronousAudioSource','embedded source; separate primary table141595C68',_NEW+'0x140b55400.json'),
        _field('ratio',951264,'double','ctor1.0',_NEW+'0x140b55400.json'),
        _field('queue_limit',951452,'int32','ctor4096',_NEW+'0x140b55400.json'),
    ],[('NativeAudioSession','owned by session+456; borrows session at+16',_NEW+'0x140b5e640.json'),
       ('NativeSynchronousAudioSource','embedded+24',_NEW+'0x140b55400.json')],
    ('B55400 initializes task and embedded source then registers borrowed task with global scheduler14191D380 throughF43C60',
     'Session owns allocation; scheduler registration does not transfer ownership',
     'Session748350 virtual-deletes task; primary destructor7475D0 pending',
     'Session destruction/replacement'),[_NEW+'0x140b55400.json',_NEW+'0x140b5e640.json',_NEW+'0x140748350.json'],
    ['Task callbackB53FB0/destructor7475D0 and initialized state951272..951503 require reconstruction.']),
    _model('NativeSynchronousAudioSource',dict(storage_extent_bytes=951240,
        vtable='0x141595C68',applicability='embeddedtask+24; next outertask field951264; no standalone sizeof assertion'),[
        _field('vtable',0,'NativeAudioSourceInterface table*','dtor746960/prepareB51BA0/releaseB51B00/renderB51810',_NEW+'0x140b55400.json'),
        _field('session',8,'NativeAudioSession*','borrowed',_NEW+'0x140b55400.json'),
        _field('block_size',16,'int32','copied from session420',_NEW+'0x140b55400.json'),
        _field('sample_rate',20,'int32','copied from session424',_NEW+'0x140b55400.json'),
        _field('render_pool',64,'AudioRenderPool','embedded;ctorB62A00(flag0)',_NEW+'0x140b55400.json'),
        _field('source_reset',475304,'AudioSourceReset','embedded;B3F740 borrows session.project, uses rate',_NEW+'0x140b55400.json'),
    ],[('NativeAudioSourceInterface','implements four-slot contract',_NEW+'0x140b55400.json'),
       ('AudioRenderPool','embedded+64',_NEW+'0x140b55400.json'),
       ('AudioSourceReset','embedded+475304',_NEW+'0x140b55400.json')],
    ('B55400 inlines prefix, constructs pool and source-reset',
     'Embedded owned subobject; session borrowed',
     'Deleting destructor746960 pending; owner uses containingtask destructor',
     'Containing task destruction'),[_NEW+'0x140b55400.json'],
    ['Selected prepare/release/render and destructor require full capture; prefix scalars24..63 and trailing951208..951239 are initialized but not logically subdivided.']),
])
_by_id = {m['id']:m for m in MODELS}
_by_id['NativeAudioSession']['fields'] = [dict(f,type='NativeAudioRenderTask*')
    if f['offset']==456 else f for f in _by_id['NativeAudioSession']['fields']]
_by_id['NativeAudioSession']['relationships'].append(dict(target='NativeAudioRenderTask',relation='owns at+456',evidence=[_NEW+'0x140b5e640.json',_NEW+'0x140748350.json']))
_task = _by_id['NativeAudioRenderTask']
_task['fields'] += [
    _field('owned_object456',951456,'native polymorphic object*','owned;7475D0 calls virtualdeletingdestructor(flags1)',_NEW+'0x1407475d0.json'),
    _field('owned_object464',951464,'native polymorphic object*','owned;7475D0 calls virtualdeletingdestructor(flags1)',_NEW+'0x1407475d0.json'),
    _field('owned_objects',951472,'JuceArrayHeader<native polymorphic object*>','owns elements and pointerbacking;70FA00 deletes each',_NEW+'0x1407475d0.json'),
    _field('pod_array',951488,'JuceArrayHeader<untyped POD>','owns backing only;count951500 cleared thenfree',_NEW+'0x1407475d0.json'),
]
_task['evidence'].append(_NEW+'0x1407475d0.json')
_task['lifetime']['release'] = (
    '7475D0 unregisters task throughF43BA0, frees PODarray, deletes ownedobjectarray '
    'elements/backing, deletes two ownedobjects, invokes embeddedsource cleanupB51D50, flags1 frees task')
_task['unresolved'] = [
    'Callback-populated objects951456/951464 and objectarray951472 concrete types, '
    'PODarray elementwidth, and initialized state951272..951447 remain unresolved. '
    'These are alternate-render subsystem state, not direct script argument/result storage.']
_by_id['NativeSynchronousAudioSource']['evidence'].append(_NEW+'0x140746960.json')
_by_id['NativeSynchronousAudioSource']['lifetime']['release'] = '746960 delegates cleanupB51D50; flags1 frees standalone source receiver'
MODELS.append(_model('NativeFileInputStream',dict(size_bytes=40,vtable='0x1415C4288',
    allocation_evidence=_NEW+'0x140f34bf0.json'),[
    _field('vtable',0,'native input-stream virtual table*','dynamic format reader receives this contract',_NEW+'0x140f3d650.json'),
    _field('path',8,'JuceString','owned retained path text',_NEW+'0x140f3d650.json'),
    _field('handle',16,'Win32 HANDLE','ctorNULL; successfulCreateFileW storeshandle; deletion pending',_NEW+'0x140f3d650.json'),
    _field('position',24,'int64','ctor0; subsequent position semantics not inferred from init alone',_NEW+'0x140f3d650.json'),
    _field('error',32,'JuceString','owned error text; empty on success;F34BF0 rejects nonempty',_NEW+'0x140f3d650.json'),
], [('JuceString','retains path and owns error text',_NEW+'0x140f3d650.json')],
    ('F34BF0 allocates40B;F3D650 retains path, opens file read-only/share7/openexisting and records error onfailure',
     'EC5E10 transfers opened stream to selected format virtualslot10 withownershipflag1',
     'F34BF0 virtualdeletes failed stream; concrete7FB240 destruction pending',
     'Failed open or codec-owned stream disposal'),
    [_NEW+'0x140f34bf0.json',_NEW+'0x140f3d650.json',_NEW+'0x140ec5e10.json'],
    ['Destructor7FB240 must establish OS handle close and String releases; remaining virtual stream ABI is format-owned.']))
_by_id = {m['id']:m for m in MODELS}
_by_id['AudioReaderWrapper']['relationships'].append(dict(target='NativeFileInputStream',relation='dynamic format factory consumes stream withownershipflag1',evidence=[_NEW+'0x140ec5e10.json']))

for _name,_proof in [('ProjectTrackArray','befbd0'),('ProjectLibraryArray','bf0200'),('TrackReferenceArray','c11f40')]:
    _array = _by_id[_name]
    _array['evidence'] += [_NEW+'0x140'+_proof+'.json',_NEW+'0x140703490.json']
    _array['native_identity'] = dict(size_bytes=16,element_stride_bytes=8,
        applicability='owning raw-model pointer array; count/capacity are int32')
    _array['fields'][0]['ownership'] = 'owns backing and each attached raw model; holder transfer is synchronous and non-refcounted'
    _array['lifetime']['retain'] = (
        'Insertion sets model.parent through virtualslot2 and consumes inputpointer '
        'holder; growth uses8-byte pointers, capacity rounded to multiple8 near1.5*newcount')
    _array['limitations'] = [
        'No universal allocationfailure/exception rollback or reentrancy guarantee inferred from selected complete normal paths.']
_by_id['ProjectTrackArray']['evidence'].append(_NEW+'0x140bef3e0.json')
_by_id['ProjectTrackArray']['lifetime']['release'] = (
    'BEF3E0 captures optional undo snapshot, extracts indexedpointer by memmove, '
    'decrementscount, shrinks when2*count<capacity, synchronously notifies with '
    'borrowed removedpointer then virtual-deletes model(flags1)')
_by_id['ProjectTrackArray']['unresolved'] = []
_by_id['ProjectLibraryArray']['evidence'] += [_NEW+'0x140bef590.json',_NEW+'0x14076e460.json']
_by_id['ProjectLibraryArray']['lifetime']['release'] = (
    'BEF590 first removes every extra Track reference whose target+512 equals '
    'removedgroup, records optional snapshot, compacts library/shrinksbacking, '
    'synchronously notifies with borrowedgroup then virtual-deletes group(flags1)')
_by_id['ProjectLibraryArray']['unresolved'] = []
_by_id['TrackReferenceArray']['evidence'] += [_NEW+'0x140774390.json',_NEW+'0x140c0d740.json',_NEW+'0x140c08820.json']
_by_id['TrackReferenceArray']['lifetime']['release'] = (
    '774390 extracts indexed extra withoutdelete, compacts/count--/optionalshrink; '
    'C0D740 records optional snapshot, notifies with borrowed removedpointer '
    'then virtual-deletes(flags1); copyC08820 deletes oldextras and deep-clones536B newextras')
_by_id['TrackReferenceArray']['unresolved'] = [
    'Sorted insertion7742F0 and explicit insertion774410 remain to capture; parent/holder transfer and removal/disposal established.']
_text = _by_id['ProjectTextState']
_text['fields'] = [dict(f,type='NativeSharedPtr',ownership=
    '16-byte pair;71BC30 copies payload/control, retains newstrong then releases oldstrong/weak')
    if f['offset'] in (8,24) else f for f in _text['fields']]
_text['relationships'].append(dict(target='NativeSharedPtr',relation='owns two shared payloads at+8/+24',evidence=[_NEW+'0x14071bc30.json']))
_text['evidence'].append(_NEW+'0x14071bc30.json')
_text['unresolved'] = ['Concrete shared payload/control specializations at+8/+24 remain to identify; generic pair copy ownership is established.']
_text['semantic_unknowns'] = ['Friendly names and units of scalar fields40..84; scalar widths and String ownership are established.']

_fxproof = _NEW+'0x140ba42a0.json'
_by_id['FxFilter']['native_identity'] = dict(size_bytes=12,
    applicability='three embedded filter records; getter/setter and constructor use12-byte stride')
_by_id['FxFilter']['evidence'] += [_fxproof,_NEW+'0x140c0e8d0.json']
for _f in _by_id['FxFilter']['fields']:
    _f['native_setter'] = dict(conversion='Var virtualbyte32 ->double thenfloat32',
        finite_bounds={'freq':[25.0,19500.0],'gain':[-24.0,24.0],'q':[0.1,18.0]}[_f['name']],
        nonfinite='ordered lower/upper comparisons choose upper bound for NaN; no rejection',
        evidence=[_fxproof])
_by_id['FxFilter']['lifetime']['construct'] = (
    'MixerC0E8D0 sets eachgain0 andqbits1060487823; three frequency defaults '
    'bits1122723430/1143812915/1165941555; direct setters preserve absent leaves')
_by_id['FxFilter']['unresolved'] = []
_fx = _by_id['FxParameters']
_fx['native_identity'] = dict(storage_extent_bytes=112,minimum_access_bytes=108,
    applicability='Mixer embeds at88 with nextsnapshot at200; no standalone sizeof assertion')
_fx['evidence'] += [_fxproof,_NEW+'0x140c0e8d0.json']
_fx['native_setter'] = dict(
    schema='sparse DynamicObject; present non-VOID leaves mutate, absent/VOID preserve; nested wrong types not validated before dereference',
    filters='DynamicObject named entries parsed as integerkeys; only1..3 mutate; ARRAY is not interchangeable',
    bool_conversion='Var virtualbyte48, lowbyte stored',enum_conversion='reverb.type virtualbyte16 ->int32; no enum boundcheck',
    scalar_conversion='virtualbyte32 ->double; ordered lower thenupper clamp; float32store',
    finite_bounds={'room.size':[5,30],'room.reflectionGain':[-15,15],
        'eq.lowShelf.freq':[20,20000],'eq.lowShelf.gain':[-24,24],
        'compressor.attack':[0,0.5],'compressor.ratio':[1,40],'compressor.threshold':[-70,12],
        'reverb.preDelay':[0,0.2],'reverb.decay':[0.1,10],'reverb.dryWet':[0,1]},
    unbounded=['room.positionX','room.positionY'],
    nonfinite='clamped leaves choose upper bound forNaN; unbounded positions narrow normally',
    evidence=[_fxproof])
_fx['unresolved'] = []
_fx['semantic_unknowns'] = ['Internal low-shelf float32 at32 is initialized tobits1060487823 and copied; no public setter/getter label.']
_fx['limitations'] = ['Parent-reserved finalbytes108..111 have no observed member; standalone aggregate sizeof not proven.']
METHODS['TrackMixer.setFxParams']['native_preconditions'] = [
    'Nested objects must satisfy DynamicObject representation; official body does not guard every failed nested cast.',
    'Getter emits a different public schema (ARRAY filters/type labels/dryWetRatio); setter consumes numeric-key DynamicObject/int type/dryWet.']
METHODS['TrackMixer.setFxParams']['unresolved'] = []
METHODS['TrackMixer.setFxParams']['evidence'].append(_fxproof)
_by_id['TrackReferenceArray']['evidence'] += [_NEW+'0x1407742f0.json',_NEW+'0x140774410.json']
_by_id['TrackReferenceArray']['lifetime']['retain'] += (
    ';7742F0 obtains sortedslot fromC08320 then grows/shifts/stores/count++; '
    '774410 explicitslot grows/shifts ifslot<count, otherwise appends; '
    'C11F40 returns requestedslot+1 for explicit path')
_by_id['TrackReferenceArray']['unresolved'] = []
_by_id['TrackReferenceArray']['semantic_unknowns'] = [
    'Sorted comparatorC08320 ordering/tie policy still to inspect; storage/ownership graph is established.']
_by_id['ProjectTextState']['unresolved'] = []
_by_id['ProjectTextState']['limitations'] = [
    'Selected ctor initializes both sharedpairsNULL; copy/cleanup only manipulate '
    'pair/control ABI and do not dereference payload. Concrete dynamic payload '
    'specializations are not claimed or needed for selected copied-value contract.']
_by_id['NativeFileInputStream']['evidence'].append(_NEW+'0x1407fb240.json')
_by_id['NativeFileInputStream']['unresolved'] = [
    'Deleting destructor7FB240 delegatesF3D5C0; that cleanup must establish OS handleclose and String releases.']
_aux = _by_id['ProjectAuxiliaryState']
_aux['fields'] = [dict(f,type='ScriptDataOwner') if f['offset']==48 else f for f in _aux['fields']]
_aux['relationships'].append(dict(target='ScriptDataOwner',relation='embedded8-byte metadata owner+48, copied through7A48F0',evidence=[_NEW+'0x140bf0b80.json']))
_aux['evidence'].append(_NEW+'0x140bf0b80.json')
_aux['unresolved'] = []
_aux['semantic_unknowns'] = ['RTTI friendly purpose and flag56 meaning; selected ctor/copy/destructor storage is established.']
_project = _by_id['Project']
_project['lifetime']['construct'] += (
    ';BF0B80 shared-copies ProjectTextState pairs, retains Strings, copies '
    'auxiliary metadata/flags and rootScriptData, deep-clones720B librarygroups '
    'preserving UUIDs, clones1568B tracks, then replaces clonedextra refs with '
    '536B copies retargeted byUUID into copiedlibrary; extras without matching '
    'librarytarget are skipped. Ownedpointer360 initializesNULL and is not copied')
_project['unresolved'] = []
_project['semantic_unknowns'] = ['Auxiliary scalar flags and text-setting friendly names remain unspecified.']
_project['limitations'] = ['Selected ctor/copy leave ownedpointer360 NULL; its external producer/concrete type is not claimed. No general allocationfailure rollback guarantee.']
_file = _by_id['NativeFileInputStream']
_file['evidence'].append(_NEW+'0x140f3d5c0.json')
_file['lifetime']['release'] = (
    '7FB240 callsF3D5C0: invokes externalhandlecleanup0x7FFA49A46E80(handle16), '
    'releaseserrorString32 andpathString8; flags1 frees40-byte allocation. '
    'Cleanup calls externalroutine even whenhandleNULL; no conditional close inferred')
_file['unresolved'] = []
_file['limitations'] = [
    'External file-open/handle-cleanup ABI is identified by fixed calltarget/argument '
    'and constructor flag pattern; linked OS implementation is outside native model scope.']
_by_id['AudioReaderWrapper']['unresolved'] = []
_by_id['AudioReaderWrapper']['limitations'] = [
    'Concrete codec reader depends on dynamic recognized format; selected wrapper '
    'owns/borrows reader byflag16 and dispatches native virtual interface. '
    'EC5E10 transfers NativeFileInputStream toformat slot10 withownershipflag1.']
_by_id['AudioReaderWrapper']['evidence'] += [_NEW+'0x140f3d650.json',_NEW+'0x140f3d5c0.json']
_by_id['TrackReferenceArray']['evidence'].append(_NEW+'0x140c08320.json')
_by_id['TrackReferenceArray']['semantic_unknowns'] = []
_by_id['TrackReferenceArray']['native_ordering'] = dict(
    comparison='signedint64 lexicographic begin/duration through NoteGroupReference.secondary+56 virtualslots1/2',
    algorithm='low0/midpoint search; equality at currentlow returns low+1 immediately; final compare767770 selects low/low+1',
    limitation='Not claimed to be general stable lower_bound/upper_bound; selected branch-level behavior is explicit',
    evidence=[_NEW+'0x140c08320.json'])
MODELS.append(_model('NativeAudioTrackState',dict(size_bytes=96,
    allocation_evidence=_NEW+'0x140b5e640.json'),[
    _field('lock',0,'NativeCriticalSection','40B native lock within48B parentstorage',_NEW+'0x140b57210.json'),
    _field('reference_states',48,'JuceArrayHeader<native720B reference-state*>','owns mainreference entry then each extra;B5A460 producer',_NEW+'0x140b57210.json'),
    _field('session',64,'NativeAudioSession*','borrowed',_NEW+'0x140b57210.json'),
    _field('engine',72,'native engine*','borrowed constructorinput',_NEW+'0x140b57210.json'),
    _field('track',80,'Track*','borrowed constructorinput',_NEW+'0x140b57210.json'),
    _field('value88',88,'uint64 bits','ctor0; no semanticrole inferred',_NEW+'0x140b57210.json'),
], [('NativeAudioSession','owned in session.track_states; borrows session',_NEW+'0x140b57210.json'),
    ('Track','borrows source track',_NEW+'0x140b57210.json')],
    ('B57210 initializes lock/header, builds720B state for embeddedmain then each extra reference underlock',
     'Session owns this96B allocation and reference-state array',
     '748600 removes eachtrackstate, calls7486B0(reference_states), destroys lock thenfrees96B state; frees outerpointerbacking',
     'Containing session replacement/destruction'),[_NEW+'0x140b57210.json',_NEW+'0x140748600.json',_NEW+'0x140b5e640.json'],
    ['Owned720B reference-state producerB5A460 and arraycleanup7486B0 remain to type;96B holder fields/ownership are established.']))
_by_id = {m['id']:m for m in MODELS}
_session = _by_id['NativeAudioSession']
_session['fields'] = [dict(f,type='JuceArrayHeader<NativeAudioTrackState*>') if f['offset']==104 else f for f in _session['fields']]
_session['relationships'].append(dict(target='NativeAudioTrackState',relation='owns per-track holder array+104',evidence=[_NEW+'0x140b5e640.json',_NEW+'0x140748600.json']))
_session['evidence'] += [_NEW+'0x140b57210.json',_NEW+'0x140748600.json']
_session['unresolved'] = ['Initialized internal session state232..415 and480..511 has no selected consumer subdivision yet; owning allocations and selected copied fields are established.']
_by_id['NativeCriticalSection']['limitations'] = _by_id['NativeCriticalSection']['unresolved']
_by_id['NativeCriticalSection']['unresolved'] = []
_by_id['NativeThread']['limitations'] = [
    'Optional configuration payload32..87 is not accessed by selected constructor/stop/wait/listener paths; concrete optional type not claimed.']
_by_id['NativeThread']['unresolved'] = []
_by_id['NativeAudioSession']['limitations'] = _by_id['NativeAudioSession']['unresolved']
_by_id['NativeAudioSession']['unresolved'] = []
_by_id['AudioRenderPacket']['semantic_unknowns'] = _by_id['AudioRenderPacket']['unresolved']
_by_id['AudioRenderPacket']['unresolved'] = []
for _id in ('AudioRenderSlot','AudioRenderProcessorHandle','NativeAudioTransport'):
    _by_id[_id]['limitations'] = _by_id[_id]['unresolved']
    _by_id[_id]['unresolved'] = []
_by_id['AudioSourceReset']['limitations'] = [
    'Unobserved internal state between selected samplebuffers/pool/trackrecord members is not asserted as padding or typed members; actual pool uncertainty is recorded on AudioRenderPool.']
_by_id['AudioSourceReset']['semantic_unknowns'] = ['Remaining reset-processing scalar friendly names/units.']
_by_id['AudioSourceReset']['unresolved'] = []
_task = _by_id['NativeAudioRenderTask']
_task['fields'] = [dict(f,type='NativeAudioSourceInterface*',ownership='owned polymorphic source;callback invokes render virtualslot3')
                   if f['offset']==951464 else
                   dict(f,type='JuceArrayHeader<int32>',ownership='owned4-byte track-selection indices; -1 means combined tracks')
                   if f['offset']==951488 else
                   dict(f,type='JuceArrayHeader<native audio-writer*>',ownership='owns polymorphic writers; callbackEC3F30 uses each, completion70FA00 virtual-deletes')
                   if f['offset']==951472 else f for f in _task['fields']]
_task['fields'] += [
    _field('completion_event',951280,'NativeWaitableEvent','168-byte embedded event; completion signals after writercleanup',_NEW+'0x140b53fb0.json'),
    _field('active',951448,'uint8 boolean','callback returns10 whenfalse; completion clears0',_NEW+'0x140b53fb0.json'),
    _field('waiting',951449,'uint8 boolean','waits while sessionB5DAD0>0, clears whenready',_NEW+'0x140b53fb0.json'),
    _field('completion_requested',951450,'uint8 boolean','exhaustion sets1; NEXT callback cleansup then clears',_NEW+'0x140b53fb0.json'),
]
_task['relationships'] += [dict(target='NativeWaitableEvent',relation='embedded completionevent+951280',evidence=[_NEW+'0x140b55400.json',_NEW+'0x140b53fb0.json']),
    dict(target='NativeAudioSourceInterface',relation='owns source+951464, callbackborrows output descriptor',evidence=[_NEW+'0x140b53fb0.json'])]
_task['evidence'].append(_NEW+'0x140b53fb0.json')
_task['lifetime']['release'] += (
    ';B53FB0 completion clears flags, destroyswriterarray andint32selectionbacking, '
    'calls embeddedsource.release, signals completionevent then queues24B '
    'message withborrowedtaskpointer; activefalse/event are not proof queuedcallback finished')
_task['unresolved'] = ['Ownedobject951456 concrete producer/type and remaining initialized state951272..951279 remain unspecified; writer types are dynamic format-owned.']
_task['limitations'] = ['WriterEC3F30 return is ignored; completion does not establish successful disk output. No task/render call executed.']
_pool = _by_id['AudioRenderPool']
_pool['fields'] = [f for f in _pool['fields'] if f['offset'] not in (409624,409632,409688)] + [
    _field('ring_capacity',409624,'int32','F2F990 consumes firstDWORD of12-byte ringstate',_NEW+'0x140b60ff0.json'),
    _field('ring_read_index',409628,'atomic int32','ringstate secondDWORD; full ringhelper contract pending',_NEW+'0x140b60ff0.json'),
    _field('ring_write_index',409632,'atomic int32','B60FF0 advances/wraps thirdDWORD after consumed block',_NEW+'0x140b60ff0.json'),
    _field('level_bits',409688,'atomic uint32 carryingfloat32','B60FF0 computes floating metric then exchangebits',_NEW+'0x140b60ff0.json'),
    _field('consumed_frames',409692,'atomic int32','InterlockedAdd(framecount) when ringdata available',_NEW+'0x140b60ff0.json'),
]
_pool['evidence'].append(_NEW+'0x140b60ff0.json')
_pool['unresolved'] = ['Output destination409696..475231 is populated by1EDD50; exact outputfield subdivision remains to capture. Ringstate F2F990 exact producer protocol remains unmodeled.']
_pool['semantic_unknowns'] = ['Friendly names of selected numeric metrics and DSP snapshot contents.']
MODELS.extend([
    _model('NativeAudioReferenceState',dict(size_bytes=720,vtable='0x141595EC8',
        allocation_evidence=_NEW+'0x140b57210.json'),[
        _field('base',0,'opaque616-byte native base','B43380 constructs; owning field subdivision pending',_NEW+'0x140b5a460.json'),
        _field('session',616,'NativeAudioSession*','borrowed',_NEW+'0x140b5a460.json'),
        _field('reference',624,'NoteGroupReference*','borrowed',_NEW+'0x140b5a460.json'),
        _field('reference_uuid',632,'JuceString','owned retained from reference+64',_NEW+'0x140b5a460.json'),
        _field('interval',664,'double','ctor0.05; numerical role not inferred',_NEW+'0x140b5a460.json'),
        _field('backend',672,'NativeSharedPtr','owned factoryB46730 result; dynamic implementation selected by settings',_NEW+'0x140b5a460.json'),
        _field('callback_state',688,'NativeSharedPtr','owns88-byte payload within104-byte sharedblock; vt141595EA0',_NEW+'0x140b5a460.json'),
        _field('alive_flag',704,'NativeSharedPtr','owns shared boolean; callbackcapture retainsweakowner',_NEW+'0x140b5a460.json'),
    ],[('NativeAudioTrackState','owned pointerarray entry',_NEW+'0x140b57210.json'),
       ('NativeAudioSession','borrows parent session',_NEW+'0x140b5a460.json'),
       ('NoteGroupReference','borrows reference',_NEW+'0x140b5a460.json'),
       ('NativeSharedBooleanControl','strong pair+704; callable capturesweakpair',_NEW+'0x140b5a460.json')],
    ('B5A460 constructs616-byte base, retainsUUID, allocates callbackstate/aliveflag and initializes shared backend',
     'NativeAudioTrackState owns720-byte allocation; session/reference borrowed; three sharedpairs own payloads',
     '7486B0 virtual-deletes each record(flags1) thenfreespointerbacking; concrete destructor748240 pending',
     'Containing track-state destruction'),[_NEW+'0x140b5a460.json',_NEW+'0x140b57210.json',_NEW+'0x1407486b0.json'],
    ['BaseB43380,destructor748240,callbackpayload727C80/748C40 and dynamic backend virtual contract remain to type.']),
    _model('NativeSharedBooleanControl',dict(size_bytes=24,vtable='0x14158D488'),[
        _field('prefix',0,'NativeSharedControlBlock','strong8/weak12 initialized1/1;dispose7067D0 empty,weak-delete forwards70F180->710000',_NEW+'0x140b5a460.json'),
        _field('value',16,'uint8 boolean','ctor0; pointee is sharedpayload',_NEW+'0x140b5a460.json'),
    ], [('NativeSharedControlBlock','generic16-byte refcounted controlprefix',_NEW+'0x140b5a460.json')],
    ('B5A460 alloc24,counts1/1,value0','strong/weak owner pairs','emptydispose;finalweak deletes control throughslot2','lastweakrelease'),
    [_NEW+'0x140b5a460.json',_NEW+'0x14070f180.json'],kind='shared_control_block'),
])
_by_id = {m['id']:m for m in MODELS}
_by_id['NativeAudioTrackState']['fields'] = [dict(f,type='JuceArrayHeader<NativeAudioReferenceState*>') if f['offset']==48 else f for f in _by_id['NativeAudioTrackState']['fields']]
_by_id['NativeAudioTrackState']['relationships'].append(dict(target='NativeAudioReferenceState',relation='owns reference-state array+48',evidence=[_NEW+'0x140b57210.json',_NEW+'0x1407486b0.json']))
_by_id['NativeAudioTrackState']['unresolved'] = []
_by_id['NativeAudioTrackState']['evidence'].append(_NEW+'0x1407486b0.json')
_by_id['NativeSharedBooleanControl']['unresolved'] = [
    'Final deleting entry710000 is resolved from original vtable; fullbody stillneeded for exact allocation release.']
_pool = _by_id['AudioRenderPool']
_pool['fields'] += [
    _field('processor_snapshot',409696,'32-bit POD[16384]','embedded64KB capacity;1EDD50 writes size*modecount4-byte entries in ringorder',_NEW+'0x1401edd50.json'),
    _field('snapshot_state',475233,'uint8','written from1EDCA0 when snapshot initialized',_NEW+'0x140b60ff0.json'),
]
_pool['evidence'].append(_NEW+'0x1401edd50.json')
_pool['unresolved'] = ['RingstateF2F990 exact producer protocol remains unmodeled; constructor/storage widths/selected snapshotcopy are established.']
_pool['semantic_unknowns'].append('Processor snapshot4-byte POD numerical interpretation; copy count uses table14122C560 mode0/1/2=>1/2/4 times source size.')
MODELS.extend([
    _model('NativeAudioReferenceCallbackState',dict(size_bytes=88,
        applicability='payload16 of104Bsharedcontrol'),[
        _field('callback',0,'NativeCallableHolder','64B owned type-erased callable;710CB0 clones/reforwards assignment',_NEW+'0x140727c80.json'),
        _field('flag64',64,'uint8 boolean','ctor0; selected semantic meaning unknown',_NEW+'0x140727c80.json'),
        _field('alive',72,'NativeSharedPtr','owns boolean initializedtrue; sharedcontrol24B',_NEW+'0x140727c80.json'),
    ], [('NativeCallableHolder','embedded64Bcallback holder',_NEW+'0x140727c80.json'),
        ('NativeSharedBooleanControl','owns sharedaliveflag',_NEW+'0x140727c80.json')],
        ('727C80 installsdefaultcallable and allocates sharedboolean(true)',
         'Owned by sharedcontrol104B; callback maycapture borrowedrawrefstate withweakalivepair',
         '748C40 disposes via728510(payload16); finalweakslot2=749000',
         'Laststrongrelease'),[_NEW+'0x140727c80.json',_NEW+'0x140748c40.json',_NEW+'0x140b5a460.json'],
        ['Payload destructor728510 remains to establish cancellation/ownedcallable release ordering.']),
    _model('NativeAudioReferenceCallbackControl',dict(size_bytes=104,vtable='0x141595EA0'),[
        _field('prefix',0,'NativeSharedControlBlock','strong8/weak12 initialized1/1;dispose748C40/finalweak70F180->slot2',_NEW+'0x140b5a460.json'),
        _field('payload',16,'NativeAudioReferenceCallbackState','embedded88B payload;727C80 ctor',_NEW+'0x140b5a460.json'),
    ], [('NativeSharedControlBlock','16B sharedcontrol prefix',_NEW+'0x140b5a460.json'),
        ('NativeAudioReferenceCallbackState','embedded at16',_NEW+'0x140b5a460.json')],
        ('B5A460 allocates104B/controlcounts1/1 and constructs payload',
         'Strong/weak ownerpairs', 'Dispose748C40 calls728510(payload);slot2 finaldelete749000 body notseparatelycaptured',
         'Lastweakrelease'),[_NEW+'0x140b5a460.json',_NEW+'0x140748c40.json',_NEW+'0x14070f180.json'],
        ['Final deleting entry749000 fullbody notcaptured.'],kind='shared_control_block'),
])
_by_id = {m['id']:m for m in MODELS}
_ref = _by_id['NativeAudioReferenceState']
_ref['fields'] = [dict(f,ownership='owns88B NativeAudioReferenceCallbackState within104Bcontrol') if f['offset']==688 else f for f in _ref['fields']]
_ref['relationships'].append(dict(target='NativeAudioReferenceCallbackControl',relation='sharedpair688 owns payload16/control',evidence=[_NEW+'0x140b5a460.json']))
_ref['evidence'] += [_NEW+'0x140b43380.json',_NEW+'0x140748240.json']
_ref['unresolved'] = ['616B base owningfields B43380/F36F50 need subdivision and720B cleanupB5A170 remains; dynamic backend concreteimplementation is notclaimed.']
_by_id['NativeSharedBooleanControl']['fields'][1]['ownership'] = 'constructor0 forreferencealive,1 forcallbackalive;sharedpayload pointsbyte16'
_by_id['NativeSharedBooleanControl']['evidence'].append(_NEW+'0x140727c80.json')
MODELS.extend([
    _model('NativeAudioReferenceBase',dict(storage_extent_bytes=616,vtable='0x141595910',
        applicability='720B derivedreference nextmember616; standalone sizeof notasserted'),[
        _field('prefix',0,'opaque24-byte polymorphic prefix','B44D00 initializes; selected subdivision pending',_NEW+'0x140b43380.json'),
        _field('value24',24,'double','stored from incoming floating register; constructor publiccalling ABI notclaimed',_NEW+'0x140b43380.json'),
        _field('engine',32,'native engine*','borrowed B43380 input',_NEW+'0x140b43380.json'),
        _field('shared_vector',40,'NativeSharedPtr','owns separate24-byte vectorpayload through24Bcontrol vt141596228',_NEW+'0x140b43380.json'),
        _field('ratio56',56,'double','ctor1.0',_NEW+'0x140b43380.json'),
        _field('work_state',80,'NativeAudioWorkState','embedded376B constructorF36F50',_NEW+'0x140b43380.json'),
        _field('callback',536,'NativeCallableHolder','embedded64B,defaultcallable then selfcapture replaced through710CB0',_NEW+'0x140b43380.json'),
        _field('interval600',600,'int32','ctor100',_NEW+'0x140b43380.json'),
        _field('pointer608',608,'native pointer','ctorNULL; ownership awaitsbasecleanup',_NEW+'0x140b43380.json'),
    ], [('NativeAudioWorkState','embedded+80',_NEW+'0x140b43380.json'),
        ('NativeCallableHolder','embedded+536',_NEW+'0x140b43380.json')],
        ('B43380 constructs prefix, workstate, sharedvector andselfcapturecallable',
         'Embedded by NativeAudioReferenceState; owns sharedvector/callable/workstate resources',
         'B5A170 invokes B43050 after derivedresources; exactbasecleanup pending',
         'Containingreference disposal'),[_NEW+'0x140b43380.json',_NEW+'0x140b5a170.json'],
        ['BasecleanupB43050 andprefixB44D00; initialized state64..79/456..535 remains logically untyped.']),
    _model('NativeAudioWorkState',dict(storage_extent_bytes=376,
        applicability='embedded atReferenceBase80; nextmember456'),[
        _field('state0',0,'int32','ctor0; roleunspecified',_NEW+'0x140f36f50.json'),
        _field('event8',8,'NativeWaitableEvent','embedded168B manualfalse; STLmutex/conditionstate matches threadevent offsets',_NEW+'0x140f36f50.json'),
        _field('event176',176,'NativeWaitableEvent','embedded168B manualfalse',_NEW+'0x140f36f50.json'),
        _field('pointer344',344,'native pointer','ctorNULL; ownertype pendingcleanup',_NEW+'0x140f36f50.json'),
        _field('pointer352',352,'native pointer','ctorNULL; ownertype pendingcleanup',_NEW+'0x140f36f50.json'),
        _field('entries',360,'JuceArrayHeader<16-byte POD>','ownsbacking;712150 reserves32elements/512B,logicalcount0',_NEW+'0x140712150.json'),
    ], [('NativeWaitableEvent','twoembedded events8/176',_NEW+'0x140f36f50.json')],
        ('F36F50 inlineinitializes events/state andreserves32PODentries','containingreference owns embeddedstate',
         'Cleanup reachedfromB43050 pending','containingreference disposal'),
        [_NEW+'0x140f36f50.json',_NEW+'0x140712150.json'],
        ['Cleanup andpointer344/352 actualtypes remain totrace;16B POD elementscalar boundaries unspecified.']),
])
_by_id = {m['id']:m for m in MODELS}
_ref = _by_id['NativeAudioReferenceState']
_ref['fields'][0] = _field('base',0,'NativeAudioReferenceBase','embedded616B base',_NEW+'0x140b43380.json')
_ref['relationships'].append(dict(target='NativeAudioReferenceBase',relation='616B prefix',evidence=[_NEW+'0x140b43380.json']))
_ref['evidence'].append(_NEW+'0x140b5a170.json')
_ref['lifetime']['release'] = (
    'B5A170 sets callbackstate.flag64 then consumesflag/invokes callable slot2, '
    'releases alive/control+712,callback+696,backend+680,UUID632, thenbaseB43050; '
    '748240 flags1 frees720B allocation')
_ref['unresolved'] = []
_ref['limitations'] = ['Dynamic backend concrete implementation is selected externally; selected state owns genericsharedpair672. Baseowner gaps live on NativeAudioReferenceBase.']
_cb = _by_id['NativeAudioReferenceCallbackState']
_cb['evidence'].append(_NEW+'0x140728510.json')
_cb['lifetime']['release'] = '728510 releases sharedalive control80,then disposes callabletarget56 via slot4(deleteflag target!=inline), clears target56'
_cb['unresolved'] = []
_by_id['NativeSharedBooleanControl']['evidence'].append(_NEW+'0x140710000.json')
_by_id['NativeSharedBooleanControl']['lifetime']['release'] = '710000 restores ownvtable;flags1 frees24Bcontrol, no payload release needed'
_by_id['NativeSharedBooleanControl']['unresolved'] = []
_aliases['NativeAudioWorkState'] = 'ComputedDatabaseRecursiveLock'
MODELS[:] = [_replace_scheduler_aliases(m) for m in MODELS if m['id']!='NativeAudioWorkState']
METHODS = _replace_scheduler_aliases(METHODS)
_by_id = {m['id']:m for m in MODELS}
_base = _by_id['NativeAudioReferenceBase']
_base['fields'] = [f for f in _base['fields'] if f['offset'] not in (0,608)] + [
    _field('vtable',0,'native polymorphic table*','prefixB44D00 installs141595698;B43380 overrides141595910',_NEW+'0x140b44d00.json'),
    _field('lifetime',8,'NativeSharedPtr','owns sharedboolean initializedtrue;prefixcleanup73F3A0 pending',_NEW+'0x140b44d00.json'),
    _field('weak_jobs',64,'JuceArrayHeader<NativeWeakPtr>','owns16B weakpairs;B43050 CAS-promotes each to cancel activejob underjoblock120',_NEW+'0x140b43050.json'),
    _field('values',456,'native24B vector<4-byte POD> header','ownsbacking only;7035C0 frees withalignedallocationmetadata',_NEW+'0x140b43050.json'),
    _field('array520',520,'JuceArrayHeader<untyped POD>','ownsbacking only;B43050 clearscount532 thenfreesdata520',_NEW+'0x140b43050.json'),
    _field('owned608',608,'native object*','owned;B43050 invokes742E50 cleanup',_NEW+'0x140b43050.json'),
]
_base['relationships'] += [dict(target='NativeSharedBooleanControl',relation='owns sharedlifetimepair8',evidence=[_NEW+'0x140b44d00.json']),
    dict(target='NativeWeakPtr',relation='weakjob array64',evidence=[_NEW+'0x140b43050.json'])]
_base['evidence'] += [_NEW+'0x140b44d00.json',_NEW+'0x140b43050.json',_NEW+'0x1407035c0.json']
_base['lifetime']['release'] = (
    'B43050 promotes weakjobpairs and cancels livejobs, disposes owned608, '
    'callabletarget592, PODarray520,vector456,recursiveLock.waiterbacking440, '
    'weakjobarray64,sharedvector40,then lifetimeprefix73F3A0')
_base['unresolved'] = ['Owned608 cleanup742E50,weakarray742DE0,lifetimeprefix73F3A0 andsharedvectorcontrol74ADD0/7100C0 require actualrelease bodies. Array520 elementwidth and initialized scalar fields480..519 remain unspecified.']
_by_id['NativeAudioReferenceCallbackControl']['evidence'].append(_NEW+'0x140749000.json')
_by_id['NativeAudioReferenceCallbackControl']['lifetime']['release'] = 'Dispose748C40 invokes728510(payload);749000 flags1 frees104Bcontrol without repeatedpayloadcleanup'
_by_id['NativeAudioReferenceCallbackControl']['unresolved'] = []
_by_id['AudioProcessorStageB']['fields'].append(_field('ring_position',8,'uint32',
    '1EDD50 starts ringcopy at thisindex and wraps bysize4',_NEW+'0x1401edd50.json'))
_by_id['AudioProcessorStageB']['evidence'] += [_NEW+'0x1401edd50.json',_NEW+'0x1401e9fa0.json']
_by_id['AudioRenderPool']['relationships'].append(dict(target='AudioProcessorStageB',relation='processor virtualslot20 returns handle474304 ->StageB704;1EDD50 snapshots thatringbuffer',evidence=[_NEW+'0x1401e9fa0.json',_NEW+'0x140b60ff0.json',_NEW+'0x1401edd50.json']))
MODELS.extend([
    _model('NativeAudioSharedArrayState',dict(size_bytes=24,
        allocation_evidence=_NEW+'0x140b43380.json'),[
        _field('value0',0,'uint64 initialization bits','constructor0; logicalrole notclaimed',_NEW+'0x140b43380.json'),
        _field('items',8,'JuceArrayHeader<untyped POD>','owns backing;dispose clearscount20/freesdata8, no elementdestructor',_NEW+'0x14074add0.json'),
    ], [], ('B43380 allocates24B andzeros allfields','sharedcontrol owns heapstate',
        '74ADD0 clearscount20,frees data8,then frees24Bstate','laststrongrelease'),
        [_NEW+'0x140b43380.json',_NEW+'0x14074add0.json'],
        ['Array elementwidth is not read by selected emptyconstructor/backing-only disposer; no concrete populated-element ABI asserted.']),
    _model('NativeAudioSharedArrayControl',dict(size_bytes=24,vtable='0x141596228'),[
        _field('prefix',0,'NativeSharedControlBlock','strong8/weak12 ctor1/1',_NEW+'0x140b43380.json'),
        _field('payload',16,'NativeAudioSharedArrayState*','owns separate24B allocation',_NEW+'0x140b43380.json'),
    ], [('NativeSharedControlBlock','genericcontrolprefix',_NEW+'0x140b43380.json'),
        ('NativeAudioSharedArrayState','owns indirect24B payload',_NEW+'0x14074add0.json')],
        ('B43380 allocatescontrol andpayload separately','sharedstrong/weakpairs',
         '74ADD0 disposes payload;7100C0 flags1 frees24Bcontrol','lastweakrelease'),
        [_NEW+'0x140b43380.json',_NEW+'0x14074add0.json',_NEW+'0x1407100c0.json'],kind='shared_control_block'),
])
_by_id = {m['id']:m for m in MODELS}
_base = _by_id['NativeAudioReferenceBase']
_base['fields'] = [dict(f,type='NativeSharedPtr*',ownership='owns heap16B-minimum pair;742E50 releasescontrol8 thenfreeswrapper')
                   if f['offset']==608 else
                   dict(f,ownership='owns separate24B NativeAudioSharedArrayState via24B NativeAudioSharedArrayControl')
                   if f['offset']==40 else f for f in _base['fields']]
_base['relationships'] += [dict(target='NativeAudioSharedArrayControl',relation='strongpair40 owns indirectsharedarray state',evidence=[_NEW+'0x140b43380.json',_NEW+'0x14074add0.json']),
    dict(target='NativeSharedPtr',relation='owns heappair608;strongrelease thenfreewrapper',evidence=[_NEW+'0x140742e50.json'])]
_base['evidence'] += [_NEW+'0x140742e50.json',_NEW+'0x140742de0.json',_NEW+'0x14073f3a0.json',_NEW+'0x14074add0.json',_NEW+'0x1407100c0.json']
_base['unresolved'] = []
_base['limitations'] = [
    'Array520 selectedctor isNULL and selectedcleanup freesbacking without elementaccess; elementwidth/populedproducer notasserted.',
    'Initialized scalar region480..519 is not assigned friendlyfield meanings; B5A460 consumes int32count480 and timestampstore512. No hiddenowner assumed.']
_base['lifetime']['release'] += (
    ';742DE0 releases eachweakcontrol thenbacking;742E50 releases '
    'ownedheappair.control thenwrapper;73F3A0 releasesprefixalivepair; '
    '74ADD0 disposes indirectsharedarraypayload and7100C0 freescontrol')
_by_id['NativeAudioSharedArrayState']['limitations'] = _by_id['NativeAudioSharedArrayState']['unresolved']
_by_id['NativeAudioSharedArrayState']['unresolved'] = []

# Selected transport continuation: constructor spans are shared event storage.
_read_ahead = _by_id['NativeAudioReadAhead']
_read_ahead['fields'] = [f for f in _read_ahead['fields'] if not 448 <= f['offset'] < 616] + [
    _field('buffer_ready',448,'NativeWaitableEvent','embedded168B manual-resetfalse event; constructor layout matches shared event ABI',_NEW+'0x140e77510.json'),
]
_read_ahead['relationships'].append(dict(target='NativeWaitableEvent',relation='embedded buffer-ready event448..615',evidence=[_NEW+'0x140e77510.json']))
_read_ahead['fields'] = [dict(f,name='channels',type='int32',ownership='constructor2 output channels') if f['offset']==52 else f for f in _read_ahead['fields']]
_sync_source = _by_id['NativeSynchronousAudioSource']
_sync_source['fields'] += [
    _field('packet',951216,'AudioRenderPacket*','owned;B51D50 destroys packet entries/backing thenfreespacket',_NEW+'0x140b51d50.json'),
    _field('array951224',951224,'JuceArrayHeader<untyped POD>','ownsbacking;B51D50 clearscount951236 thenfreesdata',_NEW+'0x140b51d50.json'),
]
_sync_source['relationships'].append(dict(target='AudioRenderPacket',relation='owns packet951216',evidence=[_NEW+'0x140b51d50.json',_NEW+'0x140746cc0.json']))
_sync_source['evidence'] += [_NEW+'0x140b51d50.json',_NEW+'0x140746cc0.json',_NEW+'0x1407498f0.json',_NEW+'0x1407035c0.json']
_sync_source['lifetime']['release'] = (
    'B51D50 clears/freesPODarray951224, destroys packet951216 via746CC0 then '
    'freespacket, invokes741F20(source_reset475304), frees poolvectorbackings '
    '409704/409728, destroys128slots3200B via7498F0;746960 flags1 freesreceiver')
_sync_source['unresolved'] = [
    'Resetcleanup741F20 remains to capture; selected prepare/release/render fields '
    'and PODarray951224 elementwidth remain unmodeled.']
_queue = _by_id['AudioQueueState']
_queue['evidence'] += [_NEW+'0x140746d60.json',_NEW+'0x140b51f90.json',_NEW+'0x140b52430.json']
_queue['lifetime']['retain'] = (
    '746D60 copies raw packet pointer into current tail slot then publishes next '
    'write index; input holder is unchanged. Full tail reuses tail.next when it '
    'differs from head, otherwise allocates and links a new node. Capacity doubles '
    'until512 then remains512; failed allocation returnsfalse without publication')
_queue['native_protocol'] = dict(
    producer='tail64 owns write_index64/cached_read72; refreshes cached_read from node.read0 when nextwrite would collide',
    consumer='head0 owns read_index0/cached_write8; refreshes cached_write from node.write64 when apparentlyempty; advances head to next node only after current node empty and head!=tail',
    capacity='power-of-two node allocation, mask=capacity-1, one slot left empty; growth preserves old ring and inserts after currenttail',
    machine_publication='aligned64-bit loads/stores; pointer write precedes write-index/link/tail stores in complete function; C++ memory-order spelling not inferred',
    evidence=[_NEW+'0x140746d60.json',_NEW+'0x140b51f90.json'])
_queue['unresolved'] = []
_queue['limitations'] = ['Rootbytes8..63 have no selected accesses; no independent members or C++ padding semantics asserted. Producer caller success/failure owner handling remains on stream.']
_node = _by_id['AudioQueueNode']
_node['fields'] = [dict(f,name='cached_read_index',ownership='producer cache of consumer.read0; refreshed on collision') if f['offset']==72 else
                   dict(f,ownership='cyclic non-owning link inside queue-owned ring') if f['offset']==128 else f for f in _node['fields']]
_node['evidence'] += [_NEW+'0x140746d60.json',_NEW+'0x140b51f90.json']
_node['unresolved'] = []
_node['limitations'] = ['Unused header intervals16..63/80..127 are not interpreted as members; selected indices and single-owner allocation release are established.']
_read_ahead = _by_id['NativeAudioReadAhead']
_read_ahead['fields'] = [f for f in _read_ahead['fields'] if f['offset'] not in (616,624,632,640,648,650)] + [
    _field('valid_start',616,'int64 samples','protected valid-range boundary; prepare resets0',_NEW+'0x140e60a00.json'),
    _field('valid_end',624,'int64 samples','protected valid-range boundary; prepare resets0',_NEW+'0x140e60a00.json'),
    _field('next_position',632,'atomic int64 samples','seek exchange and render add; getter optionallymodulo source length',_NEW+'0x140e605e0.json'),
    _field('sample_rate',640,'double','prepare stores supplied rate',_NEW+'0x140e60a00.json'),
    _field('state648',648,'uint8','constructor0; refill consumer remains to inspect',_NEW+'0x140e77510.json'),
    _field('prepared',649,'uint8 boolean','prepare1/release0',_NEW+'0x140e608f0.json'),
    _field('prefill_on_prepare',650,'uint8 boolean','constructor1; prepare waits for min(rate/4,bufferframes/2) validframes whiletrue',_NEW+'0x140e60a00.json'),
]
_read_ahead['evidence'] += [_NEW+'0x140e60a00.json',_NEW+'0x140e608f0.json',_NEW+'0x140e606c0.json',_NEW+'0x140e605e0.json',_NEW+'0x140e60650.json',_NEW+'0x140e60290.json']
_read_ahead['relationships'].append(dict(target='AudioSourceChannelInfo',relation='render borrows output descriptor, clears unavailable portions and copies valid ringsegments',evidence=[_NEW+'0x140e606c0.json']))
_read_ahead['lifetime']['construct'] += ';E60A00 prepares source, allocates max(2*blockframes,requested) ringbuffer, resets validrange and registers secondaryclient+8;prefill maywait'
_read_ahead['unresolved'] = ['RefillE60360/rangeE60530 remain to establish validrange synchronization and state648; all embedded member boundaries are established.']
_by_id['AudioSourceReset']['evidence'].append(_NEW+'0x140741f20.json')
_by_id['AudioSourceReset']['lifetime']['release'] = (
    '741F20 deletes owned trackrecords through741F90, frees two poolvectorbackings, '
    'destroys128poolslots3200B, frees second bufferstorage368 thenfirst72; borrowedProject remains borrowed')
_sync_source['evidence'].append(_NEW+'0x140741f20.json')
_sync_source['unresolved'] = ['Selected prepare/release/render fields and PODarray951224 elementwidth remain unmodeled; destructor-owned resources are closed.']
for _f in _by_id['NativeCriticalSection']['fields']:
    if _f['name']=='native_state':
        _f['type'] = 'WindowsCriticalSection'
_by_id['NativeCriticalSection']['relationships'].append(dict(target='WindowsCriticalSection',relation='known40B platform state inside48B parent reservation; tail8 remains unassigned',evidence=[_H+':2493']))
_by_id['Project']['relationships'].append(dict(target='RootNestedObject',relation='64-byte root nested-object prefix; existing selected projections retained',evidence=[_NEW+'0x140d9ac20.json',_NEW+'0x140d9aaa0.json']))
MODELS.append(_model('NativeUnlockedListenerControl',dict(size_bytes=32,
    vtable='0x1415C73F8',applicability='selected ValueTree listener-family specialization; other families may use other tables'),[
    _field('control',0,'NativeSharedControlBlock','strong8/weak12 initialized1/1',_NEW+'0x140a95f10.json'),
    _field('payload',16,'NativeUnlockedListenerArray','embedded16B owning pointer-array header',_NEW+'0x140a95f10.json'),
], [('NativeSharedControlBlock','16-byte prefix',_NEW+'0x140a95f10.json'),
    ('NativeUnlockedListenerArray','embedded payload16',_NEW+'0x140a95f10.json')],
    ('A95F10 lazy CAS0->1 builds32Bcontrol and empty16Bpayload; sibling40Biteration owner; phase publishes2',
     'NativeListenerListState sharedpair owns payload; listener raw pointers remain borrowed',
     '720720 clearscount28/freesdata16;70F180 forwards finalweak to810190(flags1), which frees32Bcontrol',
     'Lastweakrelease'),[_NEW+'0x140a95f10.json',_NEW+'0x140720720.json',_NEW+'0x140810190.json',_NEW+'0x14070f180.json'],kind='control_block'))
_by_id = {m['id']:m for m in MODELS}
_unlocked = _by_id['NativeUnlockedListenerArray']
_unlocked['relationships'].append(dict(target='NativeUnlockedListenerControl',relation='embedded16B payload of32Bcontrol',evidence=[_NEW+'0x140a95f10.json']))
_unlocked['evidence'] += [_NEW+'0x140a95f10.json',_NEW+'0x140720720.json',_NEW+'0x140810190.json']
_unlocked['lifetime']['construct'] = 'A95F10 initializes empty16Bpayload within32Bcontrol, rejects duplicate rawlistener, grows pointerbacking via703490 and appends8B pointer'
_unlocked['lifetime']['release'] += ';720720 laststrong clearscount and freesbacking;810190 lastweak frees containing32Bcontrol'
_unlocked['unresolved'] = []
_list = _by_id['NativeListenerListState']
_list['evidence'] += [_NEW+'0x140a95f10.json',_NEW+'0x140720720.json',_NEW+'0x140810190.json',_NEW+'0x1408101c0.json']
_list['relationships'].append(dict(target='NativeUnlockedListenerControl',relation='unlocked variant lazyproducer owns32Barraycontrol and40Biterationcontrol',evidence=[_NEW+'0x140a95f10.json']))
_list['unresolved'] = []
_list['limitations'] = ['Physical list-state/owner ABI shared across listener families; template-specialized vtable/RTTI identities are kept distinct. Selected unlocked producer is ValueTree, locked producer ShutdownDetector.']
_iteration = _by_id['NativeListenerIterationControl']
_iteration['native_identity'] = dict(size_bytes=40,vtable_variants=['0x1415C76F0','0x1415C73D0'],
    applicability='ShutdownDetector locked / ValueTree unlocked listener families; same24B iteration-vector payload at16')
_iteration['evidence'] += [_NEW+'0x140a95f10.json',_NEW+'0x1408101c0.json']
_iteration['lifetime']['construct'] += ';A95F10 creates same40Bcontrol/24Bpayload for unlocked ValueTree family'
_iteration['lifetime']['release'] = '7206B0 disposes24Bvectorpayload;70F180 forwards finalweakslot2 to816710(ShutdownDetector) or8101C0(ValueTree),flags1 free40Bcontrol'
_by_id['NativeChangeBroadcaster']['unresolved'] = []
_by_id['NativeChangeBroadcaster']['limitations'] = ['Uses generic unlocked NativeListenerListState owner ABI; producer/RTTI specialization table identity is listener-family dependent, not asserted equal to ValueTree.']
MODELS.extend([
    _model('AudioRenderEvent',dict(size_bytes=16,minimum_access_bytes=12),[
        _field('coordinate',0,'double','copied from source event throughXMM1; sorted lexicographically with value',_NEW+'0x140b53360.json'),
        _field('value',8,'float32','copied throughXMM2; secondary ordering key',_NEW+'0x140d984e0.json'),
    ],[],('B53360 inserts source pairs throughD984E0','inline POD vector element',
        '707770 frees vectorbacking; no elementrelease','vector resize/disposal'),
        [_NEW+'0x140b53360.json',_NEW+'0x140d984e0.json',_NEW+'0x140707770.json']),
    _model('AudioRenderEventState',dict(size_bytes=40,
        applicability='entry304..343; metadata follows344'),[
        _field('events',0,'native24B vector<AudioRenderEvent> header','owned16B-stride storage; D984E0 sortedinsert/growth76AD80',_NEW+'0x140d984e0.json'),
        _field('cache24',24,'int32','insertion resets0',_NEW+'0x140d984e0.json'),
        _field('cache32',32,'uint64 bits','insertion resets0; no owned pointer inferred',_NEW+'0x140d984e0.json'),
    ],[('AudioRenderEvent','owns POD eventvector',_NEW+'0x140d984e0.json')],
        ('B53360 initializes emptyvector/cache values','owned inline in400Bentry',
         '707770 frees alignedbacking only','entry disposal/move'),
        [_NEW+'0x140b53360.json',_NEW+'0x140d984e0.json',_NEW+'0x140707770.json']),
    _model('NativeAudioSelectedResult',dict(size_bytes=24,
        applicability='B53360 temporary readiness-selected result records'),[
        _field('backend',0,'NativeSharedPtr','strong-retained from720B referenceState+672',_NEW+'0x140b53360.json'),
        _field('track_index',16,'uint32','selected sessiontrack index',_NEW+'0x140b53360.json'),
        _field('reference_index',20,'uint32','selected trackstate reference index; main0 followedextras',_NEW+'0x140b53360.json'),
    ],[('NativeSharedPtr','owns backend strongreference while collecting/rendering',_NEW+'0x140b53360.json')],
        ('B53360 retainsbackend control then747190 appends24Brecord to localarray',
         'Temporary readinesslist owns strongreferences','746E90 clearscollection; helperbody pending',
         'Readiness retry or producer return'),[_NEW+'0x140b53360.json'],
        ['24B append747190 andcollectionrelease746E90 need fullcapture.']),
])
_by_id = {m['id']:m for m in MODELS}
_by_id['AudioRenderEvent']['semantic_unknowns'] = ['Coordinate units and rendering meaning of floatvalue; storage and ordering are established.']
_by_id['AudioRenderEvent']['limitations'] = ['Last4B are not assigned or consumed as a logical member; no padding-value guarantee.']
_by_id['AudioRenderEventState']['semantic_unknowns'] = ['Cache24/cache32 logical names beyond invalidation tozero.']
_metadata = _by_id['AudioRenderMetadata']
_metadata['fields'] = [dict(f,type='AudioMetadataArrayElement*',ownership='owns outer16B-header array, deep-copied by71BB90') if f['offset']==8 else
                       dict(f,type='32-bit POD*',ownership='owns4B-stride trivial elements, copied by70F110') if f['offset']==40 else f for f in _metadata['fields']]
_metadata['evidence'] += [_NEW+'0x14071bb90.json',_NEW+'0x14070f110.json',_NEW+'0x140b53360.json']
_metadata['lifetime']['construct'] = 'B53360 retainsString, deep-copies outer16B arrayheaders through71BB90 (each inner4B POD through70F110), copies scalar24/28/32, copies second4B PODarray through70F110'
_metadata['unresolved'] = []
_metadata['semantic_unknowns'] = ['Numerical interpretation of4B POD elements; friendly names/units for scalar24/32. Width/count/ownership are established.']
_inner = _by_id['AudioMetadataArrayElement']
_inner['fields'] = [dict(f,type='32-bit POD*',ownership='owns4B-stride trivial-element backing') if f['offset']==0 else f for f in _inner['fields']] + [
    _field('capacity',8,'int32','70F110 grows backing when count+append exceeds capacity',_NEW+'0x14070f110.json')]
_inner['native_identity'] = dict(size_bytes=16,element_stride_bytes=4,applicability='JuceArrayHeader<4B POD> inside outer metadata array')
_inner['evidence'] += [_NEW+'0x14071bb90.json',_NEW+'0x14070f110.json']
_inner['lifetime']['construct'] = '71BB90 zero-initializes16Bheader;70F110 appends sourcecount4B elements and incrementscount12, using capacity8'
_inner['unresolved'] = []
_inner['semantic_unknowns'] = ['4B POD numerical interpretation; no payload object ownership implied.']
_entry = _by_id['AudioRenderEntry']
_entry['fields'] = [f for f in _entry['fields'] if f['offset'] not in (0,304,312,320,328,336,344,352,368,372,376,384)] + [
    _field('track_index',0,'uint32','packed selectedresult.track_index; source temporary+16',_NEW+'0x140b53360.json'),
    _field('reference_index',4,'uint32','packed selectedresult.reference_index; source temporary+20',_NEW+'0x140b53360.json'),
    _field('events',304,'AudioRenderEventState','embedded40B owning eventvector/cache',_NEW+'0x140b53360.json'),
    _field('metadata',344,'AudioRenderMetadata','embedded56B owned metadata',_NEW+'0x140b53360.json'),
]
_entry['relationships'] += [dict(target='AudioRenderEventState',relation='embedded40B at304',evidence=[_NEW+'0x140b53360.json']),
    dict(target='NativeAudioSelectedResult',relation='copies selectedtrack/reference indices to entry0/4',evidence=[_NEW+'0x140b53360.json'])]
_entry['evidence'] += [_NEW+'0x140b53360.json',_NEW+'0x140d984e0.json']
_entry['unresolved'] = []
_entry['semantic_unknowns'] = ['Event-coordinate and metadata POD numerical meaning; concrete widths and owners are established.']
_stream = _by_id['AudioOutputStream']
_stream['evidence'] += [_NEW+'0x140b52290.json',_NEW+'0x140b52430.json',_NEW+'0x140746d60.json',_NEW+'0x140b51f90.json']
_stream['lifetime']['retain'] += (
    ';B52290 captures generation100, createspacket before producerlock116, '
    'publishes toreadyqueue128 only if samegeneration andactive80; successful '
    'enqueue clears localowner/incrementsgeneration. Stale/stopped/failed '
    'enqueue destroys localpacket. Retiredqueue208 drained underlock')
_stream['limitations'] = ['B53360 readiness retry has no generation/cancel/deadline check; publication gate runs only after packet creation returns. No bounded cancellation/completion claim.']
_read_ahead = _by_id['NativeAudioReadAhead']
_read_ahead['fields'] = [dict(f,name='last_looping',ownership='E60360 compares to source.looping slot7; change invalidates validrange') if f['offset']==648 else f for f in _read_ahead['fields']]
_read_ahead['evidence'] += [_NEW+'0x140e60360.json',_NEW+'0x140e60530.json']
_read_ahead['native_protocol'] = dict(
    valid_range='lock400 guards start616/end624, loopstate648 and seek coordination; E60530 projects requested interval into valid relative[start,end] offsets',
    refill='E60360 computes <=2048-frame refill and ringwrap outside lock400, callsE602C0, then publishes start/end underlock400 and signals event448',
    render='E606C0 obtains valid offsets then lock352 guards buffer copies and atomic next_position632 advance',
    evidence=[_NEW+'0x140e60360.json',_NEW+'0x140e60530.json',_NEW+'0x140e606c0.json'])
_read_ahead['unresolved'] = ['E602C0 remains to establish source-read/buffer-lock order; TimeSliceClient16 scheduling field requires workerregistrationF43C60.']
MODELS.append(_model('NativeTimeSliceClient',dict(size_bytes=16,
    applicability='ReadAhead secondary8..23, stream secondary48..63, render-task prefix0..15'),[
    _field('vtable',0,'native callback table*','slot0 deletingdestructor,slot1 callback returning next-delay integer',_NEW+'0x140e60290.json'),
    _field('next_call_time',8,'int64 milliseconds token','F43C60 stores seconds*1000+millisecond component under worker.list_lock',_NEW+'0x140f43c60.json'),
],[],('Containing owners inlineinitialize table/deadline;F43C60 sets registrationdeadline',
    'Worker registration stores borrowed rawpointer; no ownertransfer',
    'Containing owner unregisters throughF43BA0 before destruction','containingowner destruction'),
    [_NEW+'0x140f43c60.json',_NEW+'0x140f43ba0.json',_NEW+'0x140e60290.json',_NEW+'0x140b52430.json']))
_by_id = {m['id']:m for m in MODELS}
_read_ahead = _by_id['NativeAudioReadAhead']
_read_ahead['fields'] = [f for f in _read_ahead['fields'] if f['offset']!=16] + [
    _field('audio_source',0,'NativeAudioSourceInterface','primary virtual interface',_NEW+'0x140e77510.json'),
    _field('worker_client',8,'NativeTimeSliceClient','secondary16B interface; registration deadline atouter16',_NEW+'0x140f43c60.json'),
]
_read_ahead['relationships'].append(dict(target='NativeTimeSliceClient',relation='secondaryclient8; worker borrows duringregistration',evidence=[_NEW+'0x140f43c60.json',_NEW+'0x140e60a00.json']))
_read_ahead['evidence'] += [_NEW+'0x140e602c0.json',_NEW+'0x140f43c60.json']
_read_ahead['native_protocol']['source_read'] = 'E602C0 checks source.position slot5 and seeks throughslot4 beforebufferlock; constructs AudioSourceChannelInfo for ringoffset/frames; lock352 surrounds source.render slot3; then unlocks'
_read_ahead['native_protocol']['evidence'].append(_NEW+'0x140e602c0.json')
_read_ahead['unresolved'] = []
_read_ahead['limitations'] = ['Selected lock/order and member boundaries are established; no universal concurrency or bounded prefill-time guarantee inferred.']
_stream = _by_id['AudioOutputStream']
_stream['fields'] = [dict(f,type='NativeTimeSliceClient',name='worker_client',ownership='secondary16B client;deadline56, borrowedregistration') if f['offset']==48 else
                     dict(f,type='uint8',name='exclude_selected_track',ownership='B53360 reads onlybyte24; whennonzero skips track matching borrowedpointer32') if f['offset']==24 else f
                     for f in _stream['fields'] if f['name']!='registration40']
if not any(f['offset']==32 for f in _stream['fields']):
    _stream['fields'].append(_field('excluded_track',32,'Track*','borrowed filterkey; consulted onlywhen byte24!=0',_NEW+'0x140b53360.json'))
_stream['relationships'].append(dict(target='NativeTimeSliceClient',relation='secondaryclient48 withdeadline56',evidence=[_NEW+'0x140b53080.json',_NEW+'0x140f43c60.json']))
_stream['evidence'].append(_NEW+'0x140f43c60.json')
_task = _by_id['NativeAudioRenderTask']
_task['fields'] = [f for f in _task['fields'] if f['offset']!=8] + [
    _field('worker_client',0,'NativeTimeSliceClient','primary16B schedulerclient;deadline8',_NEW+'0x140b55400.json')]
_task['relationships'].append(dict(target='NativeTimeSliceClient',relation='primary schedulerclient0',evidence=[_NEW+'0x140b55400.json',_NEW+'0x140f43c60.json']))
_worker = _by_id['NativeAudioWorker']
_worker['fields'].append(_field('thread',0,'NativeThread','inherited536B thread/event/listener state',_NEW+'0x1406f3730.json'))
_worker['fields'] = [dict(f,type='NativeTimeSliceClient**',ownership='owns pointerbacking; eachclient borrowed') if f['offset']==632 else
                     dict(f,type='NativeTimeSliceClient*',ownership='borrowed activecallback target; unregister fences callback_lock') if f['offset']==648 else f for f in _worker['fields']]
_worker['evidence'].append(_NEW+'0x140f43c60.json')
_worker['lifetime']['retain'] += ';F43C60 underlist_lock584 setsclientdeadline8, duplicate-checks, grows8B pointerarray632, appends borrowedclient, signals inheritedevent312'
_worker['unresolved'] = ['Selected worker run/dispatchF07790 remains to inspect; registration/non-owningclient layout and unregister fencing are established.']
_selected = _by_id['NativeAudioSelectedResult']
_selected['evidence'] += [_NEW+'0x140747190.json',_NEW+'0x140746e90.json']
_selected['lifetime']['construct'] = '747190 grows24B-stride array, moves existingstrongpairs byzeroing oldpairs, freesoldbacking, then appends copy withstrongretain andcopies indices16/20'
_selected['lifetime']['release'] = '746E90 releases eachcontrolstrong/weak at24Bstride and clearscount;B53360 separately frees arraybacking'
_selected['unresolved'] = []
_metadata = _by_id['AudioRenderMetadata']
_metadata['evidence'].append(_NEW+'0x14071fa40.json')
_metadata['lifetime']['construct'] += ';71FA40 reserves rounded16B outerheaders, moves each innerowner byzeroing oldheader, then freesoldouterbacking'
_sync_source = _by_id['NativeSynchronousAudioSource']
_sync_source['fields'] += [
    _field('exclude_selected_track',24,'uint8','B53360 skips matchingtrack whennonzero',_NEW+'0x140b53360.json'),
    _field('excluded_track',32,'Track*','borrowed filterkey',_NEW+'0x140b53360.json'),
    _field('position',48,'int64 samples','render advances;release clears0',_NEW+'0x140b51810.json'),
    _field('block_index',56,'int32','B53360 requestindex; incremented atblockboundary;release0',_NEW+'0x140b51810.json'),
    *[_field('flag'+str(o),o,'uint8','prepare passes flag to poolrefresh',_NEW+'0x140b51ba0.json') for o in (951208,951209,951210)],
]
_sync_source['evidence'] += [_NEW+'0x140b51ba0.json',_NEW+'0x140b51b00.json',_NEW+'0x140b51810.json']
_sync_source['lifetime']['retain'] += ';B51810 owns currentpacket951216, lazilybuilds throughB53360 and replaces/deletes atblockboundary while advancingposition48/blockindex56'
_sync_source['lifetime']['release'] += ';B51B00 release clearsposition/blockindex, destroys currentpacket, releasesembeddedsource and conditionallyposts empty24Bmessage beforeclearingPODcount'
_sync_source['unresolved'] = ['PODarray951224 elementwidth and actualmixingconsumerB516D0 remain to inspect; owning lifetimes and selected sourceprefix/packet state are established.']


# Reviewed DSP field/owner graph: full consumers through1DDD40.


def _merge_dsp_fields(model_id, additions):
    model = _by_id[model_id]
    for addition in additions:
        current = next((f for f in model['fields'] if f['offset'] == addition['offset']), None)
        if current is None:
            model['fields'].append(addition)
        else:
            evidence = list(dict.fromkeys(current['evidence'] + addition['evidence']))
            current.update(addition)
            current['evidence'] = evidence
        model['evidence'] = list(dict.fromkeys(model['evidence'] + addition['evidence']))


_merge_dsp_fields('AudioProcessorIndexNode32', [{'name': 'key',
  'offset': 16,
  'type': 'uint32',
  'ownership': 'four-byte key copied/hashed/compared; not a pointer',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dd5d0.json',
               'captures/model-inventory-20261023/functions/0x1401d98c0.json']},
 {'name': 'payload',
  'offset': 24,
  'type': 'AudioProcessorNode32Payload* or NULL',
  'ownership': 'exclusive866224B allocation; initializedNULL at insertion; setup allocates/replaces; '
               'erase/destruction frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dd5d0.json',
               'captures/model-inventory-20261023/functions/0x1401d93f0.json',
               'captures/model-inventory-20261023/functions/0x1401d9970.json']}])

_by_id['AudioProcessorIndexNode32']['lifetime'] = {'construct': '1DD5D0 finds uint32key or allocates32B, initializeskey16/payload24=NULL, links node and '
              'updatesbucket endpoints/count; returns {node*,insertedbyte} throughcallerresult',
 'retain': 'index owns node; node owns payload24; sentinel has uninitialized payload and is freed separately',
 'release': '1D9970 removes matchingnode, frees payload24 ifnonNULL then node;1DD260/1D9AC0 clear all real '
            'nodes before sentinel',
 'invalidation': 'erase/clear/disposal; rehash relinks but does not itself invalidate allocation',
 'evidence': ['captures/model-inventory-20261023/functions/0x1401dd5d0.json',
              'captures/model-inventory-20261023/functions/0x1401d9970.json',
              'captures/model-inventory-20261023/functions/0x1401dd260.json',
              'captures/model-inventory-20261023/functions/0x1401d9ac0.json']}

_by_id['AudioProcessorIndexNode32']['allocation_bytes'] = 32

_by_id['AudioProcessorIndexNode32']['unresolved'] = []

_merge_dsp_fields('AudioProcessorIndexNode80', [{'name': 'key',
  'offset': 16,
  'type': 'uint32',
  'ownership': 'four-byte FNV-key input; copied and compared',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ed380.json',
               'captures/model-inventory-20261023/functions/0x1401e90f0.json']},
 {'name': 'parameters',
  'offset': 24,
  'type': 'float32[3]',
  'ownership': 'three scalar coordinates consumed by scalar/SIMD float subtraction',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401e8fb0.json',
               'captures/model-inventory-20261023/functions/0x1401e98b0.json',
               'captures/model-inventory-20261023/functions/0x1401eb570.json']},
 {'name': 'dirty',
  'offset': 36,
  'type': 'uint8',
  'ownership': 'insertion initializes1 afterzeroingDWORD36',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ed380.json']},
 {'name': 'linear_level',
  'offset': 68,
  'type': 'float32',
  'ownership': 'insertion1.0; setup converts supplied level; getter threshold/log conversion',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ed380.json',
               'captures/model-inventory-20261023/functions/0x1401e9a70.json',
               'captures/model-inventory-20261023/functions/0x1401e9c80.json']},
 {'name': 'direction',
  'offset': 40,
  'type': 'float32[3]',
  'ownership': 'computed normalized parameter difference; first two stored by64-bit SIMD move',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json']},
 {'name': 'smoothed_direction',
  'offset': 52,
  'type': 'float32[3]',
  'ownership': 'per-sample interpolation state; firstfloat sentinel -6666666.5',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json']},
 {'name': 'direction_step',
  'offset': 64,
  'type': 'float32',
  'ownership': 'maximum-component interpolation step',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json']},
 {'name': 'smoothed_level',
  'offset': 72,
  'type': 'float32',
  'ownership': 'per-sample interpolation state; sentinel -6666666.5',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json']},
 {'name': 'level_step',
  'offset': 76,
  'type': 'float32',
  'ownership': 'level interpolation step',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json']}])

_by_id['AudioProcessorIndexNode80']['lifetime'] = {'construct': '1ED380 finds uint32key or allocates80B, initializeskey16 and20..79 inline state, inserts '
              'list/buckets and returns {node*,insertedbyte}',
 'retain': 'index owns node; selected80B construction/destruction contains no nested owning pointer',
 'release': '1ECF30 frees erased node range and repairs endpoints/size;1ED120 frees remainingnodes '
            'andsentinel',
 'invalidation': 'erase/clear/disposal; rehash relinks existing nodes',
 'evidence': ['captures/model-inventory-20261023/functions/0x1401ed380.json',
              'captures/model-inventory-20261023/functions/0x1401ecf30.json',
              'captures/model-inventory-20261023/functions/0x1401ed120.json']}

_by_id['AudioProcessorIndexNode80']['allocation_bytes'] = 80

_by_id['AudioProcessorIndexNode80']['unresolved'] = []

_by_id['AudioProcessorIndexNode80']['limitations'] = ['Bytes20..23 and37..39 initializedzero but not read as members in verified selected '
 'insertion/setup/processing/destruction; do not invent padding semantics.']

_by_id['AudioProcessorIndexNode32']['relationships'].append(dict(target='AudioProcessorNode32Payload', relation='exclusive payload24; real nodes only', evidence=[_NEW+'0x1401d93f0.json']))

MODELS.append({'id': 'AudioProcessorNode32Payload',
 'kind': 'native_class',
 'native_identity': '866224B allocation made/zeroed by1D93F0; no invented DSP algorithm identity',
 'fields': [{'name': 'key',
             'offset': 0,
             'type': 'uint32',
             'ownership': 'copy of indexkey',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401d93f0.json']},
            {'name': 'parameters',
             'offset': 4,
             'type': 'float32[3]',
             'ownership': 'three scalar/SIMD float parameters compared againstStageA264..275',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401d93f0.json',
                          'captures/model-inventory-20261023/functions/0x1401d9c40.json',
                          'captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'level_input',
             'offset': 32,
             'type': 'float32',
             'ownership': 'supplied scalar level copied by1E9A70',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401e9a70.json']},
            {'name': 'parameters_dirty',
             'offset': 36,
             'type': 'uint8',
             'ownership': 'constructor1; setup1',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401d93f0.json',
                          'captures/model-inventory-20261023/functions/0x1401d9c40.json']},
            {'name': 'parameter_offsets',
             'offset': 16,
             'type': 'float32[4]',
             'ownership': 'inline vector added to supplied level and per-block terms',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'filter_state',
             'offset': 40,
             'type': 'float32[24]',
             'ownership': 'inline filter state; firstfloat sentinel -6666666.5;1DC720 '
                          'initializes/updatesall24floats',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
                          'captures/model-inventory-20261023/functions/0x1401dc720.json']},
            {'name': 'primary_block',
             'offset': 136,
             'type': 'AudioProcessorInlineBlock',
             'ownership': 'inline23400B; always processed for each active node',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'optional_blocks',
             'offset': 23536,
             'type': 'AudioProcessorOptionalBlock[36]',
             'ownership': 'inline36*23408B; first6 then30 loop-selected entries; activeflag controls '
                          'consumption',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']}],
 'relationships': [{'target': 'AudioProcessorInlineBlock',
                    'relation': 'primary inline block136',
                    'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
                   {'target': 'AudioProcessorOptionalBlock',
                    'relation': '36 inline blocks at23536',
                    'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']}],
 'lifetime': {'construct': '1D93F0 allocates/zeroes866224B then initializesinline state; replaces node24 '
                           'after freeing oldpayload',
              'retain': 'exclusive owner at32Bnode24',
              'release': 'hostfree only in selectederase/clear/destructor; no nested owner cleanup',
              'invalidation': 'node erase/clear/indexdisposal',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401d93f0.json',
                           'captures/model-inventory-20261023/functions/0x1401d9970.json',
                           'captures/model-inventory-20261023/functions/0x1401dd260.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401d93f0.json',
              'captures/model-inventory-20261023/functions/0x1401d9c40.json',
              'captures/model-inventory-20261023/functions/0x1401e9a70.json',
              'captures/model-inventory-20261023/functions/0x1401d9de0.json',
              'captures/model-inventory-20261023/functions/0x1401da620.json'],
 'unresolved': [],
 'limitations': ['Selected constructor/setup/processing/erase/destructor graph only; prefix37..39, '
                 'block4..7/23398..23399 and optionalwrapper23401..23407 have no observed members.',
                 'Entire866224B inline graph has no nested heap owner in selectedpaths; no whole-program '
                 'stale/reentrant safety claim.'],
 'allocation_bytes': 866224})

MODELS.append({'id': 'AudioProcessorInlineBlock',
 'kind': 'embedded_value',
 'native_identity': '23400B inline processor state; no separate allocation',
 'fields': [{'name': 'ring_cursor',
             'offset': 0,
             'type': 'uint32',
             'ownership': 'uint32 writecursor; increments and wraps1455slots',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
                          'captures/model-inventory-20261023/functions/0x1401ddd40.json']},
            {'name': 'target_position',
             'offset': 8,
             'type': 'float64',
             'ownership': 'double interpolation target; configurationclamps to1454',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
                          'captures/model-inventory-20261023/functions/0x1401ddd40.json']},
            {'name': 'ring',
             'offset': 32,
             'type': 'float32[1455][4]',
             'ownership': 'inline23280B ring; fourlane write/read andlinear interpolation; noheapowner',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
                          'captures/model-inventory-20261023/functions/0x1401ddd40.json']},
            {'name': 'distance',
             'offset': 23312,
             'type': 'float32',
             'ownership': 'length of three-coordinate difference',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'parameters',
             'offset': 23316,
             'type': 'float32[4]',
             'ownership': 'computed vector parameter values',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'direction',
             'offset': 23332,
             'type': 'float32[3]',
             'ownership': 'normalized coordinate difference',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'randomized_parameters',
             'offset': 23360,
             'type': 'float32[4]',
             'ownership': 'four computed scalar/SIMD float components; no semantic algorithm name',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'flag',
             'offset': 23396,
             'type': 'uint8',
             'ownership': 'copied fromStageA28',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'mode_flag',
             'offset': 23397,
             'type': 'uint8',
             'ownership': 'controls random-value sign policy',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'smoothed_direction',
             'offset': 23344,
             'type': 'float32[3]',
             'ownership': 'componentwise interpolation state; firstfloat sentinel',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401dcd70.json']},
            {'name': 'direction_step',
             'offset': 23356,
             'type': 'float32',
             'ownership': 'maximum-component interpolation step',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401dcd70.json']},
            {'name': 'smoothed_randomized_parameters',
             'offset': 23376,
             'type': 'float32[4]',
             'ownership': 'four-component interpolation state',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401dcd70.json']},
            {'name': 'parameter_step',
             'offset': 23392,
             'type': 'float32',
             'ownership': 'maximum-component interpolation step',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401dcd70.json']},
            {'name': 'smoothed_position',
             'offset': 16,
             'type': 'float64',
             'ownership': 'per-frame interpolation state; sentinel-6.66e68',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddd40.json']},
            {'name': 'position_step',
             'offset': 24,
             'type': 'float64',
             'ownership': 'maximum interpolation step',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddd40.json']}],
 'relationships': [],
 'lifetime': {'construct': '1DA620 initializes selected inline blocks;1DDB10 configures;1DCD70/1DDD40 '
                           'process',
              'retain': 'containing payload owns storage; scalar/ring state only',
              'release': 'containing payload free; no independent owner cleanup',
              'invalidation': 'containing node erase/clear/disposal',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
                           'captures/model-inventory-20261023/functions/0x1401ddd40.json',
                           'captures/model-inventory-20261023/functions/0x1401dcd70.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
              'captures/model-inventory-20261023/functions/0x1401ddd40.json',
              'captures/model-inventory-20261023/functions/0x1401dcd70.json'],
 'unresolved': [],
 'size_bytes': 23400,
 'limitations': ['Bytes4..7 and23398..23399 have no selected member access; no padding meaning inferred.',
                 'Field names describe arithmetic/storage roles, not a friendly DSP algorithm.']})

MODELS.append({'id': 'AudioProcessorOptionalBlock',
 'kind': 'embedded_value',
 'native_identity': '23408B inline processor state; no separate allocation',
 'fields': [{'name': 'state',
             'offset': 0,
             'type': 'AudioProcessorInlineBlock',
             'ownership': 'inline23400B; initialized lazily beforeactive flag1',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
            {'name': 'active',
             'offset': 23400,
             'type': 'uint8',
             'ownership': 'checked beforeprocessing; lazy initializer sets1; setup clears excluded entries',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']}],
 'relationships': [{'target': 'AudioProcessorInlineBlock',
                    'relation': 'inline at0',
                    'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']}],
 'lifetime': {'construct': '1DA620 initializes selected inline blocks;1DDB10 configures;1DCD70/1DDD40 '
                           'process',
              'retain': 'containing payload owns storage; scalar/ring state only',
              'release': 'containing payload free; no independent owner cleanup',
              'invalidation': 'containing node erase/clear/disposal',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json'],
 'unresolved': [],
 'size_bytes': 23408,
 'limitations': ['Bytes23401..23407 have no selected member access.']})

_by_id = {m['id']: m for m in MODELS}

_merge_dsp_fields('AudioProcessorStageA', [{'offset': 456,
  'type': 'native24B vector<borrowed pointer> header',
  'element_bytes': 8,
  'ownership': 'owns backing only; elements point into corresponding live node payload+40',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']},
 {'offset': 480,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns scratch backing; logical size=nodecount*4*processingcount; passed to1DC720 then '
               'per-node block processor',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json']}])

_merge_dsp_fields('AudioProcessorCoefficientState', [{'name': 'processing_coefficients',
  'offset': 60,
  'type': 'float32[15]',
  'ownership': 'second15-coefficient set consumed by scalar/SIMD float operations',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dc720.json']},
 {'name': 'initialization_coefficients_0',
  'offset': 168,
  'type': 'float32[4]',
  'ownership': 'remaining12 initialization coefficients consumed by1DC720; constructorzeroes storage',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dc720.json',
               'captures/model-inventory-20261023/functions/0x1401d8ed0.json']},
 {'name': 'initialization_coefficients_1',
  'offset': 184,
  'type': 'float32[4]',
  'ownership': 'remaining12 initialization coefficients consumed by1DC720; constructorzeroes storage',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dc720.json',
               'captures/model-inventory-20261023/functions/0x1401d8ed0.json']},
 {'name': 'initialization_coefficients_2',
  'offset': 200,
  'type': 'float32[4]',
  'ownership': 'remaining12 initialization coefficients consumed by1DC720; constructorzeroes storage',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dc720.json',
               'captures/model-inventory-20261023/functions/0x1401d8ed0.json']}])

_by_id['AudioProcessorCoefficientState'].update({'minimum_access_bytes': 216,
 'qualification': 'StageA+36 through+251; constructor zeroes thisfullinline span. This is observed '
                  'storage/access extent, not independent heap allocation.'})

_by_id['AudioProcessorCoefficientState']['unresolved'] = []

_by_id['AudioProcessorStageA']['native_identity'] = 'Embedded at AudioRenderProcessor+0x88 (136 decimal); observed initialized stage extent504B, ctor1D8ED0, vtable14122B708. All StageA field offsets are relative to this StageA receiver.'

_by_id['AudioProcessorCoefficientState']['native_identity'] = 'Observed216B coefficient storage/access extent beginning StageA+0x24; normalized_0/1/2 offsets120/136/152 are relative to coefficient receiver, not StageA or containing processor.'

for _relation in _by_id['AudioProcessorStageA']['relationships']:
    if _relation['target'] == 'AudioProcessorCoefficientState':
        _relation['relation'] = 'embedded at StageA+0x24 (36 decimal)'
    elif _relation['target'] == 'AudioProcessorIndex':
        _relation['relation'] = 'embedded at StageA+0x178 (376 decimal); 32B node specialization'
_by_id['AudioProcessorStageA']['unresolved'] = [
    'Additional selected setup/processing scalar and inline-state fields still need a complete field inventory; vector widths, node payload and coefficient storage are established.']
_by_id['AudioProcessorIndex']['unresolved'] = []
_by_id['AudioProcessorIndex']['limitations'] = ['32/80/136B specializations established for selected constructor/setup/processing/erase/destructor paths; sentinel payload is not initialized as a real node.']
_stage_b = _by_id['AudioProcessorStageB']
_ring_fields = [f for f in _stage_b['fields'] if f['offset']==8]
_ring_evidence = list(dict.fromkeys(e for f in _ring_fields for e in f['evidence']))
_stage_b['fields'] = [f for f in _stage_b['fields'] if f['offset']!=8] + [
    dict(name='ring_position',offset=8,type='uint32',ownership='constructor0;1EDD50 starts ringcopy here and wraps byrequested_size',evidence=_ring_evidence)]


_stage_b['selected_empty_storage'] = {'vector_offsets': [32, 80],
 'classification': 'Constructed empty headers and freed by destructor; no populated elements in '
                   'verified1E8A60/73E890/1EA250/1EDD50/1ED950 chain.',
 'trailing_range': [104, 120],
 'trailing_classification': 'Constructor writes zero to104..119; no selected processing reads observed. '
                            'Preserve as unaccessed initialized storage, not invented pointers/padding.',
 'evidence': ['captures/model-inventory-20261023/functions/0x1401e8a60.json',
              'captures/model-inventory-20261023/functions/0x14073e890.json',
              'captures/model-inventory-20261023/functions/0x1401ea250.json',
              'captures/model-inventory-20261023/functions/0x1401edd50.json',
              'captures/model-inventory-20261023/functions/0x1401ed950.json']}

_stage_b['unresolved'] = []

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'owned_vector_0x280',
  'offset': 640,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers '
               'in1EA250;1ED680 frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ed680.json'],
  'access_sites': ['0x1401ea36e', '0x1401ea387', '0x1401ea39f']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'owned_vector_0x298',
  'offset': 664,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers '
               'in1EA250;1ED680 frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ed680.json'],
  'access_sites': ['0x1401ea2e4', '0x1401ea2ff', '0x1401ea302']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'owned_vector_0x3b0',
  'offset': 944,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers '
               'in1EA250;1ED680 frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ed680.json'],
  'access_sites': ['0x1401ea7b6', '0x1401ea7d2', '0x1401ea7d5']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'owned_vector_0x25c50',
  'offset': 154704,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers '
               'in1EA250;1ED680 frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ed680.json'],
  'access_sites': ['0x1401ea9d9', '0x1401ea9f5', '0x1401ea9f8']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'owned_vector_0x73b18',
  'offset': 473880,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers '
               'in1EA250;1ED680 frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ed680.json'],
  'access_sites': ['0x1401ead31', '0x1401ead4d', '0x1401ead50']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'owned_vector_0x73c30',
  'offset': 474160,
  'type': 'native24B vector<float32> header',
  'element_bytes': 4,
  'ownership': 'owns backing allocation; logical length4*processingcount; float scalar/SIMD consumers '
               'in1EA250;1ED680 frees',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ed680.json'],
  'access_sites': ['0x1401eadaf', '0x1401eadc3', '0x1401eadc6']}])

_by_id['AudioRenderProcessor']['unresolved'] = ['Embedded flat-state and bulk DSP-state logical members still require complete selected-consumer field inventory; six owned vectors are float32 and ownership is established.']

# Transport continuation after the independently reviewed DSP amendment batch.
MODELS.extend([
    _model('NativeAudioRenderedResult',dict(size_bytes=368,
        allocation_evidence=_NEW+'0x140b463c0.json'),[
        _field('samples',0,'AudioSampleBuffer','embedded296B samplebuffer; selected caller moves storage into400B entry',_NEW+'0x140b463c0.json'),
        _field('values',296,'native24B vector<4-byte POD> header','owns backing;7035C0 cleanup',_NEW+'0x140b4aea0.json'),
        _field('events',320,'JuceArrayHeader<AudioRenderEvent>','owns16B eventrecords, no elementowner',_NEW+'0x140b53360.json'),
        _field('labels',336,'JuceArrayHeader<NativeAudioRenderedLabel>','owns16B records withString at8',_NEW+'0x140729680.json'),
        _field('metadata',352,'AudioRenderMetadata*','optionalowned56B value;B4AEA0 destroyscontents thenallocation',_NEW+'0x140b4aea0.json'),
        _field('initial_storage360',360,'uint8[8]','constructorzero; no selected scalar or pointer meaning asserted',_NEW+'0x140b463c0.json'),
    ], [('AudioSampleBuffer','embedded at0; storage owner moves toentry',_NEW+'0x140b53360.json'),
        ('AudioRenderEvent','owns16B eventarray320',_NEW+'0x140b53360.json'),
        ('NativeAudioRenderedLabel','owns16B labelarray336',_NEW+'0x140729680.json'),
        ('AudioRenderMetadata','owns optionalvalue352',_NEW+'0x140b4aea0.json')],
        ('B463C0 allocates368B and initializes every ownerempty before dynamicbackend fillsresult',
         'Returned rawpointer owner held by B53360; sample storage is moved, events/metadata copied',
         'B4AEA0 destroys/freesmetadata, releaseslabelStrings andlabelbacking, freeseventbacking, valuesvectorbacking andsamplestorage;caller frees368B allocation',
         'Producer consumes/cleans result'),[_NEW+'0x140b463c0.json',_NEW+'0x140b4aea0.json',_NEW+'0x140b53360.json',_NEW+'0x140729680.json']),
    _model('NativeAudioRenderedLabel',dict(size_bytes=16,
        applicability='result336 owningarray; selected cleanup readsString8 only'),[
        _field('prefix_storage',0,'uint8[8]','unconsumed prefix; no scalar subdivision asserted',_NEW+'0x140729680.json'),
        _field('text',8,'JuceString','owned retainedString; cleanup releases textheaderref',_NEW+'0x140729680.json'),
    ],[('JuceString','owned text at8',_NEW+'0x140729680.json')],
        ('Dynamicbackend fills16B resultarray records','owning arrayelement',
         '729680 iterates16B and releasesString8,clearscount;parent freesbacking',
         'Rendered result disposal'),[_NEW+'0x140729680.json']),
    _model('NativeAudioBackendReadView',dict(minimum_access_bytes=544,
        applicability='borrowed dynamicbackend ABI read byB463C0; concrete allocation/derived fields notasserted'),[
        _field('vtable',0,'native backend table*','slot4 fills caller-owned368B result',_NEW+'0x140b463c0.json'),
        _field('wait_interval',88,'int32 milliseconds','used as eventwait timeout',_NEW+'0x140b463c0.json'),
        _field('lock',96,'NativeCriticalSection','guards blockread-state lookup/counters',_NEW+'0x140b463c0.json'),
        _field('read_ready',192,'NativeWaitableEvent','wait/signal event usedwhile pendingblock flagtrue',_NEW+'0x140b463c0.json'),
        _field('readers_changed',360,'NativeWaitableEvent','signalled when selectedblock active-readers reaches0',_NEW+'0x140b463c0.json'),
        _field('blocks',528,'JuceArrayHeader<NativeAudioBlockReadState*>','borrowed readiness-indexed state underlock96; selectedreader doesnot allocate/delete entries',_NEW+'0x140b463c0.json'),
    ], [('NativeWaitableEvent','selected synchronization values192/360',_NEW+'0x140b463c0.json'),
        ('NativeAudioBlockReadState','borrows indexed statepointer',_NEW+'0x140b463c0.json'),
        ('NativeAudioRenderedResult','virtualslot4 fills preallocatedresult',_NEW+'0x140b463c0.json')],
        ('Externally selected dynamic implementation; allocation notclaimed',
         'NativeAudioSelectedResult strongpair holds actualbackend lifetime;thisview isborrowed',
         'Actualbackend release follows its sharedcontrol virtualcontract; no selected field owner transfer',
         'Actualbackend laststrongrelease'),[_NEW+'0x140b463c0.json']),
    _model('NativeAudioBlockReadState',dict(minimum_access_bytes=5,
        applicability='borrowed counter/pending prefix accessed byB463C0; sizeof/allocation notasserted'),[
        _field('active_readers',0,'int32','increment/decrement underbackend.lock96; zero signalsbackend events',_NEW+'0x140b463c0.json'),
        _field('pending',4,'uint8 boolean','reader waitswhile nonzero',_NEW+'0x140b463c0.json'),
    ],[],('Externalbackend constructs state','borrowed underbackendlock',
        'Selected reader doesnot releaseallocation','backend managedlifetime'),[_NEW+'0x140b463c0.json']),
])
_by_id = {m['id']:m for m in MODELS}
_by_id['NativeAudioRenderedLabel']['limitations'] = ['Prefix0..7 is not read by selected cleanup; dynamic producer payload meaning is notclaimed.']
_by_id['NativeAudioBackendReadView']['limitations'] = ['This is the selected borrowed access contract, not a complete concrete backend class or owner reconstruction. No dormant backend production branch expanded.']
_by_id['AudioRenderEntry']['relationships'].append(dict(target='NativeAudioRenderedResult',relation='moves samples andcopies events/metadata fromowned368B temporary',evidence=[_NEW+'0x140b53360.json',_NEW+'0x140b4aea0.json']))
_by_id['NativeAudioSelectedResult']['relationships'].append(dict(target='NativeAudioBackendReadView',relation='strongpairpayload consumed byB463C0 borrowedread ABI',evidence=[_NEW+'0x140b53360.json',_NEW+'0x140b463c0.json']))
_worker = _by_id['NativeAudioWorker']
_worker['evidence'].append(_NEW+'0x140f07790.json')
_worker['native_protocol'] = dict(
    dispatch='F07790 selects earliestdeadline underlistlock584, acquirescallbacklock536 and rechecks selection, stores borrowedcurrent648, releaseslistlock beforeclient slot1 callback',
    completion='underlistlock, negativecallback result removes borrowedclient; nonnegative result updatesdeadline8; current648 thenNULL; callbacklock released last',
    shutdown='checks inherited exitbyte493;idlewait event312 delay<=500ms; callbackduration hasno imposed bound',
    evidence=[_NEW+'0x140f07790.json',_NEW+'0x140f43ba0.json',_NEW+'0x140f43c60.json'])
_worker['unresolved'] = []
_event = _by_id['NativeWaitableEvent']
_event['evidence'].append(_NEW+'0x140f3aee0.json')
_event['native_protocol'] = dict(
    wait='F3AEE0 locks mutex8, tests triggered160, negative timeout waits oncondition88 untiltriggered; nonnegative timeout8073C0 returnsfalse ontimeout',
    success='manual_reset0 determines whether successful wait clears triggered160;unlockmutex before returning boolean',
    evidence=[_NEW+'0x140f3aee0.json',_NEW+'0x140f3ae70.json'])
_event['unresolved'] = []
_event['limitations'] = ['Exact linked STL implementation of opaque mutex/condition storage and unselected standalone reset entry ABI are not asserted. Selected wait/signal member boundaries and ownership are established.']
_sync = _by_id['NativeSynchronousAudioSource']
_sync['fields'] = [dict(f,name='suppressed_tracks',type='JuceArrayHeader<uint32 track_index>',ownership='owns4B trackindices;B50EF0 rebuilds, B516D0 compares against entry.track_index0') if f['offset']==951224 else f for f in _sync['fields']]
_sync['evidence'] += [_NEW+'0x140b516d0.json',_NEW+'0x140b50ef0.json']
_sync['native_protocol'] = dict(
    suppression='B50EF0 rebuilds4B trackindex array from selected external descriptor-record predicate; no runtime availability inquiry or inventory claim',
    render='B516D0 matches eachentry.track_index against suppressionarray;matched entry samples cleared/is_clear1 beforepool mixing; embeddedsource render then adds remainingaudio',
    evidence=[_NEW+'0x140b50ef0.json',_NEW+'0x140b516d0.json'])
_sync['unresolved'] = []
_sync['limitations'] = ['External descriptor predicate meaning and unconsumed sourceprefix flags remain unspecified; no backend/availability production branch expanded.']
MODELS.extend([
    _model('NativeAudioFormatInterface',dict(minimum_access_bytes=8,
        applicability='borrowed dynamic format receiver selected byEC5E10'),[
        _field('vtable',0,'native format table*','selectedslot2 pathpredicate andslot10 readerfactory',_NEW+'0x140ec5e10.json'),
    ],[('NativeFileInputStream','factoryslot10 receives relinquishedstream andownershipflag1',_NEW+'0x140ec5e10.json')],
        ('Externalregistry supplies concreteformat','borrowed duringformat selection',
         'No format release in selectedconsumer; streamcleanup delegatedto selectedfactory aftertransfer',
         'Externalregistry lifetime'),[_NEW+'0x140ec5e10.json'],kind='borrowed_polymorphic_interface'),
    _model('NativeAudioFormatReaderReadView',dict(minimum_access_bytes=32,
        applicability='dynamic codec reader selectedbase accesses; concrete class/sizeof notasserted'),[
        _field('vtable',0,'native reader table*','selectedvirtualslot0 deletingdestructor usedbyowningwrapper',_NEW+'0x1407ca5a0.json'),
        _field('sample_rate',8,'double','B3E630 passes totransport configuration',_NEW+'0x140b3e630.json'),
        _field('length',24,'int64 samples','EC47E0 lengthgetter;EC4600 clips/modulos sourceposition',_NEW+'0x140ec47e0.json'),
    ],[],('Selectedformat factory returns reader','wrapper ownswhen own_reader16!=0',
        '7CA5A0 dispatches virtualdeletingdestructor whenowned; concretecodec release staysdynamic',
        'Lastowningwrapper disposal'),[_NEW+'0x1407ca5a0.json',_NEW+'0x140b3e630.json',_NEW+'0x140ec4600.json',_NEW+'0x140ec47e0.json'],
        ['Selected generic readhelperEC58E0 remains to inventory its actualreaderfield accesses; no codecimplementation expansion required.'],kind='borrowed_native_layout_view'),
])
_by_id = {m['id']:m for m in MODELS}
_reader = _by_id['AudioReaderWrapper']
_reader['fields'] = [dict(f,type='NativeAudioFormatReaderReadView*') if f['offset']==8 else
                     dict(f,type='int64 samples',ownership='EC47D0 stores;EC47A0 reads/modulos lengthwhenlooping;EC4600 advances') if f['offset']==24 else
                     dict(f,name='looping',type='uint8 boolean',ownership='constructor0;7CA450 returnsbyte;render/getposition modulo reader.length whennonzero') if f['offset']==32 else f for f in _reader['fields']]
_reader['relationships'] += [dict(target='NativeAudioFormatReaderReadView',relation='owned/borrowedreader8 accordingtoflag16',evidence=[_NEW+'0x1407ca5a0.json',_NEW+'0x140ec4600.json']),
    dict(target='AudioSourceChannelInfo',relation='render borrows16B descriptor andfillsrequestedfloat samples',evidence=[_NEW+'0x140ec4600.json'])]
_reader['evidence'] += [_NEW+'0x140ec4790.json',_NEW+'0x140ec4780.json',_NEW+'0x140ec4600.json',_NEW+'0x140ec47d0.json',_NEW+'0x140ec47a0.json',_NEW+'0x140ec47e0.json',_NEW+'0x1407ca450.json']
_reader['native_protocol'] = dict(
    selected_slots='prepare1/release2 no-op; render3=EC4600; setposition4=EC47D0; getposition5=EC47A0; length6=EC47E0; looping7=7CA450',
    render='EC4600 clips reads toreader.length24, callsEC58E0 for genericread, loopswhenflag32; otherwise zero-fills beyondEOF andadvancesposition24',
    evidence=[_NEW+'0x140ec4600.json',_NEW+'0x140ec47d0.json',_NEW+'0x140ec47a0.json',_NEW+'0x140ec47e0.json',_NEW+'0x1407ca450.json'])
_registry = _by_id['AudioFormatRegistry']
_registry['kind'] = 'borrowed_registry_layout_view'
_registry['native_identity'] = dict(minimum_access_bytes=16,
    applicability='EC5E10 borrowed registry accesscontract; concrete registryallocation/registration state notasserted')
_registry['fields'][0]['type'] = 'NativeAudioFormatInterface**'
_registry['fields'][0]['ownership'] = 'borrowed array ofborrowedformat receivers duringselection; no format orbacking owner transfer'
_registry['relationships'] += [dict(target='NativeAudioFormatInterface',relation='iterates count12 andselectedvirtualslots2/10',evidence=[_NEW+'0x140ec5e10.json']),
    dict(target='NativeAudioFormatReaderReadView',relation='returns selectedformat factory ownedreaderpointer',evidence=[_NEW+'0x140ec5e10.json'])]
_registry['lifetime']['construct'] = 'Externally provided registry; selectedmethod reads existingarray/count only'
_registry['lifetime']['release'] = 'No registry/format release in selectedconsumer; factory consumes relinquished inputstream withownershipflag1 and returnsreader'
_registry['unresolved'] = []
_registry['limitations'] = ['Concrete codec classes and registryconstruction/registration are external to selectedborrowed layout. No fullcodec/allocation ownership reconstruction asserted.']
_sample = _by_id['SamplePositionInterface']
_sample['native_identity'] = dict(size_bytes=24,vtable='0x14158F778',allocation_evidence=_NEW+'0x140ab7720.json')
_sample['fields'] = [dict(f,type='atomic int64 samples',ownership='ownedlocalcounter16; getreturnsint64, setexchanges, EOF addsframes') if f['offset']==16 else f for f in _sample['fields']]
_sample['relationships'] += [dict(target='NativeAudioSourceInterface',relation='borrows source8; deletingadapter doesnot delete source',evidence=[_NEW+'0x140ab7720.json',_NEW+'0x1407100c0.json']),
    dict(target='AudioSourceChannelInfo',relation='slot3 borrows16B outputdescriptor',evidence=[_NEW+'0x140ab70e0.json'])]
_sample['evidence'] += [_NEW+'0x140ab7720.json',_NEW+'0x1407100c0.json',_NEW+'0x140ab71c0.json',_NEW+'0x140ab71a0.json',_NEW+'0x140ab70e0.json',_NEW+'0x140ab7210.json',_NEW+'0x140ab7200.json',_NEW+'0x140ab71e0.json']
_sample['native_protocol'] = dict(
    selected_slots='slot0 baredelete7100C0; prepare1 tailforwards source.framesEDX/rateXMM2;release2 forwards source.slot2;render3=AB70E0;set4=AB7210;get5=AB7200;length6=AB71E0',
    render='While source.position<source.length, synchronizes sourceposition tolocal16, invokes source.render, exchangeslocalposition fromsource; afterEOF clearsoutput andaddsframecount tolocal16',
    position='AB7210 forwardsint64RDX tosource.slot4 beforeexchanginglocal16; AB7200 returnslocalint64; ownlength slot6 constant0x0FFFFFFFFFFFFFFF',
    evidence=[_NEW+'0x140ab71c0.json',_NEW+'0x140ab71a0.json',_NEW+'0x140ab70e0.json',_NEW+'0x140ab7210.json',_NEW+'0x140ab7200.json',_NEW+'0x140ab71e0.json'])
_sample['lifetime']['construct'] = 'AB7720 allocates24B,sets table/source8/position16=0 underPlaybackcontrol spin188'
_sample['lifetime']['release'] = '7100C0 flags1 freesadapter only; borrowedsource lifetimeowned byNativeAudioSession'
_sample['unresolved'] = []
_sample['limitations'] = ['Selected fixedvirtual slots and dataowners are established; no standalone hostcall or global concurrency guarantee implied.']
_doc = _by_id['Document']
_doc['kind'] = 'selected_host_owner_layout_view'
_doc['native_identity'] = dict(minimum_access_bytes=10016,vtable='0x14158D628',
    applicability='borrowed GUI-host document selectedfields/owners; applicationallocation andunconsumed UIstate outside thisview')
_doc['evidence'].append(_NEW+'0x140a87a10.json')
_doc['unresolved'] = []
_doc['limitations'] = ['SelectedProject/UndoManager/Playback/AudioSession ownership ismodeled. FullDocument sizeof andother embeddedUI objects are notrequired orasserted bythisborrowed selectedcontract.']
_stream = _by_id['AudioOutputStream']
_stream['native_identity'] = dict(size_bytes=951680,vtable='0x141595D00',
    allocation_evidence=_NEW+'0x140b5e640.json')
_stream['fields'] = [f for f in _stream['fields'] if f['name'] not in ('queueA_head','queueA_tail','queueB_head','queueB_tail','reset_token')] + [
    _field('state104',104,'int32','render/seek clear0;logical meaning beyondselected resets unspecified',_NEW+'0x140b52770.json'),
    _field('underrun_frames',108,'int32 frames','accumulates missingframes; optionalcatchup advancesposition andconsumes skippedblocks',_NEW+'0x140b52770.json'),
]
_stream['fields'] = [dict(f,name='render_seek_lock',type='atomic int32 spinlock',ownership='B52770/B52DD0 CAS0->1,exchange0;distinct producerlock116') if f['offset']==120 else
                     dict(f,name='direct_processing',type='uint8 boolean',ownership='B52770 nonzero selectsdirectpoolprocessing instead ofreadyqueue') if f['offset']==45 else f for f in _stream['fields']]
_stream['evidence'] += [_NEW+'0x140b52770.json',_NEW+'0x140b52dd0.json',_NEW+'0x140b52ea0.json']
_stream['native_protocol'] = dict(
    locks='render/seek spin120 surrounds normalrender/seek; producer/drain spin116 serializes publish/drain, seek takes120 thencallsdrain116',
    queued_render='B52770 peeksreadyqueue128, renders400Bentry packet, atblockboundary pops through7469A0 then enqueuesretired208 through746D60; workerB52290 destroysretiredpackets',
    seek='B52DD0 forwards embeddedsource/metronome seeks, gatesactive80, exchangesposition88/blockindex96, drainsqueues, restoresgate, clearsDWORDs104/108',
    destruction='B52EA0 unregisters secondaryworkerclient48, deactivates80/drainsqueues, destroysbeatvector/TimeAxis/source-records/buffers/pools, frees eachringnode.originalallocation, cancels/releases asyncmessage72',
    evidence=[_NEW+'0x140b52770.json',_NEW+'0x140b52dd0.json',_NEW+'0x140b52ea0.json',_NEW+'0x140b52290.json'])
_stream['unresolved'] = ['Queuepeek746A40/pop7469A0 exact return/ownership contract still requireshelperbodies; retirementcaller andinlinequeue fields are identified.']
_stream['limitations'] += ['Retiredqueue enqueue return is ignored inB52770; no allocation-failure cleanup guarantee inferred. Underrunskip advances readindices without visible perpacket release inthisbody; helper review required before claiming every ownerbranch.']


# Complete selected DSP scalar and inline-ring consumer inventory.

_merge_dsp_fields('AudioProcessorStageA', [{'name': 'processing_flag',
  'offset': 28,
  'type': 'uint8',
  'ownership': 'copied into each inline block flag23396; constructor1',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401d8ed0.json',
               'captures/model-inventory-20261023/functions/0x1401da620.json']},
 {'name': 'setup_parameters',
  'offset': 252,
  'type': 'float32[3]',
  'ownership': 'scalar float inputs to recovered switch cases; independent from parameters264',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
               'captures/model-inventory-20261023/functions/0x1401d8ed0.json']},
 {'name': 'parameter_table',
  'offset': 276,
  'type': 'float32[6][4]',
  'ownership': 'six inline16B constant records; selected processing loads/adds indexedvectors',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401d8ed0.json',
               'captures/model-inventory-20261023/functions/0x1401da620.json']},
 {'name': 'output_scale',
  'offset': 440,
  'type': 'float32[3]',
  'ownership': 'target/current/maximum-step interpolation controls; current resets sentinel',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401da620.json',
               'captures/model-inventory-20261023/functions/0x1401d9de0.json']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'input_scale',
  'offset': 104,
  'type': 'float32[3]',
  'ownership': 'target/current/step;1EB570 receiverprocessor+24 accessesrelative80/84/88',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 {'name': 'input_parameters',
  'offset': 116,
  'type': 'float32[3]',
  'ownership': 'three-coordinate difference inputs;1EB570 receiver+24 accessesrelative92/96/100',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json',
               'captures/model-inventory-20261023/functions/0x1401e8ec0.json']},
 {'name': 'input_parameters_dirty',
  'offset': 128,
  'type': 'uint8',
  'ownership': '1EB570 tests/clears relative104; constructor/setup sets1',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401eb570.json',
               'captures/model-inventory-20261023/functions/0x1401e8ec0.json']},
 {'name': 'blend_688',
  'offset': 688,
  'type': 'float32[3]',
  'ownership': 'target/current/maximum-step controls read/written by scalar interpolation; current sentinel '
               'reset onclear',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 {'name': 'blend_968',
  'offset': 968,
  'type': 'float32[3]',
  'ownership': 'target/current/maximum-step controls read/written by scalar interpolation; current sentinel '
               'reset onclear',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 {'name': 'blend_473904',
  'offset': 473904,
  'type': 'float32[3]',
  'ownership': 'target/current/maximum-step controls read/written by scalar interpolation; current sentinel '
               'reset onclear',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 {'name': 'blend_474184',
  'offset': 474184,
  'type': 'float32[3]',
  'ownership': 'target/current/maximum-step controls read/written by scalar interpolation; current sentinel '
               'reset onclear',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 {'name': 'blend_input_0',
  'offset': 154728,
  'type': 'float32',
  'ownership': 'multiplied by blendinput1 to produce blend154736target',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json']},
 {'name': 'blend_input_1',
  'offset': 154732,
  'type': 'float32',
  'ownership': 'multiplied by blendinput0; no algorithm-friendly name inferred',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json']},
 {'name': 'blend_154736',
  'offset': 154736,
  'type': 'float32[3]',
  'ownership': 'derived target/current/maximum-step controls;154736=154728*154732',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json']},
 {'name': 'output_control_0',
  'offset': 474272,
  'type': 'float32[3]',
  'ownership': 'target/current/maximum-step output controls; scalarfloat arithmetic',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ea190.json',
               'captures/model-inventory-20261023/functions/0x1401ea1f0.json']},
 {'name': 'output_control_1',
  'offset': 474284,
  'type': 'float32[3]',
  'ownership': 'secondtarget/current/maximum-step output controls',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ea250.json',
               'captures/model-inventory-20261023/functions/0x1401ea190.json',
               'captures/model-inventory-20261023/functions/0x1401ea1f0.json']}])

_merge_dsp_fields('AudioProcessorStageA', [{'name': 'vptr',
  'offset': 0,
  'type': 'table14122B708*',
  'ownership': 'static operation table',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401d8ed0.json']},
 {'name': 'tag',
  'offset': 8,
  'type': 'int32',
  'ownership': 'constructor -268435456; semantic role unassigned',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401d8ed0.json']},
 {'name': 'raw_state32',
  'offset': 32,
  'type': 'uint32',
  'ownership': 'constructor1; no selected read observed',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401d8ed0.json']}])

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'vptr',
  'offset': 0,
  'type': 'table14122C088*',
  'ownership': 'static primary operation table',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401e85d0.json']},
 {'name': 'secondary_tag',
  'offset': 32,
  'type': 'int32',
  'ownership': 'constructor -268435456; secondaryinterface24 tag',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401e85d0.json']}])

_merge_dsp_fields('AudioProcessorStageC', [{'name': 'vptr',
  'offset': 0,
  'type': 'table14122BE68*',
  'ownership': 'static operation table',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401dee70.json']}])

MODELS.append({'id': 'AudioProcessorFlatStateA',
 'kind': 'embedded_value',
 'native_identity': '153720B inline state consumed by selected processing',
 'fields': [{'name': 'owns_allocation',
             'offset': 0,
             'type': 'uint8',
             'ownership': 'embedded0; containing handle cleanup testsflag',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401e85d0.json']},
            {'name': 'sample_rate',
             'offset': 4,
             'type': 'uint32',
             'ownership': '48000constructor; used inactualpow/timeconstant calculation',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'four_lane_ring_state',
             'offset': 16,
             'type': 'AudioProcessorFourLaneRingState',
             'ownership': 'inline153648B; helper1DE320',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'time_parameter',
             'offset': 153664,
             'type': 'float64',
             'ownership': 'actualMULSD with samplerate before reciprocal/exponent computation; '
                          'omittedbypseudocode',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'decay',
             'offset': 153672,
             'type': 'float64',
             'ownership': 'lazycomputedboundeddecay; sentinel-6666666.5',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'energy_state',
             'offset': 153680,
             'type': 'float64',
             'ownership': 'double recurrence from maximum squaredfourlane input',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'target_level',
             'offset': 153688,
             'type': 'float32',
             'ownership': 'computed targetfloat level',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'current_level',
             'offset': 153692,
             'type': 'float32',
             'ownership': 'smoothedlevel, scalarfloatgain appliedtooutput',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'shape_parameters',
             'offset': 153696,
             'type': 'float32[3]',
             'ownership': 'SUBSS/DIVSS andpiecewise float arithmetic; pseudocodeomitsarguments',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']},
            {'name': 'time_parameters',
             'offset': 153708,
             'type': 'float32[2]',
             'ownership': 'SETNB produces0/1 index; actualMOVSS indexedfieldread',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']}],
 'relationships': [{'target': 'AudioProcessorFourLaneRingState',
                    'relation': 'embedded at16',
                    'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json']}],
 'lifetime': {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in '
                           'evidence',
              'retain': 'Allstateinline; no nestedheap owner inselectedpaths.',
              'release': 'containing processor disposal; no nested allocation owner in this inline state',
              'invalidation': 'containing processor disposal or reset',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json',
                           'captures/model-inventory-20261023/functions/0x1401e85d0.json',
                           'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json',
              'captures/model-inventory-20261023/functions/0x1401e85d0.json',
              'captures/model-inventory-20261023/functions/0x1401e8bc0.json'],
 'unresolved': [],
 'storage_extent_bytes': 153720,
 'limitations': ['Bytes8..15 and153716..153719 have no selectedmember access.'],
 'minimum_access_bytes': 153716})

MODELS.append({'id': 'AudioProcessorBulkStateB',
 'kind': 'embedded_value',
 'native_identity': '319124B inline state consumed by selected processing',
 'fields': [{'name': 'vptr',
             'offset': 0,
             'type': 'table14122C3B8*',
             'ownership': 'static',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401e85d0.json']},
            {'name': 'owns_allocation',
             'offset': 8,
             'type': 'uint8',
             'ownership': 'embedded0; containing handle cleanup tests thisflag',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401e85d0.json']},
            {'name': 'parameters',
             'offset': 16,
             'type': 'float32[6]',
             'ownership': 'scalarconfiguration inputs consumed byfloat/double arithmetic; no '
                          'friendlyalgorithm names',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'current_parameters',
             'offset': 40,
             'type': 'float32[3]',
             'ownership': 'per-block floatinterpolation state; firstfloat sentinel',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'coefficient_dirty',
             'offset': 52,
             'type': 'uint8',
             'ownership': 'setupbranch1 rebuilds8coefficient records thenclearsflag',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'parameters_dirty',
             'offset': 53,
             'type': 'uint8',
             'ownership': 'setupbranch1 rebuilds currentparameters thenclearsflag',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'stereo_ring_state',
             'offset': 56,
             'type': 'AudioProcessorStereoRingState',
             'ownership': 'inline38440B, ownsnoallocation; helper1EDA70',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'coefficient_records',
             'offset': 74716,
             'type': 'float32[8][6]',
             'ownership': '8inline24Brecords: first2floatshistory, remaining4floatcoefficients; no '
                          'ownedpointers',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_0',
             'offset': 38496,
             'type': 'uint32',
             'ownership': 'increments/wraps at977',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_0',
             'offset': 38500,
             'type': 'float32[977]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_1',
             'offset': 42408,
             'type': 'uint32',
             'ownership': 'increments/wraps at1172',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_1',
             'offset': 42412,
             'type': 'float32[1172]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_2',
             'offset': 47100,
             'type': 'uint32',
             'ownership': 'increments/wraps at1517',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_2',
             'offset': 47104,
             'type': 'float32[1517]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_3',
             'offset': 53172,
             'type': 'uint32',
             'ownership': 'increments/wraps at1312',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_3',
             'offset': 53176,
             'type': 'float32[1312]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_4',
             'offset': 58424,
             'type': 'uint32',
             'ownership': 'increments/wraps at1099',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_4',
             'offset': 58428,
             'type': 'float32[1099]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_5',
             'offset': 62824,
             'type': 'uint32',
             'ownership': 'increments/wraps at1406',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_5',
             'offset': 62828,
             'type': 'float32[1406]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_6',
             'offset': 68452,
             'type': 'uint32',
             'ownership': 'increments/wraps at646',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_6',
             'offset': 68456,
             'type': 'float32[646]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_cursor_7',
             'offset': 71040,
             'type': 'uint32',
             'ownership': 'increments/wraps at918',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'small_samples_7',
             'offset': 71044,
             'type': 'float32[918]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_0',
             'offset': 74908,
             'type': 'uint32',
             'ownership': 'increments/wraps at6373',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_0',
             'offset': 74912,
             'type': 'float32[6373]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_1',
             'offset': 100404,
             'type': 'uint32',
             'ownership': 'increments/wraps at8927',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_1',
             'offset': 100408,
             'type': 'float32[8927]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_2',
             'offset': 136116,
             'type': 'uint32',
             'ownership': 'increments/wraps at4619',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_2',
             'offset': 136120,
             'type': 'float32[4619]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_3',
             'offset': 154596,
             'type': 'uint32',
             'ownership': 'increments/wraps at11019',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_3',
             'offset': 154600,
             'type': 'float32[11019]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_4',
             'offset': 198676,
             'type': 'uint32',
             'ownership': 'increments/wraps at7287',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_4',
             'offset': 198680,
             'type': 'float32[7287]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_5',
             'offset': 227828,
             'type': 'uint32',
             'ownership': 'increments/wraps at7825',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_5',
             'offset': 227832,
             'type': 'float32[7825]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_6',
             'offset': 259132,
             'type': 'uint32',
             'ownership': 'increments/wraps at5354',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_6',
             'offset': 259136,
             'type': 'float32[5354]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_cursor_7',
             'offset': 280552,
             'type': 'uint32',
             'ownership': 'increments/wraps at9642',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']},
            {'name': 'large_samples_7',
             'offset': 280556,
             'type': 'float32[9642]',
             'ownership': 'inlinefloat read/write arithmetic; capacity provedbywrap andnextfieldboundary',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']}],
 'relationships': [{'target': 'AudioProcessorStereoRingState',
                    'relation': 'embedded at56',
                    'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json']}],
 'lifetime': {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in '
                           'evidence',
              'retain': 'Allstate/ringsinline; no nestedheap allocation/free '
                        'inselectedconstructor/reset/processing.',
              'release': 'containing processor disposal; no nested allocation owner in this inline state',
              'invalidation': 'containing processor disposal or reset',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json',
                           'captures/model-inventory-20261023/functions/0x1401e8bc0.json',
                           'captures/model-inventory-20261023/functions/0x1401e85d0.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json',
              'captures/model-inventory-20261023/functions/0x1401e8bc0.json',
              'captures/model-inventory-20261023/functions/0x1401e85d0.json'],
 'unresolved': [],
 'storage_extent_bytes': 319124,
 'limitations': ['Bytes9..15 and54..55 have no selected member access.',
                 'End319124 mapsprocessor473876; nextvectorstarts473880, leaving4B parentgap.']})

MODELS.append({'id': 'AudioProcessorOutputState',
 'kind': 'embedded_value',
 'native_identity': '76B inline state consumed by selected processing',
 'fields': [{'name': 'owns_allocation',
             'offset': 0,
             'type': 'uint8',
             'ownership': 'embedded0; handlecleanup testsflag',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json']},
            {'name': 'target_coefficients',
             'offset': 8,
             'type': 'float32[8]',
             'ownership': 'two4-lane outputtargetcoefficient vectors',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json']},
            {'name': 'current_coefficients',
             'offset': 40,
             'type': 'float32[8]',
             'ownership': 'incremented floatcoefficients; sentinelfirstfloat',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json']},
            {'name': 'dirty',
             'offset': 72,
             'type': 'uint8',
             'ownership': 'rebuild/initialize transition thenclear',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json']}],
 'relationships': [],
 'lifetime': {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in '
                           'evidence',
              'retain': 'Inline two-output projection state; no heap owner.',
              'release': 'containing processor disposal; no nested allocation owner in this inline state',
              'invalidation': 'containing processor disposal or reset',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json',
                           'captures/model-inventory-20261023/functions/0x1401e85d0.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json',
              'captures/model-inventory-20261023/functions/0x1401e85d0.json'],
 'unresolved': [],
 'storage_extent_bytes': 76,
 'limitations': ['Selectedprocessing uses0/8..71/72; constructorinitializesDWORD4 but no selectedread; '
                 'bytes73..75 unaccessed.']})

MODELS.append({'id': 'AudioProcessorFourLaneRingState',
 'kind': 'embedded_value',
 'native_identity': '153648B inline state consumed by selected processing',
 'fields': [{'name': 'cursor',
             'offset': 0,
             'type': 'uint32',
             'ownership': 'increments/wraps at9601',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']},
            {'name': 'target',
             'offset': 8,
             'type': 'float64',
             'ownership': 'desired ringposition',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']},
            {'name': 'current',
             'offset': 16,
             'type': 'float64',
             'ownership': 'interpolated position; sentinel-6.66e68',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']},
            {'name': 'step',
             'offset': 24,
             'type': 'float64',
             'ownership': 'maximum-position interpolation step',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']},
            {'name': 'samples',
             'offset': 32,
             'type': 'float32[9601][4]',
             'ownership': 'inlinefixedcapacity ring; typedfloat read/write/interpolation',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']}],
 'relationships': [],
 'lifetime': {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in '
                           'evidence',
              'retain': 'Inline ring storage only; no heap owner.',
              'release': 'containing processor disposal; no nested allocation owner in this inline state',
              'invalidation': 'containing processor disposal or reset',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401de320.json'],
 'unresolved': [],
 'storage_extent_bytes': 153648,
 'limitations': ['Bytes4..7 unaccessed inselected constructor/reset/processing; no padding meaning '
                 'inferred.']})

MODELS.append({'id': 'AudioProcessorStereoRingState',
 'kind': 'embedded_value',
 'native_identity': '38440B inline state consumed by selected processing',
 'fields': [{'name': 'cursor',
             'offset': 0,
             'type': 'uint32',
             'ownership': 'increments/wraps at4801',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']},
            {'name': 'target',
             'offset': 8,
             'type': 'float64',
             'ownership': 'desired ringposition',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']},
            {'name': 'current',
             'offset': 16,
             'type': 'float64',
             'ownership': 'interpolated position; sentinel-6.66e68',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']},
            {'name': 'step',
             'offset': 24,
             'type': 'float64',
             'ownership': 'maximum-position interpolation step',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']},
            {'name': 'samples',
             'offset': 32,
             'type': 'float32[4801][2]',
             'ownership': 'inlinefixedcapacity ring; typedfloat read/write/interpolation',
             'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']}],
 'relationships': [],
 'lifetime': {'construct': 'containing1E85D0 initializes storage; selected processing/reset functions in '
                           'evidence',
              'retain': 'Inline ring storage only; no heap owner.',
              'release': 'containing processor disposal; no nested allocation owner in this inline state',
              'invalidation': 'containing processor disposal or reset',
              'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json']},
 'evidence': ['captures/model-inventory-20261023/functions/0x1401eda70.json'],
 'unresolved': [],
 'storage_extent_bytes': 38440,
 'limitations': ['Bytes4..7 unaccessed inselected constructor/reset/processing; no padding meaning '
                 'inferred.']})

_by_id = {m['id']: m for m in MODELS}

_processor = _by_id['AudioRenderProcessor']

_processor['fields'] = [f for f in _processor['fields'] if f['name'] not in ['zeroed_state_A', 'zeroed_state_B', 'embedded_interface_25C80']]

_processor['relationships'].append({'target': 'AudioProcessorFlatStateA',
 'relation': 'inline at984',
 'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json',
              'captures/model-inventory-20261023/functions/0x1401e85d0.json',
              'captures/model-inventory-20261023/functions/0x1401e8bc0.json']})

_processor['relationships'].append({'target': 'AudioProcessorBulkStateB',
 'relation': 'inline at154752',
 'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json',
              'captures/model-inventory-20261023/functions/0x1401e8bc0.json',
              'captures/model-inventory-20261023/functions/0x1401e85d0.json']})

_processor['relationships'].append({'target': 'AudioProcessorOutputState',
 'relation': 'inline at474196',
 'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json',
              'captures/model-inventory-20261023/functions/0x1401e85d0.json']})

_merge_dsp_fields('AudioRenderProcessor', [{'name': 'flat_state_A',
  'offset': 984,
  'type': 'AudioProcessorFlatStateA',
  'ownership': 'embedded; no independent allocation',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ddf80.json',
               'captures/model-inventory-20261023/functions/0x1401e85d0.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json']},
 {'name': 'bulk_state_B',
  'offset': 154752,
  'type': 'AudioProcessorBulkStateB',
  'ownership': 'embedded; no independent allocation',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401ebc70.json',
               'captures/model-inventory-20261023/functions/0x1401e8bc0.json',
               'captures/model-inventory-20261023/functions/0x1401e85d0.json']},
 {'name': 'output_state',
  'offset': 474196,
  'type': 'AudioProcessorOutputState',
  'ownership': 'embedded; no independent allocation',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401de530.json',
               'captures/model-inventory-20261023/functions/0x1401e85d0.json']}])

_processor['unresolved'] = []

_processor['limitations'] = ['Selected constructor/setup/processing/reset/disposal fields are recorded; unaccessed gaps are not inferred as members. Concrete DSP algorithms are not reimplemented or validated by this static inventory.']

_by_id['AudioProcessorStageA']['unresolved'] = []

_by_id['AudioProcessorStageA']['limitations'] = ['Selected field access and ownership only; raw_state32 has constructor write1 but no selected read. Unaccessed bytes do not acquire invented semantics.']

_by_id['AudioProcessorStageA']['semantic_unknowns'] = ['Tag/raw_state32 domain meaning and friendly coefficient/algorithm names.']

for _stage_field in _by_id['AudioProcessorStageB']['fields']:
    if _stage_field['offset']==16:
        _stage_field.update(type='float32*',ownership='owned 4*requested_size*mode_multiplier bytes;1EA250 copies knownfloat32 vector data into thisring,1EDD50 copies it out')
        _stage_field['evidence'] += [_NEW+'0x1401ea250.json',_NEW+'0x1401edd50.json']
_by_id['AudioProcessorStageB']['selected_element_contract'] = {'storage': '1EA250 copies known float32 processor-vector elements into4B StageB storage '
            'usingDWORDmoves;1EDD50 copies out unchanged4B values. This establishes selected typedfloat32 '
            'dataflow, though these copies alone contain nofloat arithmetic on storage.',
 'vector56': '73E890 only reserves4B elements and preserves size/data; verified constructor leaves '
             'logicalsize0.1EA250 never reads/writes thisvector. No actual float consumer forvector56 in '
             'verified selectedchain; keep4-byte POD, selectedempty boundary.',
 'qualification': 'Do not infer vector56 element type merely from nearby storage/array types.'}

_by_id['AudioProcessorStageB']['semantic_unknowns'] = ['Friendly mode multiplier/algorithm meaning; vector56 has no populated element consumer in selected paths.']

_merge_dsp_fields('AudioProcessorStageC', [{'offset': 96,
  'type': 'native24B vector<AudioProcessorIndexNode136*> header',
  'ownership': 'ownsbacking only; entriesborrow corresponding live136Bnodes; processing passes node+8 '
               'to1E7AF0 andclearsvectorwhen removingmarkednode',
  'evidence': ['captures/model-inventory-20261023/functions/0x1401e7140.json'],
  'name': 'node_worklist'}])

_by_id['AudioProcessorStageC']['relationships'].append(dict(target='AudioProcessorIndexNode136',relation='borrowed worklist96 entries; index owns nodes',evidence=[_NEW+'0x1401e7140.json']))

_by_id['AudioProcessorStageC']['semantic_unknowns'] = ['Friendly sample-rate-stage algorithm name.']
# 168: selected queue consumer and ring reservation contracts.
_by_id = {m['id']:m for m in MODELS}
_queue = _by_id['AudioQueueState']
_queue['evidence'] += [_NEW+'0x140746a40.json',_NEW+'0x1407469a0.json']
_queue['native_protocol']['peek'] = '746A40 refreshes head.cached_write8 from published_write64; empty head==tail returnsNULL; exhausted head before another node returns address of nextnode first unread pointer slot without advancing head/read. Otherwise returns address of current unread pointer slot. No payload retain/delete.'
_queue['native_protocol']['pop'] = '7469A0 returnsfalse without touching output when empty. Otherwise copies raw pointer into caller output then advances read0=(read+1)&mask144; exhausted head advances root.head to existing nextnode before consuming. Does not clear slot, delete payload or free nodes; caller owns popped payload.'
_stream = _by_id['AudioOutputStream']
_stream['evidence'] += [_NEW+'0x140746a40.json',_NEW+'0x1407469a0.json']
_stream['unresolved'] = []
_stream['limitations'] = [s for s in _stream.get('limitations',[]) if 'helper review required' not in s] + ['B52770 ignores retiredqueue enqueue failure; 746D60 does not consume its input on failure, so that branch has no visible payload cleanup. Underrunskip directly advances queue readindices without popping/destroying skipped packets. These are observed cleanup limitations, not inferred ownership guarantees.']
_pool = _by_id['AudioRenderPool']
_pool['evidence'].append(_NEW+'0x140f2f990.json')
_pool['native_protocol'] = dict(_pool.get('native_protocol',{}),ring_reservation='F2F990 reads int32 capacity0/read4/write8 without mutation. Free space=(read-write modulo capacity)-1, leaving one slot empty. Clamps requested count to free space; outputs start1=write, count1=min(requested,capacity-write), start2=0,count2=min(requested-count1,read), or allzero when count<=0. B60FF0 produces into these regions and InterlockedExchanges write8=(oldwrite+count1+count2) modulo capacity afterwards. Reservation helper does not publish or allocate.',ring_evidence=[_NEW+'0x140f2f990.json',_NEW+'0x140b60ff0.json'])
_pool['fields'] = [dict(f,ownership='int32 reader position; F2F990 reads for free-space calculation') if f['offset']==409628 else dict(f,ownership='atomic int32 producer position; B60FF0 publishes after writing reserved regions') if f['offset']==409632 else f for f in _pool['fields']]
_pool['unresolved'] = []
_reader = _by_id['NativeAudioFormatReaderReadView']
_reader['native_identity']['minimum_access_bytes'] = 37
_reader['fields'] += [_field('channels',32,'uint32','EC58E0 determines whether reader exposes second channel',_NEW+'0x140ec58e0.json'),_field('floating_point_data',36,'uint8 boolean','EC58E0 zero selects integer-to-float conversion; nonzero leaves float samples',_NEW+'0x140ec58e0.json')]
_reader['evidence'].append(_NEW+'0x140ec58e0.json')
_reader['native_protocol'] = dict(read='EC58E0 accepts AudioSampleBuffer, destination frameoffset/count and int64 sourceposition; nonpositive count succeeds. Marks samples.is_clear288 false; <=2 destination channels reads through EC5090 and duplicates first channel when needed, converts integer samples if flag36 false. >2 channels uses EC4FA0 with stack pointerarray up to64 or temporary heap pointerarray above64; temporary freed after call.',evidence=[_NEW+'0x140ec58e0.json'])
_reader['unresolved'] = ['EC5090 and multichannel EC4FA0 underlying read/selected virtualslot and additional reader accesses pending full captured helper review.']
_task = _by_id['NativeAudioRenderTask']
_task['fields'] += [_field('initialized_byte272',951272,'uint8','B55400 zero; no selected callback/destructor access found yet',_NEW+'0x140b55400.json'),_field('initialized_dword276',951276,'uint32','B55400 zero; no selected callback/destructor access found yet',_NEW+'0x140b55400.json')]
_task['unresolved'] = ['Ownedobject951456 concrete producer/type remains unresolved; ctorNULL and virtual-deleting-destructor ownership are established.']
_task.setdefault('limitations',[]).append('Bytes951273..951275 have no observed initialization/access; fields951272/951276 are initialization-only in current selected constructors/callback/destructor, not claimed consumed payload or padding.')
# Generic reader leafs: selected dynamically-dispatched read ABI, not codec layouts.
_reader = _by_id['NativeAudioFormatReaderReadView']
_reader['evidence'] += [_NEW+'0x140ec5090.json',_NEW+'0x140ec4fa0.json']
_reader['native_protocol']['read_slot4'] = 'EC5090 calls reader.vtable+32 (slot4): bool read(reader, int32-or-float32** borrowed_destinations, int32 min(destinationchannels,reader.channels32), int32 destinationoffset, int64 sourceposition, int32 framecount). Negative sourcepositions zero-fill prefix, then pass sourceposition0/offsetprefix; nonpositive remainder succeeds without virtualcall. On success excess destinations are copied from last available nonNULL source channel when fillCopies true, otherwise zeroed. No ownership transfer.'
_reader['native_protocol']['multichannel_adapter'] = 'EC4FA0 builds NULL-terminated borrowed destination pointerarray from AudioSampleBuffer.channels16 plus frameoffset, clears buffer.is_clear288, calls EC5090(fillCopies1), optionally converts int32 samples in place to float32; conversion follows the flag even if underlying read returnedfalse. Temporary pointerarray ownership remains with EC58E0.'
_reader['native_protocol']['evidence'] += [_NEW+'0x140ec5090.json',_NEW+'0x140ec4fa0.json']
_reader['unresolved'] = []
_reader.setdefault('limitations',[]).append('Reader slot4 implementation is dynamically selected by file format. Selected common fields and read/deleting-destructor ABI are established; concrete codec payload sizes and internals are not asserted.')
# Clarify radix in reviewed DSP relationships without changing the physical model.
for _r in _by_id['AudioRenderProcessor']['relationships']:
    if _r['target']=='AudioProcessorIndex': _r['relation']='embedded at+0x28 (40 decimal)'
    if _r['target']=='AudioProcessorStageA': _r['relation']='embedded at+0x88 (136 decimal)'
for _r in _by_id['AudioProcessorStageC']['relationships']:
    if _r['target']=='AudioProcessorIndex': _r['relation']='embedded at+0x20 (32 decimal);136B-node specialization'
_task = _by_id['NativeAudioRenderTask']
_task['fields'] = [dict(f,name='export_option272',ownership='B54F90 copies exportsettings byte289; semantic option name unspecified') if f['offset']==951272 else dict(f,name='export_rate276',type='int32',ownership='B54F90 copies exportsettings rate284; same rate passed to416Bsource construction') if f['offset']==951276 else f for f in _task['fields']]
_task['evidence'] += [_NEW+'0x140b54f90.json',_NEW+'0x140b54d60.json',_NEW+'0x140b55350.json']
_task['limitations'] = [s for s in _task['limitations'] if 'initialization-only' not in s]+['Bytes951273..951275 have no observed initialization/access and are not asserted as fields or padding. Exportoption272 exact semantic name remains unspecified.']
_task['native_protocol'] = dict(_task.get('native_protocol',{}),setup='B54F90 clears source currentpacket, copies export flags/rate, replaces951456 with EC5DB0-constructed32B object (deletesold), replaces951464 with B40020-constructed416B source (deletesold). B54D60 appends int32selection, creates owned filestream, invokes951456 virtualslot14 tocreate writer; failedcreation deletesstream, success appendswriter toownedarray951472. Setup may returnfalse with earlier appended selections/writers retained forlatercleanup.',evidence=[_NEW+'0x140b54f90.json',_NEW+'0x140b54d60.json',_NEW+'0x140b55350.json'])
_task['unresolved'] = ['Concrete32B formatobject951456 ctorEC5DB0 and416B source951464 ctorB40020 require captured owned-layout review.']
# The same displacement on the realtime stream belongs to its embedded metronome,
# not the task-owned format pointer.
_reset = _by_id['AudioPositionReset']
_reset['fields'] = [dict(f,ownership='ctor1; enclosing stream B52C20/B53EB0 overwrite from external setting predicate; B53EB0 returns priorbyte') if f['offset']==16 else f for f in _reset['fields']]
_reset['evidence'] += [_NEW+'0x140b52c20.json',_NEW+'0x140b53eb0.json']
MODELS.extend([
    _model('NativeWavAudioFormat',dict(size_bytes=32,vtable='0x1415B9C50',allocation_evidence=_NEW+'0x140b54f90.json'),[
        _field('vtable',0,'native format table*','selectedslot0 deletingdestructor7DB1F0;slot14 factoryadapterE79740',_NEW+'0x140ec5db0.json'),
        _field('name',8,'JuceString','owned reference-counted UTF8 WAV file',_NEW+'0x140ec5db0.json'),
        _field('extensions',16,'JuceArrayHeader<JuceString>','owned16B tokenarray;F37960 tokenizes .wav .bwf',_NEW+'0x140f37960.json'),
    ],[('JuceString','owns name andextension strings',_NEW+'0x140ec5db0.json')],
    ['EC5DB0 constructs32B object; native factory owned by task951456','B54F90 replaces/deletes previous format','7DB1F0 invokes EC5740 base cleanup then optionalflags1 free','task disposal/replacement'],
    [_NEW+'0x140ec5db0.json',_NEW+'0x140b54f90.json',_NEW+'0x140f37960.json',_NEW+'0x1407db1f0.json',_NEW+'0x140e79740.json'],['EC5740 owned extension/name cleanup requires full helper review.']),
    _model('NativeOfflineResamplingSource',dict(size_bytes=416,vtable='0x1415958B0',allocation_evidence=_NEW+'0x140b54f90.json'),[
        _field('vtable',0,'native audio source table*','selectedslots0=7420D0/1=B3FDF0/2=B3FD80/3=B3FC00',_NEW+'0x140b40020.json'),
        _field('ratio',8,'double','input rate/output rate; prepare scales sourceframes',_NEW+'0x140b40020.json'),
        _field('input_rate',16,'double','constructorinput',_NEW+'0x140b40020.json'),
        _field('output_rate',24,'double','constructorinput from exportsettings284',_NEW+'0x140b40020.json'),
        _field('samples',32,'AudioSampleBuffer','embedded owned planar storage; configured channelcount constructorargument',_NEW+'0x140b40020.json'),
        _field('state336',336,'native vector24B','owned backing;7035C0 disposal; elementwidth pending refill review',_NEW+'0x1407420d0.json'),
        _field('state360',360,'native vector24B','owned backing;7035C0 disposal; elementwidth pending refill review',_NEW+'0x1407420d0.json'),
        _field('source',384,'NativeSynchronousAudioSource*','borrowed task.source24 when own392false; otherwise virtualdelete ondisposal',_NEW+'0x140b40020.json'),
        _field('owns_source',392,'uint8 boolean','constructorargument; task passes0',_NEW+'0x140b54f90.json'),
        _field('channel_states',400,'JuceArrayHeader<native48B channelstate*>','owns one48B state per samplechannel;742190 cleanup pending',_NEW+'0x140b40020.json'),
    ],[('AudioSampleBuffer','embedded32',_NEW+'0x140b40020.json'),('NativeSynchronousAudioSource','borrows task.source24 via source384',_NEW+'0x140b54f90.json')],
    ['B40020 constructs416B source; creates one48B channelstate/16B sentinel perchannel','prepareB3FDF0 resizes buffer with64 spareframes and replaces perchannel8B interpolationholder; renderB3FC00 refills until queuedframecount sufficient then consumes4B samples','7420D0 destroyschannelstates, conditionallydeletes source, freesvectors336/360 and samples.storage64; flags1 frees416B','task disposal/replacement'],
    [_NEW+'0x140b40020.json',_NEW+'0x140b54f90.json',_NEW+'0x1407420d0.json',_NEW+'0x140b3fdf0.json',_NEW+'0x140b3fd80.json',_NEW+'0x140b3fc00.json'],['Owned48B channelstate/8B interpolationholder and336/360 vectors require selected refill/cleanup leafreview.']),
])
_by_id = {m['id']:m for m in MODELS}
_task = _by_id['NativeAudioRenderTask']
_task['fields'] = [dict(f,name='format',type='NativeWavAudioFormat*',ownership='owned32B WAV format; B54F90 replace/delete, B54D60 slot14 writerfactory') if f['offset']==951456 else dict(f,name='resampling_source',type='NativeOfflineResamplingSource*',ownership='owned416B source; borrows embedded task.source24') if f['offset']==951464 else f for f in _task['fields']]
_task['relationships'] += [dict(target='NativeWavAudioFormat',relation='owns951456',evidence=[_NEW+'0x140b54f90.json']),dict(target='NativeOfflineResamplingSource',relation='owns951464',evidence=[_NEW+'0x140b54f90.json'])]
_task['unresolved'] = []
_task['limitations'].append('Selected Playback.play constructs NativeAudioSession owning task+456, whose constructor leaves exportformat/source/writers NULL and task inactive. B54F90/B54D60 describe producer/ownership of existing host exportstate; no selected275-method reachability to export setup is asserted. Owned nested models cover possible disposal/callback data, not a complete encoder implementation.')
for _id in ('NativeWavAudioFormat','NativeOfflineResamplingSource'):
    _by_id[_id].setdefault('limitations',[]).append('Existing host exportstate owned by session task; selected Playback.play itself does not populate this initiallyNULL taskmember. Concrete encoding implementation is outside selected data-model contract.')
_wav = _by_id['NativeWavAudioFormat']
_wav['evidence'].append(_NEW+'0x140ec5740.json')
_wav['lifetime']['release'] = '7DB1F0->EC5740 sets base table,7063E0 releases each extension String, frees arraybacking16, decrements name8 nativeString refcount (free on-1), optionalflags1 frees32B'
_wav['unresolved'] = []
_resample = _by_id['NativeOfflineResamplingSource']
_resample['fields'] = [dict(f,offset=40) if f['name']=='samples' else dict(f,type='native vector<float32>24B',ownership='owned planar temporary samples; B3F900 copy loop accesses4B stride') if f['offset']==336 else dict(f,type='native vector<float32>24B',ownership='owned interpolationoutput temporary; B3F900 accesses4B stride') if f['offset']==360 else f for f in _resample['fields']]
_resample['fields'].append(_field('channel_count',32,'int32','constructorargument; loops channelstates',_NEW+'0x140b40020.json'))
for _r in _resample['relationships']:
    if _r['target']=='AudioSampleBuffer':_r['relation']='embedded+40 (296B)'
_resample['evidence'] += [_NEW+'0x140742190.json',_NEW+'0x140b3f900.json',_NEW+'0x141163590.json']
_resample['native_protocol'] = dict(refill='B3F900 renders underlying borrowedsource.slot3 into samplebuffer40; copies eachchannel tofloatvector336, invokes984330 with interpolationobject behind channelstate.holder0, appendsfloatvector360 results to48Bstate deque in16B float[4] blocks. B3FC00 consumes float[4] blocks byreadindex32/count40; refill maywait indefinitely onunderlying source.',evidence=[_NEW+'0x140b3f900.json',_NEW+'0x140b3fc00.json'])
_resample['lifetime']['release'] = '7420D0 calls742190: eachchannel deque708060 cleared, frees16B sentinel8, owned8B holder0 virtual-deletes120B interpolationobject thenfreed, frees48Bchannelstate andarraybacking; conditionallydeletes source384, freesvectors336/360 and samples.storage64, flags1 frees416B'
MODELS.append(_model('NativeAudioWriterWriteView',dict(minimum_access_bytes=25,applicability='owned polymorphic writer selected common writecontract; concrete formatallocation not asserted'),[
    _field('vtable',0,'native writer table*','slot0 deletingdestructor; slot1 writes borrowed planar int32/float32 arrays',_NEW+'0x140ec3f30.json'),
    _field('floating_point_data',24,'uint8 boolean','EC3F30 nonzero forwards floatplanes; zero convertsfloat32 toint32 temporary planes',_NEW+'0x140ec3f30.json'),
],[('NativeAudioRenderTask','owns writerarray951472; completion destroyswriters',_NEW+'0x140b53fb0.json')],
['B54D60 format.slot14 factoryreturns ownedwriter; callerdeletesoutputstream iffactoryfails, doesnotdeleteit onsuccess','EC3F30 borrows inputplanes;nonpositive framecount succeeds; integerpath owns/frees temporary2048B pointerarray plus aligned16384B samples, writeschunks via slot1','70FA00 virtual-deletes writers via slot0 then arraycaller freesbacking','task completion/disposal'],
[_NEW+'0x140ec3f30.json',_NEW+'0x140b54d60.json',_NEW+'0x140b53fb0.json'],kind='owned_polymorphic_access_contract'))
_by_id = {m['id']:m for m in MODELS}
_task['fields'] = [dict(f,type='JuceArrayHeader<NativeAudioWriterWriteView*>') if f['offset']==951472 else f for f in _task['fields']]
_task['relationships'].append(dict(target='NativeAudioWriterWriteView',relation='owns each951472 writer; borrowsfloatplanes onwrite',evidence=[_NEW+'0x140b53fb0.json',_NEW+'0x140ec3f30.json']))
_resample['unresolved'] = ['Owned120B interpolationobject ctor982060/consumer984330/destructor and48Bdeque708060/742520 map/block lifetime need selected leaf review; top-level allocation/buffer/vector widths and disposal chain established.']
_by_id['NativeAudioWriterWriteView']['limitations'] = ['Selected sharedflag/slotwrite/deleting-destructor contract only; concrete format-specific encoding storage and outputstream internals are not asserted. Task ignores writefailure; caller completion is not proof successful output.']
MODELS.extend([
    _model('NativeOfflineChannelState',dict(size_bytes=48,allocation_evidence=_NEW+'0x140b40020.json'),[
        _field('interpolator_holder',0,'NativeOfflineInterpolatorHolder*','owns8Bholder; prepare replaces/releases previous',_NEW+'0x140b3fdf0.json'),
        _field('proxy',8,'NativeOfflineDequeProxy*','owns16B proxy;742190 frees after708060 deque clear',_NEW+'0x140742190.json'),
        _field('block_map',16,'float32**','owns pointermap and16B float[4] blocks; mapgrow moves pointers without reallocating blocks',_NEW+'0x140742520.json'),
        _field('map_capacity',24,'uint64','poweroftwo blockpointer count;742520 min8 anddoubles',_NEW+'0x140742520.json'),
        _field('read_index',32,'uint64','logical floatindex; wrap via map_capacity*4-1; reset0 whenlastsamplepopped',_NEW+'0x140b3fc00.json'),
        _field('sample_count',40,'uint64','queuedfloat count; refill appends, render decrements',_NEW+'0x140b3fc00.json'),
    ],[('NativeOfflineInterpolatorHolder','owns0',_NEW+'0x140742190.json'),('NativeOfflineDequeProxy','owns8',_NEW+'0x140b40020.json')],
    ['B40020 zeroes48B andallocates16B proxy; prepare createsinterpolatorholder','B3F900 mapgrow742520 preserves existingblockpointers; allocates16B blocks lazily andappendsfloat32','708060 clearscount/readindex, frees every mapblock and mapallocation (largeallocation header validated);742190 freesproxy/holder/state','resampling source destruction'],
    [_NEW+'0x140b40020.json',_NEW+'0x140b3fdf0.json',_NEW+'0x140b3fc00.json',_NEW+'0x140b3f900.json',_NEW+'0x140742190.json',_NEW+'0x140708060.json',_NEW+'0x140742520.json']),
    _model('NativeOfflineDequeProxy',dict(size_bytes=16,allocation_evidence=_NEW+'0x140b40020.json'),[
        _field('container',0,'native deque state*','borrowed backpointer to channelstate+8',_NEW+'0x140b40020.json'),
        _field('iterator_state',8,'void*','initializedNULL; no selected payload access',_NEW+'0x140b40020.json'),
    ],[],['B40020 alloc16B/setowner/NULL','owned bychannelstate.proxy8','742190 frees after deque clear','owner disposal'],[_NEW+'0x140b40020.json',_NEW+'0x140742190.json']),
    _model('NativeOfflineInterpolatorHolder',dict(size_bytes=8,allocation_evidence=_NEW+'0x140b3fdf0.json'),[
        _field('value',0,'NativeOfflineInterpolationOwner*','owns nullable120B polymorphicinterpolationobject',_NEW+'0x141163590.json'),
    ],[('NativeOfflineInterpolationOwner','ownsvalue0',_NEW+'0x141163590.json')],
    ['B3FDF0 alloc8B;1163590 constructs120B owner','replace deletesoldinner then freesold8Bholder','742190 virtualdeletes inner flags1 then freesholder','channel prepare replacement/disposal'],[_NEW+'0x140b3fdf0.json',_NEW+'0x141163590.json',_NEW+'0x140742190.json']),
])
_by_id = {m['id']:m for m in MODELS}
_resample['fields'] = [dict(f,type='JuceArrayHeader<NativeOfflineChannelState*>',ownership='owns one48B state perchannel;742190 destroys each and freesbacking') if f['offset']==400 else f for f in _resample['fields']]
_resample['relationships'].append(dict(target='NativeOfflineChannelState',relation='owns channel_states400',evidence=[_NEW+'0x140b40020.json',_NEW+'0x140742190.json']))
MODELS.extend([
    _model('NativeOfflineInterpolationOwner',dict(size_bytes=120,vtable='0x1415E9960',allocation_evidence=_NEW+'0x141163590.json'),[
        _field('vtable',0,'native interpolation table*','slot0=9834A0;slot6=983340',_NEW+'0x1409834a0.json'),
        _field('stage_allocation',8,'void*','owns raw stagepointerallocation; aligned array16 insideallocation; free983210',_NEW+'0x140982060.json'),
        _field('stages',16,'NativeOfflineInterpolationStageInterface**','64B-aligned owned stagepointerarray',_NEW+'0x140982060.json'),
        _field('stage_capacity',24,'int32','grows8 pointers atatime',_NEW+'0x140982060.json'),
        _field('stage_count',28,'int32','numberownedstageobjects',_NEW+'0x140982060.json'),
        _field('input_block_size',32,'int32','constructorinput',_NEW+'0x140982060.json'),
        _field('scratch_allocation',40,'void*','owns8*(capacities72+76)+64B rawallocation; aligneddata48',_NEW+'0x1409833e0.json'),
        _field('scratch_aligned',48,'float64*','borrowed64B-aligned pointer inside scratchallocation40',_NEW+'0x1409833e0.json'),
        _field('scratch_planes',56,'float64*[2]','borrowedregions insideallocation40; slot6 alternates betweenplanes',_NEW+'0x140983340.json'),
        _field('scratch_capacities',72,'int32[2]','maxintermediateframecounts by alternatingstageindex',_NEW+'0x140982060.json'),
        _field('plane_index',80,'int32','constructoralternates via XOR1',_NEW+'0x140982060.json'),
        _field('output_frame_bound',84,'int32','updated by eachstage.slot4 inputbound mapping',_NEW+'0x140982060.json'),
        _field('stage_metric',88,'double','updated from eachstage.slot3; exactalgorithmmeaning notasserted',_NEW+'0x140982060.json'),
        _field('double_input',96,'native vector<float64>24B','owned vector;984330 converts4Binput floats to8Bdoubles here;701120 freesbacking',_NEW+'0x141163590.json'),
    ],[('NativeOfflineInterpolationStageInterface','owns stagearray members',_NEW+'0x140983210.json')],
    ['1163590 alloc120B;982060 constructsrate-dependent stages andscratch;750300 initializes doubleinput vector96','984330 borrowsfloatvector, converts to doubleinput, dispatches ownslot6;983340 chainsstage.slot6 using alternating scratchplanes and returnsborrowed finaldoubleoutput, then984330 converts tofloatoutputvector','9834A0 freesvector96 via701120,983210 virtualdeletes eachstage flags1 and frees scratch40/stageallocation8; flags1 freesowner120B','channelholderreplacement/disposal'],
    [_NEW+'0x141163590.json',_NEW+'0x140982060.json',_NEW+'0x140984330.json',_NEW+'0x1409834a0.json',_NEW+'0x140983210.json',_NEW+'0x1409833e0.json',_NEW+'0x140983340.json',_NEW+'0x140701120.json']),
    _model('NativeOfflineInterpolationStageInterface',dict(minimum_access_bytes=8,observed_concrete_allocation_bytes=[160,2432,4520,17032],applicability='export-only rate-dependent implementation objects; common owner/virtual contract only'),[
        _field('vtable',0,'native interpolation-stage table*','slot0 deletingdestructor;slot3 returnsdouble metric;slot4 mapsint32framebound;slot6 processesborrowed float64planes andreturnsint32count plusborrowedoutputpointer',_NEW+'0x140982060.json'),
    ],[],['982060 buildsrate-dependent concrete stages and appendsowningpointer','983340 callsstage.slot6 with borrowed input/scratch pointers; outputpointer remainsborrowed','983210 invokes eachstage.slot0(flags1)','parent120Bownerdisposal'],
    [_NEW+'0x140982060.json',_NEW+'0x140983210.json',_NEW+'0x140983340.json'],kind='owned_polymorphic_access_contract'),
])
_by_id = {m['id']:m for m in MODELS}
_resample['unresolved'] = []
_resample['limitations'].append('120B interpolationowner and48Bdeque physical ownership/contracts are modeled. Rate-dependent stage algorithms remain export-only implementations; no complete resampling algorithm reconstruction is claimed.')
_by_id['NativeOfflineInterpolationOwner']['limitations'] = ['Bytes36..39 have no selected observedaccess and are not asserted padding. Concrete stage internals are export-only algorithmimplementation data beyond selected275-method consumption; known allocations and common dispatch/ownership remain explicit.']
_by_id['NativeOfflineInterpolationStageInterface']['limitations'] = ['Concrete stage allocations160/2432/4520/17032B are observed in982060; their full internals are not reconstructed or claimed complete. This interface is reached through existing host exportstate, not populated by selected Playback.play constructor.']
# Final positive audit: fields actually consumed by selected derived construction
# must not live only in a limitation paragraph.
_refbase = _by_id['NativeAudioReferenceBase']
_refbase['fields'] += [
    _field('count480',480,'int32','B5A460 reads signedcount, usesmax(count,0) as B40580 rangeupper',_NEW+'0x140b5a460.json'),
    _field('counter_sample512',512,'uint64','B5A460 stores zero-extended32bit A2C1B0 return; physicalQWORD store, timeunitnotasserted',_NEW+'0x140b5a460.json'),
]
_refbase['evidence'].append(_NEW+'0x140b5a460.json')
_refbase['fields'] = [dict(f,ownership='owns sharedboolean initializedtrue;73F3A0 releases strongcontrol andprefixstate') if f['offset']==8 else f for f in _refbase['fields']]
_refbase['limitations'] = [s for s in _refbase['limitations'] if 'scalar region480..519' not in s]+['Selected count480/counter_sample512 are explicitfields; remaining region484..511 has no selected subdivision asserted. Physical512store is64bits carrying zero-extended32bit sample; no timeunit claim.']
_by_id['AudioSourceReset']['limitations'] = ['Unaccessed intervals between selected samplebuffers/pool/trackrecord members are not asserted as fields or padding; selected pool storage and producer reservation protocol are modeled on AudioRenderPool.']
_by_id['AudioRenderSlot']['limitations'] = ['Initializer/destructor, eight vectorheaders/elementwidths and ownedprocessorhandles are traced; selected transitive processor statefields are modeled on AudioRenderProcessor, without claiming DSP algorithm equivalence.']
_by_id['AudioRenderProcessorHandle']['limitations'] = ['Handle indirection and conditionaldeletion established; selected transitive processor state/ownership is modeled on AudioRenderProcessor.']
_by_id['NativeAudioTransport']['limitations'] = ['Broadcaster uses generic40B NativeListenerListState ownerABI; listener-family specializedRTTI is not asserted equal to ValueTree. NativeCriticalSection retains known40Baccess/48Bparentreservation distinction.']
# Positive argument audit: the native compare/fmin chain is not a finite check.
METHODS['TrackMixer.setGainDecibel']['arguments'][0]['type'] = 'double-convertible Var; native comparison/fmin bounds[-24,24]'
METHODS['TrackMixer.setPan']['arguments'][0]['type'] = 'double-convertible Var; native comparison/fmin bounds[-1,1]'
# Full-width consumer review (B41E00) corrects the earlier lowDWORD-only view.
_refbase['fields'] = [dict(f,name='bit_count',type='uint64',ownership='B41E00 comparesall64bits at480;B40580/B5A460 use signedlow32 tobound bit ranges') if f['offset']==480 else dict(f,name='validity_words',type='native vector<uint32>24B',ownership='ownsbitvectorbacking;B40580/B41E00 addressword[index>>5], bit[index&31];740B10 resizes32B bitarrayview at456;7035C0 freesbacking') if f['offset']==456 else f for f in _refbase['fields']]
_refbase['evidence'] += [_NEW+'0x140b41e00.json',_NEW+'0x140b40580.json',_NEW+'0x140740b10.json',_NEW+'0x140b435e0.json']
_refbase['limitations'] = [s for s in _refbase['limitations'] if 'Selected count480' not in s]+['Bit_count480 is64bits; some selected ranges intentionally use signedlow32. Unaccessed region488..511 is not subdivided. Counter_sample512 unit is notasserted.']
_refbase['native_protocol'] = dict(_refbase.get('native_protocol',{}),validity_bits='B41E00 underrecursiveLock80 grows bitarray456 if incoming64bit logicalbitcount exceedsbit_count480, copiesbits via32bit word masks, clearsarray520 count/backing. B40580 converts zero-bit runs intoint32 range pairs; job weakpairs are CAS-promoted during activejob count/cancellation, no lifetime inference from rawweakpointer alone.',evidence=[_NEW+'0x140b41e00.json',_NEW+'0x140b40580.json',_NEW+'0x140b435e0.json'])
_session = _by_id['NativeAudioSession']
_session['fields'] += [
    _field('axis_lock',232,'ModelChildCollectionLock','embedded184B state; same spin0/event8/counters176/180 protocol:70A670 readerentry andB59B50 readerexit',_NEW+'0x14070a670.json'),
    _field('changed_begin',480,'int64 blick','B55F90 MOVUPS loadsrange480/488 then C07D00 converts each toseconds',_NEW+'0x140b55f90.json'),
    _field('changed_end',488,'int64 blick','B55F90 converts toseconds and dispatches ordered2xdouble range',_NEW+'0x140b55f90.json'),
    _field('debounce_ticks',496,'int32','ctor-1;B55F90 whennonnegative increments;>2 dispatchespertrackupdate then resets-1',_NEW+'0x140b55f90.json'),
]
_session['relationships'].append(dict(target='ModelChildCollectionLock',relation='embedded184B+232; reuses reader/exclusive counterlayout confirmed bysame event and70A670/B59B50 consumers',evidence=[_NEW+'0x140b5e640.json',_NEW+'0x14070a670.json',_NEW+'0x140b59b50.json']))
_session['evidence'] += [_NEW+'0x14070a670.json',_NEW+'0x140b59b50.json',_NEW+'0x140b55f90.json',_NEW+'0x140b5dad0.json']
_session['native_protocol'] = dict(axis_read='70A670 spins/waits until exclusivecounter176==0, incrementsreaders180, releases spin;B59B50 computesreferenceend throughsession.time_axis128 then decrementsreaders180 underspin andsignals event8 whenlastreader leaves.',timer='B5E640 starts100ms timer; actualslot1 B55F90 debouncesrange480/488 throughcounter496 then dispatches B56740 pertrack with2xdouble secondsrange; ordinary selectedplay session path, not export-only.',active_jobs='B5DAD0 locks eachtrackstate, traverses refarray48/count60 andsumsB435E0 counts ofweakjobs whosepromotedstate32!=1.',evidence=[_NEW+'0x14070a670.json',_NEW+'0x140b59b50.json',_NEW+'0x140b55f90.json',_NEW+'0x140b5dad0.json'])
_session['limitations'] = ['Only field504 constructor1.0 and other untouched alignmentbytes remain without selected consumer meaning; synchronization232..415 andtimerrange480..499 are explicitly modeled. No boundedtimer/callback completion guarantee.']
_refbase['fields'].append(_field('changed_frame_range',488,'int32[2]','B56740 stores begin/end aspackedQWORD; range isclipped to signedlow32 bit_count480',_NEW+'0x140b56740.json'))
_refbase['evidence'].append(_NEW+'0x140b56740.json')
_refbase['limitations'] = [s for s in _refbase['limitations'] if 'Unaccessed region488' not in s]+['Bit_count480 is64bits with selected signedlow32 rangeconsumers; packedframe range488 isexplicit. Remaining state496..511 pendingfinalordinary callbackhelper review; counter_sample512 unitnotasserted.']
_session['evidence'] += [_NEW+'0x140b56740.json',_NEW+'0x140b55f80.json',_NEW+'0x140b55e90.json']
_session['native_protocol']['listeners'] = 'Listener40.slot1=B55F80 no-op; listener48.slot1=B55E90 receives session+48, accesses trackarray via secondary+56/count68 (absolute104/116), dispatches B40580 acrossrefs when externalglobalpredicate true; no callbackargumentpayload is consumed.'
_session['native_protocol']['track_update'] = 'B56740 receivesborrowedtrackstate andcaller2xdouble range, enters eachreference recursiveLock80; formsclipped int32range andstorespackedQWORD488, enumeratesstrong-promoted jobs viaB41920, dispatches selectedpriority jobs, thenB413B0/B40580/B41130 refreshesreference. No pertrack ownershiptransfer.'
_session['limitations'] = ['Initialized coefficient504 constructor1.0 has no current selected consumer meaning; ordinary100ms timer/listener paths are explicitly modeled. No boundedtimer/callback completion guarantee.']
_refbase['fields'].append(_field('split_frame',500,'int32','B413B0 splitspendingpriority2 request range atthisframe; friendlyrole notasserted beyondselected arithmetic',_NEW+'0x140b413b0.json'))
_refbase['evidence'] += [_NEW+'0x140b413b0.json',_NEW+'0x140b41130.json']
_refbase['limitations'] = [s for s in _refbase['limitations'] if 'Remaining state496' not in s]+['Bit_count480 is64bits with selected signedlow32 rangeconsumers; range488 andsplit500 areexplicit. Bytes496..499/504..511 have no current selected access; counter_sample512 unitnotasserted.']
_refstate = _by_id['NativeAudioReferenceState']
_refstate['fields'] += [
    _field('reference_range648',648,'int64 blick','B59B50 stores referenceoffset-derivedvalue; constructorzero',_NEW+'0x140b59b50.json'),
    _field('reference_range656',656,'int64 blick','B59B50 stores comparison-selected offset/duration-derivedvalue; passedtoTimeAxis C07D00',_NEW+'0x140b59b50.json'),
]
_refstate['evidence'].append(_NEW+'0x140b59b50.json')
_refstate.setdefault('semantic_unknowns',[]).append('Friendly interpretation of648/656 beyond observed offset/duration arithmetic is not asserted.')
_refbase['unresolved'] = [
    'Positive completion audit found promoted job actualfields beyond generic weakpair:856B B5CC10 request base/cleanup and engineownership still underreview.',
    'Populated intervalarray520 elementwidth via7430D0 and deferredcallback owner608 via7428A0 need concrete producer review; former empty/backing-only limit disproved byB42C70.',
]
MODELS.append(_model('NativeAudioValidityBitset',dict(size_bytes=32,applicability='caller-owned value32B;nativevector<uint32>24B pluslogicalbitcount64'),[
    _field('words',0,'native vector<uint32>24B','owns contiguous4B bitwords;wordindex=bit>>5,mask=1<<(bit&31)',_NEW+'0x140b41e00.json'),
    _field('bit_count',24,'uint64','logicalbits;B41E00 comparesfullwidth,740B10 resizes insert/remove bitranges',_NEW+'0x140740b10.json'),
],[('NativeAudioReferenceBase','bitset view atbase+456 combineswords456 withbit_count480',_NEW+'0x140b41e00.json')],
['B3B5D0 constructs/moves32B result;emptyresult allzero','B41E00 copiesbits underrecursiveLock80 intoexistingbitset;resize740B10 uses fillflag, no elementowners','7035C0 freeswordvectorbacking; scalarbitcount has no independentresource','owningstackvalue orreferencebase disposal'],
[_NEW+'0x140b3b5d0.json',_NEW+'0x140b41e00.json',_NEW+'0x140740b10.json',_NEW+'0x1407035c0.json']))
_by_id = {m['id']:m for m in MODELS}
_refbase['relationships'].append(dict(target='NativeAudioValidityBitset',relation='view+456,wordvector24B thenuint64bit_count480;flatfieldprojections retained',evidence=[_NEW+'0x140b41e00.json',_NEW+'0x140740b10.json']))
_refbase['fields'] = [dict(f,name='pending_ranges',type='JuceArrayHeader<int32[2]>',ownership='owns8B begin/end records;7430D0 inserts,splits/sorts/coalesces adjacentintervals; B41E00 clearscount/freesbacking;B43050 freesbacking') if f['offset']==520 else f for f in _refbase['fields']]
_refbase['evidence'] += [_NEW+'0x140b42c70.json',_NEW+'0x140b42de0.json',_NEW+'0x1407430d0.json',_NEW+'0x1407428a0.json']
_refbase['limitations'] = [s for s in _refbase['limitations'] if 'Array520' not in s]+['Pending_ranges520 ispopulated8B int32pair storage; prior empty-only interpretation disproved byB42C70/7430D0. No allocationfailure or synchronizationbeyondselectedlocks guarantee.']
_refbase['native_protocol']['pending_ranges'] = 'B42C70 convertsincomingrange toint32pair, inserts/coalesces8B records via7430D0 underrecursiveLock80, copiescallback536 andschedules deferredexecution through7428A0; owns16B sharedbooleanpair at608, not a directTimer object. B42DE0 invokescallback andcomparesnewbitcount;resizeupdatesactive jobranges/cancellation.'
MODELS.append(_model('NativeCachedAudioBackendView',dict(minimum_access_bytes=816,vtable='0x141595780',rtti='z4Ki13nsey66pEiSMj90YXFE',applicability='selected RTTI-narrowed backend member/owner view; whole allocation and DSPimplementation not asserted'),[
    _field('metadata_int24',24,'int32','B5C7D0 passesbackendDWORD24 tocachemetadatawriter',_NEW+'0x140b5c7d0.json'),
    _field('metadata_int28',28,'int32','B5C7D0 passesbackendDWORD28 tocachemetadatawriter',_NEW+'0x140b5c7d0.json'),
    _field('text736',736,'JuceString','owned referencecounted member;740780 releases',_NEW+'0x140740780.json'),
    _field('text744',744,'JuceString','owned referencecounted member;740780 releases',_NEW+'0x140740780.json'),
    _field('cache_version',752,'uint64','B5A460 storesg_meta INT64-derivedvalue;B5C7D0 updatesunderlock776 whenrequestversion isnewer',_NEW+'0x140b5a460.json'),
    _field('database',760,'ComputedPersistentDatabase*','owns416B lazydatabase;B3C700 alloc/replace,740780->73DC30 closes/frees',_NEW+'0x140b3c700.json'),
    _field('cache_path',768,'JuceString','owned referencecounted cachepath;B3C700 opensdatabase;740780 releases',_NEW+'0x140740780.json'),
    _field('cache_lock',776,'WindowsCriticalSection','40B OS-managedstate;B3B5D0/B5C7D0 lock,740780 deletes',_NEW+'0x140740780.json'),
],[('ComputedPersistentDatabase','owns database760;exact416B existingtype',_NEW+'0x140b3c700.json'),('NativeAudioValidityBitset','B3B5D0 returnsowned32B snapshot',_NEW+'0x140b3b5d0.json'),('NativeAudioBackendReadView','RTTI-narrowed selected cachefamily supplementscommon selectedreadcontract; no wholeclass sizeof claim',_NEW+'0x140b5a460.json')],
['B3C700 lazilyallocates416B database from nonemptycachepath andopens viaD997E0;openfailure replacesownerNULL/disposesresource','B3B5D0 locks776 and reads validity_map throughdatabase, returns32B bitset;B4E2B0 reads g_meta intoVar tree andnumericoutputs','740780 flushesdatabase, releasespath/texts,deleteslock,73DC30 closes/freesdatabase;delegatesB3C2F0/B4B340 basecleanup;optionalflags1 delete','referencebackend laststrong release'],
[_NEW+'0x140b5a460.json',_NEW+'0x140b3c700.json',_NEW+'0x140b3b5d0.json',_NEW+'0x140b4e2b0.json',_NEW+'0x140b5c7d0.json',_NEW+'0x140740780.json',_NEW+'0x14073dc30.json'],['Basecleanup B3C2F0/B4B340 requiresselected ownedfield review; no full backendclass reconstruction claimed.'],kind='selected_backend_layout_view'))
_by_id = {m['id']:m for m in MODELS}
_refstate['relationships'].append(dict(target='NativeCachedAudioBackendView',relation='RTTI-narrowed cachefamily ofsharedbackend672;selectedcachemember/owneraccess',evidence=[_NEW+'0x140b5a460.json']))
MODELS.append(_model('NativeAudioDeferredCallback',dict(size_bytes=96,vtable='0x1415958D8',allocation_evidence=_NEW+'0x1407428a0.json'),[
    _field('vtable',0,'native callable operations*','copy743820 alloc96B;move709A90 returnsNULL;invoke743770;type743760;destroy743720',_NEW+'0x140743820.json'),
    _field('owner_pair_address',8,'NativeSharedPtr*','borrowed storedaddress of reference-owned16B pair; copiedwithoutdereference inselected operations',_NEW+'0x1407428a0.json'),
    _field('lifetime',16,'NativeWeakPtr<bool>','ownsweakreference toNativeSharedBooleanControl payload;invokeCAS-promotes thenreleasesstrong',_NEW+'0x140743770.json'),
    _field('callback',32,'NativeCallableHolder','owns64B copiedcallback;target88;copytarget throughslot0, destroythroughslot4',_NEW+'0x140742af0.json'),
],[('NativeSharedBooleanControl','weaklifetime16 ownsweakcount only',_NEW+'0x1407428a0.json'),('NativeCallableHolder','owns64B member32',_NEW+'0x140742af0.json'),('NativePublisherDispatcher','B44A90 receivesownedheapcallback via64B holder andschedules native delay',_NEW+'0x1407428a0.json')],
['7428A0 createsheap96B callable,copycallbackschedules throughpublisher;externalreference owns16B strongbooleanpair','743770 CAS-promotes lifetime;ifvalid invokes callback thenstorespayloadbool1;strongreleased afterinvoke;743820 copyretainsweak anddeep-copiescallbacktarget','743720->742AF0 destroyscallbacktarget first,releasesweakcontrol,optionallyfrees96B','publishercallbackretirement orownerstronggateinvalidated'],
[_NEW+'0x1407428a0.json',_NEW+'0x140743820.json',_NEW+'0x140709a90.json',_NEW+'0x140743770.json',_NEW+'0x140743760.json',_NEW+'0x140743720.json',_NEW+'0x140742af0.json']))
_by_id = {m['id']:m for m in MODELS}
_refbase['fields'] = [dict(f,type='NativeSharedPtr<bool>*',ownership='ownsheap16B sharedbooleanpair from7428A0;742E50 releasescontrol thenfree;deferredpayload96 keepsweakgate only') if f['offset']==608 else f for f in _refbase['fields']]
_refbase['relationships'].append(dict(target='NativeAudioDeferredCallback',relation='7428A0 schedules96B callbackweak-gated byowned608 pair;publisherownscallable',evidence=[_NEW+'0x140b42c70.json',_NEW+'0x1407428a0.json']))
_refbase['unresolved'] = [s for s in _refbase['unresolved'] if 'Populated intervalarray' not in s]
_refbase['fields'] = [dict(f,name='rounded_value512',ownership='B5A460 mathA2C1B0 floatingreturn converted toint32 thenzero-extendedQWORD store; numericunitnotasserted') if f['offset']==512 else f for f in _refbase['fields']]
_refbase['semantic_unknowns'] = ['Friendly roles/units of rounded_value512 andsplit_frame500 beyondobserved numericoperations.']
_deferred = _by_id['NativeAudioDeferredCallback']
_deferred['lifetime']['construct'] = '7428A0 alwaysreturnsnewsharedboolean(false) pair; onlyif727B10 dispatcher exists allocates96B/clonescallback/schedulesB44A90; alwaysdestroys incomingcallbackholdertarget before return'
_deferred['lifetime']['retain'] = '743770 CAS-promotesweak; ifpayloadnonNULL invokes nestedtarget.slot2 thennormalreturn storesbool1;743820 copy retainsweak anduses target-defined clone(slot0) forcallback'
_deferred['limitations'] = ['No dispatcher means returnedfalse booleanpair butno96Bcallback allocation/execution; no boundedexecution orcallback exception guarantee. Bool1store occurs onlyafter nestedcallback normalreturn.']
MODELS.extend([
    _model('NativeAudioJobSubscription',dict(size_bytes=24,applicability='embeddedrequest+64;constructorB65B00 writespair/counter/flag'),[
        _field('state',0,'NativeSharedPtr','ownsstrong shared24B NativeAudioSharedArrayState',_NEW+'0x140b65ea0.json'),
        _field('marker',16,'atomic uint32','ctor0;B65C70 clearsallmarkers when sharedactive_count reaches0',_NEW+'0x140b65c70.json'),
        _field('active',20,'uint8 boolean','B65C70 togglesandatomicallyincrements/decrements sharedactive_count',_NEW+'0x140b65c70.json'),
    ],[('NativeAudioSharedArrayState','retainsstate;state.array8 borrows thissubscription address',_NEW+'0x140b65ea0.json')],
    ['B65B00 initializes24B;B65EA0 retainsincomingstate andregistersborrowedthis underspin4','activeflag20 participates insharedactive_count0;markerclear understate.spin4','B65D50 deactivates ifneeded,removesborrowedaddress fromstate array8,releasesstrongcontrol','requestdisposal'],[_NEW+'0x140b65b00.json',_NEW+'0x140b65ea0.json',_NEW+'0x140b65c70.json',_NEW+'0x140b65d50.json']),
    _model('NativeAudioBufferStorageOwner',dict(minimum_access_bytes=32,applicability='selectedownedbuffer cleanupview; no fullallocation orAudioSampleBuffer296 alias asserted'),[
        _field('storage',24,'void*','ownsbufferbacking;B4A7E0 freesstorage thenouterallocation',_NEW+'0x140b4a7e0.json'),
    ],[],['Externallypopulated reservation48;selectedctor initializesNULL','ownedbyreservation48','B4A7E0 freesstorage24 thenouterpointer','reservationdisposal'],[_NEW+'0x140b4a7e0.json'],kind='owned_cleanup_access_view'),
    _model('NativeAudioBackendReservation',dict(minimum_access_bytes=72,applicability='ownedrequest296 cleanup/registrationcontract; whole allocation notasserted'),[
        _field('backend',0,'NativeSharedPtr','retainsbackend;control8 releasedlast',_NEW+'0x140b4a7e0.json'),
        _field('registered',16,'uint8 boolean','when1 andfinished17false,cleanup clearsbackend slotunder spin560 andsignalsstate568',_NEW+'0x140b4a7e0.json'),
        _field('finished',17,'uint8 boolean','skipsbackend registrationclear whentrue',_NEW+'0x140b4a7e0.json'),
        _field('index',20,'uint32','backend slotindex passedto744C60',_NEW+'0x140b4a7e0.json'),
        _field('buffer',48,'NativeAudioBufferStorageOwner*','ownsbufferstorageandouterallocation',_NEW+'0x140b4a7e0.json'),
        _field('rendered',56,'NativeAudioRenderedResult*','ownsresult;B4AEA0 nestedcleanup thenfreeouter',_NEW+'0x140b4a7e0.json'),
        _field('text',64,'JuceString','ownedString;decrement/refree duringcleanup',_NEW+'0x140b4a7e0.json'),
    ],[('NativeAudioBufferStorageOwner','owns48',_NEW+'0x140b4a7e0.json'),('NativeAudioRenderedResult','owns56',_NEW+'0x140b4a7e0.json'),('NativeCachedAudioBackendView','retainedbackend supplies registrationfields544/560/568; concretefamily notasserted forallreservations',_NEW+'0x140b4a7e0.json')],
    ['Populatedexternalbackendreservation assignedrequest296;selectedrequestctorNULL','holdsstrongbackend;borrowedregistration slot iscleared beforechildresource release','B4A7E0 clearsregistrations asflagspermit,releasesString64,result56,buffer48,thenbackendcontrol8;request7480B0 freesouterreservation','requestreplacement/disposal'],[_NEW+'0x140b4a7e0.json',_NEW+'0x1407480b0.json'],kind='owned_cleanup_access_view'),
    _model('NativeAudioRequestRange',dict(element_stride_bytes=32,copy_bytes=32),[
        _field('note_begin',0,'int32','B5CC10 spanbuilder storesfirstnoteindex',_NEW+'0x140b5cc10.json'),
        _field('note_end',4,'int32','B5CC10 spanbuilder storeslastnoteindex',_NEW+'0x140b5cc10.json'),
        _field('begin',8,'double seconds','TimeAxis conversionresult',_NEW+'0x140b5cc10.json'),
        _field('end',16,'double seconds','TimeAxis conversionresult',_NEW+'0x140b5cc10.json'),
        _field('split',24,'double seconds','comparison-selected subdivisionboundary',_NEW+'0x140b5cc10.json'),
    ],[],['B5CC10 constructs32Bstackvalue;748900 copies twoOWORDs','PODbyvalue inownedrequest352 array','arraybackingfree only;noelementresources','requestdisposal'],[_NEW+'0x140b5cc10.json',_NEW+'0x140748900.json']),
    _model('NativeAudioRequestLane',dict(element_stride_bytes=56,minimum_access_bytes=40),[
        _field('name',8,'JuceString','ownedString;748860 decrementsnativeString refcount',_NEW+'0x140748860.json'),
        _field('values',16,'native vector<16B POD>24B','ownsbacking;707770 allocatorwidth16B;noelementdestructors',_NEW+'0x140748860.json'),
    ],[],['Selectedrequestctor initializeslanearrays empty;externalresultproducer maypopulate','PODprefix/tail notread byselectedcleanup;knownString/vectorowners preserved','748860 destroysString8/vector16 for56Bstride thenfreesarraybacking','requestdisposal'],[_NEW+'0x140748860.json',_NEW+'0x140707770.json']),
    _model('NativeAudioQueuedResultVectors',dict(minimum_access_bytes=96,applicability='ownedqueuedrecord cleanupview; no standalonesize/allocationassertion'),[
        _field('vectors',0,'native vector<4B POD>[4];24B each','owns fourbackings at0/24/48/72,7035C0 releasesall',_NEW+'0x140748d50.json'),
    ],[],['Selectedrequestctor queueempty;resultproducer maypopulate','ownedpointee inrequest deque800','748D50 destroysfourvectors thenfreesrecord;allmapblocks/backingalsofreed','requestdisposal'],[_NEW+'0x140748d50.json',_NEW+'0x1407035c0.json'],kind='owned_cleanup_access_view'),
    _model('NativeAudioOwnedResultInterface',dict(minimum_access_bytes=8,applicability='selectedownedpolymorphic deletinginterface; implementationallocationnotasserted'),[
        _field('vtable',0,'native deletinginterface*','slot0 flags1 deletesownedobject;payload notinspected byselectedrequestcleanup',_NEW+'0x1407480b0.json'),
    ],[],['Externallypopulatedrequestownedpointers248/720;selectedctorNULL','uniqueowner untilqueuedpublicationtransfer','requestbase248 andunmoved720 callvirtualslot0(flags1);747BF0 consumes720 intopublisherenvelope','ownerdisposal/recipientpublication'],[_NEW+'0x1407480b0.json',_NEW+'0x140b5c7d0.json',_NEW+'0x140747bf0.json'],kind='owned_polymorphic_access_contract'),
])
_by_id = {m['id']:m for m in MODELS}
_arraystate = _by_id['NativeAudioSharedArrayState']
_arraystate['fields'] = [f for f in _arraystate['fields'] if f['offset']!=0]
_arraystate['fields'] = [dict(f,type='JuceArrayHeader<NativeAudioJobSubscription*>',ownership='owns8B pointerbacking,borrowssubscriptionaddresses;B65EA0 append/B65D50 remove underspin4') if f['offset']==8 else f for f in _arraystate['fields']] + [
    _field('active_count',0,'atomic int32','B65C70 subscriptionactive transitionadds/subtracts1;when0 clearsallsubscriptionmarkers',_NEW+'0x140b65c70.json'),
    _field('spin',4,'atomic int32','CAS0->1 protects borrowedsubscriptionarray;exchange0 releases',_NEW+'0x140b65d50.json'),
]
_arraystate['evidence'] += [_NEW+'0x140b65ea0.json',_NEW+'0x140b65c70.json',_NEW+'0x140b65d50.json']
_arraystate['limitations'] = ['Prior uint64/empty-only interpretation ofprefix0/array8 disproved byactualregistrationconsumers; physicalpayload remains24B, ownsbacking only, notsubscriptions.']
_arraystate['relationships'].append(dict(target='NativeAudioJobSubscription',relation='borrowsregisteredpointers inarray8;subscriptionretainsstate',evidence=[_NEW+'0x140b65ea0.json',_NEW+'0x140b65d50.json']))
# Concrete ordinary playback render request, allocated by its selected factory.
_request_fields = [
    _field('vtable',0,'native request interface*','final141595F10;deleting748070->B5C7D0;enginecontrol710B30 callsflags1',_NEW+'0x140b5cc10.json'),
    _field('initial_value8',8,'uint64','B65B00 initializes0;selectedcleanup doesnotownresourcehere',_NEW+'0x140b65b00.json'),
    _field('flag16',16,'uint8','B65B00 initializes0',_NEW+'0x140b65b00.json'),
    _field('priority_class',20,'uint16','low16 ofconstructorpriority;selectedconsumers compare1/2',_NEW+'0x140b40580.json'),
    _field('priority_order',22,'int16','signedhigh16 used assecondarycomparison inB40580',_NEW+'0x140b40580.json'),
    _field('initial_priority',24,'uint32','B65B00 copiesentirepriority DWORD',_NEW+'0x140b65b00.json'),
    _field('value28',28,'int32','B65B00 initializes0',_NEW+'0x140b65b00.json'),
    _field('cancel_state',32,'NativeSharedPtr<atomic uint32>','ownscontrol141202E38;payloadinitialized0,cancellationexchanges1',_NEW+'0x140b65b00.json'),
    _field('priority_state',48,'NativeSharedPtr<atomic uint32>','ownssecond141202E38 control;lowpriorityclass1/2 stores1/2',_NEW+'0x140b65b00.json'),
    _field('subscription',64,'NativeAudioJobSubscription','embedded24B registrationretainingreferencesharedstate',_NEW+'0x140b40da0.json'),
    _field('reference_owner',88,'NativeAudioReferenceBase*','borrowed;B43050/B41920 clearunderlock120 beforeownerdisposal',_NEW+'0x140b64030.json'),
    _field('flag96',96,'uint8','B64030 initializes0',_NEW+'0x140b64030.json'),
    _field('metric104',104,'double','ctor0;B5C7D0 compares>0 foroptionalstatistics;unitnotasserted',_NEW+'0x140b5c7d0.json'),
    _field('initial_value112',112,'uint64','B64030 initializes0;noindependentowner',_NEW+'0x140b64030.json'),
    _field('owner_lock',120,'NativeCriticalSection','40B OSstate within48B parentreservation beforelock168',_NEW+'0x140b64030.json'),
    _field('result_lock',168,'NativeCriticalSection','40B OSstate within48B parentreservation beforerange216',_NEW+'0x140b64030.json'),
    _field('frame_range',216,'int32[2]','constructorpackedbegin/end;activejobs split/merge/clamp;B40580/B41130 writeend220',_NEW+'0x140b40580.json'),
    _field('self_weak',224,'NativeWeakPtr','B40DA0 storesweakpointer/controltoengine-ownedrequest object;released7480B0',_NEW+'0x140b40da0.json'),
    _field('source_value240',240,'uint32','copiedfromreferenceDWORD516 byB64030;meaningnotguessed',_NEW+'0x140b64030.json'),
    _field('auxiliary',248,'NativeAudioOwnedResultInterface*','ownednullablepolymorphic pointer;7480B0 virtualdeleteflags1',_NEW+'0x1407480b0.json'),
    _field('value256',256,'int32','ctor0',_NEW+'0x140b64030.json'),
    _field('flags260',260,'uint16[2]','ctorDWORD1;highWORD262 checked4/6 byB41920/B40580',_NEW+'0x140b41920.json'),
    _field('factor264',264,'double','ctor1.0',_NEW+'0x140b64030.json'),
    _field('channel_count',272,'int32','B5CC10 stores2*selecteddescriptor/acoustic-derivedcount;noavailabilityqueryexecuted',_NEW+'0x140b5cc10.json'),
    _field('backend',280,'NativeSharedPtr','retainedcopyofreference.backend672',_NEW+'0x140b5cc10.json'),
    _field('reservation',296,'NativeAudioBackendReservation*','ownsnullable72B-min cleanupview;7480B0 disposesB4A7E0 thenfree',_NEW+'0x1407480b0.json'),
    *[_field('rendered'+str(o),o,'NativeAudioRenderedResult*','owns368B result;B4AEA0 nestedcleanup thenfree',_NEW+'0x1407480b0.json') for o in (304,312,320)],
    _field('rendered_array',328,'JuceArrayHeader<NativeAudioRenderedResult*>','owns8Bpointerelements;748F70 destroysresults,7480B0 freesbacking',_NEW+'0x140748f70.json'),
    _field('flags344',344,'uint8[2]','ctorzeroWORD;individualsemanticsnotasserted',_NEW+'0x140b5cc10.json'),
    _field('ranges',352,'JuceArrayHeader<NativeAudioRequestRange>','owns32B PODrecords;748900 actualappendstride32',_NEW+'0x140748900.json'),
    _field('threshold',368,'double seconds','ctor0.5;rangebuilder usesselectedcomparison/arithmetic',_NEW+'0x140b5cc10.json'),
    _field('cache_version',376,'uint64','copiedreference504;B5C7D0 comparesagainstcachedbackend752',_NEW+'0x140b5c7d0.json'),
    _field('callback_state',384,'NativeSharedPtr','retainsNativeAudioReferenceCallbackState fromreference688;separatefromrecipient704',_NEW+'0x140b5cc10.json'),
    _field('metric404',404,'int32','B5C7D0 requires>0 foroptionalstatistics;noindependentowner',_NEW+'0x140b5c7d0.json'),
    _field('initialized_storage408',408,'uint8[23]','QWORDzerostores408/416/424;selectedcleanup doesnotinterpretthese23bytes asmembers;finalbyte431 separateflag',_NEW+'0x140b5cc10.json'),
    _field('flag431',431,'uint8','B5CC10 storesglobalpredicatebyte',_NEW+'0x140b5cc10.json'),
    _field('voice_descriptor',432,'VoiceDatabaseDescriptor','owned7String56B snapshot;709AF0 releasesall',_NEW+'0x140b5cc10.json'),
    _field('voice_parameters',488,'VoiceParameters','owned208B acoustic snapshot;70A790 exactcleanup',_NEW+'0x140b5cc10.json'),
    _field('metadata',696,'AudioRenderMetadata*','ownsnullablemetadata;718CE0 nestedcleanup thenfree',_NEW+'0x140b5c7d0.json'),
    _field('recipient',704,'NativeSharedPtr','retainsresultrecipient;selecteddtor temporarilyretainsrecipient.memberString48;publisherenvelope receivescopy',_NEW+'0x140b5c7d0.json'),
    _field('result',720,'NativeAudioOwnedResultInterface*','ownsnullablepolymorphic result;747BF0 consumes intopublisherenvelope orvirtualdeleteifremaining',_NEW+'0x140b5c7d0.json'),
    _field('lanes728',728,'JuceArrayHeader<NativeAudioRequestLane>','owns56B records/String/vector;748860 cleanup',_NEW+'0x140748860.json'),
    _field('lanes744',744,'JuceArrayHeader<NativeAudioRequestLane>','ownssecond56B recordarray',_NEW+'0x140b5c7d0.json'),
    _field('values760',760,'native vector<16B POD>24B','ownsbacking;707770 allocatorstride16B',_NEW+'0x140707770.json'),
    _field('value784',784,'int32','ctor0',_NEW+'0x140b5cc10.json'),
    _field('value792',792,'uint64','ctor0;noindependentowner',_NEW+'0x140b5cc10.json'),
    _field('result_queue',800,'NativePublisherDequeHeader','40B owneddequeheader;8B pointers/16Bblocks pointtoNativeAudioQueuedResultVectors;748D50 clearsallchildren',_NEW+'0x140748d50.json'),
    _field('value840',840,'uint64','ctor0;noindependentowner',_NEW+'0x140b5cc10.json'),
    _field('metric848',848,'int64','B5C7D0 compares>100 andscalesby0.005 foroptionalstatistics;numericunitnotasserted',_NEW+'0x140b5c7d0.json'),
]
MODELS.extend([
    _model('NativeAudioRenderRequest',dict(size_bytes=856,vtable='0x141595F10',allocation_evidence=_NEW+'0x140b58aa0.json'),_request_fields,[
        ('NativeAudioJobSubscription','embedded64',_NEW+'0x140b40da0.json'),
        ('NativeSharedAtomicInt32Control','ownsstate32 andpriority48',_NEW+'0x140b65b00.json'),
        ('NativeAudioBackendReservation','owns296',_NEW+'0x1407480b0.json'),
        ('NativeAudioRenderedResult','owns304/312/320 andarray328elements',_NEW+'0x1407480b0.json'),
        ('NativeAudioRequestRange','owns32B rangeelements352',_NEW+'0x140748900.json'),
        ('VoiceDatabaseDescriptor','owned56B snapshot432',_NEW+'0x140b5cc10.json'),
        ('VoiceParameters','owned208B snapshot488',_NEW+'0x140b5cc10.json'),
        ('AudioRenderMetadata','owns696',_NEW+'0x140b5c7d0.json'),
        ('NativeAudioReferenceCallbackState','sharedowner384',_NEW+'0x140b5cc10.json'),
        ('NativeAudioRequestLane','owns56B lane arrays728/744',_NEW+'0x140748860.json'),
        ('NativeAudioQueuedResultVectors','ownsdeque800 pointees',_NEW+'0x140748d50.json'),
        ('NativeAudioOwnedResultInterface','owns248 and720;result720 transferstoexternalpublisher',_NEW+'0x140747bf0.json'),
    ],['B58AA0 allocates856B;B5CC10/B64030/B65B00 constructcommonstate,retainedbackend,snapshots,emptyresults/containers;B40DA0 attaches sharedsubscription andsubmits toengine',
       'B663C0 alloc24B control141596268 owning SAME rawrequestpointer;enginequeue retainsstrongowner;reference weak_jobs64 andrequest.self_weak224 retainweak only;B41920 CAS-promotesexistingpairs withoutpointerprojection',
       'Laststrongcontrol710B30 virtualdeletes856B request;748070->B5C7D0 closesderivedowners andpublishesmovedresult720;7480B0 destroysresultarray/individualresults/reservation/backendpair/auxiliary/selfweak/locks;7478E0/B65D50 removes subscription and releases twoatomicstatecontrols',
       'enginejobqueue retirement/laststrongowner release'],
       [_NEW+'0x140b58aa0.json',_NEW+'0x140b5cc10.json',_NEW+'0x140b64030.json',_NEW+'0x140b65b00.json',_NEW+'0x140b40da0.json',_NEW+'0x140b663c0.json',_NEW+'0x140b41920.json',_NEW+'0x140710b30.json',_NEW+'0x140748070.json',_NEW+'0x140b5c7d0.json',_NEW+'0x1407480b0.json',_NEW+'0x1407478e0.json',_NEW+'0x140b65d50.json']),
    _model('NativeAudioRenderRequestControl',dict(size_bytes=24,vtable='0x141596268',allocation_evidence=_NEW+'0x140b663c0.json'),[
        _field('base',0,'NativeSharedControlBlock','strong/weak16B prefix;slot0=710B30,slot1=70F180->slot2=7100C0',_NEW+'0x140b663c0.json'),
        _field('request',16,'NativeAudioRenderRequest*','ownsrawrequest;strongdispose710B30 virtualdeleteflags1',_NEW+'0x140710b30.json'),
    ],[('NativeSharedControlBlock','inherits16B',_NEW+'0x140b663c0.json'),('NativeAudioRenderRequest','ownsrequest16',_NEW+'0x140710b30.json')],
    ['B663C0 alloc24B andsetsstrong=weak=1','queue ownsstrong;reference arraysownweak;CASpromotionpreventsresurrectionafterstrong0','710B30 releasesrequest;70F180 finalweakbridge->7100C0 freescontrol','lastweakowner release'],[_NEW+'0x140b663c0.json',_NEW+'0x140710b30.json',_NEW+'0x14070f180.json',_NEW+'0x1407100c0.json']),
])
_by_id = {m['id']:m for m in MODELS}
_refbase['fields'] = [dict(f,type='JuceArrayHeader<NativeWeakPtr<NativeAudioRenderRequest>>',ownership='ownsweakpairs only;B41920 CAS-promotes SAMErequest pointer, filtersactive/state andoptionallykind4/6,retainsstrongpairs inoutarray;B43050 cancelsunderrequest.lock120 thenreleasesweakarray') if f['offset']==64 else f for f in _refbase['fields']]
_refbase['relationships'] += [dict(target='NativeAudioRenderRequest',relation='factoryB58AA0 creates856Brequest;engineowningqueue holdsstrong,ref.weak_jobs64 onlyweak',evidence=[_NEW+'0x140b58aa0.json',_NEW+'0x140b40da0.json',_NEW+'0x140b663c0.json']),dict(target='NativeAudioJobSubscription',relation='sharedstate40 arrayborrowsrequest.subscription64 addresses',evidence=[_NEW+'0x140b65ea0.json'])]
_refbase['evidence'] += [_NEW+'0x140b58aa0.json',_NEW+'0x140b40da0.json',_NEW+'0x140b41920.json']
_refbase['unresolved'] = []
_by_id['NativeAudioRequestLane']['limitations'] = ['Only ownedString8/vector16 areconsumed inselectedcleanup;prefix0..7 andtail40..55 arenotassignedinvented membersemantics.']
_by_id['NativeAudioRenderRequest']['limitations'] = ['Selectedconstructors/ordinarycallbackconsumers andownedcleanup aremodeled; rawinitializationstorage doesnotassertfriendlyalgorithmfields. Virtualbackend/result implementation algorithms andexternalstatistics subsystem are not reconstructed; theirdirectlyconsumed fields/ownershipcontracts remainexplicit. Reservation/buffer/queuedrecord types remainminimumcleanupviews, not wholeallocation sizeofclaims. No voiceavailabilityworkflow orhostcallperformed.']
MODELS.append(_model('NativeAudioReleaseOwnerReadView',dict(minimum_access_bytes=56,applicability='retainedsharedpayload selectedstatsread; no concreteallocation/classsizeofassertion'),[
    _field('text',48,'JuceString','B5C7D0 temporarilyretains/releases memberString foroptionalstatistics;otherpayloadfieldsunconsumed bydeferredreleasequeue',_NEW+'0x140b5c7d0.json'),
],[],['Externallyselectedenginepayload assignedrequest704','request704 anddeferredreleaseenvelope retainsharedowner;selectedstatsreadsString48 synchronously','sharedcontrol strongdispose/finalweak usesselectedvirtualcontrolABI;no concretepayloadlayout beyondselectedmember asserted','laststrongowner release'],[_NEW+'0x140b5c7d0.json',_NEW+'0x140747bf0.json'],kind='retained_payload_access_contract'))
_by_id = {m['id']:m for m in MODELS}
_request = _by_id['NativeAudioRenderRequest']
_request['fields'] = [dict(f,name='release_owner',type='NativeSharedPtr<NativeAudioReleaseOwnerReadView>',ownership='retainedsharedpayload;optionalstats borrowsString48;deferredreleaseenvelope retainscopy untilresultdestruction;NO callbackdispatch') if f['offset']==704 else dict(f,ownership='ownsnullablepolymorphic result;747BF0 consumes intodeferred-destructionenvelope, no delivery/invocation') if f['offset']==720 else f for f in _request['fields']]
_request['relationships'].append(dict(target='NativeAudioReleaseOwnerReadView',relation='retained704;stats readsString48;deferredqueue retainsowner solelythroughcleanup',evidence=[_NEW+'0x140b5c7d0.json',_NEW+'0x140747bf0.json']))
_request['lifetime']['release'] = _request['lifetime']['release'].replace('publishesmovedresult720','defersdestructionofmovedresult720')
for _r in _request['relationships']:
    if _r['target']=='NativeAudioOwnedResultInterface':_r['relation']='owns248/720;720 transferredintodeferred-destructionqueue, not delivered'
_oi = _by_id['NativeAudioOwnedResultInterface']
_oi['lifetime']['retain'] = 'uniqueowner untildeferred-destructionqueuetransfer;retainedsharedowner ensuresassociatedpayload remainsaliveuntilcleanup'
_oi['lifetime']['release'] = 'requestbase248 andunmoved720 callvirtualslot0(flags1);747BF0 consumes720 intodeferred-destructionenvelope, whosecleanupvirtualdeletes it'
_oi['lifetime']['invalidation'] = 'owner disposal ordeferredqueueretirement;no callbackdispatch'
# Reviewed finite cached-backend owner proposal; reuse existing8B record model.
MODELS.extend([
    _model('NativeBackendAvailabilityState',dict(storage_extent_bytes=456,minimum_access_bytes=456,applicability='embeddedbackend+88 selected member/ownercontract; no standaloneallocationassertion'),[
        _field('timeout',0,'int32','D93D40 usesastimedwait duration;B463C0 viewreadsbackend88',_NEW+'0x140d93d40.json'),
        _field('lock',8,'WindowsCriticalSection','40B OSresource;nextlock56 leavesparent-reservedbytesuninterpreted',_NEW+'0x140d93f20.json'),
        _field('resize_lock',56,'WindowsCriticalSection','second40B OSresource;D93F20 deletesbeforelock8',_NEW+'0x140d93f20.json'),
        _field('changed',104,'NativeWaitableEvent','embedded168B;D93D40 signalsafterresize',_NEW+'0x140d93d40.json'),
        _field('quiescent',272,'NativeWaitableEvent','embedded168B;resizewaitsfornonquiescentrecords withtimeout0',_NEW+'0x140d93d40.json'),
        _field('records',440,'JuceArrayHeader<NativeAudioBlockReadState*>','owns8B allocationsandpointerbacking;D93D40 grows/79E800 compacts andrawdeletesremoved suffix',_NEW+'0x14079e800.json'),
    ],[('NativeWaitableEvent','embedded104/272 exact168B',_NEW+'0x140d93d40.json'),('NativeAudioBlockReadState','ownsarray440 records;8Ballocationproven',_NEW+'0x140d93d40.json')],
    ['D93D40 growswithseparateoperator_new8 zeroQWORDrecords;parentbackendconstructsstate','Shrinkwaitsforrecord.state4==0 andcount0<=0,marksstate4=1 before79E800 compaction/removal;readerretainscountunderlock8','D93F20 raw-freesallremainingrecords/backing,deleteslocks56/8;79E800 raw-freesremovedrecords andtemporarypointerbuffer','backenddisposal'],
    [_NEW+'0x140d93d40.json',_NEW+'0x140d93f20.json',_NEW+'0x14079e800.json',_NEW+'0x140b463c0.json']),
    _model('NativeBackendThreadNode',dict(minimum_access_bytes=40,applicability='selectedtree-node ownerview; no standaloneallocationstrideassertion'),[
        _field('left',0,'NativeBackendThreadNode*','treeinternalnonowninglink',_NEW+'0x140710820.json'),
        _field('parent',8,'NativeBackendThreadNode*','treeinternalnonowninglink',_NEW+'0x140d94cd0.json'),
        _field('right',16,'NativeBackendThreadNode*','treeinternalnonowninglink',_NEW+'0x140710820.json'),
        _field('nil',25,'uint8','sentinelmarker;subtreecleanupstopswhennonzero',_NEW+'0x140710820.json'),
        _field('thread',32,'NativeThread*','borrowedpayload;observer signalsdefault_event312/removeslistenerfrom496;neverdeletesthread',_NEW+'0x140d94cd0.json'),
    ],[('NativeThread','borrowsregisteredthread32',_NEW+'0x140d94cd0.json')],
    ['Externallypopulatedobserver-ownedtree','nodes/sentinelownedbyobserver;NativeThread payloadborrowed','79EA80/710820 recursivelyfreenodes/sentinel withoutpayloaddelete','observerdisposal'],[_NEW+'0x140d94cd0.json',_NEW+'0x14079ea80.json',_NEW+'0x140710820.json']),
    _model('NativeBackendThreadObserver',dict(storage_extent_bytes=72,minimum_access_bytes=64,vtable='0x1415B5528',applicability='parentbackend568..639 reservation;headerword64 notconsumed byselectedcleanup'),[
        _field('vtable',0,'native observer table*','D94CD0 installs1415B5528',_NEW+'0x140d94cd0.json'),
        _field('lock',8,'WindowsCriticalSection','40B OSstate;unaccessed48..55 nottypedmembers',_NEW+'0x140d94cd0.json'),
        _field('tree_head',56,'NativeBackendThreadNode*','ownsnodegraph/sentinel;payloadthreadpointersborrowed',_NEW+'0x14079ea80.json'),
    ],[('NativeBackendThreadNode','ownshead/nodegraph56',_NEW+'0x14079ea80.json'),('NativeThread','borrowsnodepayloadthreads;usesexistingsharedNativeThreadmodel',_NEW+'0x140d94cd0.json')],
    ['Backendembeds72B reservation;selectedcleanuprevealsfirst64B access','D94CD0 locks,signals eachthread.event312 andunregistersborrowedthis fromthread.listeners496','79EA80/710820 rawfreenodes/sentinel only;D94CD0 deleteslock8','backenddisposal'],[_NEW+'0x140d94cd0.json',_NEW+'0x14079ea80.json',_NEW+'0x140710820.json']),
])
_by_id = {m['id']:m for m in MODELS}
_block = _by_id['NativeAudioBlockReadState']
_block['native_identity'] = dict(size_bytes=8,allocation_evidence=_NEW+'0x140d93d40.json')
_block['evidence'] += [_NEW+'0x140d93d40.json',_NEW+'0x140d93f20.json',_NEW+'0x14079e800.json']
_block['lifetime']['construct'] = 'D93D40 operator_new8 andzeroQWORD;availabilitystate ownsrecord'
_block['lifetime']['release'] = '79E800/D93F20 rawfreerecord;no nestedowners'
_block['limitations'] = ['Bytes5..7 zeroedbywholeQWORDinit butnotconsumed aslogicalmembers;no paddingsemanticsasserted.']
_readview = _by_id['NativeAudioBackendReadView']
_readview['relationships'].append(dict(target='NativeBackendAvailabilityState',relation='selectedstateatbackend+88;existingflatreaderfieldprojections retained',evidence=[_NEW+'0x140b463c0.json',_NEW+'0x140d93f20.json']))
_readview['fields'] = [dict(f,ownership='availabilitystate owns8B records/backing;thisviewborrowsrecordpointers underlock96;D93D40 allocates,D93F20/79E800 rawdelete') if f['offset']==528 else f for f in _readview['fields']]
_cached = _by_id['NativeCachedAudioBackendView']
_cached['fields'] += [
    _field('vtable',0,'native backend table*','primary141595780;740780 deletingentry',_NEW+'0x140740780.json'),
    _field('lifetime',8,'NativeWeakPtr','weakcontrol16 releasedlast byB4B340',_NEW+'0x140b4b340.json'),
    _field('lock',40,'WindowsCriticalSection','B4B340 enters/leavesaroundavailability shrink,then deletes',_NEW+'0x140b4b340.json'),
    _field('availability',88,'NativeBackendAvailabilityState','embedded456B selectedstate/ownercontract',_NEW+'0x140d93f20.json'),
    _field('slots',544,'JuceArrayHeader<raw slot>','ownsbacking only;count556 cleared/frees544 withoutpointeedelete;744C60 selectedsetter pendingelementwidthreview',_NEW+'0x140b4b340.json'),
    _field('slots_lock',560,'atomic int32','B4A7E0 CAS/exchange gates slotindexcleanup',_NEW+'0x140b4a7e0.json'),
    _field('thread_observer',568,'NativeBackendThreadObserver','embedded72B reservation;ownsnodegraph,borrowsthreads',_NEW+'0x140d94cd0.json'),
    _field('observer_lock',640,'WindowsCriticalSection','OSresource deletedbyB4B340',_NEW+'0x140b4b340.json'),
    _field('listeners',688,'NativeListenerListState','exact40B genericshared-ownerlist;71B880 disposal',_NEW+'0x14071b880.json'),
    _field('text728',728,'JuceString','ownedreferencecountedString;B4B340 releases',_NEW+'0x140b4b340.json'),
]
_cached['relationships'] += [dict(target='NativeBackendAvailabilityState',relation='owns/embeds88',evidence=[_NEW+'0x140d93f20.json']),dict(target='NativeBackendThreadObserver',relation='owns/embeds568',evidence=[_NEW+'0x140d94cd0.json']),dict(target='NativeListenerListState',relation='embeds688;71B880 genericownerdisposal',evidence=[_NEW+'0x14071b880.json'])]
_cached['evidence'] += [_NEW+'0x140b3c2f0.json',_NEW+'0x140b4b340.json',_NEW+'0x140d93d40.json',_NEW+'0x140d93f20.json',_NEW+'0x140d94cd0.json',_NEW+'0x14071b880.json',_NEW+'0x14079e800.json',_NEW+'0x14079ea80.json',_NEW+'0x140710820.json']
_cached['lifetime']['release'] = '740780 optionallyflushesdatabase760, B3C2F0 iteratescachekeys/usesowned32B iterator thencloses/resetsdatabase, deleteslock776,releasespath768,73DC30 databaseowner,releases744/736;B4B340 shrinksavailabilityto0,releasesString728/listeners688/lock640/observer568/slotbacking544/availability88/lock40,finallyweakcontrol16;optionalrawdelete'
_cached['native_identity']['nominal_deleting_size_bytes'] = 824
_cached['limitations'] = ['740780 sizeddelete argument824 isnotindependentfactoryallocationproof; selectedminimumaccess remains816. Unaccessedtail816..823 isnottyped. NativeBackendThreadObserver header64 andnode.color24 areunconsumedhere. No backendprocessingalgorithm orwholeclasssizeof claim.']
_cached['unresolved'] = ['Selectedslotsetter744C60 requiredtoidentify elementwidth ofownedbacking544;allfinite nestedcleanupfields andownerchains otherwiseestablished.']

# Independently reviewed deferred-destruction owner graph.
MODELS.extend([{'id': 'NativeAudioDeferredReleasePublisher',
  'kind': 'native_class',
  'native_identity': {'allocation_bytes': 72,
                      'primary_vtable': '0x141595E30',
                      'registration_vtable': '0x141595F00',
                      'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140747e30.json'},
  'fields': [{'name': 'async_update',
              'offset': 0,
              'type': 'NativeAsyncUpdateState',
              'ownership': 'inline16B base owns message8; selected primary callback747DD0 clears deferred '
                           'owners',
              'evidence': ['captures/model-inventory-20261023/functions/0x140747e30.json',
                           'captures/model-inventory-20261023/functions/0x140747dd0.json',
                           'captures/model-inventory-20261023/functions/0x140747f90.json']},
             {'name': 'global_registration',
              'offset': 16,
              'type': 'NativeGlobalRegistration',
              'ownership': 'inline8B secondary base; deleting thunk7498B0 adjusts receiver-16',
              'evidence': ['captures/model-inventory-20261023/functions/0x140747e30.json',
                           'captures/model-inventory-20261023/functions/0x1407498b0.json']},
             {'name': 'deferred_owners',
              'offset': 24,
              'type': 'NativePublisherDequeHeader<NativeAudioDeferredReleaseEnvelope*>',
              'ownership': 'owns proxy/map/16B blocks and8B envelope pointers; generic40B header reused',
              'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
                           'captures/model-inventory-20261023/functions/0x140748c50.json']},
             {'name': 'spin_lock',
              'offset': 64,
              'type': 'atomic int32',
              'ownership': 'CAS0->1 spin/yield; queue push and async clear execute under lock',
              'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
                           'captures/model-inventory-20261023/functions/0x140747dd0.json']}],
  'relationships': [{'target': 'NativeAsyncUpdateState',
                     'relation': 'base0; F50C10 creates independently refcounted message, cancellation '
                                 'resets pending before owner release',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140747e30.json',
                                  'captures/model-inventory-20261023/functions/0x140747f90.json']},
                    {'target': 'NativeGlobalRegistration',
                     'relation': 'secondary base16; F50E40/F50D50 registration owner contract reused',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140747e30.json',
                                  'captures/model-inventory-20261023/functions/0x140747f90.json']},
                    {'target': 'NativePublisherDequeHeader',
                     'relation': 'inline40B at24;8B pointer elements, two per16B block',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
                                  'captures/model-inventory-20261023/functions/0x140748c50.json']},
                    {'target': 'NativeAudioDeferredReleaseEnvelope',
                     'relation': 'exclusive queued envelope owner; cleanup removes from back and deletes '
                                 'result before releasing retained shared pair',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
                                  'captures/model-inventory-20261023/functions/0x140748c50.json',
                                  'captures/model-inventory-20261023/functions/0x140748580.json']}],
  'lifetime': {'construct': '747E30 lazily allocates72B under global lock14191D610, guard141930042; '
                            'publishes singleton14191D640. Constructs async-update base0/registration16, '
                            'empty header24 with16B proxy, spin64=0. Reentry can returnNULL; no stronger '
                            'caller-safety claim.',
               'retain': 'Process-global owner; lookup does not retain publisher. Queue envelopes retain '
                         'their own shared pair, independently of the request owner.',
               'release': '747F90 conditionally clears global singleton, calls748C50(header24), frees16B '
                          'proxy24, unregisters secondarybase16, cancels message.pending24 then releases '
                          'owned message ref; flags&1 frees72B.7498B0 adjusts receiver-16 then calls747F90.',
               'invalidation': 'Global teardown; pending cancellation is not an arbitrary concurrent target '
                               'lifetime guarantee.',
               'evidence': ['captures/model-inventory-20261023/functions/0x140747e30.json',
                            'captures/model-inventory-20261023/functions/0x140747f90.json',
                            'captures/model-inventory-20261023/functions/0x1407498b0.json',
                            'captures/model-inventory-20261023/functions/0x140747dd0.json',
                            'captures/model-inventory-20261023/functions/0x140748c50.json',
                            'captures/model-inventory-20261023/functions/0x140748580.json']},
  'unresolved': [],
  'operation_contract': {'enqueue': '747BF0 consumes incoming local NativeSharedPtr owner and owned result '
                                    'slot, clears result slot, appends24B envelope. F50920 failed-post '
                                    'branch resets pending but does not roll back envelope insertion or '
                                    'restore ownership. ReturnAL is not an acceptance flag.',
                         'async_callback': '747DD0 holds spin64 while748C50 destroys all queued envelopes '
                                           'from BACK to FRONT, frees blocks/map and resets size/start. No '
                                           'callback/result-delivery invocation exists in this path.',
                         'teardown': '747F90 uses same748C50 cleanup without a separate callback execution '
                                     'phase.'},
  'limitations': ['Allocation68..71 is zero-initialized by constructor bulk stores; no separate selected '
                  'member role/read is established.',
                  'Queued shared payload and polymorphic result concrete schemas are not inferred from '
                  'unrelated callback/result families.',
                  'Virtual result destructor may have its own side effects; this graph only proves invoking '
                  'deleting slot0, not callback semantics.'],
  'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
               'captures/model-inventory-20261023/functions/0x140747dd0.json',
               'captures/model-inventory-20261023/functions/0x140747e30.json',
               'captures/model-inventory-20261023/functions/0x140747f90.json',
               'captures/model-inventory-20261023/functions/0x140748580.json',
               'captures/model-inventory-20261023/functions/0x140748c50.json',
               'captures/model-inventory-20261023/functions/0x1407498b0.json']},
 {'id': 'NativeAudioDeferredReleaseEnvelope',
  'kind': 'native_owned_record',
  'native_identity': {'allocation_bytes': 24,
                      'allocation_evidence': 'captures/model-inventory-20261023/functions/0x140747bf0.json'},
  'fields': [{'name': 'shared_owner',
              'offset': 0,
              'type': 'NativeSharedPtr<NativeAudioReleaseOwnerReadView>',
              'ownership': 'owned strong pair copied/retained from request704/712 through caller local; '
                           'opaque concrete pointee, not established as NativeAudioReferenceCallbackState',
              'evidence': ['captures/model-inventory-20261023/functions/0x140b5c7d0.json',
                           'captures/model-inventory-20261023/functions/0x140747bf0.json',
                           'captures/model-inventory-20261023/functions/0x140748580.json']},
             {'name': 'result',
              'offset': 16,
              'type': 'NativeAudioOwnedResultInterface* or NULL',
              'ownership': 'exclusive virtual-delete owner; moved from request720 via local slot; cleanup '
                           'invokes slot0(flags1)',
              'evidence': ['captures/model-inventory-20261023/functions/0x140b5c7d0.json',
                           'captures/model-inventory-20261023/functions/0x140747bf0.json',
                           'captures/model-inventory-20261023/functions/0x140748580.json']}],
  'relationships': [{'target': 'NativeSharedPtr',
                     'relation': 'owns one strong reference; cleanup strong8-- then dispose slot0 and '
                                 'implicitweak12--/slot1 on last owner',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
                                  'captures/model-inventory-20261023/functions/0x140748580.json']},
                    {'target': 'NativeAudioReleaseOwnerReadView',
                     'relation': 'retainsassociatedowner;onlyrequeststats readsString48,no '
                                 'payloadreadinthiscleanup',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140b5c7d0.json']},
                    {'target': 'NativeAudioOwnedResultInterface',
                     'relation': 'owns16 untilvirtualdeleteflags1',
                     'evidence': ['captures/model-inventory-20261023/functions/0x140748580.json']}],
  'lifetime': {'construct': '747BF0 allocates24B, moves and clears result inputslot, increments copied '
                            'sharedcontrol strong8 and stores pointer/control0/8. On exit consumes local '
                            'incoming shared owner; request original pair is released separately by B5C7D0.',
               'retain': 'Publisher deque exclusively owns envelope allocation; shared pair owns only its '
                         'actual unknown pointee; result is exclusively held until deletion.',
               'release': '748580(slot_address) on nonNULL envelope first invokes result16 deleting '
                          'slot0(flags1), then releases sharedcontrol8 strong/implicitweak, then frees24B '
                          'envelope. Queue backing is separately disposed by748C50.',
               'invalidation': 'Async queue clear or publisher teardown; no borrowed result delivery is '
                               'proved.',
               'evidence': ['captures/model-inventory-20261023/functions/0x140b5c7d0.json',
                            'captures/model-inventory-20261023/functions/0x140747bf0.json',
                            'captures/model-inventory-20261023/functions/0x140748c50.json',
                            'captures/model-inventory-20261023/functions/0x140748580.json']},
  'unresolved': [],
  'limitations': ['Not the computed publisher32B envelope: no weak publisher pair or event8 fields are '
                  'present here.',
                  'No evidence of callback invocation by748580/747DD0; do not call this generic result '
                  'delivery.'],
  'evidence': ['captures/model-inventory-20261023/functions/0x140747bf0.json',
               'captures/model-inventory-20261023/functions/0x140748580.json',
               'captures/model-inventory-20261023/functions/0x140748c50.json',
               'captures/model-inventory-20261023/functions/0x140b5c7d0.json']}])
_by_id = {m['id']:m for m in MODELS}
_cached['fields'] = [dict(f,type='JuceArrayHeader<uint8>',ownership='ownsBYTEbacking;744C60 writesdata[index] orappendsONE BYTE whenindex>=count;B4B340 clearscount/freesbacking,no pointees') if f['offset']==544 else f for f in _cached['fields']]
_cached['evidence'].append(_NEW+'0x140744c60.json')
_cached['unresolved'] = []
_by_id['NativeAudioDeferredReleasePublisher']['relationships'].append(dict(target='NativeAudioRenderRequest',relation='requestdtor transfers720 result andretains704 owner fordeferreddestruction ONLY',evidence=[_NEW+'0x140b5c7d0.json',_NEW+'0x140747bf0.json']))
_request['relationships'].append(dict(target='NativeAudioDeferredReleasePublisher',relation='747BF0 consumesunique720 result andlocal704sharedpair intodeferred-destructionqueue,no callbackdelivery',evidence=[_NEW+'0x140b5c7d0.json',_NEW+'0x140747bf0.json']))
# Positive audit: the 32B temporary is call data even though it is not persisted.
_iterator_evidence = [_NEW+'0x140'+va+'.json' for va in ('b3c2f0','d988c0','d98e10','d98ce0','d98c50')]
MODELS.append(_model('NativeCachedDatabaseKeyIterator',
    dict(allocation_bytes=32, allocation_evidence=_NEW+'0x140b3c2f0.json'),
    [_field('database',0,'ComputedPersistentDatabase*','borrowed from cached backend760; iterator does not release database',_NEW+'0x140b3c2f0.json'),
     _field('cursor',8,'opaque native database cursor* or NULL','owned conditionally: D98E10 allocates392 or888 bytes through A16270, initializes with A527C0; D988C0 unlinks and raw-frees only when cursor+8 isNULL, then always clears this slot',_NEW+'0x140d988c0.json'),
     _field('transaction',16,'opaque native database transaction* or NULL','owned acquisition from A5A180; D988C0 optionally calls A59DC0 when handle+8 nonNULL, then A59E00(handle,0x200022), clears slot; same failure cleanup in D98E10',_NEW+'0x140d98e10.json'),
     _field('valid',24,'uint8','D98E10 first-position result and D98C50 next-position result; D98CE0 requires valid and cursor before producing copied key',_NEW+'0x140d98c50.json')],
    [('ComputedPersistentDatabase','borrows backend database during synchronous key scan; iterator is disposed before backend closes/releases database',_NEW+'0x140b3c2f0.json'),
     ('NativeStdString','D98CE0 writes copied current key to caller-owned32B string via701380; B3C2F0 disposes key and prefix temporaries by their heap/inline string capacity',_NEW+'0x140b3c2f0.json')],
    ('B3C2F0 allocates32B, stores borrowed database0, clears8/16 and valid24; D98E10 initializes first position and returns AL boolean',
     'Not copyable/retained by observed path; cursor and transaction are opaque internal database handles, not shared_ptr or native model wrappers',
     'B3C2F0 calls D988C0 then frees32B iterator on normal success/end/failure branches; database owner is separate',
     'D98C50 advances with native operation8; updates valid24. D98CE0 returns AL success and copies current key, never transfers cursor/page storage'),
    _iterator_evidence,kind='native_temporary'))
_iterator=MODELS[-1]
_iterator['native_protocol']=dict(
    input_output='D98E10(this)->AL first-position success; D98C50(this)->AL next-position success; D98CE0(this,NativeStdString*out)->AL key-copy success. Failed key-copy leaves output caller-owned; caller initializes/releases it.',
    cursor_handle_contract='Opaque database algorithm state. D98E10 chooses392/888B allocation, cursor+8 controls raw-free eligibility, +24 borrows transaction, +32 is uint32 unlink bucket, +68 DWORD flags. Database helper manages internal pages/stacks; no C++ model size or application payload type inferred from these handles.',
    transaction_handle_contract='Opaque database ABI: D98E10 acquires handle, reads status byte124 and native words for cursor initialization; cleanup checks handle+8, then calls native transaction release. These are internal handle accesses, not an additional script argument/result or persistent model payload.')
_iterator['limitations']=['Bytes25..31 are not accessed by selected scan; no asserted padding meaning. Database cursor/page/tree algorithm and all general transaction semantics are outside this handle contract; observed392/888B allocation sizes do not describe a reusable cursor struct.']
_cached['relationships'].append(dict(target='NativeCachedDatabaseKeyIterator',relation='B3C2F0 owns32B temporary for database key scan and disposes it before closing database; temporary key strings are separately caller-owned',evidence=_iterator_evidence))
_by_id={m['id']:m for m in MODELS}
# Remove labels left over from the superseded hypothesis, without changing facts.
_refbase['limitations']=[s.replace('counter_sample512','rounded_value512') for s in _refbase.get('limitations',[])]
for f in _refbase['fields']:
    if f['offset']==520:
        f['ownership']=f['ownership'].replace('splits/sorts','sorts')
# The concrete control is produced by the reference registration path, not owned
# as a child allocation by the request. Keep the weak/strong distinction explicit.
_by_id['NativeAudioReferenceBase']['relationships'].append(dict(
    target='NativeAudioRenderRequestControl',
    relation='B40DA0 calls B663C0 through borrowed engine32 to construct24B control around raw request; engine queue retains strong ownership; weak_jobs64 stores weak handles to this concrete control and increments weak12 only',
    evidence=[_NEW+'0x140b40da0.json',_NEW+'0x140b663c0.json']))
