/**
 * Menu auto-click fix plugin for Synthesizer V Studio Pro / Flat 1.11.0b1.
 *
 * Loaded by server/dwmapi.dll from `<host_dir>\plugins\menu_fix.dll` on the
 * host UI thread after unpacking completes. In JUCE 7.0.4, MouseSourceState
 * initializes lastMousePos to (0, 0), marks wasDown=1 when a menu opens under
 * a held button, and triggers or dismisses the menu on release once
 * now > windowCreationTime + 250 ms.
 *
 * Because synthv-studio.mz maps its image sections with SEC_NO_CHANGE (blocking
 * VirtualProtect on .rdata/.text), this plugin clones the MenuWindow and
 * MouseSourceState vtables (including RTTICompleteObjectLocator at slot -1)
 * into its own read/write storage and swaps heap-allocated object vptrs via
 * UI-thread-local WH_CALLWNDPROC / WH_GETMESSAGE hooks.
 */

#include <windows.h>
#include <mmsystem.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include "menu_guard.h"
#include "menu_trace.h"
#include "sv_plugin.h"

/* ------------------------------------------------------------------------ */
/* 1. Host verification metadata (Synthesizer V Studio Pro 1.11.0b1)        */
/* ------------------------------------------------------------------------ */

#define TARGET_TIMESTAMP            0x65616d4bu
#define TARGET_SIZE_OF_IMAGE        0x02c5f000u

#define RVA_MENU_WINDOW_VT          0x00b456c0u
#define RVA_MOUSE_STATE_VT          0x00b3bb00u
#define RVA_MENU_BAR_VT             0x00b3c790u
#define RVA_BAR_MOVE                0x00898640u
#define RVA_BAR_DOWN                0x00898890u
#define RVA_BAR_DRAG                0x00898830u
#define RVA_BAR_SHOW                0x00898c70u
#define RVA_BAR_ITEM_AT             0x00899590u
#define RVA_EVENT_RELATIVE          0x008f5e30u
#define RVA_POPUP_METHODS_VT        0x00b08378u
#define RVA_POPUP_PARENT            0x00906f40u
#define RVA_POPUP_PREPARE           0x00906ff0u
#define RVA_MAIN_WINDOW_VT          0x00b26f80u
#define RVA_TOP_LEVEL               0x008f46f0u
#define RVA_ACTIVE_MENUS            0x00d61d18u
#define RVA_CURRENT_MODIFIERS       0x00d4944cu
#define RVA_DESKTOP_INSTANCE        0x00d494b0u
#define RVA_LAST_MS_COUNTER         0x00d4f8dcu
#define RVA_MODAL_MANAGER           0x00d610f8u
#define RVA_MENU_LOST_FOCUS         0x00d6102bu

#define RVA_MENU_WINDOW_DTOR        0x0015e190u
#define RVA_MENU_MOUSE_THUNK        0x0015ac40u
#define RVA_MENU_VISIBLE            0x0090e480u
#define RVA_MENU_COMMAND            0x0015ac30u
#define RVA_MENU_CAN_MODAL          0x0090d550u
#define RVA_MENU_INPUT_ATTEMPT      0x0015aa60u
#define RVA_MENU_HANDLE_MOUSE       0x0015ac80u
#define RVA_MENU_GET_MOUSE_STATE    0x0015ae4au
#define RVA_MENU_CLOCK_LOAD         0x00159627u
#define RVA_DESKTOP_LOAD_INSN       0x001598c6u
#define RVA_MOUSE_STATE_TIMER       0x0015d0a0u
#define RVA_CHECK_BUTTON_HEAD       0x0015d430u
#define RVA_CHECK_BUTTON_MODS       0x0015d463u
#define RVA_CHECK_BUTTON_TRIG       0x0015d57eu
#define RVA_CHECK_BUTTON_FOCUS      0x0015d5f0u
#define RVA_ADD_GLOBAL_MOUSE_LIST   0x008f466au

#define MENU_WINDOW_VT_SLOTS        45u
#define MENU_BAR_VT_SLOTS           45u
#define POPUP_METHODS_VT_SLOTS      25u
#define MOUSE_STATE_VT_SLOTS        2u

#define OFF_DESKTOP_LISTENERS_DATA  0x38u
#define OFF_DESKTOP_LISTENERS_COUNT 0x44u
#define OFF_BAR_OPEN_INDEX          0x12cu

#define OFF_MENU_HAS_BEEN_OVER      0x160u
#define OFF_MENU_CREATION_TIME      0x198u
#define OFF_MENU_LAST_FOCUSED_TIME  0x19cu
#define OFF_MENU_MSS_DATA           0x1a8u
#define OFF_MENU_MSS_COUNT          0x1b4u

#define OFF_MSS_WINDOW              0x18u
#define OFF_MSS_SOURCE_PIMPL        0x20u
#define OFF_MSS_WAS_DOWN            0x40u

#define OFF_MOUSE_EVENT_SOURCE      0x50u
#define MODIFIER_BUTTON_MASK        0x70u
#define CREATION_TIME_BACKSHIFT     251u
#define MAX_MOUSE_SOURCES           64
#define MAX_DESKTOP_LISTENERS       4096

static const uint8_t BYTES_MENU_MOUSE_THUNK[] = {
    0xe9, 0x3b, 0x00, 0x00, 0x00
};
static const uint8_t BYTES_MENU_HANDLE_MOUSE[] = {
    0x48, 0x89, 0x5c, 0x24, 0x08, 0x57, 0x48, 0x83, 0xec, 0x20, 0x48, 0x8b,
    0x42, 0x50, 0x48, 0x8b, 0xda, 0x48, 0x8d, 0x54, 0x24, 0x38, 0x48, 0x89
};
static const uint8_t BYTES_MENU_GET_MOUSE_STATE[] = {
    0x48, 0x8b, 0x99, 0xa8, 0x01, 0x00, 0x00, 0x48, 0x63, 0x81, 0xb4, 0x01, 0x00, 0x00
};
static const uint8_t BYTES_MENU_CLOCK_LOAD[] = {
    0x8b, 0x0d, 0xaf, 0x62, 0xbf, 0x00
};
static const uint8_t BYTES_DESKTOP_LOAD_INSN[] = {
    0x48, 0x8b, 0x05, 0xe3, 0xfb, 0xbe, 0x00
};
static const uint8_t BYTES_MOUSE_STATE_TIMER[] = {
    0x40, 0x53, 0x48, 0x83, 0xec, 0x40, 0x0f, 0x29, 0x74, 0x24, 0x30, 0x0f,
    0x29, 0x7c, 0x24, 0x20, 0x48, 0x8b, 0xd9, 0x48, 0x8b, 0x41, 0x20, 0x8b,
    0x50, 0x14, 0xff, 0xca
};
static const uint8_t BYTES_CHECK_BUTTON_HEAD[] = {
    0x48, 0x89, 0x5c, 0x24, 0x10, 0x48, 0x89, 0x6c, 0x24, 0x18, 0x56, 0x57,
    0x41, 0x54, 0x41, 0x56, 0x41, 0x57, 0x48, 0x83, 0xec, 0x20, 0x45, 0x0f,
    0xb6, 0xe1, 0x45, 0x8b, 0xf8, 0x48, 0x8b, 0xda, 0x48, 0x8b, 0xe9, 0x48,
    0x8b, 0x51, 0x18, 0x80, 0xba, 0x60, 0x01, 0x00
};
static const uint8_t BYTES_CHECK_BUTTON_MODS[] = {
    0x8b, 0x05, 0xe3, 0xbf, 0xbe, 0x00, 0xa8, 0x70
};
static const uint8_t BYTES_CHECK_BUTTON_TRIG[] = {
    0x45, 0x84, 0xe4, 0x74, 0x6d, 0x48, 0x8b, 0x4d, 0x18, 0x8b, 0x81, 0x98,
    0x01, 0x00, 0x00, 0x05, 0xfa, 0x00, 0x00, 0x00, 0x44, 0x3b, 0xf8, 0x76,
    0x59, 0x80, 0x7d, 0x40, 0x00, 0x75, 0x53, 0x80
};
static const uint8_t BYTES_CHECK_BUTTON_FOCUS[] = {
    0x48, 0x8b, 0x45, 0x18, 0x44, 0x89, 0xb8, 0x9c, 0x01, 0x00, 0x00, 0xeb,
    0x20, 0x48, 0x8b, 0x4d, 0x18, 0x8b, 0x81, 0x9c, 0x01, 0x00, 0x00, 0x83,
    0xc0, 0x0a, 0x44, 0x3b, 0xf8, 0x76, 0x0e
};
static const uint8_t BYTES_MENU_WINDOW_DTOR[] = {
    0x48, 0x89, 0x5c, 0x24, 0x08, 0x57, 0x48, 0x83, 0xec, 0x20, 0x8b, 0xda,
    0x48, 0x8b, 0xf9, 0xe8
};
static const uint8_t BYTES_ADD_GLOBAL_MOUSE_LIST[] = {
    0x48, 0x8b, 0x41, 0x38, 0x4c, 0x63, 0x49, 0x44, 0x4a, 0x8d, 0x14, 0xc8
};

/* ------------------------------------------------------------------------ */
/* 2. Shadow vtables, diagnostics, and state                                */
/* ------------------------------------------------------------------------ */

typedef struct SvMenuFixDiag {
    uint32_t initialized;
    uint32_t ui_thread_id;
    uintptr_t host_base;
    uintptr_t hooked_menu_vt;
    uintptr_t hooked_mss_vt;
    uintptr_t cwp_hook;
    uintptr_t msg_hook;
    SvMenuTrace trace;
} SvMenuFixDiag;

_Static_assert(offsetof(SvMenuFixDiag, trace) == 48, "Unexpected menu diagnostics layout");
__declspec(dllexport) SvMenuFixDiag g_sv_menu_fix_diag;

typedef void* (*MenuDtorFn)(void* win, uint32_t flags);
typedef void (*MenuMouseFn)(void* win, const void* event);
typedef void (*MouseTimerFn)(void* mss);
typedef void (*MenuVisibleFn)(void* win, bool visible);
typedef void (*MenuCommandFn)(void* win, uint32_t command);
typedef bool (*MenuCanModalFn)(void* win, void* component);
typedef void (*MenuInputAttemptFn)(void* win);
typedef void* (*RelativeEventFn)(const void* event, void* out, const void* component);
typedef int32_t (*BarItemAtFn)(void* bar, uint64_t point);
typedef void (*BarShowFn)(void* bar, int32_t index);
typedef void* (*PopupParentFn)(void* methods, const uint8_t* options);
typedef void (*PopupPrepareFn)(void* methods, void* win);
typedef void* (*TopLevelFn)(void* component);

static uintptr_t g_host_base;
static volatile LONG g_installed;
static uintptr_t g_menu_vt_storage[1 + MENU_WINDOW_VT_SLOTS];
static uintptr_t g_mss_vt_storage[1 + MOUSE_STATE_VT_SLOTS];
static uintptr_t g_bar_vt_storage[1 + MENU_BAR_VT_SLOTS];
static uintptr_t g_popup_vt_storage[1 + POPUP_METHODS_VT_SLOTS];
#define g_hooked_popup_vt (&g_popup_vt_storage[1])
#define g_hooked_bar_vt  (&g_bar_vt_storage[1])
#define g_hooked_menu_vt (&g_menu_vt_storage[1])
#define g_hooked_mss_vt  (&g_mss_vt_storage[1])

static PopupParentFn g_orig_popup_parent;
static PopupPrepareFn g_orig_popup_prepare;
static MenuDtorFn g_orig_menu_dtor;
static MenuMouseFn g_orig_mouse_move;
static MenuMouseFn g_orig_mouse_down;
static MenuMouseFn g_orig_mouse_drag;
static MenuMouseFn g_orig_mouse_up;
static MouseTimerFn g_orig_mss_timer;
static MenuVisibleFn g_orig_visible;
static MenuCommandFn g_orig_command;
static MenuCanModalFn g_orig_can_modal;
static MenuInputAttemptFn g_orig_input_attempt;

static SRWLOCK g_guard_lock = SRWLOCK_INIT;
static SvMenuGuardTable g_guard_table;

static bool range_committed(const void* addr, size_t size, DWORD* out_prot) {
    MEMORY_BASIC_INFORMATION info;
    if (!addr || size == 0 || !VirtualQuery(addr, &info, sizeof(info))) return false;
    if (info.State != MEM_COMMIT) return false;
    if (info.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return false;
    uintptr_t start = (uintptr_t)addr;
    uintptr_t region_end = (uintptr_t)info.BaseAddress + info.RegionSize;
    if (start + size < start || start + size > region_end) return false;
    if (out_prot) *out_prot = info.Protect & 0xffu;
    return true;
}

static bool readable(const void* addr, size_t size) {
    return range_committed(addr, size, NULL);
}

static bool code_bytes_match(uint32_t rva, const uint8_t* expected, size_t size) {
    DWORD prot = 0;
    const void* addr = (const void*)(g_host_base + rva);
    if (!range_committed(addr, size, &prot)) return false;
    if (prot != PAGE_EXECUTE_READ && prot != PAGE_EXECUTE_READWRITE) return false;
    return memcmp(addr, expected, size) == 0;
}

static bool is_menu_vptr(uintptr_t vptr) {
    return vptr == g_host_base + RVA_MENU_WINDOW_VT
        || vptr == (uintptr_t)g_hooked_menu_vt;
}

static bool is_mss_vptr(uintptr_t vptr) {
    return vptr == g_host_base + RVA_MOUSE_STATE_VT
        || vptr == (uintptr_t)g_hooked_mss_vt;
}

static bool host_is_menu_window(const void* win) {
    return win != NULL && is_menu_vptr(*(const uintptr_t*)win);
}

static bool host_is_mouse_state(const void* mss) {
    return mss != NULL && is_mss_vptr(*(const uintptr_t*)mss);
}

static bool read_is_button_down(void) {
    const uint8_t* mods = (const uint8_t*)(g_host_base + RVA_CURRENT_MODIFIERS);
    return (*mods & MODIFIER_BUTTON_MASK) != 0;
}

/* Match JUCE Time::getMillisecondCounter() monotonic clamp on 1.11.0b1. */
static uint32_t read_juce_ms_now(void) {
    uint32_t now = (uint32_t)timeGetTime();
    uint32_t last = *(const uint32_t*)(g_host_base + RVA_LAST_MS_COUNTER);
    if (now < last && now >= last - 1000u) {
        return last;
    }
    return now;
}

static void sample_foreground_state(bool* out_in_fg, bool* out_fg_null) {
    HWND fg = GetForegroundWindow();
    if (!fg) {
        *out_in_fg = false;
        *out_fg_null = true;
        return;
    }
    DWORD fg_pid = 0;
    GetWindowThreadProcessId(fg, &fg_pid);
    *out_in_fg = (fg_pid == GetCurrentProcessId());
    *out_fg_null = false;
}

static void refresh_menu_focus_time(void* win) {
    if (!host_is_menu_window(win)) return;
    uint32_t* last_focused = (uint32_t*)((uint8_t*)win + OFF_MENU_LAST_FOCUSED_TIME);
    *last_focused = read_juce_ms_now();
}

static void sync_window_mouse_states(void* win) {
    if (!host_is_menu_window(win)) return;
    const uint8_t* w = (const uint8_t*)win;
    int32_t count = *(const int32_t*)(w + OFF_MENU_MSS_COUNT);
    if (count <= 0 || count > MAX_MOUSE_SOURCES) return;
    void* const* items = *(void* const* const*)(w + OFF_MENU_MSS_DATA);
    if (!items) return;
    uintptr_t orig_vt = g_host_base + RVA_MOUSE_STATE_VT;
    uintptr_t shadow_vt = (uintptr_t)g_hooked_mss_vt;
    for (int32_t i = 0; i < count; i++) {
        void* mss = items[i];
        if (mss && *(uintptr_t*)mss == orig_vt) {
            *(uintptr_t*)mss = shadow_vt;
        }
    }
}

static void trace_event(const char* name, void* win, const void* event, void* source,
                        uint32_t detail, bool capture_stack);

/* JUCE's active window list covers both desktop and embedded popups. The
   latter are not global mouse listeners. preparePopupMenuWindow runs before
   creation of the first MouseSourceState, so rescan sources at dispatch. */
static void observe_menu(void* win) {
    if (!win) return;
    uintptr_t vptr = *(const uintptr_t*)win;
    if (vptr == (uintptr_t)g_hooked_menu_vt) {
        sync_window_mouse_states(win);
        return;
    }
    if (vptr != g_host_base + RVA_MENU_WINDOW_VT) return;
    *(uintptr_t*)win = (uintptr_t)g_hooked_menu_vt;
    sync_window_mouse_states(win);
    uint32_t now_tick = GetTickCount();
    uint32_t msg_time = (uint32_t)GetMessageTime();
    bool button_down = read_is_button_down();
    AcquireSRWLockExclusive(&g_guard_lock);
    sv_menu_guard_register_open(&g_guard_table, win, now_tick, msg_time, true, button_down);
    ReleaseSRWLockExclusive(&g_guard_lock);
    trace_event("open", win, NULL, NULL, 0, true);
    bool in_fg, fg_null;
    sample_foreground_state(&in_fg, &fg_null);
    if (in_fg || fg_null) refresh_menu_focus_time(win);
}

static void* weak_target(const uint8_t* ref) {
    return ref ? *(void* const*)(ref + 0x10) : NULL;
}

/* The constructor consults this JUCE extension point before creating a
   native peer. Explicit parents (including those inherited by submenus)
   and menus belonging to other top-level windows must keep their owner. */
static void* hook_popup_parent(void* methods, const uint8_t* options) {
    void* parent = g_orig_popup_parent(methods, options);
    if (parent || GetCurrentThreadId() != g_sv_menu_fix_diag.ui_thread_id) return parent;

    const uint8_t* target_ref = *(const uint8_t* const*)(options + 0x10);
    const uint8_t* desktop = *(const uint8_t* const*)(g_host_base + RVA_DESKTOP_INSTANCE);
    if (!desktop || *(const int32_t*)(desktop + 0x8c) != 1) return NULL;
    uint8_t* const* roots = *(uint8_t* const* const*)(desktop + 0x80);
    uint8_t* root = roots ? roots[0] : NULL;
    if (!root || *(const uintptr_t*)root != g_host_base + RVA_MAIN_WINDOW_VT
        || (root[0xd8] & 3) != 3) return NULL;
    if (target_ref) {
        void* target = weak_target(target_ref);
        if (!target || ((TopLevelFn)(g_host_base + RVA_TOP_LEVEL))(target) != root) return NULL;
    }
    trace_event("embedded", NULL, NULL, NULL, 0, true);
    return root;
}

static void hook_popup_prepare(void* methods, void* win) {
    if (GetCurrentThreadId() == g_sv_menu_fix_diag.ui_thread_id) observe_menu(win);
    g_orig_popup_prepare(methods, win);
}

static void sync_open_menu_vtables(void) {
    if (!g_sv_menu_fix_diag.initialized) return;
    const uint8_t* desktop = *(const uint8_t* const*)(g_host_base + RVA_DESKTOP_INSTANCE);
    if (!desktop) return;
    uint8_t* theme = weak_target(*(const uint8_t* const*)(desktop + 0xc0));
    if (theme) {
        /* PopupMenu::LookAndFeelMethods is a secondary base of this theme. */
        uintptr_t* popup_vptr = (uintptr_t*)(theme + 0x40);
        if (*popup_vptr == g_host_base + RVA_POPUP_METHODS_VT)
            *popup_vptr = (uintptr_t)g_hooked_popup_vt;
    }

    const uint8_t* active = (const uint8_t*)(g_host_base + RVA_ACTIVE_MENUS);
    int32_t count = *(const int32_t*)(active + 0xc);
    void* const* menus = *(void* const* const*)active;
    if (menus && count > 0 && count <= MAX_DESKTOP_LISTENERS) {
        for (int32_t i = 0; i < count; ++i) observe_menu(menus[i]);
    }

    int32_t n = *(const int32_t*)(desktop + OFF_DESKTOP_LISTENERS_COUNT);
    if (n <= 0 || n > MAX_DESKTOP_LISTENERS) return;
    void* const* list = *(void* const* const*)(desktop + OFF_DESKTOP_LISTENERS_DATA);
    if (!list) return;
    for (int32_t i = n - 1; i >= 0; i--) {
        void* item = list[i];
        if (!item) continue;
        uintptr_t vptr = *(const uintptr_t*)item;
        if (vptr == g_host_base + RVA_MENU_BAR_VT) {
            *(uintptr_t*)item = (uintptr_t)g_hooked_bar_vt;
            trace_event("bar-attached", NULL, NULL, NULL, 0, false);
        } else if (vptr == g_host_base + RVA_MENU_WINDOW_VT) {
            /* Desktop windows can receive messages before joining the active list. */
            observe_menu(item);
        }
    }
}

static void clear_all_was_down(void* win) {
    if (!host_is_menu_window(win)) return;
    const uint8_t* w = (const uint8_t*)win;
    int32_t count = *(const int32_t*)(w + OFF_MENU_MSS_COUNT);
    if (count <= 0 || count > MAX_MOUSE_SOURCES) return;
    void* const* items = *(void* const* const*)(w + OFF_MENU_MSS_DATA);
    if (!items) return;
    for (int32_t i = 0; i < count; i++) {
        uint8_t* mss = (uint8_t*)items[i];
        if (host_is_mouse_state(mss)) {
            mss[OFF_MSS_WAS_DOWN] = 0;
        }
    }
}

static void* find_active_mouse_state(void* win, const void* event, void* explicit_mss) {
    if (explicit_mss && host_is_mouse_state(explicit_mss)) return explicit_mss;
    if (!host_is_menu_window(win)) return NULL;
    const uint8_t* w = (const uint8_t*)win;
    int32_t count = *(const int32_t*)(w + OFF_MENU_MSS_COUNT);
    if (count <= 0 || count > MAX_MOUSE_SOURCES) return NULL;
    void* const* items = *(void* const* const*)(w + OFF_MENU_MSS_DATA);
    if (!items) return NULL;

    const void* source_pimpl = NULL;
    if (event) {
        source_pimpl = *(const void* const*)((const uint8_t*)event + OFF_MOUSE_EVENT_SOURCE);
    }
    void* fallback = NULL;
    for (int32_t i = 0; i < count; i++) {
        uint8_t* mss = (uint8_t*)items[i];
        if (!host_is_mouse_state(mss)) continue;
        if (!fallback) fallback = mss;
        if (source_pimpl && *(const void* const*)(mss + OFF_MSS_SOURCE_PIMPL) == source_pimpl) {
            return mss;
        }
    }
    return fallback;
}

/* exitModalState stores the result and clears active before asynchronous
   deletion. triggerCurrentlyHighlightedItem can finish without setVisible(false).
   Read the actual result while this window still has a modal record. */
static void trace_modal_result(SvMenuTraceEvent* entry, const void* win) {
    const uint8_t* manager = *(const uint8_t* const*)(g_host_base + RVA_MODAL_MANAGER);
    if (!manager) return;
    int32_t count = *(const int32_t*)(manager + 0x24);
    const uint8_t* const* list = *(const uint8_t* const* const*)(manager + 0x18);
    if (!list || count <= 0 || count > 4096) return;
    for (int32_t i = count - 1; i >= 0; --i) {
        const uint8_t* record = list[i];
        if (!record || *(const void* const*)(record + 0x40) != win) continue;
        entry->modal = record[0x5c] ? 1 : 2;
        if (entry->modal == 2) entry->result = *(const int32_t*)(record + 0x58);
        return;
    }
}

static void trace_event(const char* name, void* win, const void* event, void* source,
                        uint32_t detail, bool capture_stack) {
    SvMenuTrace* trace = &g_sv_menu_fix_diag.trace;
    if (!trace->enabled || GetCurrentThreadId() != g_sv_menu_fix_diag.ui_thread_id) return;
    SvMenuTraceEvent entry = { 0 };
    entry.ms = timeGetTime();
    entry.message_ms = (uint32_t)GetMessageTime();
    entry.detail = detail;
    strncpy(entry.name, name, sizeof(entry.name) - 1);
    entry.juce_down = read_is_button_down();
    entry.physical_down = ((GetAsyncKeyState(VK_LBUTTON) | GetAsyncKeyState(VK_RBUTTON)
                          | GetAsyncKeyState(VK_MBUTTON)) & 0x8000) != 0;
    bool in_fg, fg_null;
    sample_foreground_state(&in_fg, &fg_null);
    entry.foreground = fg_null ? 2 : in_fg;
    if (win) {
        const uint8_t* w = win;
        const uint8_t* mss = find_active_mouse_state(win, event, source);
        entry.win = (uintptr_t)win;
        entry.parent = *(const uintptr_t*)(w + 0xe0);
        entry.created_ms = *(const uint32_t*)(w + OFF_MENU_CREATION_TIME);
        entry.focused_ms = *(const uint32_t*)(w + OFF_MENU_LAST_FOCUSED_TIME);
        entry.was_down = mss && mss[OFF_MSS_WAS_DOWN];
        entry.has_been_over = w[OFF_MENU_HAS_BEEN_OVER];
        entry.visible = (w[0xd8] & 2) != 0;
        entry.dismissed = w[0x1bc];
        entry.lost_focus = *(const uint8_t*)(g_host_base + RVA_MENU_LOST_FOCUS);
        entry.highlighted = *(const uintptr_t*)(w + 0x178) != 0;
        entry.mouse_sources = w[OFF_MENU_MSS_COUNT];
        trace_modal_result(&entry, win);
    }
    if (capture_stack) {
        void* stack[32];
        USHORT count = CaptureStackBackTrace(0, ARRAYSIZE(stack), stack, NULL);
        size_t n = 0;
        for (USHORT i = 0; i < count && n < ARRAYSIZE(entry.callers); ++i) {
            uintptr_t rva = (uintptr_t)stack[i] - g_host_base;
            if (rva < TARGET_SIZE_OF_IMAGE) entry.callers[n++] = (uint32_t)rva;
        }
    }
    sv_menu_trace_publish(trace, &entry);
}

static SvMenuGuardInput sample_input(SvMenuEventKind kind, void* win) {
    SvMenuGuardInput in = { 0 };
    in.kind = kind;
    in.now_ms = GetTickCount();
    in.msg_time = (uint32_t)GetMessageTime();
    in.has_msg_time = true;
    in.is_button_down = read_is_button_down();
    if (host_is_menu_window(win)) {
        const uint8_t* w = (const uint8_t*)win;
        in.has_been_over = (w[OFF_MENU_HAS_BEEN_OVER] != 0);
    }
    sample_foreground_state(&in.app_in_foreground, &in.foreground_is_null);
    return in;
}

static void apply_after_actions(void* win, const void* event, void* explicit_mss,
                                const SvMenuGuardActions* actions) {
    if (!actions->tracked || !host_is_menu_window(win)) return;
    if (actions->clear_was_down) {
        clear_all_was_down(win);
    }
    if (actions->adjust_creation_time) {
        uint32_t* created = (uint32_t*)((uint8_t*)win + OFF_MENU_CREATION_TIME);
        *created -= CREATION_TIME_BACKSHIFT;
    }
    if (actions->set_was_down) {
        uint8_t* mss = (uint8_t*)find_active_mouse_state(win, event, explicit_mss);
        if (mss) {
            mss[OFF_MSS_WAS_DOWN] = 1;
        }
    }
}

/* ------------------------------------------------------------------------ */
/* 3. Shadow vtable hooks and UI-thread message hooks                       */
/* ------------------------------------------------------------------------ */

/* JUCE registers the open MenuBarComponent as a global listener. Its
   mouseMove and mouseDrag normally call showMenu even without a new click.
   Use JUCE's coordinate conversion and item hit test on the actual press. */
static void dispatch_bar(SvMenuEventKind kind, size_t slot, void* bar, const void* event) {
    const int32_t active = *(const int32_t*)((const uint8_t*)bar + OFF_BAR_OPEN_INDEX);
    SvMenuBarAction action = sv_menu_bar_action(kind, active);
    if (action == SV_MENU_BAR_NATIVE) {
        const uintptr_t* vt = (const uintptr_t*)(g_host_base + RVA_MENU_BAR_VT);
        ((MenuMouseFn)vt[slot])(bar, event);
        return;
    }
    if (action == SV_MENU_BAR_KEEP_OPEN) return;

    /* MouseEvent is 0x60 bytes. getEventRelativeTo writes Point<int> at +8. */
    uint64_t relative[12];
    ((RelativeEventFn)(g_host_base + RVA_EVENT_RELATIVE))(event, relative, bar);
    int32_t hit = ((BarItemAtFn)(g_host_base + RVA_BAR_ITEM_AT))(bar, relative[1]);
    if (hit < 0 || hit == active) return;
    trace_event("bar-switch", NULL, NULL, NULL, (uint32_t)hit, true);
    ((BarShowFn)(g_host_base + RVA_BAR_SHOW))(bar, hit);
}

static void hook_bar_move(void* bar, const void* event) {
    dispatch_bar(SV_MENU_EVT_MOVE, 1, bar, event);
}

static void hook_bar_down(void* bar, const void* event) {
    dispatch_bar(SV_MENU_EVT_DOWN, 4, bar, event);
}

static void hook_bar_drag(void* bar, const void* event) {
    dispatch_bar(SV_MENU_EVT_DRAG, 5, bar, event);
}

static void hook_menu_visible(void* win, bool visible) {
    trace_event(visible ? "show" : "hide", win, NULL, NULL, 0, true);
    g_orig_visible(win, visible);
}

static void hook_menu_command(void* win, uint32_t command) {
    trace_event("command", win, NULL, NULL, command, true);
    g_orig_command(win, command);
}

static bool hook_menu_can_modal(void* win, void* component) {
    /* The exitModalState notification can still have the entire synchronous
       selection stack, including checkButtonState's return address. */
    if ((uintptr_t)__builtin_return_address(0) == g_host_base + 0x189323u) {
        trace_event("modal-notify", win, NULL, NULL, 0, true);
    }
    return g_orig_can_modal(win, component);
}

static void hook_menu_input_attempt(void* win) {
    trace_event("input-attempt", win, NULL, NULL, 0, true);
    g_orig_input_attempt(win);
}

static void* hook_menu_window_dtor(void* win, uint32_t flags) {
    trace_event("destroy", win, NULL, NULL, flags, true);
    AcquireSRWLockExclusive(&g_guard_lock);
    sv_menu_guard_remove(&g_guard_table, win);
    ReleaseSRWLockExclusive(&g_guard_lock);
    if (win && *(uintptr_t*)win == (uintptr_t)g_hooked_menu_vt) {
        *(uintptr_t*)win = g_host_base + RVA_MENU_WINDOW_VT;
    }
    return g_orig_menu_dtor(win, flags);
}

static void dispatch_mouse(SvMenuEventKind kind, MenuMouseFn orig, void* win, const void* event) {
    if (!host_is_menu_window(win)) {
        orig(win, event);
        return;
    }
    sync_window_mouse_states(win);

    SvMenuGuardInput before_in = sample_input(kind, win);
    AcquireSRWLockExclusive(&g_guard_lock);
    SvMenuGuardBeforeActions before = sv_menu_guard_before(&g_guard_table, win, &before_in);
    ReleaseSRWLockExclusive(&g_guard_lock);
    static const char* const enter[] = { "move.in", "down.in", "drag.in", "up.in" };
    trace_event(enter[kind], win, event, NULL,
                before.clear_was_down | (before.refresh_last_focused_time << 1), false);
    if (before.clear_was_down) {
        clear_all_was_down(win);
    }
    if (before.refresh_last_focused_time) {
        refresh_menu_focus_time(win);
    }

    orig(win, event);

    /* Never touch win or mss if orig destroyed the MenuWindow. */
    AcquireSRWLockExclusive(&g_guard_lock);
    bool tracked = sv_menu_guard_is_tracked(&g_guard_table, win);
    ReleaseSRWLockExclusive(&g_guard_lock);
    if (!tracked) return;

    sync_window_mouse_states(win);
    SvMenuGuardInput after_in = sample_input(kind, win);
    AcquireSRWLockExclusive(&g_guard_lock);
    SvMenuGuardActions actions = sv_menu_guard_after(&g_guard_table, win, &after_in);
    ReleaseSRWLockExclusive(&g_guard_lock);
    static const char* const leave[] = { "move.out", "down.out", "drag.out", "up.out" };
    trace_event(leave[kind], win, event, NULL, actions.clear_was_down
                | (actions.set_was_down << 1) | (actions.adjust_creation_time << 2), false);
    apply_after_actions(win, event, NULL, &actions);
}

static void hook_mouse_move(void* win, const void* event) {
    dispatch_mouse(SV_MENU_EVT_MOVE, g_orig_mouse_move, win, event);
}

static void hook_mouse_down(void* win, const void* event) {
    dispatch_mouse(SV_MENU_EVT_DOWN, g_orig_mouse_down, win, event);
}

static void hook_mouse_drag(void* win, const void* event) {
    dispatch_mouse(SV_MENU_EVT_DRAG, g_orig_mouse_drag, win, event);
}

static void hook_mouse_up(void* win, const void* event) {
    dispatch_mouse(SV_MENU_EVT_UP, g_orig_mouse_up, win, event);
}

static void hook_timer_callback(void* mss) {
    if (!host_is_mouse_state(mss)) {
        g_orig_mss_timer(mss);
        return;
    }
    void* win = *(void* const*)((const uint8_t*)mss + OFF_MSS_WINDOW);
    if (!host_is_menu_window(win)) {
        g_orig_mss_timer(mss);
        return;
    }
    sync_window_mouse_states(win);

    SvMenuGuardInput before_in = sample_input(SV_MENU_EVT_TIMER, win);
    AcquireSRWLockExclusive(&g_guard_lock);
    SvMenuGuardBeforeActions before = sv_menu_guard_before(&g_guard_table, win, &before_in);
    ReleaseSRWLockExclusive(&g_guard_lock);
    trace_event("timer.in", win, NULL, mss,
                before.clear_was_down | (before.refresh_last_focused_time << 1), false);
    if (before.clear_was_down) {
        clear_all_was_down(win);
    }
    if (before.refresh_last_focused_time) {
        refresh_menu_focus_time(win);
    }

    g_orig_mss_timer(mss);

    /* Never touch win or mss if orig destroyed the MenuWindow. */
    AcquireSRWLockExclusive(&g_guard_lock);
    bool tracked = sv_menu_guard_is_tracked(&g_guard_table, win);
    ReleaseSRWLockExclusive(&g_guard_lock);
    if (!tracked) return;

    sync_window_mouse_states(win);
    SvMenuGuardInput after_in = sample_input(SV_MENU_EVT_TIMER, win);
    AcquireSRWLockExclusive(&g_guard_lock);
    SvMenuGuardActions actions = sv_menu_guard_after(&g_guard_table, win, &after_in);
    ReleaseSRWLockExclusive(&g_guard_lock);
    trace_event("timer.out", win, NULL, mss, actions.clear_was_down
                | (actions.set_was_down << 1) | (actions.adjust_creation_time << 2), false);
    apply_after_actions(win, NULL, mss, &actions);
}

static bool is_cwp_sync_message(UINT msg) {
    switch (msg) {
        case WM_NCCREATE:
        case WM_CREATE:
        case WM_SHOWWINDOW:
        case WM_WINDOWPOSCHANGING:
        case WM_WINDOWPOSCHANGED:
        case WM_ACTIVATE:
        case WM_ACTIVATEAPP:
        case WM_SETFOCUS:
        case WM_KILLFOCUS:
        case WM_MOUSEACTIVATE:
            return true;
        default:
            return msg >= WM_USER;
    }
}

static LRESULT CALLBACK menu_cwp_hook(int code, WPARAM wparam, LPARAM lparam) {
    if (code >= 0 && lparam) {
        const CWPSTRUCT* cwp = (const CWPSTRUCT*)lparam;
        if (g_sv_menu_fix_diag.trace.enabled && cwp->message == WM_NCCREATE && cwp->lParam) {
            const CREATESTRUCTW* create = (const CREATESTRUCTW*)cwp->lParam;
            trace_event("peer-create", NULL, NULL, NULL, create->dwExStyle, true);
        }
        if (is_cwp_sync_message(cwp->message)) {
            sync_open_menu_vtables();
        }
    }
    return CallNextHookEx(NULL, code, wparam, lparam);
}

static LRESULT CALLBACK menu_getmsg_hook(int code, WPARAM wparam, LPARAM lparam) {
    if (code >= 0 && wparam == PM_REMOVE && lparam) {
        const MSG* m = (const MSG*)lparam;
        UINT msg = m->message;
        if (msg == WM_LBUTTONDOWN || msg == WM_LBUTTONUP || msg == WM_LBUTTONDBLCLK) {
            trace_event("button", NULL, NULL, NULL, msg, false);
        }
        if ((msg >= WM_MOUSEFIRST && msg <= WM_MOUSELAST) || msg == WM_TIMER || msg >= WM_USER) {
            sync_open_menu_vtables();
        }
    }
    return CallNextHookEx(NULL, code, wparam, lparam);
}

/* ------------------------------------------------------------------------ */
/* 4. Verification, installation, and plugin entry point                    */
/* ------------------------------------------------------------------------ */

static bool verify_host_header(uintptr_t base) {
    if (!readable((const void*)base, sizeof(IMAGE_DOS_HEADER))) return false;
    const IMAGE_DOS_HEADER* dos = (const IMAGE_DOS_HEADER*)base;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return false;
    const IMAGE_NT_HEADERS64* nt = (const IMAGE_NT_HEADERS64*)(base + (uint32_t)dos->e_lfanew);
    if (!readable(nt, sizeof(*nt))) return false;
    if (nt->Signature != IMAGE_NT_SIGNATURE) return false;
    return nt->FileHeader.TimeDateStamp == TARGET_TIMESTAMP
        && nt->OptionalHeader.SizeOfImage == TARGET_SIZE_OF_IMAGE;
}

static bool verify_unpacked_signatures(const char** out_reason) {
    if (!readable((const void*)(g_host_base + RVA_MENU_WINDOW_VT - sizeof(uintptr_t)),
                  (1 + MENU_WINDOW_VT_SLOTS) * sizeof(uintptr_t))) {
        *out_reason = "MenuWindow vtable range is not readable.";
        return false;
    }
    if (!readable((const void*)(g_host_base + RVA_MOUSE_STATE_VT - sizeof(uintptr_t)),
                  (1 + MOUSE_STATE_VT_SLOTS) * sizeof(uintptr_t))) {
        *out_reason = "MouseSourceState vtable range is not readable.";
        return false;
    }
    if (!readable((const void*)(g_host_base + RVA_DESKTOP_INSTANCE), sizeof(uintptr_t))) {
        *out_reason = "Desktop instance slot is not readable.";
        return false;
    }
    if (!readable((const void*)(g_host_base + RVA_CURRENT_MODIFIERS), 1)) {
        *out_reason = "ModifierKeys::currentModifiers slot is not readable.";
        return false;
    }
    if (!readable((const void*)(g_host_base + RVA_LAST_MS_COUNTER), sizeof(uint32_t))) {
        *out_reason = "Time::lastMSCounterValue slot is not readable.";
        return false;
    }
    if (!code_bytes_match(RVA_MENU_MOUSE_THUNK, BYTES_MENU_MOUSE_THUNK, sizeof(BYTES_MENU_MOUSE_THUNK))) {
        *out_reason = "MenuWindow mouse thunk bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_MENU_HANDLE_MOUSE, BYTES_MENU_HANDLE_MOUSE, sizeof(BYTES_MENU_HANDLE_MOUSE))) {
        *out_reason = "MenuWindow handleMouse bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_MENU_GET_MOUSE_STATE, BYTES_MENU_GET_MOUSE_STATE, sizeof(BYTES_MENU_GET_MOUSE_STATE))) {
        *out_reason = "MenuWindow getMouseSourceState bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_MENU_CLOCK_LOAD, BYTES_MENU_CLOCK_LOAD, sizeof(BYTES_MENU_CLOCK_LOAD))) {
        *out_reason = "MenuWindow millisecond counter load bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_DESKTOP_LOAD_INSN, BYTES_DESKTOP_LOAD_INSN, sizeof(BYTES_DESKTOP_LOAD_INSN))) {
        *out_reason = "Desktop instance load bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_MOUSE_STATE_TIMER, BYTES_MOUSE_STATE_TIMER, sizeof(BYTES_MOUSE_STATE_TIMER))) {
        *out_reason = "MouseSourceState timerCallback bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_CHECK_BUTTON_HEAD, BYTES_CHECK_BUTTON_HEAD, sizeof(BYTES_CHECK_BUTTON_HEAD))) {
        *out_reason = "checkButtonState prologue bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_CHECK_BUTTON_MODS, BYTES_CHECK_BUTTON_MODS, sizeof(BYTES_CHECK_BUTTON_MODS))) {
        *out_reason = "checkButtonState modifier load bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_CHECK_BUTTON_TRIG, BYTES_CHECK_BUTTON_TRIG, sizeof(BYTES_CHECK_BUTTON_TRIG))) {
        *out_reason = "checkButtonState trigger bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_CHECK_BUTTON_FOCUS, BYTES_CHECK_BUTTON_FOCUS, sizeof(BYTES_CHECK_BUTTON_FOCUS))) {
        *out_reason = "checkButtonState focus-handoff bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_MENU_WINDOW_DTOR, BYTES_MENU_WINDOW_DTOR, sizeof(BYTES_MENU_WINDOW_DTOR))) {
        *out_reason = "MenuWindow destructor bytes do not match 1.11.0b1.";
        return false;
    }
    if (!code_bytes_match(RVA_ADD_GLOBAL_MOUSE_LIST, BYTES_ADD_GLOBAL_MOUSE_LIST, sizeof(BYTES_ADD_GLOBAL_MOUSE_LIST))) {
        *out_reason = "Desktop::addGlobalMouseListener bytes do not match 1.11.0b1.";
        return false;
    }

    const uintptr_t* menu_vt = (const uintptr_t*)(g_host_base + RVA_MENU_WINDOW_VT);
    const uintptr_t* mss_vt = (const uintptr_t*)(g_host_base + RVA_MOUSE_STATE_VT);
    if (menu_vt[0] != g_host_base + RVA_MENU_WINDOW_DTOR
        || menu_vt[1] != g_host_base + RVA_MENU_MOUSE_THUNK
        || menu_vt[4] != g_host_base + RVA_MENU_MOUSE_THUNK
        || menu_vt[5] != g_host_base + RVA_MENU_MOUSE_THUNK
        || menu_vt[6] != g_host_base + RVA_MENU_MOUSE_THUNK) {
        *out_reason = "MenuWindow vtable slots do not match 1.11.0b1.";
        return false;
    }
    if (mss_vt[1] != g_host_base + RVA_MOUSE_STATE_TIMER) {
        *out_reason = "MouseSourceState vtable slot 1 does not match 1.11.0b1.";
        return false;
    }
    const uintptr_t* bar_vt = (const uintptr_t*)(g_host_base + RVA_MENU_BAR_VT);
    static const uint8_t bar_down[] = {
        0x40, 0x53, 0x48, 0x81, 0xec, 0x80, 0, 0, 0, 0x83, 0xb9, 0x2c, 1, 0, 0, 0
    };
    static const uint8_t bar_show[] = {
        0x40, 0x55, 0x53, 0x56, 0x57, 0x41, 0x56, 0x41, 0x57, 0x48, 0x8d, 0xac, 0x24, 0xb8, 0xfd, 0xff, 0xff
    };
    static const uint8_t bar_hit[] = {
        0x48, 0x89, 0x5c, 0x24, 8, 0x48, 0x89, 0x6c, 0x24, 0x18, 0x48, 0x89, 0x74, 0x24, 0x20
    };
    static const uint8_t relative[] = {
        0x48, 0x8b, 0xc4, 0x48, 0x89, 0x58, 0x20, 0x48, 0x89, 0x50, 0x10, 0x55, 0x56, 0x57, 0x41, 0x54
    };
    if (!readable(bar_vt - 1, sizeof(g_bar_vt_storage))
        || bar_vt[1] != g_host_base + RVA_BAR_MOVE
        || bar_vt[4] != g_host_base + RVA_BAR_DOWN
        || bar_vt[5] != g_host_base + RVA_BAR_DRAG
        || !code_bytes_match(RVA_BAR_DOWN, bar_down, sizeof(bar_down))
        || !code_bytes_match(RVA_BAR_SHOW, bar_show, sizeof(bar_show))
        || !code_bytes_match(RVA_BAR_ITEM_AT, bar_hit, sizeof(bar_hit))
        || !code_bytes_match(RVA_EVENT_RELATIVE, relative, sizeof(relative))) {
        *out_reason = "MenuBarComponent callbacks do not match 1.11.0b1.";
        return false;
    }
    const uintptr_t* popup = (const uintptr_t*)(g_host_base + RVA_POPUP_METHODS_VT);
    static const uint8_t active_list[] = { 0x48, 0x8d, 0x05, 0x21, 0x6f, 0xc0, 0 };
    static const uint8_t theme_ref[] = {
        0x48, 0x8b, 0x81, 0xc0, 0, 0, 0, 0x48, 0x85, 0xc0, 0x74, 9, 0x48, 0x8b, 0x40, 0x10
    };
    static const uint8_t desktop_roots[] = {
        0x4c, 0x8d, 0xb0, 0x80, 0, 0, 0, 0x49, 0x8b, 0x0e, 0x4d, 0x63, 0x46, 0x0c
    };
    static const uint8_t top_level[] = {
        0x48, 0x8b, 0x41, 0x30, 0x48, 0x85, 0xc0, 0x74, 0x13
    };
    static const uint8_t parent_call[] = {
        0x48, 0x8d, 0x48, 0x40, 0x48, 0x8b, 1, 0x48, 0x8b, 0xd6, 0xff, 0x90, 0x90, 0, 0, 0
    };
    static const uint8_t prepare_call[] = {
        0x49, 0x8d, 0x4d, 0x40, 0x48, 0x8b, 1, 0x48, 0x8b, 0xd7, 0xff, 0x90, 0x98, 0, 0, 0
    };
    if (!readable(popup - 1, sizeof(g_popup_vt_storage))
        || popup[18] != g_host_base + RVA_POPUP_PARENT
        || popup[19] != g_host_base + RVA_POPUP_PREPARE
        || !readable((const void*)(g_host_base + RVA_ACTIVE_MENUS), 16)
        || !code_bytes_match(0x15adf0, active_list, sizeof(active_list))
        || !code_bytes_match(0x8ed412, theme_ref, sizeof(theme_ref))
        || !code_bytes_match(0x90e2cb, desktop_roots, sizeof(desktop_roots))
        || !code_bytes_match(RVA_TOP_LEVEL, top_level, sizeof(top_level))
        || !code_bytes_match(0x15952e, parent_call, sizeof(parent_call))
        || !code_bytes_match(0x159eb9, prepare_call, sizeof(prepare_call))) {
        *out_reason = "PopupMenu parent and preparation methods do not match 1.11.0b1.";
        return false;
    }
    if (g_sv_menu_fix_diag.trace.enabled) {
        static const uint8_t manager_load[] = { 0x48, 0x8b, 0x05, 0x27, 0x4d, 0xd2, 0x00 };
        static const uint8_t modal_array[] = { 0x4c, 0x8b, 0x40, 0x18, 0x48, 0x63, 0x40, 0x24 };
        static const uint8_t modal_result[] = {
            0x48, 0x39, 0x68, 0x40, 0x75, 0x3f, 0x44, 0x89, 0x70, 0x58, 0x80, 0x78, 0x5c, 0
        };
        static const uint8_t focus_loss[] = { 0xc6, 0x05, 0x15, 0x3a, 0xc0, 0x00, 1 };
        if (menu_vt[11] != g_host_base + RVA_MENU_VISIBLE
            || menu_vt[39] != g_host_base + RVA_MENU_COMMAND
            || menu_vt[40] != g_host_base + RVA_MENU_CAN_MODAL
            || menu_vt[41] != g_host_base + RVA_MENU_INPUT_ATTEMPT
            || !readable((const void*)(g_host_base + RVA_MODAL_MANAGER), sizeof(uintptr_t))
            || !readable((const void*)(g_host_base + RVA_MENU_LOST_FOCUS), 1)
            || !code_bytes_match(0x03c3ca, manager_load, sizeof(manager_load))
            || !code_bytes_match(0x90d58f, modal_array, sizeof(modal_array))
            || !code_bytes_match(0x90d628, modal_result, sizeof(modal_result))
            || !code_bytes_match(0x15d60f, focus_loss, sizeof(focus_loss))) {
            *out_reason = "Menu diagnostics do not match 1.11.0b1.";
            return false;
        }
    }
    return true;
}

static bool install_menu_hooks(uint32_t ui_thread_id, const char** out_reason) {
    HMODULE pinned = NULL;
    if (!GetModuleHandleExW(
            GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN,
            (LPCWSTR)(uintptr_t)&install_menu_hooks,
            &pinned)) {
        *out_reason = "Failed to pin menu_fix.dll in process memory.";
        return false;
    }

    const uintptr_t* orig_menu_vt = (const uintptr_t*)(g_host_base + RVA_MENU_WINDOW_VT);
    const uintptr_t* orig_mss_vt = (const uintptr_t*)(g_host_base + RVA_MOUSE_STATE_VT);

    memcpy(g_menu_vt_storage, orig_menu_vt - 1, (1 + MENU_WINDOW_VT_SLOTS) * sizeof(uintptr_t));
    g_orig_menu_dtor  = (MenuDtorFn)(uintptr_t)g_hooked_menu_vt[0];
    g_orig_mouse_move = (MenuMouseFn)(uintptr_t)g_hooked_menu_vt[1];
    g_orig_mouse_down = (MenuMouseFn)(uintptr_t)g_hooked_menu_vt[4];
    g_orig_mouse_drag = (MenuMouseFn)(uintptr_t)g_hooked_menu_vt[5];
    g_orig_mouse_up   = (MenuMouseFn)(uintptr_t)g_hooked_menu_vt[6];
    g_hooked_menu_vt[0] = (uintptr_t)&hook_menu_window_dtor;
    g_hooked_menu_vt[1] = (uintptr_t)&hook_mouse_move;
    g_hooked_menu_vt[4] = (uintptr_t)&hook_mouse_down;
    g_hooked_menu_vt[5] = (uintptr_t)&hook_mouse_drag;
    g_hooked_menu_vt[6] = (uintptr_t)&hook_mouse_up;
    if (g_sv_menu_fix_diag.trace.enabled) {
        g_orig_visible = (MenuVisibleFn)orig_menu_vt[11];
        g_orig_command = (MenuCommandFn)orig_menu_vt[39];
        g_orig_can_modal = (MenuCanModalFn)orig_menu_vt[40];
        g_orig_input_attempt = (MenuInputAttemptFn)orig_menu_vt[41];
        g_hooked_menu_vt[11] = (uintptr_t)&hook_menu_visible;
        g_hooked_menu_vt[39] = (uintptr_t)&hook_menu_command;
        g_hooked_menu_vt[40] = (uintptr_t)&hook_menu_can_modal;
        g_hooked_menu_vt[41] = (uintptr_t)&hook_menu_input_attempt;
    }

    memcpy(g_mss_vt_storage, orig_mss_vt - 1, (1 + MOUSE_STATE_VT_SLOTS) * sizeof(uintptr_t));
    g_orig_mss_timer = (MouseTimerFn)(uintptr_t)g_hooked_mss_vt[1];
    g_hooked_mss_vt[1] = (uintptr_t)&hook_timer_callback;

    const uintptr_t* orig_bar_vt = (const uintptr_t*)(g_host_base + RVA_MENU_BAR_VT);
    memcpy(g_bar_vt_storage, orig_bar_vt - 1, sizeof(g_bar_vt_storage));
    g_hooked_bar_vt[1] = (uintptr_t)&hook_bar_move;
    g_hooked_bar_vt[4] = (uintptr_t)&hook_bar_down;
    g_hooked_bar_vt[5] = (uintptr_t)&hook_bar_drag;

    const uintptr_t* popup = (const uintptr_t*)(g_host_base + RVA_POPUP_METHODS_VT);
    memcpy(g_popup_vt_storage, popup - 1, sizeof(g_popup_vt_storage));
    g_orig_popup_parent = (PopupParentFn)popup[18];
    g_orig_popup_prepare = (PopupPrepareFn)popup[19];
    g_hooked_popup_vt[18] = (uintptr_t)&hook_popup_parent;
    g_hooked_popup_vt[19] = (uintptr_t)&hook_popup_prepare;

    HHOOK cwp = SetWindowsHookExW(WH_CALLWNDPROC, menu_cwp_hook, NULL, ui_thread_id);
    HHOOK msg = SetWindowsHookExW(WH_GETMESSAGE, menu_getmsg_hook, NULL, ui_thread_id);
    if (!cwp || !msg) {
        if (cwp) UnhookWindowsHookEx(cwp);
        if (msg) UnhookWindowsHookEx(msg);
        *out_reason = "SetWindowsHookExW failed on host UI thread.";
        return false;
    }

    g_sv_menu_fix_diag.ui_thread_id = ui_thread_id;
    g_sv_menu_fix_diag.host_base = g_host_base;
    g_sv_menu_fix_diag.hooked_menu_vt = (uintptr_t)g_hooked_menu_vt;
    g_sv_menu_fix_diag.hooked_mss_vt = (uintptr_t)g_hooked_mss_vt;
    g_sv_menu_fix_diag.cwp_hook = (uintptr_t)cwp;
    g_sv_menu_fix_diag.msg_hook = (uintptr_t)msg;
    g_sv_menu_fix_diag.initialized = 1;
    trace_event("ready", NULL, NULL, NULL, ui_thread_id, false);

    sync_open_menu_vtables();
    return true;
}

__declspec(dllexport) const char* __cdecl sv_plugin_init(const SvPluginContext* ctx) {
    if (!ctx || ctx->abi_version != SV_PLUGIN_ABI_VERSION || ctx->struct_size < sizeof(SvPluginContext)) {
        return "Incompatible plugin host ABI version.";
    }
    if (!ctx->is_verified_flat_111 || ctx->host_base == 0) {
        return "Host is not the verified Synthesizer V Studio Pro 1.11.0b1 build.";
    }
    if (InterlockedCompareExchange(&g_installed, 0, 0) == 1) {
        return NULL;
    }
    if (!verify_host_header(ctx->host_base)) {
        return "Host PE header does not match Synthesizer V Studio Pro 1.11.0b1.";
    }
    g_host_base = ctx->host_base;
    SvMenuTrace* trace = &g_sv_menu_fix_diag.trace;
    trace->version = 1;
    trace->event_size = sizeof(SvMenuTraceEvent);
    trace->capacity = ARRAYSIZE(trace->events);
    wchar_t setting[2];
    trace->enabled = GetEnvironmentVariableW(L"SV_MENU_FIX_TRACE", setting, ARRAYSIZE(setting)) == 1
        && setting[0] == L'1';
    const char* reason = "Unknown verification failure.";
    if (!verify_unpacked_signatures(&reason)) {
        return reason;
    }
    uint32_t ui_thread_id = ctx->ui_thread_id ? ctx->ui_thread_id : GetCurrentThreadId();
    if (!install_menu_hooks(ui_thread_id, &reason)) {
        return reason;
    }
    InterlockedExchange(&g_installed, 1);
    return NULL;
}

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
        sv_menu_guard_init(&g_guard_table);
    }
    return TRUE;
}
