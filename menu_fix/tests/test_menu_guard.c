#include <stdio.h>
#include <stdlib.h>

#include "menu_guard.h"

static void check_impl(int cond, const char* expr, int line) {
    if (!cond) {
        fprintf(stderr, "FAIL line %d: %s\n", line, expr);
        exit(1);
    }
}

#define CHECK(expr) check_impl((expr), #expr, __LINE__)

static void test_slow_menu_over_stationary_cursor_blocks_opening_release(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x1000;

    /* First timer tick after a >400 ms build with cursor already inside menu. */
    SvMenuGuardInput tick1 = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 1450,
        .msg_time = 10000,
        .has_msg_time = true,
        .is_button_down = true,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    SvMenuGuardBeforeActions b1 = sv_menu_guard_before(&table, win, &tick1);
    CHECK(b1.clear_was_down == true);
    CHECK(b1.refresh_last_focused_time == true);
    SvMenuGuardActions a1 = sv_menu_guard_after(&table, win, &tick1);
    CHECK(a1.tracked && a1.clear_was_down && !a1.set_was_down && !a1.adjust_creation_time);

    /* Queued WM_MOUSEMOVE while button is still held down. */
    SvMenuGuardInput move = tick1;
    move.kind = SV_MENU_EVT_MOVE;
    move.now_ms = 1480;
    CHECK(sv_menu_guard_before(&table, win, &move).clear_was_down == true);
    SvMenuGuardActions a2 = sv_menu_guard_after(&table, win, &move);
    CHECK(a2.tracked && a2.clear_was_down && !a2.set_was_down && !a2.adjust_creation_time);

    /* Release of the opening click must stay disarmed. */
    SvMenuGuardInput up = move;
    up.kind = SV_MENU_EVT_UP;
    up.now_ms = 1520;
    up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &up).clear_was_down == true);
    SvMenuGuardActions a3 = sv_menu_guard_after(&table, win, &up);
    CHECK(a3.tracked && a3.clear_was_down && !a3.set_was_down && !a3.adjust_creation_time);
}

static void test_track_header_mousedown_open_with_long_stutter_and_cursor_drag_stays_disarmed(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x2000;

    sv_menu_guard_register_open(&table, win, 1000, 50000, true, true);

    /* After 500 ms stutter, user drags cursor into the menu while still holding opening press. */
    SvMenuGuardInput drag = {
        .kind = SV_MENU_EVT_DRAG,
        .now_ms = 1500,
        .msg_time = 50500,
        .has_msg_time = true,
        .is_button_down = true,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, win, &drag).clear_was_down == true);
    SvMenuGuardActions adrag = sv_menu_guard_after(&table, win, &drag);
    CHECK(adrag.tracked && adrag.clear_was_down && !adrag.set_was_down && !adrag.adjust_creation_time);

    /* Release of the opening press must never arm or trigger an item. */
    SvMenuGuardInput up = drag;
    up.kind = SV_MENU_EVT_UP;
    up.now_ms = 1540;
    up.msg_time = 50540;
    up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &up).clear_was_down == true);
    SvMenuGuardActions aup = sv_menu_guard_after(&table, win, &up);
    CHECK(aup.tracked && aup.clear_was_down && !aup.set_was_down && !aup.adjust_creation_time);

    /* Subsequent intentional click arms immediately, backshifts creation time once, and sets wasDown. */
    SvMenuGuardInput click_down = up;
    click_down.kind = SV_MENU_EVT_DOWN;
    click_down.now_ms = 1600;
    click_down.msg_time = 50600;
    click_down.is_button_down = true;
    CHECK(sv_menu_guard_before(&table, win, &click_down).clear_was_down == false);
    SvMenuGuardActions adown = sv_menu_guard_after(&table, win, &click_down);
    CHECK(adown.tracked && !adown.clear_was_down && adown.set_was_down && adown.adjust_creation_time);

    SvMenuGuardInput click_up = click_down;
    click_up.kind = SV_MENU_EVT_UP;
    click_up.now_ms = 1640;
    click_up.msg_time = 50640;
    click_up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &click_up).clear_was_down == false);
    SvMenuGuardActions aclick_up = sv_menu_guard_after(&table, win, &click_up);
    CHECK(aclick_up.tracked && !aclick_up.clear_was_down && !aclick_up.set_was_down && !aclick_up.adjust_creation_time);
}

static void test_synchronous_opening_mousedown_same_msg_time_does_not_arm(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x3000;

    sv_menu_guard_register_open(&table, win, 2000, 60000, true, true);

    /* Synchronous Component::internalMouseDown forwarding with identical Win32 message time. */
    SvMenuGuardInput opening_down = {
        .kind = SV_MENU_EVT_DOWN,
        .now_ms = 2010,
        .msg_time = 60000,
        .has_msg_time = true,
        .is_button_down = true,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, win, &opening_down).clear_was_down == true);
    SvMenuGuardActions a0 = sv_menu_guard_after(&table, win, &opening_down);
    CHECK(a0.tracked && a0.clear_was_down && !a0.set_was_down && !a0.adjust_creation_time);

    /* A subsequent real mouseDown with a newer message time arms cleanly. */
    SvMenuGuardInput real_down = opening_down;
    real_down.now_ms = 2150;
    real_down.msg_time = 60150;
    CHECK(sv_menu_guard_before(&table, win, &real_down).clear_was_down == false);
    SvMenuGuardActions a1 = sv_menu_guard_after(&table, win, &real_down);
    CHECK(a1.tracked && !a1.clear_was_down && a1.set_was_down && a1.adjust_creation_time);
}

static void test_second_click_fast_on_same_item_arms_and_adjusts_once(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x4000;

    SvMenuGuardInput open = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 3000,
        .msg_time = 30000,
        .has_msg_time = true,
        .is_button_down = true,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, win, &open).clear_was_down == true);
    CHECK(sv_menu_guard_after(&table, win, &open).clear_was_down);

    SvMenuGuardInput open_up = open;
    open_up.kind = SV_MENU_EVT_UP;
    open_up.now_ms = 3040;
    open_up.msg_time = 30040;
    open_up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &open_up).clear_was_down == true);
    CHECK(sv_menu_guard_after(&table, win, &open_up).clear_was_down);

    /* Fast follow-up click 80 ms later. */
    SvMenuGuardInput click2_down = open_up;
    click2_down.kind = SV_MENU_EVT_DOWN;
    click2_down.now_ms = 3120;
    click2_down.msg_time = 30120;
    click2_down.is_button_down = true;
    CHECK(sv_menu_guard_before(&table, win, &click2_down).clear_was_down == false);
    SvMenuGuardActions ad = sv_menu_guard_after(&table, win, &click2_down);
    CHECK(ad.tracked && !ad.clear_was_down && ad.set_was_down && ad.adjust_creation_time);

    /* Release triggers cleanly; creation time adjustment must not repeat. */
    SvMenuGuardInput click2_up = click2_down;
    click2_up.kind = SV_MENU_EVT_UP;
    click2_up.now_ms = 3160;
    click2_up.msg_time = 30160;
    click2_up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &click2_up).clear_was_down == false);
    SvMenuGuardActions au = sv_menu_guard_after(&table, win, &click2_up);
    CHECK(au.tracked && !au.clear_was_down && !au.set_was_down && !au.adjust_creation_time);
}

static void test_distinct_mousedown_recovers_even_if_opening_mouseup_was_swallowed(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x5000;

    sv_menu_guard_register_open(&table, win, 4000, 40000, true, true);

    /* No UP was ever observed, so opening_press_active is still true, but a new
       mouseDown arrives with a distinct message timestamp. */
    SvMenuGuardInput next_down = {
        .kind = SV_MENU_EVT_DOWN,
        .now_ms = 4200,
        .msg_time = 40200,
        .has_msg_time = true,
        .is_button_down = true,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, win, &next_down).clear_was_down == false);
    SvMenuGuardActions ad = sv_menu_guard_after(&table, win, &next_down);
    CHECK(ad.tracked && !ad.clear_was_down && ad.set_was_down && ad.adjust_creation_time);
}

static void test_submenu_or_hover_switched_menu_opened_with_button_up_arms_on_first_click(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* submenu = (void*)0x6000;

    sv_menu_guard_register_open(&table, submenu, 3000, 70000, true, false);

    /* First click arrives before any timer tick. */
    SvMenuGuardInput click = {
        .kind = SV_MENU_EVT_DOWN,
        .now_ms = 3040,
        .msg_time = 70040,
        .has_msg_time = true,
        .is_button_down = true,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, submenu, &click).clear_was_down == false);
    SvMenuGuardActions ac = sv_menu_guard_after(&table, submenu, &click);
    CHECK(ac.tracked && !ac.clear_was_down && ac.set_was_down && ac.adjust_creation_time);
}

static void test_focus_refresh_active_while_foreground_or_within_null_foreground_grace_only(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x7000;

    sv_menu_guard_register_open(&table, win, 5000, 80000, true, false);

    /* Still foreground process: keep refreshing even well after spawn grace. */
    SvMenuGuardInput fg_late = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 15000,
        .msg_time = 90000,
        .has_msg_time = true,
        .is_button_down = false,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, win, &fg_late).refresh_last_focused_time == true);

    /* Transient NULL foreground window during MenuBar HWND swap within grace window. */
    SvMenuGuardInput null_in_grace = fg_late;
    null_in_grace.now_ms = 5800;
    null_in_grace.app_in_foreground = false;
    null_in_grace.foreground_is_null = true;
    CHECK(sv_menu_guard_before(&table, win, &null_in_grace).refresh_last_focused_time == true);

    /* NULL foreground window after grace window expires must stop refreshing. */
    SvMenuGuardInput null_after_grace = null_in_grace;
    null_after_grace.now_ms = 7000;
    CHECK(sv_menu_guard_before(&table, win, &null_after_grace).refresh_last_focused_time == false);

    /* Real Alt-Tab to another process must stop refreshing immediately, even within 50 ms. */
    SvMenuGuardInput other_app = fg_late;
    other_app.now_ms = 5050;
    other_app.app_in_foreground = false;
    other_app.foreground_is_null = false;
    CHECK(sv_menu_guard_before(&table, win, &other_app).refresh_last_focused_time == false);
}

static void test_reentrant_destruction_makes_after_noop(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x8000;

    SvMenuGuardInput in = {
        .kind = SV_MENU_EVT_UP,
        .now_ms = 7000,
        .msg_time = 95000,
        .has_msg_time = true,
        .is_button_down = false,
        .has_been_over = true,
        .app_in_foreground = true,
        .foreground_is_null = false,
    };
    CHECK(sv_menu_guard_before(&table, win, &in).clear_was_down == true);
    CHECK(sv_menu_guard_is_tracked(&table, win) == true);
    sv_menu_guard_remove(&table, win);
    CHECK(sv_menu_guard_is_tracked(&table, win) == false);
    SvMenuGuardActions after = sv_menu_guard_after(&table, win, &in);
    CHECK(!after.tracked && !after.clear_was_down && !after.set_was_down && !after.adjust_creation_time);
}

static void test_menu_bar_switches_only_on_a_new_press(void) {
    CHECK(sv_menu_bar_action(SV_MENU_EVT_MOVE, -1) == SV_MENU_BAR_NATIVE);
    CHECK(sv_menu_bar_action(SV_MENU_EVT_DOWN, -1) == SV_MENU_BAR_NATIVE);
    CHECK(sv_menu_bar_action(SV_MENU_EVT_MOVE, 0) == SV_MENU_BAR_KEEP_OPEN);
    CHECK(sv_menu_bar_action(SV_MENU_EVT_DRAG, 0) == SV_MENU_BAR_KEEP_OPEN);
    CHECK(sv_menu_bar_action(SV_MENU_EVT_DOWN, 0) == SV_MENU_BAR_HIT_TEST);
    CHECK(sv_menu_bar_action(SV_MENU_EVT_UP, 1) == SV_MENU_BAR_NATIVE);
    CHECK(sv_menu_bar_action(SV_MENU_EVT_MOVE, 1) == SV_MENU_BAR_KEEP_OPEN);
}

int main(void) {
    test_slow_menu_over_stationary_cursor_blocks_opening_release();
    test_track_header_mousedown_open_with_long_stutter_and_cursor_drag_stays_disarmed();
    test_synchronous_opening_mousedown_same_msg_time_does_not_arm();
    test_second_click_fast_on_same_item_arms_and_adjusts_once();
    test_distinct_mousedown_recovers_even_if_opening_mouseup_was_swallowed();
    test_submenu_or_hover_switched_menu_opened_with_button_up_arms_on_first_click();
    test_focus_refresh_active_while_foreground_or_within_null_foreground_grace_only();
    test_reentrant_destruction_makes_after_noop();
    test_menu_bar_switches_only_on_a_new_press();
    printf("PASS: test_menu_guard (9 tests)\n");
    return 0;
}
