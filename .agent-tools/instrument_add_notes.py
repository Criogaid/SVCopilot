#!/usr/bin/env python3
"""Instrument MainThreadAddNotesCallback with failure-point status codes."""
p = 'sdk/src/sv_rpc_dispatcher.c'
src = open(p, encoding='utf8').read()

old = """static void MainThreadAddNotesCallback(void* param) {
    RpcAddNotesParam* p = (RpcAddNotesParam*)param;
    sv_project_t* proj = sv_get_current_project();
    if (!proj) return;

    if (p && p->noteCount > 0) {
        sv_track_t* trk = sv_project_get_track(proj, p->trackIndex);
        if (trk) {
            sv_note_group_t* grp = sv_track_get_main_group(trk);"""
new = """static void MainThreadAddNotesCallback(void* param) {
    RpcAddNotesParam* p = (RpcAddNotesParam*)param;
    p->status = 99; /* proof-of-run marker */
    sv_project_t* proj = sv_get_current_project();
    if (!proj) { p->status = 1; return; }

    if (p && p->noteCount > 0) {
        sv_track_t* trk = sv_project_get_track(proj, p->trackIndex);
        if (!trk) { p->status = 2; return; }
        {
            sv_note_group_t* grp = sv_track_get_main_group(trk);"""
assert old in src, 'A'
src = src.replace(old, new, 1)

old = """            if (grp) {
                for (int i = 0; i < p->noteCount; i++) {
                    sv_note_t* n = sv_note_create();
                    if (!n) continue;"""
new = """            if (!grp) { p->status = 3; return; }
            {
                int added = 0;
                for (int i = 0; i < p->noteCount; i++) {
                    sv_note_t* n = sv_note_create();
                    if (!n) continue;
                    added++;"""
assert old in src, 'B'
src = src.replace(old, new, 1)

old = """    sv_project_new_undo_record(proj);
}


int sv_rpc_dispatch"""
new = """    sv_project_new_undo_record(proj);
    p->status = 0; p->added = added;
    }
    }
}


int sv_rpc_dispatch"""
assert old in src, 'C'
src = src.replace(old, new, 1)

old = '} RpcAddNotesParam;'
new = ('    int status;   /* 0=ok 1=noProj 2=noTrack 3=noMainGroup 99=ran-no-status */\n'
       '    int added;\n'
       '} RpcAddNotesParam;')
assert old in src, 'D'
src = src.replace(old, new, 1)

# response: add diag fields
marker = '\\"refreshed\\":true}}"'
assert marker in src, 'E'
src = src.replace(
    'req_id, track_idx, task_param.noteCount, (long long)total_duration);',
    'req_id, task_param.status, task_param.added, track_idx, task_param.noteCount, (long long)total_duration);', 1)
old_resp = '{\\"status\\":\\"ok\\",\\"trackIndex\\":%d,\\"notesCount\\":%d,\\"durationBlick\\":%lld,\\"refreshed\\":true}'
new_resp = '{\\"status\\":\\"ok\\",\\"diagStatus\\":%d,\\"added\\":%d,\\"trackIndex\\":%d,\\"notesCount\\":%d,\\"durationBlick\\":%lld,\\"refreshed\\":true}'
assert old_resp in src, 'F'
src = src.replace(old_resp, new_resp, 1)

open(p, 'w', encoding='utf8', newline='').write(src)
print('instrumented OK')
