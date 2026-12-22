"""SV1 MCP 的 stdio 代理，宿主未启动时也能初始化并列出工具。

`python -B -X utf8 tools/sv_mcp_proxy.py --write-snapshot [--url URL]` 从运行中的宿主更新工具快照。
用 --url 或 SVMCP_URL 指定固定地址时，直接连接该地址，不使用实例发现。
"""

# Ported from SV2 commits 9143d790 and 472c995d (master at 69e78730).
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
from tempfile import NamedTemporaryFile

from typing import Iterable, Literal, Mapping, NamedTuple, TypedDict

if not __package__:  # Direct script entry point.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import sv_instances


class _Options(argparse.Namespace):
    def __init__(self) -> None:
        super().__init__()
        self.url: str | None = None
        self.write_snapshot = False


def _parse_options(default_url: str) -> _Options:
    parser = argparse.ArgumentParser(description="SV1 MCP stdio proxy")
    parser.add_argument("--write-snapshot", action="store_true",
                        help="从正在运行的服务端重新生成 tools/sv_mcp_snapshot.json 后退出")
    parser.add_argument("--url", help=f"服务端地址，默认 {default_url}（也可用环境变量 SVMCP_URL）")
    return parser.parse_args(namespace=_Options())


_env_url = os.environ.get("SVMCP_URL")
_default_url = sv_instances.url_of(28761)
_options = _parse_options(_env_url or _default_url) if __name__ == "__main__" else None
FIXED_URL = (_options.url if _options else None) or _env_url
MCP_URL = FIXED_URL or _default_url
SNAPSHOT = Path(__file__).with_name("sv_mcp_snapshot.json")
CACHE = sv_instances.INSTANCE_DIR.parent / "tools.json"
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26")
PROBE_SECONDS = 3
CALL_SECONDS = {"sv_open_project": 420, "sv_render": 420, "sv_eval": 1800, "sv_add_audio_track": 180}
DEFAULT_CALL_SECONDS = 180
NOT_RUNNING = ("Synthesizer V Studio Pro with the SV1 MCP DLL is not reachable ({reason}). Open the host if it is "
               "closed. The proxy stays connected to the client.")
SEVERAL = ("Several Synthesizer V hosts are running: {listing}. Call sv_instances, then sv_select_instance with the "
           "pid of the host the user means.")
GONE = ("The selected Synthesizer V host (pid {pid}) is no longer available. Call sv_instances and "
        "sv_select_instance to pick a host.")
MISMATCH = ("Could not verify the Synthesizer V host registered as pid {pid} on port {port}. "
            "Call sv_instances to check the host and retry when it is ready.")
PID_MISMATCH = ("The Synthesizer V endpoint no longer belongs to the selected host (pid {pid}). "
                "Call sv_instances and sv_select_instance to select the target again.")
INSTANCE_INSTRUCTIONS = (
    "\n- A single Synthesizer V host is selected automatically on the first tool call. With several hosts or after "
    "losing the target, use sv_instances and sv_select_instance to choose a host. owner \"user\" means a host the "
    "user opened. Use it for the requested work and leave it open. Run experiments in a separate host started with "
    "tools/host_session.py or tools/probe.py.")

JsonObject = dict[str, object]


class ToolListing(TypedDict):
    serverInfo: JsonObject
    instructions: str
    tools: list[JsonObject]


class TextContent(TypedDict):
    type: Literal["text"]
    text: str


class ToolCallResult(TypedDict):
    content: list[TextContent]
    isError: bool


class Target(NamedTuple):
    url: str
    pid: int | None


PROXY_TOOLS: list[JsonObject] = [
    {"name": "sv_instances",
     "description": ("List registered Synthesizer V hosts with pid, port, owner (\"user\" or \"agent\"), "
                     "productVersion, project {fileName, modified}, window and selected. If the host is still "
                     "starting, the entry may include an error."),
     "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
     "annotations": {"title": "List hosts", "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True,
                     "openWorldHint": False}},
    {"name": "sv_select_instance",
     "description": ("Send this session's tool calls to the Synthesizer V host with this pid from sv_instances. "
                     "Returns its sv_host_info. Choose again to switch hosts or replace a lost target."),
     "inputSchema": {"type": "object", "properties": {"pid": {"type": "integer", "minimum": 1}},
                     "required": ["pid"], "additionalProperties": False},
     "annotations": {"title": "Select host", "readOnlyHint": False, "destructiveHint": False, "idempotentHint": True,
                     "openWorldHint": False}},
]

_write_lock = threading.Lock()
_select_lock = threading.Lock()
InstanceIdentity = tuple[int, int, int | float | None, str | None]
_selected: InstanceIdentity | None = None  # Kept even when the target disappears.


def json_object(value: object) -> JsonObject:
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    entries: Iterable[tuple[object, object]] = value.items()
    result: JsonObject = {}
    for key, item in entries:
        if not isinstance(key, str):
            raise ValueError("Expected string keys in a JSON object.")
        result[key] = item
    return result


def json_array(value: object) -> list[object]:
    if not isinstance(value, list):
        raise ValueError("Expected a JSON array.")
    return value


def post(message: Mapping[str, object], timeout: int, url: str | None = None, *,
         expected_pid: int | None = None) -> JsonObject:
    """发出一条 JSON-RPC POST，并解析宿主回复。"""
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if expected_pid is not None:
        headers["X-SV1-Pid"] = str(expected_pid)
    request = urllib.request.Request(url or MCP_URL, data=json.dumps(dict(message)).encode("utf-8"), method="POST",
                                     headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            reply: object = json.loads(response.read())
    except urllib.error.HTTPError as error:
        error.close()
        raise
    return json_object(reply)


def _parse_listing(value: object) -> ToolListing:
    listing = json_object(value)
    instructions = listing.get("instructions")
    if not isinstance(instructions, str):
        raise ValueError("Expected a string in the tool listing's instructions.")
    return {"serverInfo": json_object(listing.get("serverInfo")), "instructions": instructions,
            "tools": [json_object(tool) for tool in json_array(listing.get("tools"))]}


def load_listing() -> ToolListing:
    """宿主未就绪时读取仓库快照，实例发现模式优先使用本机缓存。"""
    paths = (SNAPSHOT,) if FIXED_URL else (CACHE, SNAPSHOT)
    for path in paths:
        try:
            listing: object = json.loads(path.read_text(encoding="utf-8"))
            return _parse_listing(listing)
        except (OSError, ValueError):
            continue
    return {"serverInfo": {"name": "sv-mcp", "version": "unknown"}, "instructions": "", "tools": []}


def save_cache(listing: ToolListing) -> None:
    temporary = None
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        # A proxy can have concurrent listing requests, and several proxies share this cache.
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=CACHE.parent, delete=False) as file:
            temporary = Path(file.name)
            json.dump(listing, file, ensure_ascii=False, indent=1)
        os.replace(temporary, CACHE)
    except OSError:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


def fetch_listing(timeout: int = PROBE_SECONDS, url: str | None = None) -> ToolListing:
    """从宿主取 initialize 与 tools/list，组成可缓存的工具清单。"""
    init_reply = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": PROTOCOL_VERSIONS[0], "capabilities": {},
                                  "clientInfo": {"name": "sv-mcp-proxy", "version": "1"}}}, timeout, url)
    init = json_object(init_reply["result"])
    tools_reply = post({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, timeout, url)
    tools = json_object(tools_reply["result"])["tools"]
    return _parse_listing({"serverInfo": init.get("serverInfo", {}),
                           "instructions": init.get("instructions", ""), "tools": tools})


def reason_of(error: Exception, url: str | None = None) -> str:
    if isinstance(error, urllib.error.URLError) and isinstance(error.reason, (ConnectionRefusedError, socket.timeout)):
        return "no answer at " + (url or MCP_URL)
    return str(getattr(error, "reason", error))


def describe(instances: Iterable[sv_instances.Instance]) -> str:
    return "; ".join(f"pid {item['pid']} (port {item['port']}, owner {item['owner']})" for item in instances)


def _identity(item: sv_instances.Instance) -> InstanceIdentity:
    return item["pid"], item["port"], item["startedAt"], item.get("sessionId")


def resolve_target() -> Target | str:
    """返回本次调用的地址和预期 PID，或无法路由的原因。"""
    global _selected
    if FIXED_URL:
        return Target(FIXED_URL, None)
    with _select_lock:
        live = sv_instances.live_instances()
        if _selected is not None:
            current = next((item for item in live if _identity(item) == _selected), None)
            if current:
                return Target(current["url"], current["pid"])
            return GONE.format(pid=_selected[0]) + (" Running: " + describe(live) + "." if live else "")
        if len(live) == 1:
            item = live[0]
            if not answers_as(item):
                return MISMATCH.format(pid=item["pid"], port=item["port"])
            _selected = _identity(item)
            return Target(item["url"], item["pid"])
    if not live:
        return NOT_RUNNING.format(reason="no registered host")
    return SEVERAL.format(listing=describe(live))


def host_info(url: str, pid: int) -> JsonObject:
    reply = post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                  "params": {"name": "sv_host_info", "arguments": {}}}, 10, url, expected_pid=pid)
    result = json_object(reply["result"])
    content = json_array(result["content"])
    text = json_object(content[0]).get("text") if content else None
    if not isinstance(text, str):
        raise ValueError("Expected text in the sv_host_info response.")
    if result.get("isError"):
        raise ValueError(text)
    info: object = json.loads(text)
    return json_object(info)


def _verified_info(item: sv_instances.Instance) -> JsonObject:
    info = host_info(item["url"], item["pid"])
    pid = info.get("pid")
    if type(pid) is not int or pid != item["pid"]:
        raise ValueError(f"Port {item['port']} answers as pid {pid}, expected pid {item['pid']}. Call sv_instances again.")
    current = sv_instances.find(pid)
    if not current or _identity(current) != _identity(item):
        raise ValueError(f"The registration for pid {pid} changed during verification. Call sv_instances again.")
    return info


def answers_as(item: sv_instances.Instance) -> bool:
    try:
        _verified_info(item)
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return False
    return True


def list_instances() -> JsonObject:
    live = sv_instances.live_instances()
    selected = _selected

    def describe_one(item: sv_instances.Instance) -> JsonObject:
        entry: JsonObject = {"pid": item["pid"], "port": item["port"], "owner": item["owner"],
                             "selected": _identity(item) == selected}
        try:
            info = host_info(item["url"], item["pid"])
            pid = info.get("pid")
            if type(pid) is not int or pid != item["pid"]:
                raise ValueError(f"Port {item['port']} answers as pid {pid}, expected pid {item['pid']}.")
            entry.update({key: info.get(key) for key in ("productVersion", "project", "window")})
        except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
            entry["error"] = reason_of(error, item["url"])
        return entry

    with ThreadPoolExecutor(max_workers=max(1, len(live))) as pool:
        entries = list(pool.map(describe_one, live))
    return {"instances": entries, "selected": next((entry["pid"] for entry in entries if entry["selected"]), None)}


def select_instance(arguments: object) -> JsonObject:
    global _selected
    fields: Mapping[object, object] = arguments if isinstance(arguments, dict) else {}
    pid = fields.get("pid")
    if type(pid) is not int or pid < 1 or fields.keys() != {"pid"}:
        raise ValueError('Invalid arguments: expected {"pid": <positive integer from sv_instances>}.')
    with _select_lock:
        item = sv_instances.find(pid)
        if not item:
            live = sv_instances.live_instances()
            raise ValueError(f"No running Synthesizer V host has pid {pid}."
                             + (" Running: " + describe(live) + "." if live else " No host is running."))
        info = _verified_info(item)
        _selected = _identity(item)
    return info


def text_result(value: object, is_error: bool = False) -> ToolCallResult:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def listing_url() -> str | None:
    """为 initialize / tools/list 取地址，优先使用当前目标。"""
    if FIXED_URL:
        return FIXED_URL
    live = sv_instances.live_instances()
    selected = _selected
    chosen = next((item for item in live if _identity(item) == selected), live[0] if live else None)
    return chosen["url"] if chosen else None


def handle(message: Mapping[str, object]) -> JsonObject | None:
    """处理一条客户端消息，通知无需回复。"""
    method, request_id = message.get("method"), message.get("id")
    if "id" not in message:
        return None
    raw_params = message.get("params") or {}
    params = json_object(raw_params) if isinstance(raw_params, dict) else None

    def result(value: object) -> JsonObject:
        return {"jsonrpc": "2.0", "id": request_id, "result": value}

    def rpc_error(code: int, text: str) -> JsonObject:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": text}}

    if method == "ping":
        return result({})
    if method in ("initialize", "tools/list"):
        url = listing_url()
        try:
            listing = fetch_listing(url=url) if url else load_listing()
            if url and not FIXED_URL:
                save_cache(listing)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            listing = load_listing()
        if method == "tools/list":
            return result({"tools": listing["tools"] + ([] if FIXED_URL else PROXY_TOOLS)})
        if params is None:
            return rpc_error(-32602, "Expected an initialize parameters object.")
        requested = params.get("protocolVersion")
        instructions = listing["instructions"] + ("" if FIXED_URL else INSTANCE_INSTRUCTIONS)
        return result({"protocolVersion": requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
                       "capabilities": {"tools": {}}, "serverInfo": listing["serverInfo"],
                       "instructions": instructions})
    if method == "tools/call":
        name = params.get("name") if params is not None else None
        if params is None or not isinstance(name, str):
            return rpc_error(-32602, "Expected a tools/call parameters object with a tool name.")
        arguments = params.get("arguments", {})
        if not FIXED_URL and name == "sv_instances":
            if arguments != {}:
                return result(text_result("Invalid arguments: sv_instances takes no parameters.", True))
            return result(text_result(list_instances()))
        if not FIXED_URL and name == "sv_select_instance":
            try:
                return result(text_result(select_instance(arguments)))
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                return result(text_result(reason_of(error), True))
        target = resolve_target()
        if isinstance(target, str):
            return result(text_result(target, True))
        timeout = CALL_SECONDS.get(name, DEFAULT_CALL_SECONDS)
        try:
            reply = post(message, timeout, target.url, expected_pid=target.pid)
        except (socket.timeout, TimeoutError):
            text = (f"No reply from Synthesizer V within {timeout} s. The host may still be working: check with "
                    'sv_host_info, or sv_render action "status" for exports, before calling again.')
            return result(text_result(text, True))
        except (OSError, ValueError) as error:
            text = _call_failure(error, target)
            return result(text_result(text, True))
        reply["id"] = request_id
        return reply
    # Forward other RPC methods to the same verified target as tools/call.
    target = resolve_target()
    if isinstance(target, str):
        return rpc_error(-32603, target)
    try:
        reply = post(message, DEFAULT_CALL_SECONDS, target.url, expected_pid=target.pid)
        reply["id"] = request_id
        return reply
    except (OSError, ValueError) as error:
        return rpc_error(-32603, _call_failure(error, target))


def _call_failure(error: Exception, target: Target) -> str:
    if target.pid is not None and isinstance(error, urllib.error.HTTPError) and error.code == 409:
        return PID_MISMATCH.format(pid=target.pid)
    return NOT_RUNNING.format(reason=reason_of(error, target.url))


def _write_reply(reply: JsonObject) -> None:
    data = (json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8")
    with _write_lock:
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()


def respond(message: Mapping[str, object]) -> None:
    try:
        reply = handle(message)
    except Exception as error:  # 代理出错也要回复，以免客户端一直等待。
        reply = {"jsonrpc": "2.0", "id": message.get("id"),
                 "error": {"code": -32603, "message": f"sv-mcp proxy error: {error}"}}
    if reply is not None:
        _write_reply(reply)


def serve() -> None:
    # Keep requests independent while the client is connected, and flush accepted work on EOF.
    with ThreadPoolExecutor() as workers:
        for raw in sys.stdin.buffer:
            line = raw.strip()
            if not line:
                continue
            try:
                message: object = json.loads(line)
            except ValueError:
                _write_reply({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
                continue
            messages = json_array(message) if isinstance(message, list) else [message]
            for item in messages:
                if isinstance(item, dict):
                    # A long call must not block a ping or a render status request.
                    _ = workers.submit(respond, json_object(item))


def write_snapshot() -> None:
    url = listing_url()
    if not url:
        raise SystemExit("no running host; start one or pass --url")
    listing = fetch_listing(timeout=10, url=url)
    SNAPSHOT.write_text(json.dumps(listing, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{SNAPSHOT}: {len(listing['tools'])} tools", file=sys.stderr)


if _options is not None:
    if _options.write_snapshot:
        write_snapshot()
    else:
        serve()
