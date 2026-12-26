"""实机验收：同一 stdio 代理在专用宿主 A 正常退出后，不能自动接管 B。

在已安装 MCP DLL、没有其他宿主登记的环境执行：
  python -B -X utf8 -m tools.tests.live_binding --live
不打开或编辑工程；仅 stop_host 在正常退出前按惯例临时另存空白工程。
"""
import argparse
import json
import os
import queue
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import host_session, sv_instances, sv_mcp_proxy


def registration(host=None):
    # 不用 live_instances 做预检：它会顺手删除失效登记。旧的、损坏的登记也一律拒绝。
    directory = sv_instances.INSTANCE_DIR
    try:
        names = {p.name for p in directory.iterdir() if p.suffix.lower() == ".json"}
    except FileNotFoundError:
        names = set()
    if names != ({f"{host.pid}.json"} if host is not None else set()):
        raise RuntimeError(f"登记缺失或有其他登记，停止实机验收：{directory} {sorted(names)}")
    if host is not None:
        data = (directory / f"{host.pid}.json").read_bytes()
        target = sv_instances.Identity.from_entry(json.loads(data))
        if (host.poll() is not None or target.pid != host.pid or target.owner != "agent"
                or target != host.sv_identity):
            raise RuntimeError(f"专用宿主 PID {host.pid} 已退出或身份不符")
        return data


def check_info(host, info):
    if (info["pid"], info["port"], info["owner"]) != (host.pid, host.sv_identity.port, "agent"):
        raise RuntimeError(f"端点与专用宿主 PID {host.pid} 的登记不符")
    if info["project"] != {"fileName": "", "modified": False}:
        raise RuntimeError(f"专用宿主 PID {host.pid} 不是就绪的空白工程")


@contextmanager
def dedicated(label, registry):
    registration()
    host, info = host_session.start_host(bind=False)
    try:
        # sv_instances 会探测每一条登记。代理的私有目录只放本次启动的原始登记副本。
        copy = registry / f"{host.pid}.json"
        copy.write_bytes(registration(host))
        deadline = time.monotonic() + 40
        with host_session.at_instance(host.sv_identity):
            while info["project"] is None and time.monotonic() < deadline:
                time.sleep(0.5)
                registration(host)
                info = host_session.call_tool("sv_host_info", timeout=10)
        check_info(host, info)
        print(f"{label}: {host.sv_identity}, {info['productVersion']}, blank project", flush=True)
        yield host
        registration(host)
    finally:
        try:
            code = host_session.stop_host(host)
        except Exception as exc:
            raise RuntimeError(f"PID {host.pid} 未确认退出，请检查宿主窗口：{exc}") from exc
        if code is None:
            raise RuntimeError(f"PID {host.pid} 未退出，已保留，请在宿主窗口处理")
        if code != 0:
            raise RuntimeError(f"PID {host.pid} 异常退出：{code}")
    registration()  # 先见证 DLL 自行移除真实登记，再撤掉副本，之后才能启动下一个。
    copy.unlink()
    print(f"{label}: exit 0, deregistered", flush=True)


@contextmanager
def stdio(root):
    env = {**os.environ, "LOCALAPPDATA": str(root), "NO_PROXY": "127.0.0.1"}
    env.pop("SVMCP_URL", None)
    proxy = subprocess.Popen([sys.executable, "-B", "-X", "utf8", sv_mcp_proxy.__file__], env=env,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    replies = queue.Queue()

    def read():
        try:
            with proxy.stdout:
                for line in proxy.stdout:
                    replies.put(line)
        finally:
            replies.put(None)

    request_id = 0

    def request(host, method, **params):
        nonlocal request_id
        registration(host)
        request_id += 1
        message = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        print(json.dumps(message), file=proxy.stdin, flush=True)
        try:
            line = replies.get(timeout=30)
        except queue.Empty as exc:
            raise TimeoutError(f"代理 PID {proxy.pid} 未回复 {method} {params}") from exc
        if not line:
            raise RuntimeError("代理提前关闭了 stdout")
        reply = json.loads(line)
        if reply.get("jsonrpc") != "2.0" or reply.get("id") != request_id or "result" not in reply:
            raise RuntimeError(f"代理响应错误：{reply.get('error')}")
        return reply["result"]

    try:
        threading.Thread(target=read, daemon=True).start()
        print(f"stdio proxy PID {proxy.pid}", flush=True)
        yield request
    finally:
        proxy.stdin.close()  # EOF 正常结束代理。不借助不带超时的 Popen.__exit__。
        if proxy.wait(timeout=10) != 0:
            raise RuntimeError(f"代理 PID {proxy.pid} 异常退出：{proxy.returncode}")


def call(request, host, name, lost=None, **arguments):
    result = request(host, "tools/call", name=name, arguments=arguments)
    text = result["content"][0]["text"]
    if lost is not None:
        current = sv_mcp_proxy.describe([host.sv_identity._asdict()])
        if (result["isError"] is not True or not text.startswith(sv_mcp_proxy.GONE.format(pid=lost.pid))
                or current not in text):
            raise RuntimeError(f"{name} 未按预期拒绝失效绑定 PID {lost.pid}")
        print(f"{name}: rejected stale PID {lost.pid} with only PID {host.pid} live", flush=True)
    elif result["isError"]:
        raise RuntimeError(f"{name}: {text}")
    else:
        return json.loads(text)


def listing(request, host, selected):
    tools = request(host, "tools/list")["tools"]
    expected = {"sv_host_info", "sv_project_overview", "sv_instances", "sv_select_instance"}
    if not expected <= {t["name"] for t in tools}:
        raise RuntimeError("代理工具清单不完整")
    status = call(request, host, "sv_instances")
    entry, = status["instances"]
    if "error" in entry:
        raise RuntimeError(f"sv_instances 探测失败：{entry['error']}")
    check_info(host, entry)
    if entry["selected"] is not selected or status["selected"] != (host.pid if selected else None):
        raise RuntimeError(f"PID {host.pid} 选定状态不符，预期 selected={selected}")


def run():
    registration()
    with TemporaryDirectory(prefix="sv2-binding-") as folder, stdio(Path(folder)) as request:
        registry = Path(folder) / "sv2-mcp" / "instances"
        registry.mkdir(parents=True)
        with dedicated("A", registry) as a:
            request(a, "initialize", protocolVersion=sv_mcp_proxy.PROTOCOL_VERSIONS[0],
                    capabilities={}, clientInfo={"name": "live-binding", "version": "1"})
            listing(request, a, False)
            check_info(a, call(request, a, "sv_host_info"))
            listing(request, a, True)
        with dedicated("B", registry) as b:
            if a.sv_identity == b.sv_identity:
                raise RuntimeError("两次启动的登记身份不可区分")
            call(request, b, "sv_host_info", lost=a)
            listing(request, b, False)
            call(request, b, "sv_project_overview", lost=a)
            check_info(b, call(request, b, "sv_select_instance", pid=b.pid))
            listing(request, b, True)
            check_info(b, call(request, b, "sv_host_info"))
            print(f"explicit reselection: PID {b.pid}", flush=True)
    print("live binding: passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     allow_abbrev=False)
    parser.add_argument("--live", required=True, action="store_true", help="依次启动并正常退出两个专用宿主")
    parser.parse_args()
    run()
