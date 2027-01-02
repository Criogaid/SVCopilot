"""Read one performance record. Keep measurement coverage separate from listening."""

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from tools.edit_target import check_target
from tools.json_records import read
from tools.performance import review
from tools.production import production
from tools.production_files import RoundFiles
from tools.review_notes import template
from tools.studio import sheet, studio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--production", action="store_true", help="只读检查制作索引和关联演唱记录")
    mode.add_argument("--studio", action="store_true", help="查看全流程工作室记录")
    parser.add_argument("--sheet", action="store_true", help="与 --studio 合用，向标准输出打印制作单")
    parser.add_argument("--check-edit", action="store_true", help="检查制作锁，不授予权限。不带 --target 仅查本轮状态")
    parser.add_argument("--target", type=Path, help="写前核对宿主当前已保存的 .svp 绝对路径")
    parser.add_argument("--take", help="核对该 Take 当前选定版，省略时核对整合链")
    parser.add_argument("--copy-of", type=Path, help="刚另存的未登记工作副本所据的当前选定工程路径")
    parser.add_argument("--history", action="store_true", help="仅回放历史制作或工作室记录，不返回后续操作键")
    parser.add_argument("--note-for", metavar="VERSION", help="为指定已保存版打印补充记录模板，不写入")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--render", metavar="REPORT", help="对应的整批导出报告，路径从制作索引所在目录算")
    source.add_argument("--wav", nargs=3, metavar=("FILE", "ORIGIN", "TRACK"),
                        help="本地 WAV 文件、文件零点的工程秒与声部。其版本关系由调用者说明")
    args = parser.parse_args()
    if args.note_for is not None:
        if not args.production or args.check_edit or args.history:
            parser.error("--note-for 仅配合 --production，不能与写前检查或历史回放合用")
    elif args.render is not None or args.wav:
        parser.error("--render 和 --wav 需要 --note-for")
    if args.sheet and not args.studio:
        parser.error("--sheet 需要 --studio")
    if args.check_edit and not args.production:
        parser.error("--check-edit 需要 --production 和制作索引")
    if args.target is not None and not args.check_edit:
        parser.error("--target 需要 --production --check-edit")
    if not args.check_edit and (args.take is not None or args.copy_of is not None):
        parser.error("--copy-of 和 --take 需要 --production --check-edit --target")
    if args.history and (args.check_edit or not (args.production or args.studio)):
        parser.error("--history 只用于 --production 或 --studio，不能用于 --check-edit")
    try:
        if args.check_edit:
            result = check_target(args.plan, target=args.target, take=args.take, copy_of=args.copy_of)
        elif args.studio or args.production:
            inspect = studio if args.studio else production
            records = RoundFiles(history=args.history)
            result = inspect(args.plan, records=records)
            if args.note_for is not None:
                asset = None
                if args.render is not None:
                    asset = {"render": args.render}
                if args.wav:
                    audio, origin, track = args.wav
                    asset = dict(audio=audio, origin=float(origin), track=track)
                result = template(args.plan.resolve(), records, args.note_for, asset)
        else:
            result = review(read(args.plan))
        print(sheet(result) if args.sheet else json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, KeyError, TypeError, ValueError, ArithmeticError, AttributeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
