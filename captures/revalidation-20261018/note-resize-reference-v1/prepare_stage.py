"""Reuse scoped staging/raw blob checks without staging historical ledger edits."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=(ROOT/'captures/revalidation-20261018/note-selection-resize-v1/commit-write-v1/stage.py').read_text(encoding='utf-8')
for old,new in [('verified resize mutation milestone','verified nonzero-reference milestone'),("PREFIX='captures/revalidation-20261018/note-selection-resize-v1/'","PREFIX='captures/revalidation-20261018/note-resize-reference-v1/'"),('from checkpoint_note_resize_live import SOURCES','from checkpoint_note_resize_reference import SOURCES'),('checkpoint-write-v2/report.json','checkpoint-v1/report.json'),('passed_note_resize_live_checkpoint','passed_note_resize_reference_checkpoint'),('**2026-10-19：resize与相邻音符实机核验通过。**','**2026-10-19：非零引用偏移resize核验通过。**'),('**2026-10-19：resize差异读取及undo独立核验。**','**2026-10-19：工程时间吸附及共享组读取独立核验。**'),('**2026-10-19 当前接续：resize十场景通过。**','**2026-10-19 当前接续：非零Ref resize与共享组通过。**')]:
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
out=Path(__file__).resolve().parent/'commit-v1';assert not out.exists();out.mkdir();(out/'stage.py').write_text(s,encoding='utf-8')
