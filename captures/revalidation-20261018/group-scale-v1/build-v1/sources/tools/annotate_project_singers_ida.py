"""Append verified project-query consumer scope to the existing resolver note.

Execute through IDA MCP, then save the database and checkpoint readback using
annotate_voice_inventory_ida.checkpoint. No host calls, names or type changes.
"""
import json
from pathlib import Path
from annotate_voice_inventory_ida import annotate as append_notes

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/project-singers-v1'


def annotate(db,output):
    live=json.loads((BATCH/'fixed-live-v2/report.json').read_bytes())
    replay=json.loads((BATCH/'fixed-replay-v3/report.json').read_bytes())
    assert live['status']=='passed' and replay['status']=='passed_fixed_sample'
    return append_notes(db,output,batch=BATCH,facts={
        '../voice-c-v1/static-v1/resolvedDescriptor.json':
        'LIVE consumer: project count/scan/exact membership compose typed SDK '
        'navigation plus this resolver on GUI. Owned PID55992:11 Tracks/42 '
        'effective256B descriptors/seven fields match file oracle,5 names; '
        'worker==GUI. Capacity1:-7/canary intact,8/16/64:5/unused intact; '
        'NULL/zero/negative:-2/-3/-3. Decorated names rejected. Installed wire '
        'alias now unsupported. No new signature/refcount trace or installed/'
        'activated proof; >16/extra-only names tested only in isolation. '
        'Live evidence fixed-live-v2 + fixed-replay-v3 (462 checks).'
    })
