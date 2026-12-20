'use strict';
console.log(JSON.stringify({ tag: 'stage', name: 'start' }));

/* Hardware breakpoints only. Does not patch synthv-studio.mz.
   DR0 forces Extract Notes (command 0x3A0D) active.
   DR1 records the Voice-to-MIDI OK settings and returns before the converter. */

var mod = Process.findModuleByName('synthv-studio.mz');
if (mod === null) {
    throw new Error('synthv-studio.mz is not loaded');
}

function hexOf(p, n) {
    var a = new Uint8Array(p.readByteArray(n));
    var out = [];
    for (var i = 0; i < a.length; i++) out.push(('0' + a[i].toString(16)).slice(-2));
    return out.join('');
}

function must(rva, expected, name) {
    var p = mod.base.add(rva);
    var got = hexOf(p, expected.length);
    var want = expected.map(function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    if (got !== want) {
        throw new Error(name + ' mismatch at ' + p + ' got ' + got);
    }
    return p;
}

var activeAddr = must(0x3E5C11, [0x49, 0x8B, 0xCE], 'active');
var okAddr = must(0x3E9E00, [0x48, 0x8B, 0xC4, 0x53, 0x48, 0x81, 0xEC, 0x80], 'ok');

var cm = new CModule([
    'typedef unsigned int u32;',
    'typedef unsigned long long u64;',
    'volatile int g_activeHits;',
    'volatile int g_okHits;',
    'volatile int g_otherHits;',
    'volatile u64 g_activeRdx;',
    'volatile u64 g_okClosure;',
    'volatile u64 g_okSettings;',
    'volatile u64 g_activeAddr;',
    'volatile u64 g_okAddr;',
    'unsigned char g_raw[48];',
    'static int user_ptr(u64 p) {',
    '  u64 top;',
    '  if (p < 0x10000ull) return 0;',
    '  top = p >> 48;',
    '  return top == 0 || top == 0xffffull;',
    '}',
    'static u64 r64(unsigned char *p) {',
    '  u64 v; int i;',
    '  for (i = 0; i < 8; i++) ((unsigned char *)&v)[i] = p[i];',
    '  return v;',
    '}',
    'static void w64(unsigned char *p, u64 v) {',
    '  int i; for (i = 0; i < 8; i++) p[i] = (unsigned char)(v >> (8 * i));',
    '}',
    'static u32 r32(unsigned char *p) {',
    '  return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24);',
    '}',
    'static void w32(unsigned char *p, u32 v) {',
    '  p[0] = (unsigned char)v; p[1] = (unsigned char)(v >> 8);',
    '  p[2] = (unsigned char)(v >> 16); p[3] = (unsigned char)(v >> 24);',
    '}',
    '__attribute__((ms_abi)) int hwbp_handler(void *ep) {',
    '  unsigned char *rec;',
    '  unsigned char *ctx;',
    '  u32 code;',
    '  u64 dr6, rip, rdx;',
    '  int i;',
    '  rec = *(unsigned char **)ep;',
    '  ctx = *(unsigned char **)((unsigned char *)ep + 8);',
    '  code = r32(rec);',
    '  if (code != 0x80000004u) return 0;',
    '  dr6 = r64(ctx + 0x68);',
    '  rip = r64(ctx + 0xf8);',
    '  if (rip == g_activeAddr) {',
    '    g_activeHits++;',
    '    rdx = r64(ctx + 0x88);',
    '    g_activeRdx = rdx;',
    '    w64(ctx + 0x88, (rdx & ~0xffffffffull) | 1ull);',
    '  } else if (rip == g_okAddr) {',
    '    g_okHits++;',
    '    g_okClosure = r64(ctx + 0x80);',
    '    rdx = r64(ctx + 0x88);',
    '    g_okSettings = rdx;',
    '    if (user_ptr(rdx)) {',
    '      for (i = 0; i < 48; i++) g_raw[i] = ((unsigned char *)rdx)[i];',
    '    }',
    '    if (user_ptr(r64(ctx + 0x98))) {',
    '      u64 ret = r64((unsigned char *)r64(ctx + 0x98));',
    '      w64(ctx + 0x98, r64(ctx + 0x98) + 8);',
    '      w64(ctx + 0xf8, ret);',
    '    }',
    '  } else {',
    '    g_otherHits++;',
    '    return 0;',
    '  }',
    '  w64(ctx + 0x68, 0);',
    '  w32(ctx + 0x44, r32(ctx + 0x44) | 0x10000u);',
    '  return -1;',
    '}'
].join('\n'));

cm.g_activeAddr.writePointer(activeAddr);
cm.g_okAddr.writePointer(okAddr);
console.log(JSON.stringify({ tag: 'stage', name: 'cmodule' }));

var AddVEH = new NativeFunction(
    Module.getExportByName('kernel32.dll', 'AddVectoredExceptionHandler'),
    'pointer', ['uint32', 'pointer']);
var veh = AddVEH(1, cm.hwbp_handler);
if (veh.isNull()) {
    throw new Error('AddVectoredExceptionHandler failed');
}

var OpenThread = new NativeFunction(Module.getExportByName('kernel32.dll', 'OpenThread'), 'pointer', ['uint32', 'int', 'uint32']);
var CloseHandle = new NativeFunction(Module.getExportByName('kernel32.dll', 'CloseHandle'), 'int', ['pointer']);
var SuspendThread = new NativeFunction(Module.getExportByName('kernel32.dll', 'SuspendThread'), 'uint32', ['pointer']);
var ResumeThread = new NativeFunction(Module.getExportByName('kernel32.dll', 'ResumeThread'), 'uint32', ['pointer']);
var GetThreadContext = new NativeFunction(Module.getExportByName('kernel32.dll', 'GetThreadContext'), 'int', ['pointer', 'pointer']);
var SetThreadContext = new NativeFunction(Module.getExportByName('kernel32.dll', 'SetThreadContext'), 'int', ['pointer', 'pointer']);

var THREAD_ALL_ACCESS = 0x001F03FF;
var CONTEXT_DEBUG = 0x00100010;
var CTX_SIZE = 0x4D0;
var ctxRaw = Memory.alloc(CTX_SIZE + 32);
var ctx = ctxRaw.add(31).and(ptr('0xfffffffffffffff0'));
var armed = {};
var selfTid = Process.getCurrentThreadId();

function arm(tid) {
    var handle = OpenThread(THREAD_ALL_ACCESS, 0, tid);
    if (handle.isNull()) return false;
    if (SuspendThread(handle) === 0xFFFFFFFF) {
        CloseHandle(handle);
        return false;
    }
    ctx.writeByteArray(new Uint8Array(CTX_SIZE).buffer);
    ctx.add(0x30).writeU32(CONTEXT_DEBUG);
    var ok = GetThreadContext(handle, ctx);
    if (ok) {
        ctx.add(0x48).writeU64(activeAddr);
        ctx.add(0x50).writeU64(okAddr);
        ctx.add(0x70).writeU64(uint64(0x405));
        ctx.add(0x30).writeU32(CONTEXT_DEBUG);
        ok = SetThreadContext(handle, ctx);
    }
    ResumeThread(handle);
    CloseHandle(handle);
    return ok !== 0;
}

function armNew() {
    var n = 0;
    var threads = Process.enumerateThreads();
    for (var i = 0; i < threads.length; i++) {
        var tid = threads[i].id;
        if (tid === selfTid || armed[tid]) continue;
        if (arm(tid)) {
            armed[tid] = 1;
            n++;
        }
    }
    return n;
}

function readRawDouble(off) {
    return cm.g_raw.add(off).readDouble();
}

var lastActive = 0;
var lastOk = 0;
function poll() {
    var activeHits = cm.g_activeHits.readS32();
    var okHits = cm.g_okHits.readS32();
    if (activeHits !== lastActive) {
        lastActive = activeHits;
        console.log(JSON.stringify({
            tag: 'force-active',
            hits: activeHits,
            edxBefore: cm.g_activeRdx.readU64().toString()
        }));
    }
    if (okHits !== lastOk) {
        lastOk = okHits;
        var settings = ptr(cm.g_okSettings.readU64().toString());
        var closure = ptr(cm.g_okClosure.readU64().toString());
        var text = '';
        try {
            text = cm.g_raw.add(0x28).readPointer().readUtf8String();
        } catch (e) {
            text = '<unreadable>';
        }
        var doc = '0';
        var sel = '0';
        try {
            doc = closure.add(8).readPointer().toString();
            sel = closure.add(0x10).readPointer().toString();
        } catch (e2) {}
        console.log(JSON.stringify({
            tag: 'ok',
            hits: okHits,
            closure: closure.toString(),
            document: doc,
            selection: sel,
            settings: settings.toString(),
            doubles: [readRawDouble(0), readRawDouble(8), readRawDouble(0x10), readRawDouble(0x18)],
            count: cm.g_raw.add(0x20).readS32(),
            flag0: cm.g_raw.add(0x24).readU8(),
            flag1: cm.g_raw.add(0x25).readU8(),
            language: text,
            raw: hexOf(cm.g_raw, 0x30)
        }));
    }
}

console.log(JSON.stringify({ tag: 'stage', name: 'veh', veh: veh.toString() }));
setTimeout(function () {
    var n = armNew();
    console.log(JSON.stringify({
        tag: 'armed',
        base: mod.base.toString(),
        active: activeAddr.toString(),
        ok: okAddr.toString(),
        threads: n,
        veh: veh.toString()
    }));
    setInterval(function () {
        armNew();
        poll();
    }, 500);
}, 1500);
