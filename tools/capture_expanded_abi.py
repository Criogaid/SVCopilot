"""Review-selected full-function captures, called through authoritative IDA MCP.

No host execution, IDB edits or extracted-data patches. Each output must be a
new directory; use audit_c_abi_ida's original identity and full-byte checks.
"""
from pathlib import Path
from audit_c_abi_ida import capture_functions

PHASES={
    'callback-errors':{'runtimeError':0x140B843F0,'pushNativeValue':0x140B835D0},
    'callback-resume':{'sourceRunner':0x140B85660,'luaResume':0x140E56F90,'environmentCtor':0x140B85860},
    'callback-stack':{'registryRef':0x140E562D0,'lookupEnvironment':0x140B82A00,'setTop':0x140E56E80,'getTop':0x140E56BE0},
    'writes':{'simplifyCore':0x140BE2FB0,'metadataAction30Ctor':0x1407A5110,'metadataAction40Ctor':0x1407A5B40},
    'voice-properties':{'entrySerialize':0x140AADE60,'entryParse':0x140AACDB0,'entryRecordMerge':0x140AAEC00,
                        'entryReload':0x140AAF210,'entryMerge':0x140AAF620,'catalogueRecordParser':0x140AF8A70},
    'audio':{'wrapperCtor':0x140E6BCA0,'wrapperRatio':0x140E6BC20,'wrapperInit':0x140E5EE60,
             'wrapperDestroy':0x1407ACFE0,'wrapperRelease':0x140E5ED20,'wrapperRender':0x140E5E4B0,
             'resetBuffers':0x140E5E3D0,'initializeFilters':0x140E5EDF0,
             'nestedRoot':0x140D9A920,'blickFromSeconds':0x140C07E30},
    'bridge':{'luaValueToVar':0x140B839D0,'luaMethodDispatch':0x140B82BB0,
              'dictionaryInsert':0x140F2DC40,'arrayAppend':0x140762180,
              'dictionaryDestroy':0x140800480,'arrayDestroy':0x1407FE740,
              'dictionaryChildrenClear':0x14080A160,'arrayChildrenClear':0x1407041A0,
              'envEvaluate':0x140B855A0,'expressionRunner':0x140B84F00,'envCallFunction':0x140B84900,
              'luaValueDestroy':0x140762760,'luaEnvironmentDispose':0x140B856B0,
              'luaValueRegistryDispose':0x140761D80,'timerBody':0x140BC9E10,'timerCallback':0x140B86EC0,
              'groupSetScaleInvoker':0x140B8CB70,'groupSetScaleBody':0x140BB1460,
              'pointIsTemporaryInvoker':0x140B8BDB0,'pointIsTemporaryBody':0x140BB5E70},
}


def capture(db,phase,output):
    tables={0x1415B7E70:4} if phase=='audio' else ({0x141599628:3,0x14159BB28:3,0x141597490:4,0x1415C55F0:4,0x1415C6048:4} if phase=='bridge' else {})
    return capture_functions(db,Path(output),PHASES[phase],tables)
