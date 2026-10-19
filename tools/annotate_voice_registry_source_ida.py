"""Append bounded static registry-source facts using the existing annotation owner."""
from pathlib import Path
from annotate_voice_inventory_ida import annotate, checkpoint

BATCH = Path(__file__).resolve().parents[1] / 'captures/revalidation-20261018/voice-registry-source-v1'
FACTS = {
    'source-static-v1/managerRefreshNotification.json':
        'STATIC secondary-this callback: subtracts RCX8 then tail-jumpsAA6FE0. '
        'AB1360 installs table14158F160 at manager+8 and registers that pointer '
        'in product registry+C8; slot2 at14158F170 contains718420. Not callable '
        'with complete manager*. No meaningful return or live ABI proof.',
    'source-static-v1/downloadCompletion.json':
        'STATIC/PARTIAL download-completion consumer: error path shows failure '
        'dialog; success shows completion then7069B0/AA6FE0 refresh. '
        'Owned callback arguments are cleaned up. Not a pure query; full '
        'callback lifetime/signature not live verified, no invocation.',
    'source-static-v1/productOperationCompletion.json':
        'STATIC/PARTIAL voice-download result consumer: success/failure dialogs, '
        'successful branch7069B0/AA6FE0; consumes callback-owned arguments. '
        'No standalone callable ABI or runtime ownership proof; not inventory read.',
    'source-static-v1/productSessionRestore.json':
        'STATIC/PARTIAL mutable session restore. AFCA20 supplies registry+68, '
        '+30,+A8 inRCX/RDX/R8. A8CCD0 locates session file; optional nonNULL R8 '
        'allowsAF5E80 parse and717550 append of280B product records. TimerAE6C80 '
        'usesR8=NULL. Not physical DB enumeration; no cache content read/decrypted '
        'or native call. Full ownership and cache validity unverified.',
    'source-static-v1/productSessionDatePredicate.json':
        'STATIC bool(registry*): false when String+30 empty, else now_ms > '
        'int64+40 minus60000. This is session time state, not per-voice '
        'activation/readiness. No live call or observed value.',
    'source-static-v1/sessionPath.json':
        'STATIC/PARTIAL session path producer uses host data root and license/session '
        'components, fallback branch may create path. Not a pure getter or database '
        'folder enumerator. No invocation or live file/cache inspection.',
    'source-static-v1/productRecordParse.json':
        'STATIC/PARTIAL mutable parser used byAF55F0 optional product output. '
        'Splits semicolon fields and populates280B ProductRecord including+30 '
        'raw state/+40 trialExpired; returns nonempty first twoStrings. '
        'Does not itself prove physical installation or successful activation. No live call.',
    'callbacks-static-v1/productRegistryTimer.json':
        'STATIC/PARTIAL callback at primary registry table141592E80 slot1. '
        'Allocates object at+100 if absent; AF55F0(registry+68,+30,NULL) skips '
        'optional products restore. AdvancesAE1570 orAE5E00 depending state. '
        'Not pure read and must not be invoked to fill empty registry. '
        'Static path alone does not explain current live emptiness.',
    'state-static-v1/productRegistryStateStep.json':
        'STATIC/PARTIAL mutable registry state machine using raw state+60, '
        'product list+A8 and async callbacks, updates time+88 and may invoke '
        'session-refresh requestAE5E00. Not readonly inventory or an activation '
        'predicate. No request sent; current empty-registry cause unresolved.',
    'state-static-v1/productSessionRefreshRequest.json':
        'STATIC/PARTIAL request builder uses refresh_token,grant_type,client_id '
        'keys and asynchronous request machinery. Not a read-only registry '
        'refresh or supported SDK getter. No invocation, no token/cache access '
        'or credential output. Ownership/callback ABI remains runtime-unverified.',
}


def apply(db, output):
    return annotate(db, output, batch=BATCH, facts=FACTS)


def finish(db, notes, output):
    return checkpoint(db, notes, output, batch=BATCH)
