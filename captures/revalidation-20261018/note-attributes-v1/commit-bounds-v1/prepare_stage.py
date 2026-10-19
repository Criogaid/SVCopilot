"""Specialize the exercised scoped index verifier for numeric/NaN evidence."""
from pathlib import Path
OUT=Path(__file__).resolve().parent
source=(OUT.parent/'commit-clear-v1/stage.py').read_text(encoding='utf-8')
for before,after in {
    'from checkpoint_note_attributes_write import SOURCES':'from checkpoint_note_attributes_write import SOURCES_BOUNDS as SOURCES',
    'clear-checkpoint-v1/report.json':'bounds-checkpoint-v1/report.json',
    'passed_note_attributes_clear_checkpoint':'passed_note_attributes_numeric_checkpoint',
    '**2026-10-19：非空phoneme数组清空与缺省字段。**':'**2026-10-19：属性finite bounds／quiet NaN及线编码限制。**',
    '**2026-10-19：Note属性非空数组清空补核。**':'**2026-10-19：Note属性数值边界与quiet NaN。**',
    '**2026-10-19 当前接续：非空phoneme清空及undo通过。**':'**2026-10-19 当前接续：属性有限越界／quiet NaN实机通过。**',
    'nonempty-array clearing milestone':'numeric and NaN milestone'}.items():
    assert source.count(before)==1,before
    source=source.replace(before,after)
path=OUT/'stage.py';assert not path.exists();path.write_text(source,encoding='utf-8');print(str(path))
