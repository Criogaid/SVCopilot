"""Persist static acoustic setter distinctions; no host calls or type edits."""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-setters-v1'
FACTS={
    'static-v1/refSetVoiceInvoker.json':
    'STATIC BODY(env-cell,Var*out,CallContext*),argc1; extraction label Invoker '
    'is historical, closure slot2 is B8DB40. Typed Ref plus ordinary DynamicObject '
    'input; typed Track parent/pending+618 guard, C118F0 actual index, C10350 '
    'prepare. Sparse scalar fields, C0CD60(Ref,byte1) BEFORE C0F780(track,index,-1,1). '
    'Spacing finite bounds0.5/2.0, consonant0/2.0; NaN semantics must follow '
    'COMISS/MINSS, not inherited decompiler fmin. SDK currently raw-writes with '
    'mainRef subtraction/index0 and wrong postcommit Note dirty: UNFIXED parity '
    'defect. No runtime setter/input-owner proof.',
    'static-v2/refSetVoiceClosure.json':
    'STATIC actual closure141599AC0 slot2. RCX+=8 supplies env cell to BODY '
    'BAB510; RDX result preserved/returned inRAX, R8 context unchanged. '
    'Not a callable void(Ref*,voice*) setter. No new live call.',
    'static-v2/refSetVoiceNotify.json':
    'STATIC effective inputs RCX=Ref*, DL=flag, return ignored by BAB510. '
    'Allocates32B event, compares ref+210 snapshot/acoustic state and tail-calls '
    'D9B120. Official setVoice invokes this BEFORE Track commit. This is not '
    'Note::dirty(Group*), and inherited double return type is unproved. No live call.',
    'static-v2/refIndex.json':
    'STATIC Ref index: nonzero byte+50 returns0. Otherwise index-provider* '
    'at+28, virtual slot4(provider,Ref)+1; NULL yields0. +28 is not Track parent. '
    'BAB510 obtains Track separately through virtual parent+RTTI. Main/extra '
    'handling cannot be replaced by Ref address minus3F0h. No live index call.'
}


def annotate(db,output):
    assert json.loads((BATCH/'static-replay-v1/report.json').read_bytes())['status']=='passed_static_legacy_defects_unfixed'
    return append_notes(db,output,batch=BATCH,facts=FACTS)
