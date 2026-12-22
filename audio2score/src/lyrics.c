#include "flat.h"
#include "sv_flat.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct { unsigned char languages; bool nucleus, pause; } PhoneRule;
#include "phone_layout.h"

// The model emits one extra symbol to advance the note. It participates in
// normalization and pruning but has no pronunciation in the lyric dictionary.
enum { ADVANCE = sizeof(phones) / sizeof(*phones), TOKENS = ADVANCE + 1, NO_EMISSION = TOKENS,
       LANGUAGES = sizeof(languages) / sizeof(*languages), BEAM_WIDTH = 20, FEATURES = 256 };
_Static_assert(TOKENS == 108 && LANGUAGES == 4, "Expected SV2 output and Flat languages");

typedef struct { int start, end; Segment *segment; } Span;
typedef struct {
    uintptr_t base;
    const Model *model;
    const Span *spans;
    const FloatRow *features;
    int count, language, state_size;
    Vector *input, *output;
} Search;

typedef struct {
    Vector *state;
    int span;
    bool nucleus;
    float score, rank, next[TOKENS];
    unsigned char parent, token;
} Path;

// Keep only the predecessor and token for each surviving path at each step.
// Recurrent states are needed for the two current generations only.
typedef struct History {
    struct History *previous;
    struct { unsigned char parent, token; } steps[BEAM_WIDTH];
} History;

typedef struct {
    union { char local[16]; const char *heap; };
    size_t length, capacity;
} HostString;
_Static_assert(sizeof(HostString) == 32, "Flat phone name");

typedef int (*DetectLanguage)(Analysis *);
typedef HostString *(*PhoneName)(void *, HostString *, int, int);
typedef void (*Resize)(Phones *, int);
typedef void (*FinishLyrics)(AnalysisTask *, Notes *, int);
typedef void (*Dispose)(void *);
typedef Vector **(*NewVector)(void *, Vector **, int, bool, bool);
typedef Vector **(*CopyVector)(Vector *, Vector **);
typedef int (*Rows)(void *);
typedef void (*RunToken)(void **, Vector *, Vector *, Vector *, int, int);

static int language_index(uintptr_t base, const char *language, Analysis *analysis) {
    if (!*language) return ((DetectLanguage)(base + 0x4cd300))(analysis);
    for (int i = 0; i < LANGUAGES; i++)
        if (!_stricmp(language, languages[i])) return i;
    return -1;
}

static Vector *new_vector(const Model *model, int width) {
    void *backend = model->root[9];
    Vector *row = NULL;
    ((NewVector)(*(void ***)backend)[5])(backend, &row, width, true, false);
    return row;
}

static void release_vector(Vector *v) {
    if (v) ((Destroy)v->methods[0])(v, 1);
}

static bool next_scores(const Search *s, Path *path) {
    const Span *span = &s->spans[path->span];
    // SV2 uses the frame at the following boundary, clamped at the last frame.
    memcpy(s->input->data, s->features[span->start].first, FEATURES * sizeof(float));
    memcpy(s->input->data + FEATURES, s->features[span->end].first, FEATURES * sizeof(float));
    ((RunToken)(s->base + 0x4d14b0))(s->model->root, s->output, path->state,
                                      s->input, s->language, path->token);
    // Apply language and syllable constraints after the full softmax.
    bool rest = !span->segment->voiced && path->token == ADVANCE;
    float sum = 0;
    for (int i = 0; i < TOKENS; i++) {
        bool allow = i == ADVANCE ? !rest :
                     (phones[i].languages & (1 << s->language)) &&
                     !(path->nucleus && phones[i].nucleus) && (!rest || phones[i].pause);
        path->next[i] = allow ? s->output->data[i] : 0;
        sum += path->next[i];
    }
    if (!isfinite(sum) || sum <= 0) return false;
    float best = -INFINITY;
    for (int i = 0; i < TOKENS; i++) {
        float value = (float)log((double)(path->next[i] / sum) + 1.e-50);
        path->next[i] = value;
        if (value > best) best = value;
    }
    path->rank = path->score + best;
    return true;
}

static void retain(Path *next, int *count, Path candidate) {
    int pos = 0;
    while (pos < *count && next[pos].rank >= candidate.rank) pos++;
    if (pos == BEAM_WIDTH) {
        release_vector(candidate.state);
        return;
    }
    if (*count == BEAM_WIDTH) release_vector(next[--*count].state);
    memmove(next + pos + 1, next + pos, (*count - pos) * sizeof(Path));
    next[pos] = candidate;
    ++*count;
}

static bool expand(const Search *s, const Path *current, int count, Path *next, int *found, bool *active) {
    for (int i = 0; i < count; i++) {
        const Path *parent = &current[i];
        // Retain proposals within four natural-log units of this path's best continuation.
        float threshold = parent->rank - parent->score - 4.0f;
        for (int id = parent->span < 0 ? ADVANCE : 0; id < TOKENS; id++) {
            if (parent->next[id] <= threshold) continue;
            int span = parent->span + (id == ADVANCE);
            Path path = {.span = span, .parent = (unsigned char)i, .token = (unsigned char)id,
                         .score = parent->score + parent->next[id]};
            if (parent->state)
                ((CopyVector)parent->state->methods[2])(parent->state, &path.state);
            else
                path.state = new_vector(s->model, s->state_size);
            if (!path.state || path.state->width != s->state_size) {
                release_vector(path.state);
                return false;
            }
            if (span == s->count) {
                // SV2 charges the advance but keeps the previous distribution and rank.
                // Freezing this candidate early can drop the last syllable.
                path.token = NO_EMISSION;
                path.span = parent->span;
                path.nucleus = parent->nucleus;
                path.rank = parent->rank;
                memcpy(path.next, parent->next, sizeof(path.next));
            } else {
                *active = true;
                path.nucleus = id != ADVANCE && (parent->nucleus || phones[id].nucleus);
                if (!next_scores(s, &path)) {
                    release_vector(path.state);
                    return false;
                }
            }
            retain(next, found, path);
        }
    }
    return true;
}

// Trace the winning path backwards. Prepend each phone so that the native
// syllable formatter sees the original consonant/vowel order.
static bool assign_phones(const Search *s, const History *history, int span) {
    int index = 0;
    for (const History *h = history; h; h = h->previous) {
        int token = h->steps[index].token;
        index = h->steps[index].parent;
        if (token == NO_EMISSION) continue;
        if (span < 0) return false;
        if (token == ADVANCE) {
            span--;
            continue;
        }
        Phones *dest = &s->spans[span].segment->phones;
        if (dest->count == dest->capacity)
            ((Resize)(s->base + 0x15b70))(dest, ((dest->count + 1) / 2 + dest->count + 9) & ~7);
        HostString name;
        ((PhoneName)(s->base + 0x4d0d70))(s->model->root[10], &name, token, s->language);
        const char *text = sv_flat_from_utf8(name.capacity < sizeof(name.local) ? name.local : name.heap);
        ((Dispose)(s->base + 0x84f0))(&name);
        if (!text) return false;
        memmove(dest->items + 1, dest->items, dest->count * sizeof(*dest->items));
        dest->items[0] = text;
        dest->count++;
    }
    return span == -1;
}

static bool beam_search(const Search *s) {
    Path sets[2][BEAM_WIDTH] = {0};
    Path *current = sets[0], *next = sets[1];
    current[0].span = -1;
    int count = 1;
    History *history = NULL;
    bool active = true, ok = true;
    while (active && ok) {
        int found = 0;
        active = false;
        ok = expand(s, current, count, next, &found, &active) && found > 0;
        for (int i = 0; i < count; i++) release_vector(current[i].state);
        Path *swap = current;
        current = next;
        next = swap;
        count = found;
        if (!ok) break;
        History *step = malloc(sizeof(*step));
        if (!step) {
            ok = false;
            break;
        }
        step->previous = history;
        history = step;
        for (int i = 0; i < count; i++) {
            step->steps[i].parent = current[i].parent;
            step->steps[i].token = current[i].token;
        }
    }
    if (ok) ok = assign_phones(s, history, current[0].span);
    for (int i = 0; i < count; i++) release_vector(current[i].state);
    while (history) {
        History *previous = history->previous;
        free(history);
        history = previous;
    }
    return ok;
}

bool recognize_lyrics(uintptr_t base, const Model *model, AnalysisTask *task, Notes *notes, Analysis *analysis) {
    if (!notes->count || analysis->embeddings.first == analysis->embeddings.last) return true;
    int language = language_index(base, task->language, analysis);
    if (language < 0 || language >= LANGUAGES) return false;
    Span *spans = calloc(notes->count, sizeof(Span));
    if (!spans) return false;
    int frames = (int)(analysis->embeddings.last - analysis->embeddings.first);
    int count = 0, start = 0;
    for (int i = 0; i < notes->count; i++) {
        Segment *segment = &notes->data[i];
        if (segment->frames <= 0 || segment->frames > frames - start) {
            free(spans);
            return false;
        }
        int end = start + segment->frames;
        int boundary = end < frames ? end : frames - 1;
        if (segment->voiced == 2 && count)
            spans[count - 1].end = boundary;
        else
            spans[count++] = (Span){start, boundary, segment};
        start = end;
    }
    void *weights = ((void **)model->root[18])[16];
    Search s = {.base = base, .model = model, .spans = spans, .features = analysis->embeddings.first,
                .count = count, .language = language, .state_size = ((Rows)(*(void ***)weights)[3])(weights),
                .input = new_vector(model, 2 * FEATURES), .output = new_vector(model, TOKENS)};
    bool ok = s.input && s.input->width == 2 * FEATURES && s.output && s.output->width == TOKENS &&
              beam_search(&s);
    release_vector(s.input);
    release_vector(s.output);
    free(spans);
    if (ok) ((FinishLyrics)(base + 0x4cb2b0))(task, notes, language);
    return ok;
}
