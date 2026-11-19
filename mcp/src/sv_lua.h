/** 在宿主自带的 Lua 脚本引擎里执行源码。宿主地址只出现在 sv_lua.c。 */
#ifndef SV_LUA_H
#define SV_LUA_H

#include <stdbool.h>

/**
 * text 由 malloc 分配，调用者释放。ok 为真时是结果的 JSON 文本，否则是错误信息。
 * executed 为假表示源码确定没有交给宿主执行（版本未核对、没有工程窗口等）；为真而 ok 为假时，
 * 源码可能已经执行了一部分。
 */
typedef struct {
    char* text;
    bool ok;
    bool executed;
} SvLuaResult;

/**
 * 新建一个宿主 Lua 脚本环境，执行 source（UTF-8，以 NUL 结尾），然后销毁环境。
 * 必须在宿主界面线程调用。源码里可以使用官方 `SV` API，`return` 的值作为结果。
 * 宿主不是已核对过的版本、或没有打开的工程窗口时不执行，返回错误。
 * 环境在返回前销毁，所以源码不能依赖 SV:setTimeout 等事后回调。
 */
SvLuaResult sv_lua_run(const char* source);

#endif
