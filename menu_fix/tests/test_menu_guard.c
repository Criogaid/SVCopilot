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
        .is_button_down = true,
        .dismiss_on_mouse_up = true,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 300,
        .cursor_y = 400,
    };
    CHECK(sv_menu_guard_before(&table, win, &tick1) == true);
    SvMenuGuardActions a1 = sv_menu_guard_after(&table, win, &tick1);
    CHECK(a1.tracked);
    CHECK(a1.clear_was_down);
    CHECK(!a1.set_was_down);
    CHECK(!a1.adjust_creation_time);

    /* Queued WM_MOUSEMOVE while button is still held down at the same position. */
    SvMenuGuardInput move = tick1;
    move.kind = SV_MENU_EVT_MOVE;
    move.now_ms = 1480;
    CHECK(sv_menu_guard_before(&table, win, &move) == true);
    SvMenuGuardActions a2 = sv_menu_guard_after(&table, win, &move);
    CHECK(a2.tracked && a2.clear_was_down && !a2.set_was_down && !a2.adjust_creation_time);

    /* Release of the opening click must stay disarmed. */
    SvMenuGuardInput up = move;
    up.kind = SV_MENU_EVT_UP;
    up.now_ms = 1520;
    up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &up) == true);
    SvMenuGuardActions a3 = sv_menu_guard_after(&table, win, &up);
    CHECK(a3.tracked && a3.clear_was_down && !a3.set_was_down && !a3.adjust_creation_time);
}

static void test_high_dpi_jitter_on_overlapping_menu_stays_disarmed(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x2000;

    SvMenuGuardInput open = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 2000,
        .is_button_down = true,
        .dismiss_on_mouse_up = true,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 500,
        .cursor_y = 500,
    };
    CHECK(sv_menu_guard_before(&table, win, &open) == true);
    CHECK(sv_menu_guard_after(&table, win, &open).clear_was_down);

    /* 10 px displacement and 250 ms hold must not arm a cursor-overlapping menu. */
    SvMenuGuardInput jitter = open;
    jitter.kind = SV_MENU_EVT_DRAG;
    jitter.now_ms = 2250;
    jitter.cursor_x = 506;
    jitter.cursor_y = 508;
    CHECK(sv_menu_guard_before(&table, win, &jitter) == true);
    SvMenuGuardActions aj = sv_menu_guard_after(&table, win, &jitter);
    CHECK(aj.tracked && aj.clear_was_down && !aj.set_was_down && !aj.adjust_creation_time);

    jitter.kind = SV_MENU_EVT_UP;
    jitter.now_ms = 2260;
    jitter.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &jitter) == true);
    CHECK(sv_menu_guard_after(&table, win, &jitter).clear_was_down);
}

static void test_second_click_fast_on_same_item_arms_and_adjusts_once(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x3000;

    /* Opening click down -> release over item. */
    SvMenuGuardInput open = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 3000,
        .is_button_down = true,
        .dismiss_on_mouse_up = false,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 400,
        .cursor_y = 400,
    };
    CHECK(sv_menu_guard_before(&table, win, &open) == true);
    CHECK(sv_menu_guard_after(&table, win, &open).clear_was_down);

    SvMenuGuardInput open_up = open;
    open_up.kind = SV_MENU_EVT_UP;
    open_up.now_ms = 3050;
    open_up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &open_up) == true);
    CHECK(sv_menu_guard_after(&table, win, &open_up).clear_was_down);

    /* Fast follow-up click 120 ms later at 0 px displacement. */
    SvMenuGuardInput click2_down = open_up;
    click2_down.kind = SV_MENU_EVT_DOWN;
    click2_down.now_ms = 3170;
    click2_down.is_button_down = true;
    CHECK(sv_menu_guard_before(&table, win, &click2_down) == false);
    SvMenuGuardActions ad = sv_menu_guard_after(&table, win, &click2_down);
    CHECK(ad.tracked && !ad.clear_was_down && ad.set_was_down && ad.adjust_creation_time);

    /* Release triggers cleanly; creation time adjustment must not repeat. */
    SvMenuGuardInput click2_up = click2_down;
    click2_up.kind = SV_MENU_EVT_UP;
    click2_up.now_ms = 3210;
    click2_up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &click2_up) == false);
    SvMenuGuardActions au = sv_menu_guard_after(&table, win, &click2_up);
    CHECK(au.tracked && !au.clear_was_down && !au.set_was_down && !au.adjust_creation_time);
}

static void test_menubar_press_drag_release_arms_after_short_drag(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x4000;

    /* MenuBar pull-down opens outside the button (has_been_over == false initially). */
    SvMenuGuardInput open = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 4000,
        .is_button_down = true,
        .dismiss_on_mouse_up = true,
        .has_been_over = false,
        .has_cursor_pos = true,
        .cursor_x = 100,
        .cursor_y = 20,
    };
    CHECK(sv_menu_guard_before(&table, win, &open) == true);
    CHECK(sv_menu_guard_after(&table, win, &open).clear_was_down);

    /* Too early (100 ms): still disarmed even after moving 20 px down. */
    SvMenuGuardInput early = open;
    early.kind = SV_MENU_EVT_DRAG;
    early.now_ms = 4100;
    early.has_been_over = true;
    early.cursor_y = 40;
    CHECK(sv_menu_guard_before(&table, win, &early) == true);
    CHECK(sv_menu_guard_after(&table, win, &early).clear_was_down);

    /* After 200 ms and 20 px drag into menu: armed. */
    SvMenuGuardInput drag = early;
    drag.now_ms = 4200;
    CHECK(sv_menu_guard_before(&table, win, &drag) == true);
    SvMenuGuardActions ad = sv_menu_guard_after(&table, win, &drag);
    CHECK(ad.tracked && !ad.clear_was_down && ad.adjust_creation_time);

    SvMenuGuardInput up = drag;
    up.kind = SV_MENU_EVT_UP;
    up.now_ms = 4240;
    up.is_button_down = false;
    CHECK(sv_menu_guard_before(&table, win, &up) == false);
    SvMenuGuardActions au = sv_menu_guard_after(&table, win, &up);
    CHECK(au.tracked && !au.clear_was_down && !au.adjust_creation_time);
}

static void test_overlapping_menu_deliberate_long_drag_arms(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x5000;

    SvMenuGuardInput open = {
        .kind = SV_MENU_EVT_TIMER,
        .now_ms = 5000,
        .is_button_down = true,
        .dismiss_on_mouse_up = true,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 300,
        .cursor_y = 300,
    };
    CHECK(sv_menu_guard_before(&table, win, &open) == true);
    CHECK(sv_menu_guard_after(&table, win, &open).clear_was_down);

    /* 32 px drag but only 250 ms held: still disarmed. */
    SvMenuGuardInput too_fast = open;
    too_fast.kind = SV_MENU_EVT_DRAG;
    too_fast.now_ms = 5250;
    too_fast.cursor_y = 332;
    CHECK(sv_menu_guard_before(&table, win, &too_fast) == true);
    CHECK(sv_menu_guard_after(&table, win, &too_fast).clear_was_down);

    /* 32 px drag and 320 ms held: armed. */
    SvMenuGuardInput long_drag = too_fast;
    long_drag.now_ms = 5320;
    CHECK(sv_menu_guard_before(&table, win, &long_drag) == true);
    SvMenuGuardActions ad = sv_menu_guard_after(&table, win, &long_drag);
    CHECK(ad.tracked && !ad.clear_was_down && ad.adjust_creation_time);
}

static void test_submenu_opened_under_held_button_protected_until_release(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* submenu = (void*)0x6000;

    SvMenuGuardInput open = {
        .kind = SV_MENU_EVT_MOVE,
        .now_ms = 6000,
        .is_button_down = false,
        .dismiss_on_mouse_up = true,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 600,
        .cursor_y = 200,
    };
    CHECK(sv_menu_guard_before(&table, submenu, &open) == true);
    CHECK(sv_menu_guard_after(&table, submenu, &open).clear_was_down);

    /* Because dismiss_on_mouse_up was true, opening_press_active was set initially,
       then cleared once !is_button_down was observed in after(). */
    SvMenuGuardInput click = open;
    click.kind = SV_MENU_EVT_DOWN;
    click.now_ms = 6080;
    click.is_button_down = true;
    CHECK(sv_menu_guard_before(&table, submenu, &click) == false);
    SvMenuGuardActions ac = sv_menu_guard_after(&table, submenu, &click);
    CHECK(ac.tracked && !ac.clear_was_down && ac.set_was_down && ac.adjust_creation_time);
}

static void test_reentrant_destruction_makes_after_noop(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x7000;

    SvMenuGuardInput in = {
        .kind = SV_MENU_EVT_UP,
        .now_ms = 7000,
        .is_button_down = false,
        .dismiss_on_mouse_up = true,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 200,
        .cursor_y = 200,
    };
    CHECK(sv_menu_guard_before(&table, win, &in) == true);
    CHECK(sv_menu_guard_is_tracked(&table, win) == true);
    sv_menu_guard_remove(&table, win);
    CHECK(sv_menu_guard_is_tracked(&table, win) == false);
    SvMenuGuardActions after = sv_menu_guard_after(&table, win, &in);
    CHECK(!after.tracked && !after.clear_was_down && !after.set_was_down && !after.adjust_creation_time);
}

static void test_fresh_down_on_untracked_menu_arms_immediately(void) {
    SvMenuGuardTable table;
    sv_menu_guard_init(&table);
    void* win = (void*)0x8000;

    SvMenuGuardInput down = {
        .kind = SV_MENU_EVT_DOWN,
        .now_ms = 8000,
        .is_button_down = true,
        .dismiss_on_mouse_up = false,
        .has_been_over = true,
        .has_cursor_pos = true,
        .cursor_x = 150,
        .cursor_y = 150,
    };
    CHECK(sv_menu_guard_before(&table, win, &down) == false);
    SvMenuGuardActions ad = sv_menu_guard_after(&table, win, &down);
    CHECK(ad.tracked && !ad.clear_was_down && ad.set_was_down && ad.adjust_creation_time);
}

int main(void) {
    test_slow_menu_over_stationary_cursor_blocks_opening_release();
    test_high_dpi_jitter_on_overlapping_menu_stays_disarmed();
    test_second_click_fast_on_same_item_arms_and_adjusts_once();
    test_menubar_press_drag_release_arms_after_short_drag();
    test_overlapping_menu_deliberate_long_drag_arms();
    test_submenu_opened_under_held_button_protected_until_release();
    test_reentrant_destruction_makes_after_noop();
    test_fresh_down_on_untracked_menu_arms_immediately();
    printf("PASS: test_menu_guard (8 tests)\n");
    return 0;
}
