#!/usr/bin/env python3
"""Layered split of sdk/src/sv_live.c (2026-10-17).

L0 sdk/include/sv_layout.h      - VA constants, is_valid_ptr (truth)
L1 sdk/src/sv_access.c          - object graph navigation & field reads/writes
L2 sdk/src/sv_cores.c           - host native core invocation & session model
L3 sdk/src/sv_live.c            - public API: validation + orchestration
L5 sdk/src/sv_rpc_dispatcher.c  - JSON-RPC adapter (unchanged)
"""
import re

SRC = 'sdk/src/sv_live.c'
src = open(SRC, encoding='utf8').read()
lines = src.split('\n')

sections = [
    (16,   'VA'), (117, 'STATE'), (205, 'NOTE'), (359, 'GROUP'), (438, 'NGR'),
    (469,  'TRACK'), (544, 'AUTO'), (588, 'TIME'), (643, 'PROJ'), (740, 'EDIT'),
    (783,  'MIXER'), (892, 'PLAY'), (933, 'TRAJ'), (954, 'MATH'), (991, 'VOICE'),
    (1132, 'NGRCREATE'), (1175, 'SESSION'), (1289, 'EVAL'), (1317, 'CHAIN'),
]
sec_of = {}
for i, (start, tag) in enumerate(sections):
    end = sections[i+1][0] if i+1 < len(sections) else len(lines)+1
    sec_of[tag] = (start, end)

def slice_tag(tag):
    s, e = sec_of[tag]
    return '\n'.join(lines[s-1:e-1]).rstrip('\n')

def extract_fn(text, name):
    pat = re.compile(
        r'((?:^/\*[^\n]*\n(?: \*[^\n]*\n)*? \*/\n)?)'
        r'((?:static\s+)?[A-Za-z_][A-Za-z0-9_ \*]*?\b' + re.escape(name) + r'\s*\()', re.M)
    m = pat.search(text)
    if not m:
        return text, None
    start = m.start()
    bi = text.find('{', m.end(2)-1)
    depth, i, end = 0, bi, None
    while i < len(text):
        c = text[i]
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                end = i+1
                break
        i += 1
    if end is None:
        return text, None
    while end < len(text) and text[end] == '\n': end += 1
    return text[:start] + text[end:], text[start:end]

# --- pipeline fns out of NOTE -> cores
note_sec = slice_tag('NOTE')
pipeline_fns = []
for name in ('host_note_mutate_in_group', 'host_note_mutate_bare',
             'mutate_pitch_cb', 'mutate_onset_cb', 'mutate_duration_cb',
             'mutate_lyrics_cb', 'mutate_phonemes_cb'):
    note_sec, fn = extract_fn(note_sec, name)
    if fn: pipeline_fns.append(fn)
    else: print('WARN not found in NOTE:', name)

# --- accessors out of STATE -> access
state_sec = slice_tag('STATE')
access_overrides = []
for name in ('sv_is_ready', 'sv_get_current_project', 'sv_get_editor', 'sv_get_playback_control'):
    state_sec, fn = extract_fn(state_sec, name)
    if fn: access_overrides.append(fn)
    else: print('WARN not found in STATE:', name)

va_block = slice_tag('VA')

cores_body = '\n\n'.join([state_sec.rstrip(), slice_tag('PROJ'), slice_tag('NGRCREATE'),
                          slice_tag('SESSION'), slice_tag('EVAL').rstrip()]).rstrip()
cores_body += ('\n\n/* ---- note mutation pipeline (host-exact, ledger SS14) ---- */\n\n'
               + '\n\n'.join(pipeline_fns))

access_body = '\n\n'.join([note_sec.rstrip(), slice_tag('GROUP'), slice_tag('NGR'),
                           slice_tag('TRACK'), slice_tag('CHAIN')] +
                          ['/* ---- state accessors ---- */\n\n' + '\n\n'.join(access_overrides)])

live_body = '\n\n'.join([slice_tag(t) for t in ('AUTO','TIME','EDIT','MIXER','PLAY','TRAJ','MATH','VOICE')])

# de-static crossing symbols
for name in ('host_note_mutate_in_group', 'host_note_mutate_bare'):
    cores_body = re.sub(r'(\n)static (\w[\w \*]*?\b' + name + r'\s*\()', r'\1\2', cores_body)
for g in ('g_activeProject', 'g_activeEditor', 'g_activePlayback', 'g_initialized',
          'g_sessionEnv', 'g_sessionCommitCount', 'g_sessionActive'):
    cores_body = re.sub(r'(^\s*)static (\w[\w \*]*?' + g + r'\s*(?:=|;))', r'\1\2', cores_body, flags=re.M)

header = '''#ifndef SV_LAYOUT_H
#define SV_LAYOUT_H
/* ============================================================================
 * Layer 0 - Verified memory layout truth (single source of offsets/VAs).
 * Base 0x140000000, non-ASLR. Evidence: docs/ARTIFACT_VERIFICATION.md
 * ============================================================================ */
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

''' + va_block + '''

/* pointer sanity guard shared by all layers */
static inline bool sv_is_valid_ptr(const void* ptr) {
    uintptr_t p = (uintptr_t)ptr;
    return p > 0x10000 && p < 0x7FFFFFFFFFFFULL;
}

#endif /* SV_LAYOUT_H */
'''

internal = '''#ifndef SV_INTERNAL_H
#define SV_INTERNAL_H
/* Internal cross-layer contracts (not public ABI). */
#include "sv_sdk.h"
#include "sv_layout.h"
#define is_valid_ptr sv_is_valid_ptr

/* sv_access.c (L1) */
sv_project_t* sv_get_current_project(void);
sv_editor_t*  sv_get_editor(void);
sv_playback_t* sv_get_playback_control(void);

/* sv_cores.c (L2) */
sv_error_t host_note_mutate_in_group(sv_note_t* note, sv_note_group_t* grp,
                                     void (*mutate_fn)(sv_note_t*, void*), void* arg);
void host_note_mutate_bare(sv_note_t* note, void (*mutate_fn)(sv_note_t*, void*), void* arg);
extern void* g_sessionEnv;
extern int   g_sessionCommitCount;
extern bool  g_sessionActive;

#endif /* SV_INTERNAL_H */
'''

COMMON_INC = '''#include "../include/sv_sdk.h"
#include "sv_internal.h"
#include "sv_layout.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>
'''

open('sdk/include/sv_layout.h', 'w', encoding='utf8', newline='').write(header)
open('sdk/src/sv_internal.h', 'w', encoding='utf8', newline='').write(internal)
open('sdk/src/sv_access.c', 'w', encoding='utf8', newline='').write(
    '/* Layer 1 - object graph navigation & field access */\n' + COMMON_INC + '\n' + access_body + '\n')
open('sdk/src/sv_cores.c', 'w', encoding='utf8', newline='').write(
    '/* Layer 2 - host native core invocation & session model */\n' + COMMON_INC + '\n' + cores_body + '\n')
open(SRC, 'w', encoding='utf8', newline='').write(
    '/* Layer 3 - public API: validation & orchestration\n'
    ' * (object access: sv_access.c | host cores: sv_cores.c | RPC: sv_rpc_dispatcher.c) */\n'
    + COMMON_INC + '\n' + live_body + '\n')
print('split done')
