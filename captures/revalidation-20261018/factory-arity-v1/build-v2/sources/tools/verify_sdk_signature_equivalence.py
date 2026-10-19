"""Compile before/after consumers to identical assembly after typedef consolidation."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--files",nargs="+",help="Explicit live consumer filenames; defaults to the original four")
    args=parser.parse_args(); before=args.before.resolve(); out=args.out.resolve()
    if out.exists() or not before.is_relative_to(ROOT/"captures") or not out.is_relative_to(ROOT/"captures"):
        raise SystemExit("Evidence paths must be below captures and output NEW")
    out.mkdir(parents=True)
    report={"scope":"Only typedef substitutions in four consumers; behavioral SDK change tested separately.",
            "tool_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "layout_sha256":hashlib.sha256((ROOT/"sdk/backend/live/sv_layout.h").read_bytes()).hexdigest(),"files":[]}
    names=args.files or ["sv_automation.c","sv_thunk.c","sv_scalar_setters.cpp","sv_rpc_legacy.c"]
    if any(Path(name).name!=name or not name.replace('_','').replace('.','').isalnum() or Path(name).suffix not in {'.c','.cpp'} for name in names):
        raise ValueError("Use plain C/C++ live consumer filenames")
    for name in names:
        compiler="g++" if name.endswith(".cpp") else "gcc"
        flags=["-std=c++20","-fno-exceptions","-fno-rtti"] if compiler=="g++" else ["-std=c11"]
        paths=[before/name,ROOT/"sdk/backend/live"/name]
        assembly=[]
        for label,path in zip(("before","after"),paths):
            target=out/(name+"."+label+".s")
            command=[compiler,*flags,"-O2","-Wall","-Wextra","-I","sdk/include","-I","sdk/backend/live",
                     "-x","c++" if compiler=="g++" else "c","-S","-o",str(target),"-"]
            run=subprocess.run(command,cwd=ROOT,input=path.read_text(encoding="utf-8"),text=True,capture_output=True)
            (out/(name+"."+label+".log")).write_text(run.stdout+run.stderr,encoding="utf-8")
            if run.returncode: raise RuntimeError(f"Compile failed: {path}")
            assembly.append(target.read_bytes())
        report["files"].append({"name":name,"identical":assembly[0]==assembly[1],
                                "before_source_sha256":hashlib.sha256(paths[0].read_bytes()).hexdigest(),
                                "after_source_sha256":hashlib.sha256(paths[1].read_bytes()).hexdigest(),
                                "before_sha256":hashlib.sha256(assembly[0]).hexdigest(),
                                "after_sha256":hashlib.sha256(assembly[1]).hexdigest()})
    report["status"]="passed" if all(r["identical"] for r in report["files"]) else "failed"
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report))
    return 0 if report["status"]=="passed" else 1


if __name__=="__main__": raise SystemExit(main())
