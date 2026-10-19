"""Specialize the prior scoped index verifier for nonempty-array clearing."""
from pathlib import Path
OUT=Path(__file__).resolve().parent
source=(OUT.parent/'commit-write-v1/stage.py').read_text(encoding='utf-8')
for before,after in {
    'write-checkpoint-v1/report.json':'clear-checkpoint-v1/report.json',
    'passed_note_attributes_write_checkpoint':'passed_note_attributes_clear_checkpoint',
    '**2026-10-19：所选Note属性setter实机与undo。**':'**2026-10-19：非空phoneme数组清空与缺省字段。**',
    '**2026-10-19：Note属性setter限定实机里程碑。**':'**2026-10-19：Note属性非空数组清空补核。**',
    '**2026-10-19 当前接续：官方Note属性setter限定实机通过。**':'**2026-10-19 当前接续：非空phoneme清空及undo通过。**',
    'selected setter milestone':'nonempty-array clearing milestone'}.items():
    assert source.count(before)==1,before
    source=source.replace(before,after)
path=OUT/'stage.py';assert not path.exists();path.write_text(source,encoding='utf-8');print(str(path))
