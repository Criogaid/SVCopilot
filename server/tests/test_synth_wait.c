/* Exercise the same clock used by sv_open_project and sv_render without stalling a real host. */
#include "../src/sv_synth_wait.h"
#include <stdio.h>

int main(void) {
    SvSynthWindow window = { 0 };
    if (sv_synth_settled(&window, 100, 0) || sv_synth_settled(&window, 900, 0)) {
        fputs("A UI stall must not count as continuous idle time.\n", stderr);
        return 1;
    }
    if (sv_synth_settled(&window, 1000, 2)) return 2;
    for (int t = 1100; t < 1600; t += 100) {
        if (sv_synth_settled(&window, t, 0)) return 3;
    }
    if (!sv_synth_settled(&window, 1600, 0)) return 4;
    return 0;
}
