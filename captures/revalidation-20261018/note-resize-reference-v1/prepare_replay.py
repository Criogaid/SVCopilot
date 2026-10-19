"""Extend the reviewed raw replay for source-defined Ref aliases and counts."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=(ROOT/'tools/verify_note_resize_live.py').read_text(encoding='utf-8')
def replace(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
replace('Independently replay file-based resize, adjacent snapshots and actual history.','Independently replay existing nonzero Ref admission, shared Notes and resize.')
replace('from extract_note_resize_ida import ROOT,BATCH','from note_resize_reference_cases import ROOT,BATCH,PRIOR,cases')
replace('a=p.parse_args();','p.add_argument("--admission",action="store_true");a=p.parse_args();')
replace("'adjacentPhases':0}","'adjacentPhases':0,'aliasCNoteRecords':0,'aliasCValues':0,'negativeCanonicalNotes':0,'negativeVisibleNotes':0,'offsetSensitiveTimes':0}")
replace('Native cores/flag0, actual fixed8 grid and current zero-offset Ref; no flag1/full GUI events/other settings/grid modes/nonzero Ref offsets/individual-free/render/audio proof.','Existing nonzero sample Refs/grid8/snap1/flag0; source aliases preserved. No Ref setter/flag1/fullUI/other grid/settings/per-free/render/audio proof.')
replace("live['status']=='passed_note_resize_live'", "live['status']==('passed_note_resize_reference_admission' if a.admission else 'passed_note_resize_reference_live')")
replace("gate=load(BATCH/'edge-static-replay-v2/report.json');check('original static admission',gate['status']=='passed_note_resize_edges_static'", "gate=load(BATCH/'static-replay-v1/report.json');check('original static admission',gate['status']=='passed_note_resize_reference_static'")
replace("read=load(BATCH/'read-replay-v1/report.json')", "read=load(PRIOR/'read-replay-v1/report.json')")
start=s.index("query=q['automationWrite'];exact('sample target'");end=s.index("            for k,value in read['observations']",start)
s=s[:start]+'''query=q['automationWrite'];expected_case=next(x for x in cases(fixture,a.admission) if x['label']==step['label']);exact('source-defined complete request',query,{**{k:value for k,value in expected_case.items() if k!='label'},'admissionOnly':a.admission});ref=fixture['tracks'][query['track']]['groups'][query['ref']-1];g=next(x for x in fixture['library'] if x['uuid']==ref['groupID']);exact('source group UUID',query['uuid'],g['uuid']);source=[{k:n[k] for k in ('pitch','onset','duration')} for n in g['notes']];exact('actual source Note count',len(source),query['expectedNotes'])
            chosen=query['noteIndices'];left=query['left'];pixels=query['pixels'];s=v['noteResize'];gui=v['guiBefore'];actual_cases.append(expected_case);grid=s['gridBefore'];exact('grid/config unchanged',s['gridAfter'],grid)
''' +s[end:]
replace("snaps=[];cases=[]","snaps=[];actual_cases=[]")
replace("exact('actual undo/redo/undo',[s[k] for k in ('undo1','redo','undo2')],[True,True,True]);", "check('history only when requested',not any(k in s for k in ('undo1','redo','undo2')) if a.admission else all(s[k] for k in ('undo1','redo','undo2')));")
start=s.index('            first,adj1,delta1=state(');end=s.index("            for phase in s['phases']:",start)
s=s[:start]+'''            records=s['references'];exact('all source aliases read',len(records),len(query['referenceAliases']));target=None
            for observed,alias in zip(records,query['referenceAliases']):
                alias_ref=fixture['tracks'][alias['track']]['groups'][alias['ref']-1];exact('source alias location',[observed['track'],observed['ref']],[alias['track'],alias['ref']]);check('true nonzero Ref/group owners',observed['raw']>0 and observed['group']>0);exact('shared source UUID',observed['uuid'],g['uuid']);exact('official and C signed64 Ref offset vs file',[observed['offsetOfficial'],observed['offsetC']],[alias_ref['blickOffset']]*2)
                if alias['track']==query['track'] and alias['ref']==query['ref']:target=observed
            check('target Ref in original aliases',target is not None);exact('actual fifth pointer identity',target['raw'],s['targetRef']);check('all aliases share one actual group',all(x['group']==target['group'] for x in records));check('target source offset nonzero',ref['blickOffset']>0)
            if a.admission:first=second=source;adj1=adj2=None;delta1=delta2=0
            else:first,adj1,delta1=state(source,chosen,left,pixels[0],grid,ref['blickOffset']);second,adj2,delta2=state(source,chosen,left,pixels[1],grid,ref['blickOffset'],adj1,first)
            zero1,zero_adj,_=state(source,chosen,left,pixels[0],grid,0);zero2,_,_=state(source,chosen,left,pixels[1],grid,0,zero_adj,zero1)
            flat=g['parameters'][query['type']]['points'];points=[[flat[i],struct.unpack('<f',struct.pack('<f',flat[i+1]))[0]] for i in range(0,len(flat),2)]
            if not a.admission and step['label'].endswith('minimum'):check('nonaligned minimum is not one local grid unit',first[chosen[0]]['duration']==second[chosen[0]]['duration']>=grid['minimum'] and second[chosen[0]]['duration']!=705600000//8)
            if step['label']=='origin-negative':check('global origin clamp permits negative local onset',source[0]['onset']==0 and -ref['blickOffset']<first[0]['onset']<0 and second[0]['onset']==-ref['blickOffset'])
            expected_names=['selected'] if a.admission else ['selected','prepared','resized1','resized2','committed','undo','redo','restored'];exact('actual phases',[x['phase'] for x in s['phases']],expected_names);clones={};original_storage=None
''' +s[end:]
replace("exact('all12actual Notes',len(phase['allNotes']),12)","exact('all source actual Notes',len(phase['allNotes']),len(source))")
replace("                    r['counts']['noteRecords']+=1;", "                    r['counts']['negativeCanonicalNotes']+=n['canonical']['onset']<0;r['counts']['negativeVisibleNotes']+=n['sdk']['onset']<0\n                    if name in ('resized1','resized2'):r['counts']['offsetSensitiveTimes']+=sum(n['canonical'][key]!=(zero1 if name=='resized1' else zero2)[i][key] for key in ('onset','duration'))\n                    r['counts']['noteRecords']+=1;")
needle="                exact('Automation unchanged',phase['trees']"
at=s.index(needle)
s=s[:at]+'''                exact('all live alias phase records',len(phase['aliases']),len(records))
                for alias,observed in zip(phase['aliases'],records):
                    exact('same alias Ref/group/offset',[alias['reference'],alias['group'],alias['offset']],[observed['raw'],observed['group'],observed['offsetC']]);exact('all alias Notes read',len(alias['notes']),len(source))
                    for i,n in enumerate(alias['notes']):exact('same shared Note pointer',n['raw'],phase['allNotes'][i]['raw']);exact('actual alias C values vs source/snapshot oracle',{k:n[k] for k in ('pitch','onset','duration')},visible[i]);r['counts']['aliasCNoteRecords']+=1;r['counts']['aliasCValues']+=3
''' +s[at:]
replace("exact('two native resize calls',len(s['resizeCalls']),2)","exact('native resize call count',len(s.get('resizeCalls',[])),0 if a.admission else 2)")
replace("zip(s['resizeCalls'],pixels)","zip(s.get('resizeCalls',[]),pixels)")
replace("('Note.getOnset','Note.getDuration') else 0x1415C0CC0", "('Note.getOnset','Note.getDuration','NoteGroupReference.getTimeOffset') else 0x1415C0CC0")
replace("exact('288official getters per case',note_calls,{k:96 for k in note_calls});exact('full method records per case',len(s['calls']),332+len(chosen))", "exact('official getters per case',note_calls,{k:len(source)*(1 if a.admission else 8) for k in note_calls});exact('full method records per case',len(s['calls']),(1 if a.admission else 8)*(5+3*len(source))+4+len(chosen)+len(records))")
replace("exact('requested cases actually exercised',cases,live['cases']);exact('baseline plus action/restored per case',len(snaps),1+2*len(cases))", "exact('source cases actually exercised',actual_cases,cases(fixture,a.admission));exact('requested source cases',actual_cases,live['cases']);exact('baseline/preserved plus case steps',len(snaps),2+(1 if a.admission else 2)*len(actual_cases))")
replace("[Path(owner['fixture']['copy']).as_posix()]*len(cases)","[] if a.admission else [Path(owner['fixture']['copy']).as_posix()]*len(actual_cases)")
replace("r['status']='passed_raw_note_resize_live'", "r['status']='passed_raw_note_resize_reference_admission' if a.admission else 'passed_raw_note_resize_reference_live'")
p=ROOT/'tools/verify_note_resize_reference_live.py';assert not p.exists();p.write_text(s,encoding='utf-8')
