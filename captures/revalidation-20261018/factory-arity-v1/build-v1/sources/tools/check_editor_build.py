"""Match selected current C translation units to retained SDK build objects.

Recompile selected units with the SDK's exact compile flags.
No linking, deployment or host calls. Preserve inputs and compiler output.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from revalidate_sample_reads import ROOT,sha


def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--out",type=Path,required=True)
 parser.add_argument("--units",nargs='+',default=["sv_live","sv_thunk","sv_thunk_tables"])
 args=parser.parse_args();out=args.out.resolve()
 if any(not name.startswith('sv_') or not name.replace('_','').isalnum() or not (ROOT/'sdk/backend/live'/(name+'.c')).is_file() for name in args.units):raise SystemExit('Use existing live C unit basenames')
 if out.exists() or not out.is_relative_to(ROOT/"captures"):raise SystemExit("Use new captures directory")
 out.mkdir(parents=True);rows=[]
 for name in args.units:
  source=ROOT/"sdk/backend/live"/(name+".c");target=out/(name+".o")
  command=["gcc","-c","-O2","-Wall","-Wextra","-I","include","-I","backend/live","backend/live/"+name+".c","-o",str(target)]
  result=subprocess.run(command,cwd=ROOT/"sdk",capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=60)
  row={"source":str(source),"sha256":sha(source),"command":command,"returncode":result.returncode,"stdout":result.stdout,"stderr":result.stderr}
  if result.returncode==0:
   archive=ROOT/"sdk/lib/libsv_live.a"
   extracted=out/"built";extracted.mkdir(exist_ok=True)
   subprocess.run(["ar","x",str(archive),name+".o"],cwd=extracted,capture_output=True,check=True)
   member=extracted/(name+".o")
   row.update(archive=str(archive),archive_sha256=sha(archive),member=str(member),built_sha256=sha(member),recompiled_sha256=sha(target),equal=target.read_bytes()==member.read_bytes())
  rows.append(row)
 sources=["sdk/backend/live/"+n+'.c' for n in args.units]+["sdk/backend/live/sv_internal.h","sdk/backend/live/sv_layout.h","sdk/include/sv_sdk.h","sdk/build_sdk.bat","adapter/build.bat"]
 manifest=[]
 for relative in sources:
  target=out/"sources"/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);manifest.append({"path":relative,"sha256":sha(target)})
 report={"status":"passed" if all(r.get("equal",False) for r in rows) else "failed","objects":rows,"manifest":manifest,"limits":["Changed SDK objects/source equivalence, not standalone host behavior proof; DLL deployment/live are separate."]}
 (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8");print(json.dumps({"status":report["status"],"equal":[r.get("equal") for r in rows]}));return report["status"]!="passed"


if __name__=="__main__":raise SystemExit(main())
