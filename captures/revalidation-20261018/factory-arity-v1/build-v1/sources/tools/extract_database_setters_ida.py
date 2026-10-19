"""Capture reviewed DB bind/ownership/history entries through IDA MCP only."""
from audit_c_abi_ida import capture_functions


def capture(db,output):
    return capture_functions(db,output,{
        'databaseSetter':0x140C0F490,
        'descriptorEqual':0x140C187D0,
        'descriptorAssign':0x140767DB0,
        'descriptorCopy':0x14070A830,
        # static-v1 used inverted Undo/Perform labels for these two entries.
        # Preserve those original JSON files; descriptor offsets prove direction.
        'databaseActionNewDescriptor':0x140C144E0,
        'databaseActionOldDescriptor':0x140C145B0,
        'databasePanelApply':0x140D7A380,
        'databasePanelSelection':0x140D7AE00,
    },{0x14159D7C0:4})


def capture_action_bridge(db,output):
    # D9A530 dispatches +30h only after its first-perform skip byte is clear.
    return capture_functions(db,output,{'actionPerformBridge':0x140D9A530},
                             {0x14159D7C0:7})
