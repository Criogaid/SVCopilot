"""Append byte-backed scalar setter admission findings; save via MCP separately."""
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/mixer-setters-v1'
FACTS = {
    'static-v1/gainBody.json':
        'STATIC BODY(env-cell,Var*out,CallContext*) -> out, arity1 VOID. '
        'Typed Mixer; C11CF0 prepares owned208B snapshot in+C8, Var double '
        'conversion then finite clamp[-24,+24] into+38h, C11B30(mixer,byte1). '
        'NaN branch must follow COMISD/JA/MINSD instructions, not high-level '
        'comparison pseudocode. SDK rejects nonfinite/out-of-range inputs. '
        'Shared setter lacks adjusted full span/pending+C8 guards; new C live '
        'gate pending. No direct double(Mixer*,double) ABI from this BODY.',
    'static-v1/panBody.json':
        'STATIC same arity1 VOID/typed Mixer/owned snapshot pipeline; double '
        'finite clamp[-1,+1] into+40h. Wrapper conversion uses Var slot+20h. '
        'No NaN rejection branch inferred from pseudocode; SDK rejects invalid '
        'values explicitly. No new live setter/history/FX-preservation proof.',
    'static-v1/muteBody.json':
        'STATIC arity1 VOID; typed Mixer, prepareC11CF0 then Var boolean '
        'conversion slot+30h writes+48h, commitC11B30 history byte1. '
        'Track C API currently resolves embedded Mixer in a separate dispatch '
        'and lacks pending snapshot guard; no new C live setter admission.',
    'static-v1/soloBody.json':
        'STATIC arity1 VOID; same Mixer prepare/commit(history1), Var boolean '
        'writes+49h. Not a direct bool(Mixer*,bool) ABI. No new live setter '
        'or host pending/edit-state proof; existing getters are separate evidence.',
    'static-v1/bouncedBody.json':
        'STATIC arity1 VOID, typed Track, Var boolean conversion. If byte+48h '
        'differs, assign and post24B event14159D980 throughD9B120; equal value '
        'does not post. No Mixer prepare/commit/action construction in BODY. '
        'SDK generic undo boundary must not be mistaken for bounced undo. '
        'Registration BAA920 table141599740 checked; no new C live proof.',
    'static-v2/mixerPrepare.json':
        'STATIC effective ignored-return(Mixer*), RCX: allocate208B, '
        'C0E9E0(out,current), replace owned Mixer* at+C8, delete previous '
        'snapshot flags1 if present. It overwrites existing edit state; SDK '
        'must establish an appropriate pending-state guard before entering. '
        'No new live temporary-state or allocation-failure proof.',
    'static-v2/mixerCommit.json':
        'STATIC effective ignored-return(Mixer*,uint8 history), RCX/DL. '
        'Requires non-NULL owned snapshot+C8. Compares gain/pan/FX ->32B '
        'event14159DB40; mute/solo ->24B14159DDC0; +4A/String+50 ->24B '
        '14159D998. history!=0 unconditionally builds488B action14159DE38 '
        'new Mixer+48h/old+118h, calls Mixer virtual slot7. Clears/deletes '
        'snapshot afterward. Action construction alone does not prove live '
        'equal-value history cursor behavior. No standalone SDK core call.',
    'static-v3/actionUndo.json':
        'STATIC action14159DE38 slot2 resolves saved path to typed Mixer, '
        'snapshots current into owned+C8, C0BE50 restores OLD action+118h, '
        'commitC11B30 history0 publishes changes and clears snapshot. '
        'Return boolean only on resolved object path. No live history proof.',
    'static-v3/actionRedo.json':
        'STATIC action14159DE38 slot6 resolves typed Mixer, snapshots current, '
        'C0BE50 restores NEW action+48h, commit history0. Slot1 D9A530 skips '
        'initial perform through first-skip byte+40. static-v3 captures9 words '
        'but only7 are action slots: trailing word1416195C8 is adjacent data, '
        'not a callable slot7. static-v4 retains exact7-word table prefix.',
    'static-v4/mixerAssign.json':
        'STATIC effective Mixer*(Mixer* dst,const Mixer* src), RCX/RDX/RAX. '
        'Copies scalar/FX state and owns String+50 transfer via retain/exchange/'
        'release; C0E9E0 copy constructor initializes+C8 NULL before assignment. '
        'Assignment does not copy source+C8 or replace model ownership. '
        'Used by snapshot/history, not an SDK raw-write implementation.'
}


def annotate(db, output):
    return append_notes(db, output, batch=BATCH, facts=FACTS)
