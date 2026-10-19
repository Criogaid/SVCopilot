"""Persist static publication contracts and the limited live raw-state observation."""
from pathlib import Path
from annotate_voice_inventory_ida import annotate, checkpoint

BATCH=Path(__file__).resolve().parents[1]/'captures/revalidation-20261018/voice-registry-publish-v1'
FACTS={
    'publish-static-v1/productsResponse.json':
        'STATIC/PARTIAL response consumer: AF7070 parsed status200 gates732E80 '
        'deep-copy replacement at registry+A8. Dispatches registry+C8 listener '
        'notifications via7269F0/736AC0, then callback and cleanup. This is normal '
        'product-record publication, not filesystem enumeration. No direct invocation; '
        'live-v2 only root fields observed phase0/gate0, containers empty.',
    'publish-static-v1/productsResponseParser.json':
        'STATIC/PARTIAL response parsing wrapper: F3C960 prepares representation, '
        'AF7290 parses valid representation; invalid branch returns status400 '
        'and zero array. Captured inherited one-arg signature is not a validated '
        'standalone ABI; implicit/context inputs and ownership remain unresolved. '
        'No host call or actual response/token capture.',
    'publish-static-v1/productsArraySwap.json':
        'CORRECTION STATIC: extraction label ArraySwap is misleading; '
        'effective(dest ArrayHeader*, const source ArrayHeader*) deep-copies '
        '280B elements using736650/736380, replaces destination and destroys '
        'old elements7176B0/freeA16150. Source header is not exchanged. '
        'Full failure/ownership runtime proof absent; never call as trivial header swap.',
    'publish-static-v1/registryChangedCallback.json':
        'STATIC effective listener dispatch: load [RCX] vtable, tail-jump '
        'slot+10 without this adjustment. Registry stores manager+8 secondary '
        'listener; its718420 then subtracts8 and callsAA6FE0. Not an arbitrary '
        'manager getter. No live invocation or general listener lifetime proof.',
    'publish-static-v1/listenerDispatch.json':
        'STATIC/PARTIAL registry listener-list dispatch used at registry+C8; '
        'invokes supplied functor across listener state and cleans held owners. '
        'Not pure inventory read; type-erased functor ABI/async concurrency and '
        'removal cases not live verified. No direct call in live-v2.',
    'publish-static-v1/registryReset.json':
        'STATIC/PARTIAL reset clears session fields, writesAF4F30 cache state, '
        'sets int32 registry+60=0, can update UI object and dispatch listeners. '
        'Not a readonly reset/query and not invoked. live-v2 GUI38396 raw phase0 '
        'and timer gate+90=0 cannot prove this reset actually happened or explain '
        'why products empty; no account/activation inference.',
    'parse-static-v1/productsJsonParse.json':
        'STATIC/PARTIAL product response parser: literal status/data/product/'
        'license_type/valid_to fields, constructs280B records via717550. '
        'These are product/entitlement records, not a physical DB directory scan. '
        'Five RIP-relative key literals independently captured in contracts-static-v1. '
        'No live parser call, actual network response, credentials or cache inspection.',
}


def apply(db, output):
    return annotate(db,output,batch=BATCH,facts=FACTS)


def finish(db,notes,output):
    return checkpoint(db,notes,output,batch=BATCH)
