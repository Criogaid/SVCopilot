"""Reuse unchanged product code evidence; clone diagnostics build separately."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'tools'))
import verify_note_resize_reference_product as check
check.BATCH=ROOT/'captures/revalidation-20261018/automation-clone-v1'
check.main()
