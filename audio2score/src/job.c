#include "job.h"
#include "sv_flat.h"
#include "sv_lua.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

typedef struct { void *object, *control; } Shared;
typedef struct { const char *key; void **methods; uint64_t value; } Property;
typedef struct { uint8_t reserved[24]; Property *properties; int capacity, count; } TreeNode;
typedef struct { TreeNode *node; void *listeners[3]; } Tree;

typedef void *(*GetApp)(void);
typedef Tree *(*GetOptions)(void *, Tree *);
typedef bool (*ToBool)(const uint64_t *);
typedef void (*Release)(void *);
typedef const char **(*ResolvePath)(void *, const char **);
typedef double *(*AudioRange)(void *, double *);
typedef AnalysisTask **(*CreateTask)(AnalysisTask **, const char **, double *, const Settings *);
typedef Shared *(*CreateJob)(Shared *, AnalysisTask **, bool);
typedef void (*StartJob)(void *, void *);
// The pinned Flat writer reads only the project and destination fields of its first
// argument. Give it a private view so a new track never changes the editor selection.
typedef struct {
    uint8_t reserved[0x2648];
    void *project;
    uint8_t *track;
} WriteTarget;
_Static_assert(offsetof(WriteTarget, track) == 0x2650, "Flat extraction destination");
typedef void (*InsertNotes)(WriteTarget *, void *, Notes *, FloatRow *);
typedef void *(*AllocateTrack)(size_t);
typedef uint8_t *(*ConstructTrack)(void *, void *);
typedef void (*AppendTrack)(void *, uint8_t **, int, bool);
typedef void (*NativeSubmit)(Confirmation *, Settings *);

static uintptr_t engine;
static Decode decode_clip;
static void *task_methods[5];
static void *retry_methods[5];

void request_native_retry(AnalysisTask *task) {
    // A worker can fail while other windows are still running. Mark only this
    // task and let later windows finish natively. Both tables live until exit.
    InterlockedCompareExchangePointer((void *volatile *)&task->methods,
                                      retry_methods + 1, task_methods + 1);
}

static bool multithreaded(void) {
    // Read the same AudioAnalysis property as the menu (default enabled).
    Tree tree = {0};
    ((GetOptions)(engine + 0x407580))(((GetApp)(engine + 0xa390))(), &tree);
    bool enabled = true;
    if (tree.node) {
        for (int i = 0; i < tree.node->count; i++) {
            const Property *p = &tree.node->properties[i];
            if (!strcmp(p->key, "multiThread")) {
                enabled = ((ToBool)p->methods[6])(&p->value);
                break;
            }
        }
    }
    ((Release)(engine + 0x7fc4d0))(&tree);
    return enabled;
}

// The native dialog goes away before the worker finishes. Hold the selection by
// value, just like Flat, and keep one undo transaction for all selected clips.
typedef struct {
    LONG owners;
    void *document, *project;
    Settings settings;
    bool started;
    int next, count;
    void *clips[];
} Selection;

typedef struct {
    void **methods;
    Selection *selection;
    void *clip;
} Completion;

static void release_selection(Selection *selection) {
    if (InterlockedDecrement(&selection->owners) == 0) {
        sv_flat_release(selection->settings.language);
        free(selection);
    }
}

static Completion *copy_completion(const Completion *from, Completion *to) {
    *to = *from;
    InterlockedIncrement(&to->selection->owners);
    return to;
}

static void destroy_completion(Completion *completion, bool allocated) {
    // The 24-byte functor is always inline in Flat's 56-byte small-object buffer.
    (void)allocated;
    release_selection(completion->selection);
}

static uint8_t *output_track(void *project) {
    // SV2 reuses a blank lead once. Never merge into a track that has notes,
    // an extra group (including an empty one) or an instrumental reference.
    void **tracks;
    int count;
    if (!sv_flat_tracks(&tracks, &count)) return NULL;
    if (count > 0) {
        uint8_t *lead = tracks[0];
        if (sv_flat_group_count(lead) == 1 && !lead[0x269]) {
            const uint8_t *group = *(const uint8_t **)(lead + 0x228 + 0x90);
            if (group && sv_host_readable(group, 0x90) && !*(const int *)(group + 0x8c))
                return lead;
        }
    }
    // Same ctor and ownership transfer as Track > Add Track (command 0x4004).
    // The selection already owns the undo record.
    void *storage = ((AllocateTrack)(engine + 0x387340))(0x4f8);
    if (!storage) return NULL;
    uint8_t *track = ((ConstructTrack)(engine + 0x53f780))(storage, project);
    uint8_t *owned = track;
    ((AppendTrack)(engine + 0x521e10))(project, &owned, -1, true);
    return track;
}

// Flat records AddGroup before filling it, then inserts notes with undo disabled.
// Refresh only this insertion's still-empty redo copy. The action stores a retained
// reference to the group's UUID, and Flat's own copy routine preserves automation.
static bool save_completed_group(const Selection *selection, int added_at) {
    const uint8_t *doc = selection->document;
    const PointerArray *history = (const PointerArray *)(doc + 0x98);
    int position = *(const int *)(doc + 0xcc);
    const PointerArray *groups = (const PointerArray *)((const uint8_t *)selection->project + 0x98);
    if (position < 1 || position > history->count || added_at < 0 || groups->count != added_at + 1)
        return false;
    const uint8_t *group = groups->items[added_at];
    const PointerArray *actions = history->items[position - 1];
    if (!actions || !group || *(const uintptr_t *)group != engine + 0xb16b00) return false;
    const char *id = *(const char *const *)(group + 56);
    for (int i = actions->count - 1; i >= 0; --i) {
        uint8_t *action = actions->items[i];
        if (!action || *(uintptr_t *)action != engine + 0xb16038 || action[76] ||
            *(int *)(action + 72) != added_at || *(const char **)(action + 480) != id) continue;
        uint8_t *copy = action + 80;
        if (*(uintptr_t *)copy != engine + 0xb16b00 || *(int *)(copy + 0x8c)) return false;
        typedef void *(*CopyGroup)(void *, const void *);
        ((CopyGroup)(engine + 0x539c60))(copy, group);
        return true;
    }
    return false;
}

static bool start_clip(Selection *selection, uint8_t *clip, bool native);
static bool start_next(Selection *selection);

static void finish_clip(Completion *completion, Analysis *analysis, AnalysisTask *task) {
    Selection *selection = completion->selection;
    if (!analysis || !task || selection->document != sv_flat_document() ||
        selection->project != sv_flat_project()) return;
    Notes notes = {0};
    if ((uintptr_t)task->methods == engine + 0xb11a60) {
        ((Decode)(engine + 0x4ce3b0))(task, &notes, analysis);
    } else if (task->methods != task_methods + 1 && task->methods != retry_methods + 1) {
        return;
    } else if (task->methods == retry_methods + 1 || !decode_clip(task, &notes, analysis)) {
        // A mixed clip cannot be decoded by either lyric model. Retry the original
        // audio once before opening an undo record or writing any notes.
        ((ReleaseNotes)(engine + 0x1a9d0))(&notes);
        if (!start_clip(selection, completion->clip, true)) start_next(selection);
        return;
    }
    if (!selection->started) {
        selection->started = true;
        void **methods = *(void ***)selection->project;
        ((Release)methods[8])(selection->project);
    }
    WriteTarget target = {.project = selection->project, .track = output_track(selection->project)};
    if (target.track) {
        int added_at = *(const int *)((const uint8_t *)selection->project + 0xa4);
        ((InsertNotes)(engine + 0x3f0b90))(&target, completion->clip, &notes, &analysis->midi);
        if (!save_completed_group(selection, added_at))
            OutputDebugStringA("Audio2score: could not identify the new group in the undo record.");
    } else
        OutputDebugStringA("Audio2score: cannot create a destination track.");
    ((ReleaseNotes)(engine + 0x1a9d0))(&notes);
    start_next(selection);
}

static void *completion_methods[] = {
    (void *)copy_completion, (void *)copy_completion, (void *)finish_clip,
    NULL, (void *)destroy_completion, NULL
};

static AnalysisTask *make_task(void *clip, const Settings *settings) {
    const char *path = NULL;
    ((ResolvePath)(engine + 0x53ec60))(clip, &path);
    AnalysisTask *task = NULL;
    double range[2] = {0};
    ((AudioRange)(engine + 0x53eb20))(clip, range);
    if (path && *path && isfinite(range[0]) && isfinite(range[1]) && range[1] > range[0])
        ((CreateTask)(engine + 0x1d2c0))(&task, &path, range, settings);
    sv_flat_release(path);
    if (!task) return NULL;
    if ((uintptr_t)task->methods != engine + 0xb11a60 || !task->reader) {
        ((Destroy)task->methods[0])(task, 1);
        return NULL;
    }
    return task;
}

static bool start_clip(Selection *selection, uint8_t *clip, bool native) {
    if (!clip[65]) return false;
    AnalysisTask *task = make_task(clip, &selection->settings);
    if (!task) return false;
    if (!native) task->methods = task_methods + 1;
    Shared job = {0};
    ((CreateJob)(engine + 0x18860))(&job, &task, multithreaded());
    // StartJob consumes the std::function, including our initial inline reference.
    typedef struct { Completion callback; void *padding[4]; Completion *target; } Function;
    Function fn = {
        .callback = {completion_methods, selection, clip}, .target = &fn.callback
    };
    _Static_assert(offsetof(Function, target) == 56, "Flat job completion");
    InterlockedIncrement(&selection->owners);
    ((StartJob)(engine + 0x18970))(job.object, &fn);
    ((Release)(engine + 0x14bf0))(job.control);
    return true;
}

static bool start_next(Selection *selection) {
    while (selection->next < selection->count) {
        uint8_t *clip = selection->clips[selection->next++];
        if (start_clip(selection, clip, false)) return true;
    }
    return false;
}

void submit_selection(Confirmation *confirmation, Settings *settings) {
    const PointerArray *clips = confirmation->selection;
    void *project = sv_flat_project();
    bool submitted = false;
    if (project && sv_flat_document() == confirmation->document && clips && clips->count > 0 &&
        clips->count <= clips->capacity && sv_host_readable(clips->items, clips->count * sizeof(void *))) {
        size_t size = (size_t)clips->count * sizeof(void *);
        Selection *selection = calloc(1, sizeof(*selection) + size);
        if (selection) {
            selection->owners = 1;
            selection->settings = *settings;
            selection->settings.language = sv_flat_from_utf8(settings->language);
            selection->document = confirmation->document;
            selection->project = project;
            selection->count = clips->count;
            memcpy(selection->clips, clips->items, size);
            if (selection->settings.language) submitted = start_next(selection);
            release_selection(selection);
        }
    }
    if (!submitted) ((NativeSubmit)(engine + 0x3e9e00))(confirmation, settings);
}

bool prepare_worker(uintptr_t base, Worker worker) {
    void **original = (void **)(base + 0xb11a60);
    if ((uintptr_t)original[0] != base + 0x71e50 || (uintptr_t)original[1] != base + 0x4d4560 ||
        (uintptr_t)original[2] != base + 0x4c8ed0 || (uintptr_t)original[3] != base + 0x6dd30)
        return false;
    engine = base;
    decode_clip = worker.decode;
    memcpy(task_methods, original - 1, sizeof(task_methods));
    memcpy(retry_methods, original - 1, sizeof(retry_methods));
    task_methods[3] = (void *)worker.analyze;
    return true;
}
