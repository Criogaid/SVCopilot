# Capture ground truth of an engine-native method invocation:
#  - hook the business entry (e.g. Note.setPitch @ 0x140bbc310)
#  - dump CallContext (r8) and self wrapper ([r8]) layouts at entry
#  - read the Result object after return
#  - then trigger a real call through the host's own Lua engine (session.eval path)
# Usage: python -X utf8 tools/capture_callctx.py <pid> [entryVA]
import sys
import frida

JS_HELPERS = r"""
function hexdumpPtr(p, rows) {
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
function juceStr(pp) {
  try {
    var t = pp.readPointer();
    if (t.isNull()) return '(null)';
    var ref = t.sub(0x10).add(8).readS32();
    return JSON.stringify(t.readUtf8String(120)) + ' refcnt@-8=' + ref;
  } catch (e) { return '(unreadable)'; }
}
"""

def main():
    pid = int(sys.argv[1])
    entry = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x140bbc310
    session = frida.attach(pid)
    script = session.create_script(JS_HELPERS + r"""
var entry = %d;
var seen = 0;
Interceptor.attach(ptr(entry), {
  onEnter: function (args) {
    seen++;
    if (seen > 3) { this.skip = true; return; }
    this.skip = false;
    var ctx = args[2];
    this.out = args[1];
    send({tag:'enter', n:seen, rc:args[0].toString(16), rdx:this.out.toString(16), ctx:ctx.toString(16)});
    try {
      var w = ctx.readPointer();
      send({tag:'wrapper', w:w.toString(16), wvt:w.readPointer().toString(16)});
      send({tag:'ctxdump', text:hexdumpPtr(ctx, 4)});
      send({tag:'wrapdump', text:hexdumpPtr(w, 4)});
    } catch (e) { send({tag:'err', m:''+e}); }
  },
  onLeave: function (rv) {
    if (this.skip) return;
    try {
      var vt = this.out.readPointer();
      send({tag:'result', vt:vt.toString(16)});
      if (!vt.equals(ptr('0x1415c0cc0'))) {
        send({tag:'resultErrMethod', s:juceStr(this.out.add(8))});
        send({tag:'resultErrMsg', s:juceStr(this.out.add(16))});
      }
    } catch (e) { send({tag:'errLeave', m:''+e}); }
  }
});
send({tag:'ready', entry:'0x'+entry.toString(16)});
""" % entry)
    def on_message(message, data):
        print(message)
    script.on('message', on_message)
    script.load()
    print("[*] hook armed; waiting for calls. Trigger a setPitch from host UI or eval.")
    sys.stdin.readline()
    session.detach()

if __name__ == '__main__':
    main()
