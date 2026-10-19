"""Reuse the reviewed scoped-index/raw-byte staging procedure for this milestone."""
from pathlib import Path
batch=Path(__file__).resolve().parent;s=(batch/'commit-read-v1/stage.py').read_text(encoding='utf-8')
for old,new in [('verified resize-input read milestone','verified resize mutation milestone'),('from checkpoint_note_resize_reads import SOURCES','from checkpoint_note_resize_live import SOURCES'),('checkpoint-read-v1/report.json','checkpoint-write-v2/report.json'),('passed_note_resize_reads_checkpoint','passed_note_resize_live_checkpoint'),('**2026-10-19：resize真实输入与snap读取通过。**','**2026-10-19：resize与相邻音符实机核验通过。**'),('**2026-10-19：resize网格读取独立核验。**','**2026-10-19：resize差异读取及undo独立核验。**'),('**2026-10-19 当前接续：resize只读输入准入通过。**','**2026-10-19 当前接续：resize十场景通过。**')]:
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
out=batch/'commit-write-v1';assert not out.exists();out.mkdir();(out/'stage.py').write_text(s,encoding='utf-8')
