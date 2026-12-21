/**
 * Pure per-MenuWindow click-and-focus guard state machine for JUCE 7.0.4 PopupMenu.
 *
 * Blocks the opening press (including synchronous mouseDown dispatch and slow
 * menu builds with cursor movement) from firing an item on release, while
 * preserving follow-up clicks and preventing JUCE's 10 ms focus-handoff window
 * from dismissing newly switched menus during UI stutter.
 */

#include "menu_guard.h"

#include <string.h>

SvMenuBarAction sv_menu_bar_action(SvMenuEventKind kind, int32_t open_index) {
    if (open_index < 0) return SV_MENU_BAR_NATIVE;
    if (kind == SV_MENU_EVT_DOWN) return SV_MENU_BAR_HIT_TEST;
    if (kind == SV_MENU_EVT_MOVE || kind == SV_MENU_EVT_DRAG) return SV_MENU_BAR_KEEP_OPEN;
    return SV_MENU_BAR_NATIVE;
}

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

void sv_menu_guard_register_open(SvMenuGuardTable* table, void* win,
                                 uint32_t now_ms, uint32_t msg_time,
                                 bool has_msg_time, bool is_button_down) {
    if (!table || !win) return;
    SvMenuGuardEntry* entry = find_entry(table, win);
    if (entry) {
        entry->last_seen_seq = ++table->seq;
        return;
    }
    entry = alloc_entry(table, win);
    entry->spawn_tick_ms = now_ms;
    entry->spawn_msg_time = msg_time;
    entry->has_spawn_msg_time = has_msg_time;
    entry->opening_press_active = is_button_down;
    entry->armed = false;
    entry->creation_time_adjusted = false;
    entry->last_seen_seq = ++table->seq;
}

SvMenuGuardBeforeActions sv_menu_guard_before(SvMenuGuardTable* table, void* win,
                                              const SvMenuGuardInput* in) {
    SvMenuGuardBeforeActions out = { 0 };
    if (!table || !win || !in) return out;
    SvMenuGuardEntry* entry = find_entry(table, win);
    if (!entry) {
        entry = alloc_entry(table, win);
        entry->spawn_tick_ms = in->now_ms;
        entry->spawn_msg_time = in->msg_time;
        entry->has_spawn_msg_time = in->has_msg_time;
        if (in->kind == SV_MENU_EVT_DOWN) {
            entry->opening_press_active = false;
            entry->armed = true;
        } else {
            entry->opening_press_active = in->is_button_down;
            entry->armed = false;
        }
    } else if (in->kind == SV_MENU_EVT_DOWN) {
        bool same_spawn_msg = entry->has_spawn_msg_time && in->has_msg_time
            && (in->msg_time == entry->spawn_msg_time);
        if (same_spawn_msg) {
            entry->opening_press_active = true;
        } else {
            entry->opening_press_active = false;
            entry->armed = true;
        }
    }
    entry->last_seen_seq = ++table->seq;
    out.clear_was_down = !entry->armed;
    out.refresh_last_focused_time = in->app_in_foreground
        || (in->foreground_is_null
            && (uint32_t)(in->now_ms - entry->spawn_tick_ms) <= SV_MENU_FOCUS_GRACE_MS);
    return out;
}

SvMenuGuardActions sv_menu_guard_after(SvMenuGuardTable* table, void* win,
                                       const SvMenuGuardInput* in) {
    SvMenuGuardActions out = { 0 };
    if (!table || !win || !in) return out;
    SvMenuGuardEntry* entry = find_entry(table, win);
    if (!entry) return out;

    entry->last_seen_seq = ++table->seq;
    if (!in->is_button_down) {
        entry->opening_press_active = false;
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
