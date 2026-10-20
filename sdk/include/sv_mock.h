/**
 * @file sv_mock.h
 * @brief Standalone Offline Mock Simulation Engine Header
 *
 * Provides in-memory factory and lifecycle management functions for building,
 * mutating, and simulating Synthesizer V projects without requiring the host process.
 */

#ifndef SV_MOCK_H
#define SV_MOCK_H

#include "sv_sdk.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Mock text storage includes NUL; setters/factories reject overflow. */
#define SV_MOCK_TEXT_BYTES 256

/* Note membership, default fields, sorted insertion, actual-parent assertions
 * and recorded-position value history model the verified C subset. Memory
 * remains registry/reset-owned: removal/undo do not emulate native deletion
 * and replacement identity. Reacquire Notes after history. Equal sort keys use
 * a stable mock policy; this is not proof of native tie ordering or session,
 * observer, dirty, real pending-edit or host ABI parity. */

/**
 * @brief Replace the offline world with an empty default project (120 BPM, 4/4).
 * Invalidates all handles and clears history, playback and session state.
 * If replacement allocation fails, sv_is_ready() is false; sv_init() may retry.
 */
void sv_mock_reset(void);

/* --- Standalone In-Memory Entity Lifecycle Factories --- */
/* All results, including unattached entities/Automation, are reset-owned. Do
 * not free them. reset or a valid create_project call invalidates every handle.
 * create_project replaces the old world before allocating; invalid name text
 * is rejected before replacement. Other factories preserve existing state on
 * failure. NULL means allocation/capacity/validation failure, never truncation.
 * Text must be UTF-8 and fit including NUL: names/Note text256, project name260,
 * Automation type64 bytes. NULL text selects defaults: MockProject.svp,
 * Track 1, Main Group, Note la/l aa, Automation tension. These are mock values,
 * not a host template. Track/Group/Ref/Note registries hold32/64/64/1024 items;
 * removed items still consume capacity until reset. Automation is heap-limited.
 * GroupRef target may be NULL or a current mock Group. Note numeric arguments
 * follow the public setters: pitch truncates toward zero then must be0..127,
 * signed onset,
 * duration>0. Note/Group/Track are initially unattached. Factories are synchronous
 * and single-threaded; borrowed text is copied, including the old project name. */
sv_project_t*    sv_mock_create_project(const char* name);
sv_track_t*      sv_mock_create_track(const char* name);
sv_note_group_t* sv_mock_create_group(const char* name);
sv_group_ref_t*  sv_mock_create_group_ref(sv_note_group_t* target);
sv_note_t*       sv_mock_create_note(double pitch, int64_t onset, int64_t duration, const char* lyrics, const char* phonemes);
sv_automation_t* sv_mock_create_automation(const char* type);

/**
 * @brief Advance the virtual playback clock
 * @param delta_seconds Nonnegative finite increment; invalid values are ignored.
 * Advances only while playing. This mock uses constant120 BPM for duration;
 * reaching its end stops/clamps playback, or resets looping playback to zero
 * without retaining overshoot. It does not render audio or follow the tempo map.
 */
void sv_mock_playback_tick(double delta_seconds);

#ifdef __cplusplus
}
#endif

#endif /* SV_MOCK_H */
