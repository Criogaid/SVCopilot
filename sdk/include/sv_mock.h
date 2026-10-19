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

/* Mock text storage includes NUL; setters reject overflow instead of truncating. */
#define SV_MOCK_TEXT_BYTES 256

/* Note membership, default fields, sorted insertion, actual-parent assertions
 * and recorded-position value history model the verified C subset. Memory
 * remains registry/reset-owned: removal/undo do not emulate native deletion
 * and replacement identity. Reacquire Notes after history. Equal sort keys use
 * a stable mock policy; this is not proof of native tie ordering or session,
 * observer, dirty, real pending-edit or host ABI parity. */

/**
 * @brief Reset the offline mock environment to a clean initial state
 */
void sv_mock_reset(void);

/* --- Standalone In-Memory Entity Lifecycle Factories --- */
sv_project_t*    sv_mock_create_project(const char* name);
sv_track_t*      sv_mock_create_track(const char* name);
sv_note_group_t* sv_mock_create_group(const char* name);
sv_group_ref_t*  sv_mock_create_group_ref(sv_note_group_t* target);
sv_note_t*       sv_mock_create_note(double pitch, int64_t onset, int64_t duration, const char* lyrics, const char* phonemes);
sv_automation_t* sv_mock_create_automation(const char* type);

/**
 * @brief Advance the virtual playback clock
 * @param delta_seconds Time increment in seconds for transport simulation
 */
void sv_mock_playback_tick(double delta_seconds);

#ifdef __cplusplus
}
#endif

#endif /* SV_MOCK_H */
