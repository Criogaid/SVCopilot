# One-shot ground-truth capture: arm Frida hooks on engine method entry VAs,
# then run a Lua snippet in a FRESH engine lua_State env (fresh_env_eval recipe)
# so the hooks observe genuine engine-native calls. No manual host interaction.
#
# Usage: python -X utf8 tools/capture_engine_call.py <lua-file> [va1,va2,...]
import json
import sys
import time

import frida

HOOK_JS = r"""
function juceStr(pp) {
  try {
    var t = pp.readPointer();
    if (t.isNull()) return '(null)';
    return JSON.stringify(t.readUtf8String(120));
  } catch (e) { return '(unreadable)'; }
}
function dump(p, rows) {
  var out = [];
  for (var r = 0; r < rows; r++) {
    var a = p.add(r * 16);
    var line = a.toString(16) + ':';
    try {
      for (var c = 0; c < 16; c += 8) line += ' ' + a.add(c).readPointer().toString(16);
    } catch (e) { line += ' <fault>'; }
    out.push(line);
  }
  return out.join('\n');
}

var HOOKS = [%s];
var seen = 0;
HOOKS.forEach(function (a) {
  Interceptor.attach(ptr(a), {
    onEnter: function (args) {
      seen++;
      if (seen > 8) { this.skip = true; return; }
      this.skip = false;
      this.out = args[1];
      var ctx = args[2];
      send({tag:'enter', n:seen, va:'0x'+a.toString(16), rc:args[0].toString(16),
            rdx:args[1].toString(16), ctx:ctx.toString(16)});
      try {
        var w = ctx.readPointer();
        send({tag:'ctxdump', text:'[ctx]\n'+dump(ctx,3)+'\n[wrapper]\n'+dump(w,3)});
        var argv = ctx.add(0x8).readPointer();
        send({tag:'argv', argv:argv.toString(16), text:'[argv]\n'+dump(argv,4)});
      } catch (e) { send({tag:'err', m:''+e}); }
    },
    onLeave: function (rv) {
      if (this.skip) return;
      try {
        var vt = this.out.readPointer();
        var info = {tag:'leave', vt:vt.toString(16)};
        if (!vt.equals(ptr('0x1415c0cc0'))) {
          info.errMethod = juceStr(this.out.add(8));
          info.errMsg = juceStr(this.out.add(16));
        }
        send(info);
      } catch (e) { send({tag:'errLeave', m:''+e}); }
    }
  });
});
send({tag:'armed'});
"""

EVAL_JS = r"""
const HOST_NEW   = ptr('0x1409e5710');   // operator new(size)
const ENV_CTOR   = ptr('0x140b85860');   // lua env ctor
const ENV_VT     = ptr('0x1415974a0');   // lua env vtable (signature check)
const TREE_ROOT  = ptr('0x14191CB80');   // [hdr+8]->node, [node+0x28]=doc
function p(a){try{return a.readPointer();}catch(e){return null;}}
const doc = p(p(p(TREE_ROOT).add(8)).add(0x28));
if(!doc){ throw new Error('no document'); }
const fnNew  = new NativeFunction(HOST_NEW, 'pointer', ['uint']);
const fnCtor = new NativeFunction(ENV_CTOR, 'pointer', ['pointer']);
const env = fnNew(0xB8);
fnCtor(env);
const vt = p(env);
send({env: env.toString(), vt: vt.toString(), vtOk: vt.equals(ENV_VT)});
Memory.writePointer(env.add(8), doc);      // wire document
const src = Memory.allocAnsiString(%s);
const srcPtr = Memory.alloc(8); srcPtr.writePointer(src);
const out = Memory.alloc(8); out.writeS32(0);
const fnRun = new NativeFunction(vt.add(9*8).readPointer(), 'void', ['pointer','pointer','pointer']);
try {
  fnRun(env, srcPtr, out);
  send({ran: true, status: out.readS32()});
} catch (e) {
  send({crash: '' + e});
}
"""


def main():
    lua_path = sys.argv[1]
    hooks = sys.argv[2].split(",") if len(sys.argv) > 2 else ["0x140bbc310"]
    source = open(lua_path, encoding="utf-8").read()
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    session = frida.attach(pid)
    events = []

    hook_js = (HOOK_JS % (", ".join("ptr('%s')" % h for h in hooks)))
    hs = session.create_script(hook_js)
    hs.on("message", lambda m, d: (events.append(m.get("payload")) if m.get("type") == "send" else print("HOOK-ERR:", m.get("description"))))
    hs.load()
    time.sleep(0.5)

    es = session.create_script(EVAL_JS % json.dumps(source))
    es.on("message", lambda m, d: (events.append(m.get("payload")) if m.get("type") == "send" else print("EVAL-ERR:", m.get("description"))))
    es.load()
    for _ in range(60):
        time.sleep(0.5)
        if any(e and (e.get("ran") or e.get("crash")) for e in events):
            break
    time.sleep(1.5)
    session.detach()
    for e in events:
        print(json.dumps(e, ensure_ascii=False))


if __name__ == "__main__":
    main()
