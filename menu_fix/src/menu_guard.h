#ifndef SV_MENU_GUARD_H
#define SV_MENU_GUARD_H

#include <stdbool.h>
#include <stdint.h>

#define SV_MENU_GUARD_CAP 64u

typedef enum SvMenuEventKind {
    SV_MENU_EVT_MOVE = 0,
    SV_MENU_EVT_DOWN = 1,
    SV_MENU_EVT_DRAG = 2,
    SV_MENU_EVT_UP = 3,
    SV_MENU_EVT_TIMER = 4,
} SvMenuEventKind;

typedef struct SvMenuGuardEntry {
    void* win;
    uint32_t last_seen_seq;
    uint32_t ready_ms;
    int32_t open_x;
    int32_t open_y;
    bool in_use;
    bool first_tick_done;
    bool spawned_over_cursor;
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
    bool is_button_down;
    bool dismiss_on_mouse_up;
    bool has_been_over;
    bool has_cursor_pos;
    int32_t cursor_x;
    int32_t cursor_y;
} SvMenuGuardInput;

typedef struct SvMenuGuardActions {
    bool tracked;
    bool clear_was_down;
    bool set_was_down;
    bool adjust_creation_time;
} SvMenuGuardActions;

/** Reset all slots in the open-menu guard table. */
void sv_menu_guard_init(SvMenuGuardTable* table);

/**
 * Record entry into a MenuWindow mouse handler or MouseSourceState timer callback.
 * Returns true when the caller must clear wasDown on all MouseSourceState entries
 * before invoking the original JUCE method.
 */
bool sv_menu_guard_before(SvMenuGuardTable* table, void* win, const SvMenuGuardInput* in);

/**
 * Update guard state after the original JUCE method returns and compute post-call
 * adjustments. Returns tracked=false if the window was removed (destroyed) meanwhile.
 */
SvMenuGuardActions sv_menu_guard_after(SvMenuGuardTable* table, void* win, const SvMenuGuardInput* in);

/** Remove a MenuWindow from the table when its destructor runs. */
void sv_menu_guard_remove(SvMenuGuardTable* table, void* win);

/** Return true if win currently has an active entry in the table. */
bool sv_menu_guard_is_tracked(const SvMenuGuardTable* table, const void* win);

#endif
