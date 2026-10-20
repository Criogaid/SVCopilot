"""Review-selected full-function captures, called through authoritative IDA MCP.

No host execution, IDB edits or extracted-data patches. Each output must be a
new directory; use audit_c_abi_ida's original identity and full-byte checks.
"""
from pathlib import Path
from audit_c_abi_ida import capture_functions

PHASES={
    'writes':{'simplifyCore':0x140BE2FB0,'metadataAction30Ctor':0x1407A5110,'metadataAction40Ctor':0x1407A5B40},
    'voice-properties':{'entrySerialize':0x140AADE60,'entryParse':0x140AACDB0,'entryRecordMerge':0x140AAEC00,
                        'entryReload':0x140AAF210,'entryMerge':0x140AAF620,'catalogueRecordParser':0x140AF8A70},
    'audio':{'wrapperCtor':0x140E6BCA0,'wrapperRatio':0x140E6BC20,'wrapperInit':0x140E5EE60,
             'wrapperDestroy':0x1407ACFE0,'wrapperRelease':0x140E5ED20,'wrapperRender':0x140E5E4B0,
             'resetBuffers':0x140E5E3D0,'initializeFilters':0x140E5EDF0,
             'nestedRoot':0x140D9A920,'blickFromSeconds':0x140C07E30},
}


def capture(db,phase,output):
    return capture_functions(db,Path(output),PHASES[phase],{0x1415B7E70:4} if phase=='audio' else {})
