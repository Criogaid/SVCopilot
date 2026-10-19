"""Record root-only live inventory evidence without promoting empty coverage."""
from pathlib import Path
import json
import annotate_voice_inventory_ida as owner

BATCH=owner.ROOT/'captures/revalidation-20261018/voice-inventory-live-v1'
FACTS={
 'version-static-v1/versionOwnedFactory.json':
  'STATIC: constructs owned16B shared pair from versionFactory; then calls version vt+88h and stores AL at version+34h. This INITIALIZES metadata; not a pure getter or activation action. No new host call.',
 'version-static-v1/versionFactory.json':
  'STATIC: version folder with configs.txt selects152B legacy object/vtable14158F420; otherwise168B DNNI object719E60/vtable14158F210. Input path String owner consumed. No new host call or installed decision from constructor presence.',
 'version-static-v2/legacyVersionCtor.json':
  'STATIC common version state: borrowed parent+8, owned path+10/name+18, version key+28 (int,char,int), init byte+34=0, corruption latch+90=0. These offsets are not activation flags. No positive live version instance observed in new batch.',
 'version-static-v2/nativeVersionCtor.json':
  'STATIC: enumerates *.dnni under version path; one or two results populate native paths+98/+A0. Does not itself establish successful metadata initialization or activation. Current host-derived physical tree contains6 DNNI files in3 version folders while manager is empty.',
 'version-static-v3/versionReady.json':
  'STATIC effective bool(version*) in AL = byte+34!=0 AND byte+90==0. Both concrete version vtables put this at slot1. AA83F0 identifies+90 as a corruption/load-failure latch, not activation. Probe only reads raw state; positive item branch tested synthetically, not live.',
 'version-static-v3/nativeVersionInitialize.json':
  'STATIC MUTATING metadata initialization: native DNNI path+98 must be nonempty/file; tries sibling m cache AA9890, falls back legacy provider metadata init AA7C10 and may write m viaAA8910. Not a read-only probe or activation predicate; not called by diagnostic.',
 'version-static-v3/legacyVersionInitialize.json':
  'STATIC MUTATING provider metadata initialization via version vt+ A8h; populates owned name/version/language-related metadata fields. Return gets cached at+34 byAAAE70. No new direct call, no activation conclusion.',
 'version-static-v3/versionBackendTag.json':
  'CORRECTION of extraction label:7182F0 is an OWNED String getter copying version+50h to output and retaining its String owner. It is not proven backend-tag semantics; actual concrete backend getter718350 returnsSVR3. No new host call.',
 'version-static-v3/versionFieldA.json':
  'STATIC OWNED String getter copying version+58h to output and retaining reference. Exact metadata meaning remains outside new live evidence; no positive version object captured.',
 'state-static-v1/versionLoadFailure.json':
  'STATIC: calls provider with load flag; on failure sets version+90 once and emits Voice Loading Error/file-corruption message. Mutating failure handler, not activation query. Never deliberately invoked in host.',
 'state-static-v1/entryCacheWriter.json':
  'STATIC: entry+129 byte serialized as isTrialable, +12A as isDownloadAvailable. Neither is an activated flag. Current manager0 means these entry-item fields have no new live coverage.',
 'state-static-v1/pickerStateRefresh.json':
  'STATIC picker model copies trialable/download flags separately, then AFC730 product record state+30 to model+44 and trial expiry/days using record+38/+40. Physical version presence, trialability and product state are distinct. No direct constructor call.',
 'state-static-v2/entryProductRecord.json':
  'STATIC effective borrowed ProductRecord*(registry,entry): local280B records at+A8/B4 matched by entry key+20 versus record path+0; fallback catalogue+B8/C4 matched by entry productId+28 versus record+8. Returns static default record if absent. No owned result and no new host call.',
 'state-static-v2/voiceTrialStatus.json':
  'STATIC UI trial-status decision reads entry parent+8 product record state+30, trialExpired+40 and editor product state. This status is separate from versionReady and cannot enumerate physical installs. No new direct call or activation manipulation.',
 'state-static-v2/entryStatePredicate.json':
  'STATIC UI state-dependent policy consults same borrowed product record and editor state. It is not an installed-inventory predicate. No new direct call; diagnostic does not alter or invoke license policies.',
 'roots-static-v1/productManagerCtor.json':
  'STATIC:264B product registry, vtable141592E80, local Array280B records at+A8, catalogue+B8; initializes both empty. Historical APPLICATION global14191CD28 is this registry, not a general voice list. LIVE typed root/headers empty onGUI38396, not proof no physical voices.',
 'roots-static-v1/voiceDataRoot.json':
  'STATIC appends databases toA8E0A0 result; may create directory when missing. Do not call this helper as a pure read. Native diagnostic instead uses same OS folder API(createFALSE), validates import and derives literal segments independently from binary.',
 'roots-static-v2/hostDataRoot.json':
  'STATIC SHGetSpecialFolderPathW(NULL,path,CSIDL_APPDATA=26,FALSE), append Dreamtonics/Synthesizer V Studio 2; native helper can create those folders if missing. LIVE only underlying WinAPI read called after import1411FC3B8 equality. Host-context path leads to217 observed entries and6 DNNI files; registry0 is unresolved inventory, not zero installed.',
}


def annotate(db,output):
    proof=json.loads((BATCH/'replay-v2/report.json').read_text(encoding='utf-8'))
    assert proof['status']=='passed_with_unresolved_inventory' and proof['complete_inventory_verified'] is False
    assert proof['counts']['physical_dnni_files']==6 and proof['counts']['manager_entries']==0
    return owner.annotate(db,output,batch=BATCH,facts=FACTS)


def checkpoint(db,notes,output):
    return owner.checkpoint(db,notes,output,batch=BATCH)
