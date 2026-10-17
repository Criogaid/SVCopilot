#!/usr/bin/env python3
"""Add diag.chain RPC: dump raw values of the track->mainGroup chain step by step."""
p = 'sdk/src/sv_rpc_dispatcher.c'
src = open(p, encoding='utf8').read()

anchor = '    if (strcmp(method, "session.eval") == 0) {'
assert anchor in src
diag = '''    if (strcmp(method, "diag.chain") == 0) {
        char buf[512];
        sv_project_t* proj = sv_get_current_project();
        if (!proj) { snprintf(out_response, max_response_len, "{\\"jsonrpc\\":\\"2.0\\",\\"id\\":%s,\\"result\\":{\\"proj\\":null}}", req_id); return 0; }
        sv_track_t* trk = sv_project_get_track(proj, 0);
        unsigned long long rawCnt = trk ? *(unsigned int*)((char*)trk + 0x614) : 0;
        unsigned long long arr = trk ? *(unsigned long long*)((char*)trk + 0x608) : 0;
        unsigned long long r0 = (trk && arr) ? *(unsigned long long*)arr : 0;
        unsigned long long tgt = r0 ? *(unsigned long long*)((char*)r0 + 0x200) : 0;
        snprintf(buf, sizeof(buf),
                 "{\\"proj\\":\\"%llx\\",\\"trk\\":\\"%llx\\",\\"rawCnt614\\":%llu,\\"arr608\\":\\"%llx\\",\\"ref0\\":\\"%llx\\",\\"tgt200\\":\\"%llx\\"}",
                 (unsigned long long)(uintptr_t)proj, (unsigned long long)(uintptr_t)trk,
                 rawCnt, arr, r0, tgt);
        snprintf(out_response, max_response_len, "{\\"jsonrpc\\":\\"2.0\\",\\"id\\":%s,\\"result\\":%s}", req_id, buf);
        return 0;
    }

'''
src = src.replace(anchor, diag + anchor, 1)
open(p, 'w', encoding='utf8', newline='').write(src)
print('diag.chain added')
