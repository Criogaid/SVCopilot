/**
 * Pure per-MenuWindow click-guard state machine for JUCE 7.0.4 PopupMenu.
 *
 * Keeps an opening click from triggering an item on release (whether due to
 * slow menu construction >250 ms, a menu spawning over the cursor, or minor
 * high-DPI jitter), while still allowing fast follow-up clicks and deliberate
 * press-drag-release gestures.
 */

#include "menu_guard.h"

#include <string.h>

#define MENU_BAR_DRAG_MIN_PX  12
#define MENU_BAR_DRAG_MIN_MS  180u
#define OVERLAP_DRAG_MIN_PX   28
#define OVERLAP_DRAG_MIN_MS   300u

static SvMenuGuardEntry* find_entry(SvMenuGuardTable* table, void* win) {
    for (uint32_t i = 0; i < SV_MENU_GUARD_CAP; i++) {
        if (table->entries[i].in_use && table->entries[i].win == win) {
            return &table->entries[i];
        }
    }
    return NULL;
}

static SvMenuGuardEntry* alloc_entry(SvMenuGuardTable* table, void* win) {
    SvMenuGuardEntry* oldest = &table->entries[0];
    for (uint32_t i = 0; i < SV_MENU_GUARD_CAP; i++) {
        if (!table->entries[i].in_use) {
            oldest = &table->entries[i];
            break;
        }
        if (table->entries[i].last_seen_seq < oldest->last_seen_seq) {
            oldest = &table->entries[i];
        }
    }
    memset(oldest, 0, sizeof(*oldest));
    oldest->in_use = true;
    oldest->win = win;
    return oldest;
}

void sv_menu_guard_init(SvMenuGuardTable* table) {
    if (!table) return;
    memset(table, 0, sizeof(*table));
}

bool sv_menu_guard_before(SvMenuGuardTable* table, void* win, const SvMenuGuardInput* in) {
    if (!table || !win || !in) return false;
    SvMenuGuardEntry* entry = find_entry(table, win);
    if (!entry) {
        entry = alloc_entry(table, win);
        if (in->kind == SV_MENU_EVT_DOWN) {
            entry->opening_press_active = false;
            entry->armed = true;
        } else {
            entry->opening_press_active = in->dismiss_on_mouse_up || in->is_button_down;
            entry->armed = false;
        }
    } else if (in->kind == SV_MENU_EVT_DOWN && !entry->opening_press_active) {
        entry->armed = true;
    }
    entry->last_seen_seq = ++table->seq;
    return !entry->armed;
}

SvMenuGuardActions sv_menu_guard_after(SvMenuGuardTable* table, void* win, const SvMenuGuardInput* in) {
    SvMenuGuardActions out = { 0 };
    if (!table || !win || !in) return out;
    SvMenuGuardEntry* entry = find_entry(table, win);
    if (!entry) return out;

    entry->last_seen_seq = ++table->seq;
    if (!entry->first_tick_done && in->has_cursor_pos) {
        entry->first_tick_done = true;
        entry->ready_ms = in->now_ms;
        entry->open_x = in->cursor_x;
        entry->open_y = in->cursor_y;
        entry->spawned_over_cursor = in->has_been_over;
    }

    if (!in->is_button_down) {
        entry->opening_press_active = false;
    } else if (entry->opening_press_active && !entry->armed && entry->first_tick_done && in->has_cursor_pos) {
        int64_t dx = (int64_t)in->cursor_x - (int64_t)entry->open_x;
        int64_t dy = (int64_t)in->cursor_y - (int64_t)entry->open_y;
        int64_t dist2 = dx * dx + dy * dy;
        uint32_t held_ms = in->now_ms - entry->ready_ms;
        if (!entry->spawned_over_cursor) {
            if (in->has_been_over && dist2 >= (int64_t)MENU_BAR_DRAG_MIN_PX * MENU_BAR_DRAG_MIN_PX
                && held_ms >= MENU_BAR_DRAG_MIN_MS) {
                entry->armed = true;
            }
        } else {
            if (in->has_been_over && dist2 >= (int64_t)OVERLAP_DRAG_MIN_PX * OVERLAP_DRAG_MIN_PX
                && held_ms >= OVERLAP_DRAG_MIN_MS) {
                entry->armed = true;
            }
        }
    }

    out.tracked = true;
    if (!entry->armed) {
        out.clear_was_down = true;
    } else {
        if (!entry->creation_time_adjusted) {
            out.adjust_creation_time = true;
            entry->creation_time_adjusted = true;
        }
        if (in->kind == SV_MENU_EVT_DOWN && in->has_been_over && in->is_button_down) {
            out.set_was_down = true;
        }
    }
    return out;
}

void sv_menu_guard_remove(SvMenuGuardTable* table, void* win) {
    if (!table || !win) return;
    SvMenuGuardEntry* entry = find_entry(table, win);
    if (entry) {
        memset(entry, 0, sizeof(*entry));
    }
}

bool sv_menu_guard_is_tracked(const SvMenuGuardTable* table, const void* win) {
    if (!table || !win) return false;
    for (uint32_t i = 0; i < SV_MENU_GUARD_CAP; i++) {
        if (table->entries[i].in_use && table->entries[i].win == win) {
            return true;
        }
    }
    return false;
}
