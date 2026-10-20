/* The database wire object shared by voice and installed-database reads. */
#ifndef SV_RPC_DATABASE_JSON_H
#define SV_RPC_DATABASE_JSON_H
#include "sv_sdk.h"
#include "sv_bridge_json.h"

static inline yyjson_mut_val* sv_rpc_database_json(yyjson_mut_doc* document,
                                                  const sv_database_desc_t* database) {
    if (!document || !database) return NULL;
    yyjson_mut_val* object = yyjson_mut_obj(document);
    bool ok = object &&
        yyjson_mut_obj_add_strcpy(document, object, "name", database->name) &&
        yyjson_mut_obj_add_strcpy(document, object, "language", database->language) &&
        yyjson_mut_obj_add_strcpy(document, object, "phoneset", database->phoneset) &&
        yyjson_mut_obj_add_strcpy(document, object, "languageOverride", database->language_override) &&
        yyjson_mut_obj_add_strcpy(document, object, "phonesetOverride", database->phoneset_override) &&
        yyjson_mut_obj_add_strcpy(document, object, "backend", database->backend) &&
        yyjson_mut_obj_add_strcpy(document, object, "version", database->version);
    return ok ? object : NULL;
}
#endif
