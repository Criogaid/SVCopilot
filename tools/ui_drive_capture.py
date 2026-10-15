#!/usr/bin/env python3
"""Drive the REAL host UI edit path with zero human watching:
  1. arm Frida hooks on the setPitch/getPitch business entries
  2. synthesize keyboard input (arrow-key nudge = genuine setPitch with undo)
     onto the piano-roll window using SendInput
  3. pull the captured CallContext layout

Usage: python -X utf8 tools/ui_drive_capture.py
"""
import ctypes
import json
import sys
import time

import frida

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
VK_CONTROL = 0x11
VK_UP = 0x26
VK_DOWN = 0x28
VK_Z = 0x5A


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", ctypes.c_ulong), ("u", _U)]


def send_key(vk, up=False):
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki = KEYBDINPUT(wVk=vk, dwFlags=KEYEVENTF_KEYUP if up else 0)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def press(vk, hold=0.05):
    send_key(vk)
    time.sleep(hold)
    send_key(vk, up=True)
    time.sleep(0.05)


def combo(*vks, hold=0.05):
    for vk in vks:
        send_key(vk)
        time.sleep(0.02)
    time.sleep(hold)
    for vk in reversed(vks):
        send_key(vk, up=True)
        time.sleep(0.02)
    time.sleep(0.05)


HOOK_JS = r"""
var log = [];
function safe(p) { try { return p.readPointer(); } catch (e) { return null; } }
function words(p, n) {
  var w = [];
  for (var i = 0; i < n; i++) { var v = safe(p.add(i*8)); w.push(v ? v.toString(16) : null); }
  return w;
}
function juceStrAt(pp) {
  try {
    var t = pp.readPointer();
    if (!t || t.isNull()) return null;
    var s = t.readUtf8String(100);
    return s;
  } catch (e) { return null; }
}
var HOOKS = [%s];
HOOKS.forEach(function (a) {
  Interceptor.attach(ptr(a), {
    onEnter: function (args) {
      if (log.length > 40) return;
      var ctx = args[2];
      var e = { va: a.toString(16), rc: args[0].toString(16), out: args[1].toString(16), ctx: ctx.toString(16) };
      var wrap = safe(ctx);
      if (wrap) {
        e.wrap = wrap.toString(16);
        e.wrapvt = safe(wrap) ? safe(wrap).toString(16) : null;
        e.wrapwords = words(wrap, 4);
      }
      e.ctxwords = words(ctx, 4);
      var argv = safe(ctx.add(8));
      if (argv) {
        e.argv = argv.toString(16);
        e.argvwords = words(argv, 3);
      }
      this.outp = args[1];
      log.push(e);
    },
    onLeave: function (rv) {
      if (log.length > 60) return;
      try {
        var vt = this.outp.readPointer();
        var e = { va: 'ret', vt: vt.toString(16) };
        if (!vt.equals(ptr('0x1415c0cc0'))) {
          e.errMethod = juceStrAt(this.outp.add(8));
          e.errMsg = juceStrAt(this.outp.add(16));
        }
        log.push(e);
      } catch (err) {}
    }
  });
});
rpc.exports = { pull: function () { var l = log; log = []; return l; } };
"""


def main():
    hooks = sys.argv[1].split(",") if len(sys.argv) > 1 else ["0x140bbc310"]
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    session = frida.attach(pid)
    hs = session.create_script(HOOK_JS % ", ".join("ptr('%s')" % h for h in hooks))
    hs.on("message", lambda m, d: print("HOOK-ERR:", m.get("description")))
    hs.load()
    time.sleep(0.5)

    # focus the host main window
    hwnd = user32.FindWindowW(None, None)
    EnumWindows = user32.EnumWindows

    def find_host():
        found = []
        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def cb(h, l):
            cls = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(h, cls, 64)
            title = ctypes.create_unicode_buffer(128)
            user32.GetWindowTextW(h, title, 128)
            if "Synthesizer V" in title.value:
                found.append((h, title.value))
            return True
        EnumWindows(cb, 0)
        return found

    wins = find_host()
    print("[*] windows:", [(hex(h), t) for h, t in wins])
    if not wins:
        print("[!] host window not found")
        return 1
    target = None
    for h, t in wins:
        if "Pro" in t or "Studio" in t:
            target = h
            break
    target = target or wins[0][0]
    user32.SetForegroundWindow(target)
    time.sleep(0.6)

    print("[*] pressing Ctrl+Up (nudge pitch up = real setPitch)")
    combo(VK_CONTROL, VK_UP)
    time.sleep(0.8)
    print("[*] pressing Ctrl+Down (nudge back)")
    combo(VK_CONTROL, VK_DOWN)
    time.sleep(0.8)

    events = hs.exports_sync.pull()
    session.detach()
    print(json.dumps(events, indent=1)[:8000])
    with open("captures/ui-drive-capture.json", "w", encoding="utf-8") as f:
        json.dump(events, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
