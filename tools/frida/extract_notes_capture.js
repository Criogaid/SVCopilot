'use strict';

/* Capture the Voice-to-MIDI OK payload on Synthesizer V Studio Pro 1.11.0b1.
   Forces command 0x3A0D active, then records the settings the OK closure
   receives and returns without calling the converter. */

var mod = Process.findModuleByName('synthv-studio.mz');
if (mod === null) {
    var mods = Process.enumerateModules();
    for (var i = 0; i < mods.length; i++) {
        if (mods[i].name.toLowerCase() === 'synthv-studio.mz') {
            mod = mods[i];
            break;
        }
    }
}
if (mod === null) {
    throw new Error('synthv-studio.mz is not loaded');
}
console.log(JSON.stringify({ tag: 'attached', base: mod.base.toString(), path: mod.path }));

function bytesMatch(p, expected) {
    try {
        var got = new Uint8Array(p.readByteArray(expected.length));
        for (var i = 0; i < expected.length; i++) {
            if (got[i] !== expected[i]) return false;
        }
        return true;
    } catch (e) {
        return false;
    }
}

function whenReady(rva, expected, name, done) {
    var p = mod.base.add(rva);
    var tries = 0;
    var timer = setInterval(function () {
        if (bytesMatch(p, expected)) {
            clearInterval(timer);
            done(p);
            return;
        }
        tries++;
        if (tries === 1 || tries % 25 === 0) {
            log({ tag: 'wait', name: name, tries: tries });
        }
        if (tries > 150) {
            clearInterval(timer);
            log({ tag: 'give-up', name: name, address: p.toString() });
        }
    }, 200);
}

function hexBytes(p, n) {
    var a = new Uint8Array(p.readByteArray(n));
    var out = [];
    for (var i = 0; i < a.length; i++) out.push(('0' + a[i].toString(16)).slice(-2));
    return out.join('');
}

function log(obj) {
    var line = JSON.stringify(obj);
    console.log(line);
    send(obj);
}

/* movzx edx, byte [rsp+0x40] already ran. The next instruction is mov rcx, r14
   and then setActive(info, edx). This site is only the Extract Notes case.
   The on-disk image is packed; these bytes appear only after the launcher
   finishes unpacking, so wait instead of hooking the packed page. */
whenReady(0x3E5C11, [0x49, 0x8B, 0xCE], 'extract-notes active', function (activeSite) {
    var forced = 0;
    Interceptor.attach(activeSite, {
        onEnter: function () {
            var was = this.context.edx.toUInt32() & 0xff;
            this.context.edx = 1;
            if (forced < 8) {
                forced++;
                log({ tag: 'force-active', was: was });
            }
        }
    });
    whenReady(0x595CC0, [0x48, 0x8B, 0xC4, 0x48, 0x89, 0x58, 0x10], 'extract dialog', function (dialog) {
        Interceptor.attach(dialog, {
            onEnter: function (args) {
                var closure = args[0];
                var doc = ptr(0);
                var sel = ptr(0);
                try {
                    doc = closure.add(8).readPointer();
                    sel = closure.add(0x10).readPointer();
                } catch (e) {}
                log({
                    tag: 'dialog',
                    closure: closure.toString(),
                    document: doc.toString(),
                    selection: sel.toString()
                });
            }
        });
        whenReady(0x3E9E00, [0x48, 0x8B, 0xC4, 0x53, 0x48, 0x81, 0xEC, 0x80, 0x00, 0x00, 0x00], 'ok closure', function (okAddr) {
            var okCallback = new NativeCallback(function (closure, settings) {
                try {
                    var doubles = [];
                    for (var i = 0; i < 4; i++) doubles.push(settings.add(i * 8).readDouble());
                    var text = '';
                    var strPtr = settings.add(0x28).readPointer();
                    try {
                        text = strPtr.readUtf8String();
                    } catch (e) {
                        text = '<unreadable>';
                    }
                    log({
                        tag: 'ok',
                        closure: closure.toString(),
                        document: closure.add(8).readPointer().toString(),
                        selection: closure.add(0x10).readPointer().toString(),
                        doubles: doubles,
                        count: settings.add(0x20).readS32(),
                        flag0: settings.add(0x24).readU8(),
                        flag1: settings.add(0x25).readU8(),
                        language: text,
                        raw: hexBytes(settings, 0x30)
                    });
                } catch (e) {
                    log({ tag: 'ok-error', error: String(e) });
                }
            }, 'void', ['pointer', 'pointer'], 'win64');
            Interceptor.replace(okAddr, okCallback);
            log({ tag: 'ready', base: mod.base.toString(), path: mod.path });
        });
    });
});
