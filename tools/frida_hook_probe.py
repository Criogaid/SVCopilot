#!/usr/bin/env python3
"""frida_hook_probe.py — Synthesizer V Studio 2 Frida 动态插桩与 Hook 原型探针。

验证 Hook 增强能力：
  1. 挂钩 0x140b96010 (setCurrentGroup): 实时捕获主编排器音符组切换
  2. 挂钩 0x140b964f0 (setCurrentTrack): 实时捕获轨道焦点切换
  3. 挂钩 0x140b94d60 (play): 实时捕获走带播放事件
  4. 挂钩 0x140ba1370 (newUndoRecord): 实时感知用户编辑与撤销打桩

用法:
  python frida_hook_probe.py
"""
import sys
import frida

HOOK_JS = r"""
'use strict';

const BASE = ptr('0x140000000');

function hook(offset, name, onEnterCallback) {
    const target = BASE.add(offset);
    Interceptor.attach(target, {
        onEnter: function(args) {
            try {
                onEnterCallback(this, args);
            } catch (e) {
                console.error(`[Error in ${name} hook]:`, e);
            }
        }
    });
    console.log(`[+] Successfully hooked ${name} @ ${target}`);
}

// 1. Hook setCurrentGroup (0x140b96010 - 0x140000000 = 0xb96010)
hook(0xb96010, 'MainEditorView:setCurrentGroup', function(ctx, args) {
    console.log('[EVENT] >>> MainEditorView:setCurrentGroup triggered! rcx=' + args[0] + ', rdx=' + args[1]);
});

// 2. Hook setCurrentTrack (0x140b964f0 - 0x140000000 = 0xb964f0)
hook(0xb964f0, 'MainEditorView:setCurrentTrack', function(ctx, args) {
    console.log('[EVENT] >>> MainEditorView:setCurrentTrack triggered! rcx=' + args[0] + ', rdx=' + args[1]);
});

// 3. Hook PlaybackControl:play (0x140b94d60 - 0x140000000 = 0xb94d60)
hook(0xb94d60, 'PlaybackControl:play', function(ctx, args) {
    console.log('[EVENT] >>> PlaybackControl:play triggered! Host playback started.');
});

// 4. Hook Project:newUndoRecord (0x140ba1370 - 0x140000000 = 0xba1370)
hook(0xba1370, 'Project:newUndoRecord', function(ctx, args) {
    console.log('[EVENT] >>> Project:newUndoRecord triggered! Undo checkpoint recorded.');
});

console.log('[*] All SV2 Copilot hooks activated. Listening for host events...');
"""


def on_message(message, data):
    if message["type"] == "send":
        print(f"[*] {message['payload']}")
    elif message["type"] == "error":
        print(f"[!] Error: {message['description']}")


def main():
    print("=" * 60)
    print("SV2 Frida Hook Enhancer Probe")
    print("=" * 60)
    try:
        session = frida.attach("synthv-studio.exe")
        print("[+] Attached to live synthv-studio.exe")
    except Exception as e:
        print(f"[-] Failed to attach to synthv-studio.exe: {e}")
        return 1

    script = session.create_script(HOOK_JS)
    script.on("message", on_message)
    script.load()

    print("[*] Hook injected successfully! Press Ctrl+C to detach.")
    try:
        sys.stdin.read()
    except KeyboardInterrupt:
        print("\n[*] Detaching...")
        session.detach()
        print("[+] Detached cleanly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
