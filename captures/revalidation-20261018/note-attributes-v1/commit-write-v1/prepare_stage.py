"""Derive this milestone's index verifier from the exercised prior one."""
from pathlib import Path

OUT=Path(__file__).resolve().parent
source=(OUT.parent/'commit-input-v1/stage.py').read_text(encoding='utf-8')
replacements={
    'from checkpoint_attribute_input import SOURCES':'from checkpoint_note_attributes_write import SOURCES',
    'input-checkpoint-v1/report.json':'write-checkpoint-v1/report.json',
    'passed_fixed_attribute_input_checkpoint':'passed_note_attributes_write_checkpoint',
    '**2026-10-19：固定Note属性输入实机准入。**':'**2026-10-19：所选Note属性setter实机与undo。**',
    '**2026-10-19：Note属性固定输入准入里程碑。**':'**2026-10-19：Note属性setter限定实机里程碑。**',
    '**2026-10-19 当前接续：固定Note属性输入实机准入。**':'**2026-10-19 当前接续：官方Note属性setter限定实机通过。**',
    'Stage the admission milestone':'Stage the selected setter milestone'}
for before,after in replacements.items():
    assert source.count(before)==1,before
    source=source.replace(before,after)
target=OUT/'stage.py';assert not target.exists();target.write_text(source,encoding='utf-8')
print(str(target))
