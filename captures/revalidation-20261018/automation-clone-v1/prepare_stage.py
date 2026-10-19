"""Derive explicit milestone staging and preserve historical dirty ledgers."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];s=(ROOT/'captures/revalidation-20261018/note-move-boundaries-v1/commit-v1/stage.py').read_text(encoding='utf-8')
for old,new in [('verified move boundary milestone','verified owning Automation clone milestone'),("PREFIX='captures/revalidation-20261018/note-move-boundaries-v1/'","PREFIX='captures/revalidation-20261018/automation-clone-v1/'"),('from checkpoint_note_move_boundaries import SOURCES','from checkpoint_automation_clone import SOURCES'),('passed_note_move_boundaries_checkpoint','passed_automation_clone_checkpoint'),('**2026-10-19：move边界与邻接处理核验通过。**','**2026-10-19：Automation.clone所有权与base-only语义核验通过。**'),('**2026-10-19：move时间边界及合法音高端点独立核验。**','**2026-10-19：Automation两代克隆与真实临时态独立核验。**'),('**2026-10-19 当前接续：move边界八场景通过。**','**2026-10-19 当前接续：Automation.clone普通及临时态通过。**')]:
    assert s.count(old)==1,(old,s.count(old));s=s.replace(old,new)
out=Path(__file__).resolve().parent/'commit-v1';assert not out.exists();out.mkdir();(out/'stage.py').write_text(s,encoding='utf-8')
