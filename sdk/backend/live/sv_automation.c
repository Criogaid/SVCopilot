/* Read-only Automation getters through the official method closures.
 * RV build131585: curve-sdk-v2/static, curve-sdk-v1/ownership-v1.
 * Native results are decoded and released on the GUI thread.
 * LIVE sdk-live-v1: all351 sample curves/84 points via actual DLL exports;
 * boundary-v2: 600 mouthOpening points, no bridge element/byte cap.
 * RV curve-load-v1: serialized mainGroup points can be moved/removed by
 * host reader normalization before this getter. Same raw curve had600
 * points after deserialization, then0 after140C33C60/140BE3B60. Empty
 * library pitchDelta retains4 points. Return the current host state; do
 * not reconstruct missing file points here.
 * RV automation-overlay-v1/live-v3: core selected-point staging, partial2
 * and all4 sample keys, +16blick/zero value delta. Actual C reads/owned
 * native results/releases run on GUI. Official getAllPoints returns empty
 * when the base tree is empty, even with selected points: all-selected
 * counts4/0/0/4 before/staged/shifted/committed. Preserve that behavior;
 * never synthesize hidden points. Full GUI drag/controller and arbitrary
 * overlay/boundary states remain unverified; no public setter proof.
 * RV automation-ranges-v1/live-v1/replay-v1(1732):16 additional actual
 * exported C full-point snapshots (all7 nonempty sample curves/84 source
 * points plus one empty main curve) stay exact while the independent
 * diagnostic invokes official getPoints for13 ranges each.208 native and
 *104 bridge ranges match inclusive file subsets/end=max(begin,end).
 * Public C readers still use getAllPoints; no new public ranged getter or
 * selected-overlay/arbitrary-input support is inferred from these reads. */
#include "sv_internal.h"
#include "sv_thunk_tables.h"
#include "sv_caller_text.h"
#include <stdlib.h>
#include <string.h>
#include "../../core/sv_automation_contract.h"

typedef enum { READ_TYPE, READ_COUNT, READ_POINT } AutomationOperation;
typedef struct {
    sv_automation_t* curve;
    AutomationOperation operation;
    int index, count;
    char* text;
    sv_auto_point_t point;
    sv_error_t status;
} AutomationRead;

/* SDK-owned UTF-8 survives native result cleanup. FLS frees the caller's
 * last copy on thread/fiber exit; a successful later call replaces it.
 * RV note-text-v1: shared private owner with independent Note text slots;
 * test_automation_reads retains6/6 cleanup and thread isolation coverage. */
static SvCallerText s_type_text = SV_CALLER_TEXT_INIT;

/* Borrowed view of a live owned ARRAY. No bridge wire-size limit applies to
 * public SDK reads. The owner must remain alive until decoding finishes. */
static bool automation_array(const SvThunkVar* value, const SvThunkVar** elements, int* count) {
    if (value->tag != SV_THUNK_TAG_ARRAY ||
        !sv_memory_readable((void*)value->value, SV_ARRAY_ACCESS_BYTES)) return false;
    const uintptr_t data = *(const uintptr_t*)(value->value + SV_ARRAY_FIELD_ELEMENTS);
    const int32_t size = *(const int32_t*)(value->value + SV_ARRAY_FIELD_COUNT);
    if (size < 0 || (size && !sv_memory_readable((void*)data, (size_t)size * sizeof(SvThunkVar)))) return false;
    *elements = (const SvThunkVar*)data;
    *count = size;
    return true;
}

/* RV automation-setters-v1/static-v1..v3, definitions-live-v1: ordinary
 * owned DynamicObject range ARRAY has two DOUBLE values. Borrow fields only
 * until result cleanup; no native definition ctor with a borrowed suffix.
 * GUI setter calls this before creating an undo boundary. LIVE live-v1 /
 * sdk-replay-v1 tests original double just outside mouth bounds,NaN/Inf,
 * tested mouth/loudness endpoints and pitch upper; not all11 type domains.
 * Malformed results/cleanup errors are production-code isolated tests. */
sv_error_t host_automation_validate_value(sv_automation_t* curve, double value) {
    if (!isfinite(value)) return SV_ERR_INVALID_ARG;
    const SvThunkTableEntry* entry = NULL;
    for (int i = 0; i < sv_thunk_table_count; i++)
        if (!strcmp(sv_thunk_tables[i].name, "Automation.getDefinition")) { entry = &sv_thunk_tables[i]; break; }
    if (!sv_thunk_arity_is_exact(entry, 0)) return SV_ERR_UNSUPPORTED;
    SvThunkVar self = {0}, result = {0};
    sv_error_t status = sv_thunk_wrap_object(&self, curve);
    if (status != SV_OK) return status;
    status = sv_thunk_invoke((void*)entry->table, &self, NULL, 0, &result);
    if (status == SV_OK) {
        status = SV_ERR_INTERNAL;
        if (result.tag == SV_THUNK_TAG_OBJECT && sv_memory_readable((void*)result.value, SV_WRAPPER_ACCESS_BYTES)) {
            const SvThunkRawWrapper* object = (const SvThunkRawWrapper*)result.value;
            if (object->vt == SV_VA_WRAPPER_VT && object->count >= 0 && object->capacity >= object->count &&
                (!object->count || sv_memory_readable((void*)object->entries, (size_t)object->count * sizeof(SvThunkEntry)))) {
                const SvThunkEntry* entries = (const SvThunkEntry*)object->entries;
                int found = 0;
                for (int i = 0; i < object->count; i++) {
                    if (!entries[i].id) { status = SV_ERR_INTERNAL; break; }
                    if (strcmp((const char*)entries[i].id, "range")) continue;
                    if (++found != 1) { status = SV_ERR_INTERNAL; break; }
                    SvThunkVar range = {entries[i].tag, entries[i].value};
                    const SvThunkVar* bounds; int count;
                    if (automation_array(&range, &bounds, &count) && count == 2 &&
                        bounds[0].tag == SV_THUNK_TAG_DOUBLE && bounds[1].tag == SV_THUNK_TAG_DOUBLE) {
                        double lower, upper;
                        memcpy(&lower, &bounds[0].value, sizeof(lower));
                        memcpy(&upper, &bounds[1].value, sizeof(upper));
                        status = sv_automation_value_validate(value, lower, upper);
                    }
                }
            }
        }
    }
    sv_error_t cleanup = sv_thunk_native_release(&result);
    return status == SV_OK ? cleanup : status;
}

static void automation_read_main(void* parameter) {
    AutomationRead* call = (AutomationRead*)parameter;
    if (!sv_is_host_object(call->curve, sizeof(uintptr_t))) { call->status = SV_ERR_INVALID_ARG; return; }
    /* RV STATIC curve-sdk-v2: exactly the official raw-object cast inputs;
     * reject wrong types before the invoker's observer/error branch. */
    void* curve = ((SvHostDynamicCastFn)SV_VA_DYNAMIC_CAST)(call->curve, 0, (void*)SV_TD_NESTED_OBJECT,
                                   (void*)SV_TD_AUTOMATION, 0);
    if (!curve) {
        call->status = SV_ERR_INVALID_ARG; return;
    }
    const char* method = call->operation == READ_TYPE ? "Automation.getType" : "Automation.getAllPoints";
    const SvThunkTableEntry* entry = NULL;
    for (int i = 0; i < sv_thunk_table_count; i++)
        if (!strcmp(sv_thunk_tables[i].name, method)) { entry = &sv_thunk_tables[i]; break; }
    if (!sv_thunk_arity_is_exact(entry, 0)) { call->status = SV_ERR_UNSUPPORTED; return; }
    if (!sv_session_env()) {
        call->status = sv_session_begin();
        if (call->status != SV_OK) return;
    }
    void* env = sv_session_env();
    if (!sv_memory_readable(env, SV_ENV_FIELD_DOCUMENT + sizeof(uintptr_t))) {
        call->status = SV_ERR_NOT_READY; return;
    }
    if (!*(void**)((uintptr_t)env + SV_ENV_FIELD_DOCUMENT)) {
        call->status = sv_session_wire();
        if (call->status != SV_OK) return;
    }
    /* Like bridge getters, reuse/cache the script environment, without eval,
     * finish, undo records or native model writes. Explicit sessions stay open. */
    SvThunkVar self = {0}, result = {0};
    call->status = sv_thunk_wrap_object(&self, curve);
    if (call->status != SV_OK) return;
    call->status = sv_thunk_invoke((void*)entry->table, &self, NULL, 0, &result);
    if (call->status == SV_OK) {
        call->status = SV_ERR_INTERNAL;
        if (call->operation == READ_TYPE) {
            if (result.tag == SV_THUNK_TAG_STRING && result.value) {
                const char* source = (const char*)result.value;
                size_t bytes = strlen(source) + 1;
                call->text = (char*)malloc(bytes);
                if (call->text) { memcpy(call->text, source, bytes); call->status = SV_OK; }
            }
        } else {
            const SvThunkVar* points;
            if (automation_array(&result, &points, &call->count)) {
                if (call->operation == READ_COUNT) call->status = SV_OK;
                else if (call->index >= call->count) call->status = SV_ERR_OUT_OF_RANGE;
                else {
                    const SvThunkVar* pair;
                    int count;
                    /* RV STATIC curve-sdk-v2/static/getAllPoints_body: pair
                     * [INT64 blick, DOUBLE(float control-point value)]. */
                    if (automation_array(&points[call->index], &pair, &count) && count == 2 &&
                        pair[0].tag == SV_THUNK_TAG_INT64 && pair[1].tag == SV_THUNK_TAG_DOUBLE) {
                        call->point.blick = (int64_t)pair[0].value;
                        memcpy(&call->point.value, &pair[1].value, sizeof(double));
                        call->status = SV_OK;
                    }
                }
            }
        }
    }
    /* Only the owned result, never synthetic self or borrowed pair elements. */
    sv_error_t cleanup = sv_thunk_native_release(&result);
    if (call->status == SV_OK) call->status = cleanup;
}

const char* sv_automation_get_type(sv_automation_t* curve) {
    if (!curve) return "";
    AutomationRead call = {.curve = curve, .operation = READ_TYPE, .status = SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(automation_read_main, &call) || call.status != SV_OK) {
        free(call.text); return "";
    }
    return sv_caller_text_adopt(&s_type_text, call.text);
}

int sv_automation_get_points_count(sv_automation_t* curve) {
    if (!curve) return 0;
    AutomationRead call = {.curve = curve, .operation = READ_COUNT, .status = SV_ERR_NOT_READY};
    return sv_run_on_main_thread(automation_read_main, &call) && call.status == SV_OK ? call.count : 0;
}

sv_error_t sv_automation_get_point(sv_automation_t* curve, int index, sv_auto_point_t* point) {
    if (!curve || !point || index < 0) return SV_ERR_INVALID_ARG;
    AutomationRead call = {.curve = curve, .operation = READ_POINT, .index = index, .status = SV_ERR_NOT_READY};
    if (!sv_run_on_main_thread(automation_read_main, &call)) return SV_ERR_NOT_READY;
    if (call.status == SV_OK) *point = call.point;
    return call.status;
}
