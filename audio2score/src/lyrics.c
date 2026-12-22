#include "flat.h"
#include "sv_flat.h"
#include <stdlib.h>
#include <string.h>

// Flat's beam search takes an explicit network, unlike the outer transcription
// routine which always fetches the process-wide SV1 network.
typedef struct { int start, end, index; Segment *segment; } Span;
typedef struct { Span *first, *last, *end; } Spans;
typedef struct { int span, token; } Prediction;
typedef struct {
    void **root;
    int language;
    Spans *spans;
    FloatRows *embeddings;
    FloatRow mask;
    void *bits[4], *symbols[3];
    void *scores, *input;
} Beam;
typedef struct {
    Beam *beam;
    Prediction *items;
    int capacity, count;
    void *state;
    FloatRow scores;
    float score, cost;
} Best;
typedef struct {
    union { char local[16]; const char *heap; };
    size_t length, capacity;
} HostString;

_Static_assert(sizeof(Span) == 24 && offsetof(Span, segment) == 16, "Flat lyric span");
_Static_assert(sizeof(Beam) == 128 && offsetof(Beam, scores) == 112, "Flat beam search");
_Static_assert(sizeof(Best) == 64 && offsetof(Best, state) == 24, "Flat search result");
_Static_assert(sizeof(HostString) == 32, "Flat phone name");

typedef int (*DetectLanguage)(Analysis *);
typedef void (*InitBeam)(Beam *, void **, int, Spans *, FloatRows *);
typedef Best *(*Search)(Beam *, Best *);
typedef HostString *(*PhoneName)(void *, HostString *, int, int);
typedef void (*Resize)(Phones *, int);
typedef void (*FinishLyrics)(AnalysisTask *, Notes *, int);
typedef void (*Dispose)(void *);

static int language_index(uintptr_t base, const char *language, Analysis *analysis) {
    if (!*language) return ((DetectLanguage)(base + 0x4cd300))(analysis);
    static const char *const names[] = {"japanese", "mandarin", "english", "cantonese"};
    for (int i = 0; i < 4; i++)
        if (!_stricmp(language, names[i])) return i;
    return -1;
}

static void release_search(uintptr_t base, Beam *beam, Best *best) {
    // These vectors and search states belong to the host, including on an empty result.
    Dispose release_vector = (Dispose)(base + 0x9ed0);
    release_vector(&best->scores);
    if (best->state) ((Destroy)(*(void ***)best->state)[0])(best->state, 1);
    ((Dispose)(base + 0x398d80))(best->items);
    if (beam->input) ((Destroy)(*(void ***)beam->input)[0])(beam->input, 1);
    if (beam->scores) ((Destroy)(*(void ***)beam->scores)[0])(beam->scores, 1);
    ((Dispose)(base + 0x2dbb0))(beam->symbols);
    release_vector(beam->bits);
    release_vector(&beam->mask);
}

static bool assign_phones(uintptr_t base, const Beam *beam, const Best *best) {
    const Spans *spans = beam->spans;
    for (int i = 0; i < best->count; i++) {
        Prediction p = best->items[i];
        if (p.token == 98) continue;  // advance to the next span
        if (p.span < 0 || p.span >= spans->last - spans->first || p.token < 0 || p.token >= 98)
            return false;
        HostString name;
        ((PhoneName)(base + 0x4d0d70))(beam->root[10], &name, p.token, beam->language);
        const char *text = sv_flat_from_utf8(name.capacity < sizeof(name.local) ? name.local : name.heap);
        ((Dispose)(base + 0x84f0))(&name);
        if (!text) return false;
        Phones *phones = &spans->first[p.span].segment->phones;
        if (phones->count == phones->capacity)
            ((Resize)(base + 0x15b70))(phones, ((phones->count + 1) / 2 + phones->count + 9) & ~7);
        // Transfer the new JUCE string reference to the segment's native destructor.
        phones->items[phones->count++] = text;
    }
    return true;
}

bool recognize_lyrics(uintptr_t base, const Model *model, AnalysisTask *task, Notes *notes, Analysis *analysis) {
    if (!notes->count || analysis->embeddings.first == analysis->embeddings.last) return true;
    int language = language_index(base, task->language, analysis);
    if (language < 0 || language >= 4) return false;
    Span *storage = calloc(notes->count, sizeof(Span));
    if (!storage) return false;
    Spans spans = {storage, storage, storage + notes->count};
    int start = 0;
    for (int i = 0; i < notes->count; i++) {
        Segment *segment = &notes->data[i];
        int end = start + segment->frames;
        // A tied continuation shares the preceding syllable. Keep rests in the timeline.
        if (segment->voiced == 2 && spans.last != storage)
            spans.last[-1].end = end;
        else
            *spans.last++ = (Span){start, end, i, segment};
        start = end;
    }
    Beam beam = {0};
    Best best = {0};
    ((InitBeam)(base + 0x73380))(&beam, model->root, language, &spans, &analysis->embeddings);
    ((Search)(base + 0x73ef0))(&beam, &best);
    bool ok = assign_phones(base, &beam, &best);
    release_search(base, &beam, &best);
    free(storage);
    if (ok) ((FinishLyrics)(base + 0x4cb2b0))(task, notes, language);
    return ok;
}
