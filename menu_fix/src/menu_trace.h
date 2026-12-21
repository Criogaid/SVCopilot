#ifndef SV_MENU_TRACE_H
#define SV_MENU_TRACE_H

#include <windows.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* The first 48 bytes of g_sv_menu_fix_diag predate tracing. Keep them stable
   for existing readers. menu_fix/tests/menu_trace.py decodes the suffix. */
typedef struct SvMenuTraceEvent {
    uintptr_t win;
    uintptr_t parent;
    uint32_t ms;
    uint32_t message_ms;
    uint32_t created_ms;
    uint32_t focused_ms;
    uint32_t detail;
    int32_t result;
    uint32_t callers[8];
    char name[16];
    uint8_t juce_down;
    uint8_t physical_down;
    uint8_t was_down;
    uint8_t has_been_over;
    uint8_t visible;
    uint8_t dismissed;
    uint8_t modal; /* 0 absent, 1 active, 2 completed */
    uint8_t lost_focus;
    uint8_t foreground; /* 0 other, 1 host, 2 unknown */
    uint8_t highlighted;
    uint8_t mouse_sources;
    uint8_t reserved[5];
} SvMenuTraceEvent;

typedef struct SvMenuTrace {
    uint32_t version;
    uint32_t event_size;
    uint32_t capacity;
    uint32_t enabled;
    volatile LONG64 epoch;
    SvMenuTraceEvent events[4096];
} SvMenuTrace;

_Static_assert(sizeof(SvMenuTraceEvent) == 104, "Unexpected menu event layout");
_Static_assert(offsetof(SvMenuTrace, events) == 24, "Unexpected menu trace layout");

/* Only the UI thread publishes. Build the event before entering this section
   so even a nested UI callback cannot interleave writes. A remote reader
   accepts a copy only between two identical even epochs. */
static inline void sv_menu_trace_publish(SvMenuTrace* trace, const SvMenuTraceEvent* event) {
    /* A fast mouse can fill the entire ring in seconds. Keep transitions
       and at least one sample per 50 ms of unchanged move/drag callbacks. */
    if (strncmp(event->name, "move.", 5) == 0 || strncmp(event->name, "drag.", 5) == 0) {
        LONG64 count = trace->epoch / 2;
        for (LONG64 back = 1; back <= 2 && back <= count; ++back) {
            const SvMenuTraceEvent* prev = &trace->events[(count - back) % trace->capacity];
            if (prev->win != event->win || event->ms - prev->ms >= 50) break;
            if (strcmp(prev->name, event->name) != 0) continue;
            const size_t start = offsetof(SvMenuTraceEvent, detail);
            if (memcmp((const uint8_t*)event + start, (const uint8_t*)prev + start,
                       sizeof(*event) - start) == 0) return;
            break;
        }
    }
    LONG64 stamp = InterlockedIncrement64(&trace->epoch);
    trace->events[(stamp / 2) % trace->capacity] = *event;
    InterlockedIncrement64(&trace->epoch);
}

#endif
