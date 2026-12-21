#ifndef SV_MENU_GUARD_H
#define SV_MENU_GUARD_H

#include <stdbool.h>
#include <stdint.h>

#define SV_MENU_GUARD_CAP 64u
#define SV_MENU_FOCUS_GRACE_MS 1500u

typedef enum SvMenuEventKind {
    SV_MENU_EVT_MOVE = 0,
    SV_MENU_EVT_DOWN = 1,
    SV_MENU_EVT_DRAG = 2,
    SV_MENU_EVT_UP = 3,
    SV_MENU_EVT_TIMER = 4,
} SvMenuEventKind;

typedef enum SvMenuBarAction {
    SV_MENU_BAR_NATIVE,
    SV_MENU_BAR_KEEP_OPEN,
    SV_MENU_BAR_HIT_TEST,
} SvMenuBarAction;

/** Route actual MenuBarComponent callbacks without changing popup item events. */
SvMenuBarAction sv_menu_bar_action(SvMenuEventKind kind, int32_t open_index);

typedef struct SvMenuGuardEntry {
    void* win;
    uint32_t last_seen_seq;
    uint32_t spawn_tick_ms;
    uint32_t spawn_msg_time;
    bool in_use;
    bool has_spawn_msg_time;
    bool opening_press_active;
    bool armed;
    bool creation_time_adjusted;
} SvMenuGuardEntry;

typedef struct SvMenuGuardTable {
    SvMenuGuardEntry entries[SV_MENU_GUARD_CAP];
    uint32_t seq;
} SvMenuGuardTable;

typedef struct SvMenuGuardInput {
    SvMenuEventKind kind;
    uint32_t now_ms;
    uint32_t msg_time;
    bool has_msg_time;
    bool is_button_down;
    bool has_been_over;
    bool app_in_foreground;
    bool foreground_is_null;
} SvMenuGuardInput;

typedef struct SvMenuGuardBeforeActions {
    bool clear_was_down;
    bool refresh_last_focused_time;
} SvMenuGuardBeforeActions;

typedef struct SvMenuGuardActions {
    bool tracked;
    bool clear_was_down;
    bool set_was_down;
    bool adjust_creation_time;
} SvMenuGuardActions;

/** Reset all slots in the open-menu guard table. */
void sv_menu_guard_init(SvMenuGuardTable* table);

/**
 * Record a newly observed MenuWindow before its first mouse/timer callback runs.
 * Captures the opening Win32 message timestamp and held-button state so a
 * synchronous opening mouseDown cannot arm item selection.
 */
void sv_menu_guard_register_open(SvMenuGuardTable* table, void* win,
                                 uint32_t now_ms, uint32_t msg_time,
                                 bool has_msg_time, bool is_button_down);

/**
 * Record entry into a MenuWindow mouse handler or MouseSourceState timer callback.
 * Returns pre-call actions for clearing wasDown and refreshing lastFocusedTime.
 */
SvMenuGuardBeforeActions sv_menu_guard_before(SvMenuGuardTable* table, void* win,
                                              const SvMenuGuardInput* in);

/**
 * Update guard state after the original JUCE method returns and compute post-call
 * adjustments. Returns tracked=false if the window was removed (destroyed) meanwhile.
 */
SvMenuGuardActions sv_menu_guard_after(SvMenuGuardTable* table, void* win,
                                       const SvMenuGuardInput* in);

/** Remove a MenuWindow from the table when its destructor runs. */
void sv_menu_guard_remove(SvMenuGuardTable* table, void* win);

/** Return true if win currently has an active entry in the table. */
bool sv_menu_guard_is_tracked(const SvMenuGuardTable* table, const void* win);

#endif
