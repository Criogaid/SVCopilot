import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
out=Path(__file__).resolve().parent
r={"status":"incomplete","commands":[]}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r["tool_sha256"]=sha(Path(__file__))
try:
 for label,args in [("native",[sys.executable,"-X","utf8","sdk/tests/run_native_regressions.py"]),("guard-self",[sys.executable,"-X","utf8","tools/check_re_free.py","--self-test"]),("guard",[sys.executable,"-X","utf8","tools/check_re_free.py"])]:
  stdout=out/(label+".stdout.txt");stderr=out/(label+".stderr.txt")
  with stdout.open("wb") as so,stderr.open("wb") as se:v=subprocess.run(args,cwd=ROOT,stdout=so,stderr=se,timeout=600)
  r["commands"].append({"argv":args,"exit":v.returncode,"stdout":{"path":str(stdout),"sha256":sha(stdout)},"stderr":{"path":str(stderr),"sha256":sha(stderr)}})
  assert v.returncode==0,label
 r["status"]="passed"
finally:(out/"report.json").write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"status":r["status"]}))
