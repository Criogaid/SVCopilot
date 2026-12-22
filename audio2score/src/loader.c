#include "loader.h"
#include <windows.h>
#include <bcrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include "model_layout.h"

typedef unsigned char Byte;
typedef struct { void *slots[11]; } Registry;
typedef void (*InitRegistry)(Registry *, void *);
typedef void (*RegisterCommon)(Registry *);
typedef void (*RegisterComponent)(Registry *, const uint64_t *, void **);
typedef void ***(*LoadGraph)(Registry *, void ***, const Byte *, int);
typedef void (*DestroyRegistry)(Registry *);

static bool digest_matches(Byte *bytes, ULONG size, const Byte expected[32]) {
    BCRYPT_ALG_HANDLE algorithm = NULL;
    BCRYPT_HASH_HANDLE hash = NULL;
    Byte digest[32];
    bool ok = BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_SHA256_ALGORITHM, NULL, 0) >= 0
           && BCryptCreateHash(algorithm, &hash, NULL, 0, NULL, 0, 0) >= 0
           && BCryptHashData(hash, bytes, size, 0) >= 0
           && BCryptFinishHash(hash, digest, sizeof(digest), 0) >= 0
           && !memcmp(expected, digest, sizeof(digest));
    if (hash) BCryptDestroyHash(hash);
    if (algorithm) BCryptCloseAlgorithmProvider(algorithm, 0);
    return ok;
}

static Byte *read_checked(const wchar_t *path, size_t size, const Byte expected[32]) {
    FILE *file = _wfopen(path, L"rb");
    if (!file) return NULL;
    Byte *bytes = malloc(size);
    bool ok = bytes && fread(bytes, 1, size, file) == size && fgetc(file) == EOF && !ferror(file);
    fclose(file);
    if (ok && digest_matches(bytes, (ULONG)size, expected)) return bytes;
    free(bytes);
    return NULL;
}

static Byte *assemble(const Byte *original, const Byte *updated, Upgrade *upgrade) {
    Byte *graph = malloc(GRAPH_BYTES);
    if (!graph) return NULL;
    // Only verified files reach this point. The build generates the same layout as the probe.
    memcpy(graph, original, PREFIX_BYTES);
    Byte *dest = graph + PREFIX_BYTES;
    for (size_t i = 0; i < sizeof(blocks) / sizeof(*blocks); i++) {
        memcpy(dest, original + blocks[i].descriptor, 16);
        memcpy(dest + 16, updated + blocks[i].payload, blocks[i].length);
        dest += 16 + blocks[i].length;
    }
    memcpy(upgrade->filters, updated + FILTER_OFFSET, sizeof(upgrade->filters));
    return graph;
}

static bool register_audio(uintptr_t base, Registry *registry) {
    // Flat's audio2score constructor registers four extra factories after the generic layers.
    // Borrow their exact identifiers from this build. The final store in the second group
    // uses a longer displacement, so the last immediate is three bytes further along.
    static const struct { unsigned first, stride, factory; } groups[] = {
        {0x4cdb85, 14, 0xb11ba8}, {0x4cdc6d, 14, 0xb11b70},
        {0x4cdd5b, 17, 0xb11c08}, {0x4cde6a, 17, 0xb11b10}
    };
    for (int i = 0; i < 4; i++) {
        uint64_t ids[12];
        for (int j = 0; j < 12; j++) {
            const Byte *instruction = (const Byte *)(base + groups[i].first + j * groups[i].stride);
            if (i == 1 && j == 11) instruction += 3;
            if (instruction[0] != 0x48 || instruction[1] != 0xb8) return false;
            memcpy(&ids[j], instruction + 2, sizeof(ids[j]));
        }
        void *factory[8] = {(void *)(base + groups[i].factory), ((void **)registry->slots[2])[1]};
        factory[7] = factory;
        ((RegisterComponent)(base + 0x1d2200))(registry, ids, factory);
    }
    return true;
}

static bool build_graph(uintptr_t base, Model *model, const Byte *bytes) {
    Service *service = ((GetService)(base + 0x06dd70))();
    Model *native = service ? service->model : NULL;
    if (!native || !native->root || !native->registry || !native->engine ||
        (uintptr_t)native->root[0] != base + 0xb11b48) return false;

    Registry registry = {0};
    ((InitRegistry)(base + 0x1ceb90))(&registry, native->registry);
    ((RegisterCommon)(base + 0x1c21a0))(&registry);
    void **root = NULL;
    if (register_audio(base, &registry))
        ((LoadGraph)(base + 0x1d1120))(&registry, &root, bytes, GRAPH_BYTES);
    ((DestroyRegistry)(base + 0x1d10e0))(&registry);
    if (!root) return false;
    if ((uintptr_t)root[0] != base + 0xb11b48) {
        ((Destroy)(*(void ***)root)[0])(root, 1);
        return false;
    }
    model->engine = native->engine;
    model->root = root;
    return true;
}

const char *load_upgrade(uintptr_t base, Upgrade *upgrade) {
    wchar_t path[MAX_PATH];
    DWORD len = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (!len || len >= MAX_PATH) return "Cannot locate the Flat engine.";
    Byte *image = read_checked(path, ENGINE_BYTES, engine_digest);
    if (!image) return "Unsupported Flat engine file. Audio analysis remains native.";
    free(image);

    wchar_t *slash = wcsrchr(path, L'\\');
    if (!slash) return "Cannot locate the Flat model directory.";
    slash[1] = 0;
    if (wcscat_s(path, MAX_PATH, L"audio2score.dnni")) return "Flat model path is too long.";
    Byte *original = read_checked(path, ORIGINAL_BYTES, original_digest);
    if (!original) return "Missing or unsupported Flat audio2score.dnni. Audio analysis remains native.";
    len = GetEnvironmentVariableW(L"ProgramFiles", path, MAX_PATH);
    Byte *updated = NULL;
    if (len && len < MAX_PATH && !wcscat_s(path, MAX_PATH, L"\\Synthesizer V Studio 2 Pro\\audio2score.dnni"))
        updated = read_checked(path, UPDATED_BYTES, updated_digest);
    Byte *graph = updated ? assemble(original, updated, upgrade) : NULL;
    free(original);
    if (!updated) return "Missing or unsupported SV2 audio2score.dnni. Audio analysis remains native.";
    free(updated);
    if (!graph) return "Out of memory loading audio2score.";
    bool ok = build_graph(base, &upgrade->graph, graph);
    free(graph);
    return ok ? NULL : "Flat could not load the SV2 graph. Audio analysis remains native.";
}

void release_upgrade(Upgrade *upgrade) {
    void **root = upgrade->graph.root;
    if (root) ((Destroy)(*(void ***)root)[0])(root, 1);
    upgrade->graph.root = NULL;
}
