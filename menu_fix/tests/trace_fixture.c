/* Pass a wrapped ring from the actual C writer to the Python reader. */
#include "menu_trace.h"

#include <fcntl.h>
#include <io.h>
#include <stdio.h>

int main(void) {
    static SvMenuTrace ring = {
        .version = 1, .event_size = sizeof(SvMenuTraceEvent), .capacity = 4, .enabled = 1
    };
    SvMenuTraceEvent enter = { .win = 1, .name = "move.in" };
    SvMenuTraceEvent leave = { .win = 1, .name = "move.out" };
    for (int ms = 0; ms < 50; ++ms) {
        enter.ms = leave.ms = ms;
        sv_menu_trace_publish(&ring, &enter);
        sv_menu_trace_publish(&ring, &leave);
    }
    enter.was_down = 1;
    sv_menu_trace_publish(&ring, &enter);
    SvMenuTraceEvent open = { .win = 2, .name = "open", .ms = 50 };
    SvMenuTraceEvent up = { .win = 2, .name = "up.out", .ms = 53, .message_ms = 55,
                            .modal = 2, .result = -1, .callers = { 0x15a700, 0x15d61d } };
    sv_menu_trace_publish(&ring, &open);
    sv_menu_trace_publish(&ring, &up);
    if (_setmode(_fileno(stdout), _O_BINARY) == -1) return 1;
    return fwrite(&ring, offsetof(SvMenuTrace, events) + 4 * sizeof(enter), 1, stdout) != 1;
}
