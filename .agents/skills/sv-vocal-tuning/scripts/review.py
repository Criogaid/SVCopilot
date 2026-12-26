"""Read one performance record. Keep measurement coverage separate from listening."""

import argparse
import json
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from tools.json_records import read
from tools.performance import review
from tools.production import check_edit, production
from tools.production_files import RoundFiles
from tools.studio import sheet, studio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--production", action="store_true", help="只读检查制作索引和关联演唱记录")
    mode.add_argument("--studio", action="store_true", help="查看全流程工作室记录")
    parser.add_argument("--sheet", action="store_true", help="与 --studio 合用，向标准输出打印制作单")
    parser.add_argument("--check-edit", action="store_true", help="制作写前检查：已定稿时非零退出，不授予写权限")
    parser.add_argument("--history", action="store_true", help="仅回放历史制作或工作室记录，不返回后续操作键")
    args = parser.parse_args()
    if args.sheet and not args.studio:
        parser.error("--sheet 需要 --studio")
    if args.check_edit and not args.production:
        parser.error("--check-edit 需要 --production 和制作索引")
    if args.history and (args.check_edit or not (args.production or args.studio)):
        parser.error("--history 只用于 --production 或 --studio，不能用于 --check-edit")
    try:
        records = RoundFiles(history=args.history)
        if args.studio:
            result = studio(args.plan, records=records)
        elif args.production:
            result = production(args.plan, records=records)
            if args.check_edit:
                check_edit(result)
        else:
            result = review(read(args.plan))
        print(sheet(result) if args.sheet else json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, KeyError, TypeError, ValueError, OverflowError, AttributeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
