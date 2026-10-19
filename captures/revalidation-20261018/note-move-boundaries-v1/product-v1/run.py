"""Reuse unchanged product evidence; diagnostic helper is built separately."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'tools'))
import verify_note_resize_reference_product as check
check.BATCH=ROOT/'captures/revalidation-20261018/note-move-boundaries-v1'
check.main()
