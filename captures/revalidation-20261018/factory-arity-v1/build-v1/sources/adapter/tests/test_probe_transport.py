"""Exercise native probe load/run/unload on an owned synthetic process only.

The production probe should return20 there because no SDK adapter is present;
the driver must unload it and leave that exact synthetic process alive. Also
reject an incorrect creation FILETIME before loading anything.
"""
import argparse
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--driver',type=Path,required=True)
    p.add_argument('--dll',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=False)
    source=out/'synthetic.c';exe=out/'synthetic.exe';request=out/'request.json'
    source.write_text('#include <windows.h>\nint main(void){Sleep(60000);return 0;}\n',encoding='utf-8')
    subprocess.run(['gcc','-std=c11','-O2',str(source),'-o',str(exe)],check=True,capture_output=True)
    request.write_text(json.dumps({'action':'read','argument':'project','expectedPath':'none','index':0,'output':str(out/'unused.json')})+'\n',encoding='utf-8')
    process=subprocess.Popen([str(exe)],creationflags=0x8|0x200,close_fds=True)
    report={'pid':process.pid,'cases':[]}
    try:
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
        kernel.GetProcessTimes.restype=wintypes.BOOL
        times=[wintypes.FILETIME() for _ in range(4)]
        assert kernel.GetProcessTimes(int(process._handle),*map(ctypes.byref,times))
        created=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
        for stamp,wanted in [(created+1,4),(created,9)]:
            result=subprocess.run([str(a.driver.resolve()),str(process.pid),str(exe),str(stamp),str(a.dll.resolve()),str(request)],capture_output=True,text=True,timeout=100)
            report['cases'].append({'creation':stamp,'exit':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
            assert result.returncode==wanted,report['cases'][-1]
            if wanted==9:
                assert 'run terminal 20' in result.stdout and 'unload terminal 1' in result.stdout
            assert process.poll() is None
        assert not (out/'unused.json').exists()
        report['status']='passed'
    finally:
        report['synthetic_alive_before_cleanup']=process.poll() is None
        if process.poll() is None:process.terminate()
        report['synthetic_exit']=process.wait(timeout=10)
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report))


if __name__=='__main__':main()
