---
name: sv2-voice-management
description: Enumerate installed voice databases, query track/group singer assignments, validate voicebank availability, and dynamically switch voices in Synthesizer V Studio 2 Pro via native host functions. Use when managing singers, vocal modes, or cross-lingual synthesis.
---

# Native Voice Database & Singer Management Workflow

Use this workflow to query installed voicebanks, check voice availability, inspect track voice attributes, and hot-swap singers in-memory through the host's native C++ methods.

## 1. Physical vs Online Catalog Ground Truth

- **Online Catalog (`databases/meta/*.json`)**: Contains 100+ metadata profiles for commercial voicebanks available in the online Dreamtonics store. **Do NOT scan this folder to determine installed singers.**
- **Installed Voices (`app + 0xa8` in Memory)**: The host maintains an active `juce::Array<VoiceDescriptor*>` at `[Application (0x14191CD28) + 0xa8]`. On this machine, `numUsed` is **4** (the 4 physically installed, licensed voicebanks).

### The 4 Installed AI Voicebanks on this System
1. **AVER AI 2** (`Bushiroad Music Inc.`, Japanese, A3 - G5)
   `vdb:?name=AVER%20AI%202&vendor=Bushiroad%20Music%20Inc.&version=100`
2. **Kasane Teto AI 2 (重音テト AI 2)** (`AHS Co., Ltd.`, Japanese, C3 - A4)
   `vdb:?name=Kasane%20Teto%20AI%202&vendor=AHS%20Co.%2C%20Ltd.&version=100`
3. **Cheng Xiao 2 (程潇 2)** (`Dreamtonics Co., Ltd.`, Mandarin, D4 - D5)
   `vdb:?name=Cheng%20Xiao%202&vendor=Dreamtonics%20Co.%2C%20Ltd.&version=100`
4. **An Xiao 2 (安枭 2)** (`Dreamtonics Co., Ltd.`, Mandarin, C#3 - D#4)
   `vdb:?name=An%20Xiao%202&vendor=Dreamtonics%20Co.%2C%20Ltd.&version=100`

## 2. Native C Data Models

```c
#include "sv_sdk.h"

// Metadata of an installed voice database
typedef struct {
    char name[64];
    char vendor[64];
    char version[32];
    char language[32];
    char pitchRange[32];
    char vdbUri[256];
} sv_singer_info_t;

// Track/Group voice configuration (matches 0x140bab510 setVoice dimensions)
typedef struct {
    char  vdbUri[256];         // Primary VDB URI
    char  vocalMode[32];       // e.g. "Default", "Power", "Soft"
    float loudnessDb;          // Loudness adjustment in dB
    float tension;             // Tension [-1.0, 1.0]
    float breathiness;         // Breathiness [-1.0, 1.0]
    float gender;              // Gender/Tone shift [-1.0, 1.0]
    float toneShift;           // Fine pitch shift in semitones
    int   numSingers;          // Choir voice count [1, 16]
    float stereoSpacing;       // Stereo panning width [0.0, 1.0]
} sv_voice_info_t;
```

## 3. Native Function Calls

### A. Enumerating Installed Voices
```c
int count = sv_singers_scan_installed(singers, 16);
// Calls host internal voice repository array; returns 4.
```

### B. Querying Track Voice Assignment
```c
sv_track_t* track = sv_project_get_track(project, 0);
sv_voice_info_t voice;
sv_track_get_voice(track, &voice);
// Reads voice attributes from track's main NoteGroupReference (ref + 0xC0).
```

### C. Hot-Switching Voicebank (Atomic In-Memory Rebind)
```c
sv_voice_info_t new_voice = {0};
snprintf(new_voice.vdbUri, sizeof(new_voice.vdbUri),
         "vdb:?name=Kasane%%20Teto%%20AI%%202&vendor=AHS%%20Co.%%2C%%20Ltd.&version=100");
snprintf(new_voice.vocalMode, sizeof(new_voice.vocalMode), "Default");
new_voice.tension = 0.35f;
new_voice.breathiness = 0.20f;
new_voice.numSingers = 1;
new_voice.stereoSpacing = 0.70f;

// Validates parameters, executes 0x140c109b0 prepareUndo, binds acoustic models
// (f0.dnni/timbre.dnni/vocoder.dnni via 0x140719070), commits undo entry, and repaints UI.
sv_error_t err = sv_track_set_voice(track, &new_voice);
```

### D. Voice Validity Check
```c
bool valid = sv_is_voice_valid("vdb:?name=AVER%20AI%202&vendor=Bushiroad%20Music%20Inc.&version=100");
// Returns true for the 4 installed voicebanks, false for uninstalled/missing voices.
```

## 4. JSON-RPC Automation Endpoints (port 28765)

| Method | Parameters | Returns |
|---|---|---|
| `sv_list_installed_singers` | `{}` | `{"count": 4, "singers": [...]}` |
| `sv_get_voice` | `{"trackIndex": 0}` | `{"status": "ok", "vdbUri": "...", "tension": 0.0, ...}` |
| `sv_set_voice` | `{"trackIndex": 0, "vdbUri": "...", "tension": 0.35}` | `{"status": "ok", "trackIndex": 0}` |
