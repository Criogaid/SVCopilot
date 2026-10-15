#!/usr/bin/env python3
"""Poll the running host until the demo project is loaded (track-name string in
memory), then report. Exit 0 once detected, 1 on timeout."""
import sys
import time

import frida

TRACK_NAME_HEX = '41564552204149203220e4b8bbe594b1e8bda8'  # 'AVER AI 2 主唱轨' UTF-8
TIMEOUT_S = 300


def check_once(pid: int) -> bool:
    session = frida.attach(pid)
    found = {}
    script = session.create_script(
        "setTimeout(function(){var n=0;"
        "for(const r of Process.enumerateRanges('rw-')){"
        "if(r.size>0x10000000)continue;"
        "try{for(const m of Memory.scanSync(r.base,r.size,'" + TRACK_NAME_HEX + "')){n++;if(n>2)break;}}catch(e){}}"
        "send(n>2);},0);"
    )
    script.on("message", lambda m, d: found.update(ok=m.get("payload")))
    script.load()
    for _ in range(10):
        if found:
            break
        time.sleep(1)
    session.detach()
    return bool(found.get("ok"))


def main():
    deadline = time.time() + TIMEOUT_S
    while time.time() < deadline:
        pids = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
                if p.name == "synthv-studio.exe"]
        if pids:
            try:
                if check_once(pids[0]):
                    print("PROJECT LOADED")
                    return 0
            except Exception as exc:  # host restarting mid-probe
                print("probe retry:", exc)
        time.sleep(4)
    print("timeout waiting for project")
    return 1


if __name__ == "__main__":
    sys.exit(main())
