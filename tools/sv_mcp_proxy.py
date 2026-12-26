# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""SV2 MCP 的 stdio 代理：客户端始终看得到工具，宿主何时启动或重启都不必重连。

MCP 服务端在 Synthesizer V 进程里（http://127.0.0.1:28765/mcp），宿主没开时 HTTP 连接失败，客户端会把整个
服务器标成失败，工具从会话里消失。这个代理作为 stdio 服务器常驻：

- initialize 与 tools/list 先问宿主；宿主不在时用最近一次从宿主取到的清单（本机缓存），再不行用仓库里的
  sv_mcp_snapshot.json。
- tools/call 转发给宿主。宿主不在时返回 isError 结果，说明要先打开 Synthesizer V。
- ping 与通知在本地处理。
- 本机可同时运行多个宿主（类似 adb 管理多台设备）：各宿主在 %LOCALAPPDATA%\\sv2-mcp\\instances 登记端口，
  代理加两个本地工具 sv_instances（列出）与 sv_select_instance（选定本会话的目标）。首次只有一个宿主时自动选中它；
  选中的宿主退出或登记改变后拒绝转发，直到显式重选；有多个而未选时报错并列出它们。
  设了 SVMCP_URL 或 --url 时只连那一个地址，不找实例，也不加这两个工具（离线测试用）。

`python -X utf8 tools/sv_mcp_proxy.py --write-snapshot [--url URL]` 从正在运行的服务端（宿主，或离线测试的假宿主）
重新生成 sv_mcp_snapshot.json。工具或描述变化后要重新生成，离线测试核对它与服务端一致。
仅使用 Python 标准库。
"""

import argparse
import json
import os
import socket
import sys
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    from tools import sv_instances
except ImportError:  # 作为脚本运行时 tools/ 本身在 sys.path 上
    import sv_instances

FIXED_URL = os.environ.get("SVMCP_URL")  # 设了就只连这一个地址
MCP_URL = FIXED_URL or sv_instances.url_of(28765)
SNAPSHOT = Path(__file__).with_name("sv_mcp_snapshot.json")
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "sv2-mcp" / "tools.json"
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26")
PROBE_SECONDS = 3
# 各工具等待宿主回复的上限（秒），比服务端自己的最长等待多留余量。
CALL_SECONDS = {"sv_open_project": 300, "sv_synth_changes": 300, "sv_render": 360, "sv_eval": 1800, "sv_add_audio_track": 180}
DEFAULT_CALL_SECONDS = 180
NOT_RUNNING = ("Synthesizer V Studio 2 Pro with the SV2 MCP DLL is not running ({reason}). Ask the user to open it; "
               "the tools work again as soon as the host is up, without reconnecting.")

SEVERAL = ("Several Synthesizer V hosts are running: {listing}. Call sv_instances, then sv_select_instance with the "
           "pid of the host the user means.")
GONE = ("The selected Synthesizer V host (pid {pid}) has exited or changed identity. Call sv_instances and "
        "sv_select_instance to pick one.")
INSTANCE_INSTRUCTIONS = (
    "\n- A sole host is selected automatically only on first use. With multiple hosts or after the selected host "
    "exits, call sv_instances and then sv_select_instance. owner \"user\" is a host the user opened: use it "
    "for the work the user asks about, but never close it. Run experiments in a separate host started with "
    "tools/host_session.py or tools/probe.py.")
PROXY_TOOLS = [
    {"name": "sv_instances",
     "description": ("List the running Synthesizer V hosts, like adb devices: pid, port, owner (\"user\" = opened by "
                     "the user, \"agent\" = started by a tool such as tools/host_session.py), productVersion, "
                     "project {fileName, modified}, window, and selected (where this session's tool calls go). With "
                     "one host on first use, calls go to it automatically; otherwise use sv_select_instance. "
                     "Read-only."),
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": {"title": "List hosts", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True,
                     "openWorldHint": False}},
    {"name": "sv_select_instance",
     "description": ("Send this session's tool calls to the Synthesizer V host with this pid (from sv_instances), like "
                     "adb -s. After that host exits, select again explicitly. Returns the host's sv_host_info."),
     "inputSchema": {"type": "object", "properties": {"pid": {"type": "integer", "minimum": 1}},
                     "required": ["pid"], "additionalProperties": False},
     "annotations": {"title": "Select host", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": True,
                     "openWorldHint": False}},
]

_write_lock = threading.Lock()
_select_lock = threading.Lock()
_selected: sv_instances.Identity | int | None = None  # 未选 None、已选 Identity、失效后仅留原 pid


def post(message, timeout, url=None):
    """把一条 JSON-RPC 消息发给宿主，返回解析后的回复。连接失败抛 OSError（含 URLError）。"""
    request = urllib.request.Request(url or MCP_URL, data=json.dumps(message).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json",
                                              "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def load_listing():
    """宿主不在时用的清单：本机缓存优先，其次仓库快照。"""
    for path in (CACHE, SNAPSHOT):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return {"serverInfo": {"name": "sv-mcp", "version": "unknown"}, "instructions": "", "tools": []}


def save_cache(listing):
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE.with_suffix(".tmp")
        tmp.write_text(json.dumps(listing, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, CACHE)
    except OSError:
        pass


def fetch_listing(timeout=PROBE_SECONDS, url=None):
    """从宿主取 initialize 与 tools/list，组成 {serverInfo, instructions, tools}。"""
    init = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                 "params": {"protocolVersion": PROTOCOL_VERSIONS[0], "capabilities": {},
                            "clientInfo": {"name": "sv-mcp-proxy", "version": "1"}}}, timeout, url)["result"]
    tools = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, timeout, url)["result"]["tools"]
    return {"serverInfo": init.get("serverInfo", {}), "instructions": init.get("instructions", ""), "tools": tools}


def reason_of(error, url=None):
    if isinstance(error, urllib.error.URLError) and isinstance(error.reason, (ConnectionRefusedError, socket.timeout)):
        return "no answer at " + (url or MCP_URL)
    return str(getattr(error, "reason", error))


def describe(instances):
    return "; ".join(f"pid {item['pid']} (port {item['port']}, owner {item['owner']})" for item in instances)


def selection_snapshot():
    """选择和登记取同一份快照。失效不是初次连接，即使稍后又只剩一个宿主。"""
    global _selected
    with _select_lock:
        live = sv_instances.live_instances()
        if isinstance(_selected, sv_instances.Identity) and not any(map(_selected.matches, live)):
            _selected = _selected.pid
        return _selected, live


MISMATCH = ("The Synthesizer V host registered as pid {pid} on port {port} reports a different identity. Call "
            "sv_instances and ask the user to check which host is open before editing.")


def confirm_target(target, previous):
    """HTTP 探测在锁外进行；回来时不可覆盖并发选择，也不把在途请求改投新目标。"""
    global _selected
    with _select_lock:
        if _selected is not previous and _selected != target:
            raise ValueError("Host selection changed during the request. Check sv_instances before retrying.")
        if not target.matches(sv_instances.find(target.pid)):
            if _selected is None or _selected == target:
                _selected = target.pid
            raise ValueError(GONE.format(pid=target.pid))
        _selected = target


def invalidate(target):
    global _selected
    with _select_lock:
        if _selected is target:
            _selected = target.pid


def resolve_target():
    """本次调用发往哪个宿主。返回 (url, 错误或 None)。"""
    if FIXED_URL:
        return FIXED_URL, None
    selected, live = selection_snapshot()
    if isinstance(selected, int):
        return None, GONE.format(pid=selected) + (" Running: " + describe(live) + "." if live else "")
    if not live:
        return None, NOT_RUNNING.format(reason="no registered host")
    if selected is None and len(live) != 1:
        return None, SEVERAL.format(listing=describe(live))
    try:
        target = selected or sv_instances.Identity.from_entry(live[0])
    except ValueError as error:
        return None, str(error)
    try:
        info = host_info(target.url)
    except (OSError, ValueError, KeyError) as error:
        return None, f"Cannot verify host pid {target.pid}: {reason_of(error, target.url)}. No tool was forwarded."
    if not target.answers(info):
        invalidate(target)
        return None, MISMATCH.format(**target._asdict())
    try:
        confirm_target(target, selected)
    except ValueError as error:
        return None, str(error)
    return target.url, None


def host_info(url):
    reply = post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                  "params": {"name": "sv_host_info", "arguments": {}}}, 10, url)
    result = reply["result"]
    text = result["content"][0]["text"]
    if result.get("isError"):
        raise ValueError(text)
    return json.loads(text)


def list_instances():
    selected, live = selection_snapshot()
    bound = selected if isinstance(selected, sv_instances.Identity) else None

    def describe_one(item):
        entry = {"pid": item["pid"], "port": item["port"], "owner": item["owner"],
                 "selected": bound is not None and bound.matches(item)}
        try:
            info = host_info(item["url"])
            if info.get("pid") != item["pid"] or (entry["selected"] and not bound.answers(info)):
                if entry["selected"]:
                    invalidate(bound)
                    entry["selected"] = False
                raise ValueError(f"port {item['port']} answers as pid {info.get('pid')}, not the registered pid")
            entry.update({key: info.get(key) for key in ("productVersion", "project", "window")})
        except (OSError, ValueError, KeyError) as error:
            entry["error"] = str(getattr(error, "reason", error))
        return entry

    with ThreadPoolExecutor(max_workers=max(1, len(live))) as pool:
        entries = list(pool.map(describe_one, live))
    return {"instances": entries, "selected": next((e["pid"] for e in entries if e["selected"]), None)}


def select_instance(arguments):
    pid = arguments.get("pid")
    if not isinstance(pid, int) or isinstance(pid, bool) or set(arguments) != {"pid"}:
        raise ValueError("Invalid arguments: expected {\"pid\": <integer from sv_instances>}.")
    previous, live = selection_snapshot()
    item = next((item for item in live if item["pid"] == pid), None)
    if not item:
        raise ValueError(f"No running Synthesizer V host has pid {pid}."
                         + (" Running: " + describe(live) + "." if live else " No host is running."))
    target = sv_instances.Identity.from_entry(item)
    info = host_info(target.url)
    if not target.answers(info):
        if previous == target:
            invalidate(previous)
        raise ValueError(f"Port {item['port']} answers for pid {info.get('pid')}, not {pid}; call sv_instances again.")
    confirm_target(target, previous)
    return info


def text_result(value, is_error=False):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def listing_url():
    """取工具清单用的宿主：固定地址，或选定的宿主，或任一在运行的宿主。"""
    if FIXED_URL:
        return FIXED_URL
    selected, live = selection_snapshot()
    if selected is None:
        return live[0]["url"] if live else None
    return selected.url if isinstance(selected, sv_instances.Identity) else None


def handle(message):
    """处理一条客户端消息，返回回复（通知返回 None）。"""
    method, request_id = message.get("method"), message.get("id")
    if "id" not in message:
        return None  # 通知：宿主不需要知道
    params = message.get("params") or {}

    def result(value):
        return {"jsonrpc": "2.0", "id": request_id, "result": value}

    if method == "ping":
        return result({})
    if method in ("initialize", "tools/list"):
        url = listing_url()
        try:
            if not url:
                raise OSError("no host")
            listing = fetch_listing(url=url)
            save_cache(listing)
        except (OSError, ValueError, KeyError):
            listing = load_listing()
        extra_tools = [] if FIXED_URL else PROXY_TOOLS
        if method == "tools/list":
            return result({"tools": listing["tools"] + extra_tools})
        requested = params.get("protocolVersion")
        instructions = listing["instructions"] + ("" if FIXED_URL else INSTANCE_INSTRUCTIONS)
        return result({"protocolVersion": requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                       "capabilities": {"tools": {}}, "serverInfo": listing["serverInfo"],
                       "instructions": instructions})
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if not FIXED_URL and name == "sv_instances":
            return result(text_result(list_instances()))
        if not FIXED_URL and name == "sv_select_instance":
            try:
                return result(text_result(select_instance(arguments)))
            except (OSError, ValueError, KeyError) as error:
                return result(text_result(str(getattr(error, "reason", error)), True))
        url, problem = resolve_target()
        if problem:
            return result(text_result(problem, True))
        timeout = CALL_SECONDS.get(name, DEFAULT_CALL_SECONDS)
        if name == "sv_extract_notes":
            # 服务端默认等 600 秒，可用 timeoutSeconds 改；代理多等 60 秒。
            seconds = arguments.get("timeoutSeconds")
            timeout = (seconds if isinstance(seconds, int) and not isinstance(seconds, bool) else 600) + 60
        try:
            reply = post(message, timeout, url)
        except (socket.timeout, TimeoutError):
            text = (f"No reply from Synthesizer V within {timeout} s. The host may still be working: check with "
                    "sv_host_info, or sv_render action \"status\" for exports, before calling again.")
            return result({"content": [{"type": "text", "text": text}], "isError": True})
        except (OSError, ValueError) as error:
            text = NOT_RUNNING.format(reason=reason_of(error, url))
            return result({"content": [{"type": "text", "text": text}], "isError": True})
        reply["id"] = request_id
        return reply
    url = listing_url()
    try:
        if not url:
            raise OSError("no registered host")
        reply = post(message, DEFAULT_CALL_SECONDS, url)
        reply["id"] = request_id
        return reply
    except (OSError, ValueError) as error:
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32603, "message": NOT_RUNNING.format(reason=reason_of(error))}}


def respond(message):
    try:
        reply = handle(message)
    except Exception as error:  # 代理自身出错也要回复，否则客户端一直等
        reply = {"jsonrpc": "2.0", "id": message.get("id"),
                 "error": {"code": -32603, "message": f"sv-mcp proxy error: {error}"}}
    if reply is not None:
        data = (json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8")
        with _write_lock:
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()


def serve():
    for raw in sys.stdin.buffer:
        line = raw.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except ValueError:
            respond_error = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
            with _write_lock:
                sys.stdout.buffer.write((json.dumps(respond_error) + "\n").encode("utf-8"))
                sys.stdout.buffer.flush()
            continue
        messages = message if isinstance(message, list) else [message]
        for item in messages:
            if isinstance(item, dict):
                # 每条请求一个线程：长调用（导出、打开工程）期间仍能回复 ping 与只读探针。
                threading.Thread(target=respond, args=(item,), daemon=True).start()


def write_snapshot():
    url = listing_url()
    if not url:
        raise SystemExit("no running host; start one or pass --url")
    listing = fetch_listing(timeout=10, url=url)
    SNAPSHOT.write_text(json.dumps(listing, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{SNAPSHOT}: {len(listing['tools'])} tools")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SV2 MCP stdio proxy")
    parser.add_argument("--write-snapshot", action="store_true",
                        help="从正在运行的服务端重新生成 tools/sv_mcp_snapshot.json 后退出")
    parser.add_argument("--url", help=f"服务端地址，默认 {MCP_URL}（也可用环境变量 SVMCP_URL）")
    options = parser.parse_args()
    if options.url:
        FIXED_URL = MCP_URL = options.url
    if options.write_snapshot:
        write_snapshot()
    else:
        serve()
