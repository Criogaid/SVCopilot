"""Reuse scoped raw-blob staging without unrelated historical changes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=(ROOT/'captures/revalidation-20261018/note-resize-reference-v1/commit-v1/stage.py').read_text(encoding='utf-8')
for old,new in [('verified nonzero-reference milestone','verified flag1 prepare milestone'),("PREFIX='captures/revalidation-20261018/note-resize-reference-v1/'","PREFIX='captures/revalidation-20261018/note-prepare-clear-v1/'"),('from checkpoint_note_resize_reference import SOURCES','from checkpoint_note_prepare_clear import SOURCES'),('passed_note_resize_reference_checkpoint','passed_note_prepare_clear_checkpoint'),('**2026-10-19：非零引用偏移resize核验通过。**','**2026-10-19：flag1 prepare与零时值originals核验通过。**'),('**2026-10-19：工程时间吸附及共享组读取独立核验。**','**2026-10-19：清零基线与undo快照独立核验。**'),('**2026-10-19 当前接续：非零Ref resize与共享组通过。**','**2026-10-19 当前接续：flag1八场景通过。**')]:
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
out=Path(__file__).resolve().parent/'commit-v1';assert not out.exists();out.mkdir();(out/'stage.py').write_text(s,encoding='utf-8')
