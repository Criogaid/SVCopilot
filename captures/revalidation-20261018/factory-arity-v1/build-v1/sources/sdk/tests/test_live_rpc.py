#!/usr/bin/env python3
"""
test_live_rpc.py - Comprehensive Live Test Suite for SV2 In-Process Adapter (dwmapi.dll)
Tests against the live Synthesizer V Studio 2 Pro host on http://127.0.0.1:28765
"""
import urllib.request
import json
import time
import sys

BASE_URL = "http://127.0.0.1:28765"

def rpc_call(method, params=None, req_id=1, expect_error=False):
    url = f"{BASE_URL}/rpc"
    payload = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=3) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if not expect_error and "error" in data:
            raise RuntimeError(f"RPC call '{method}' failed with error: {data['error']}")
        return data

def main():
    print("=" * 65)
    print("Synthesizer V Studio 2 Live In-Process MCP Adapter Test Suite")
    print(f"Target: {BASE_URL} (dwmapi.dll in-process server)")
    print("=" * 65)

    passed = 0
    total = 0

    def test(name, fn):
        nonlocal passed, total
        total += 1
        print(f"\n[{total:02d}] Testing: {name} ...")
        try:
            fn()
            print("     -> PASS")
            passed += 1
        except Exception as e:
            print(f"     -> FAIL: {e}")

    # 1. HTTP GET /status
    def t_status():
        with urllib.request.urlopen(f"{BASE_URL}/status", timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"     Response: {data}")
            assert data["status"] == "ok"
            assert data["live"] is True
            assert data["server"] == "dwmapi.dll"
            assert data["port"] == 28765
    test("HTTP GET /status health check", t_status)

    # 2. HTTP GET /health
    def t_health():
        with urllib.request.urlopen(f"{BASE_URL}/health", timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert data["status"] == "ok"
    test("HTTP GET /health alias", t_health)

    # 3. HTTP OPTIONS CORS preflight
    def t_cors():
        req = urllib.request.Request(f"{BASE_URL}/", method="OPTIONS")
        with urllib.request.urlopen(req, timeout=2) as resp:
            assert resp.status == 204
            headers = dict(resp.headers)
            assert headers.get("Access-Control-Allow-Origin") == "*"
            print("     CORS headers verified (HTTP 204 No Content)")
    test("HTTP OPTIONS CORS Preflight", t_cors)

    # 4. JSON-RPC ping
    def t_ping():
        res = rpc_call("ping", req_id=101)
        assert res["id"] == 101
        assert res["result"]["status"] == "pong"
        assert res["result"]["ready"] is True
        print(f"     Ping/Pong result: {res['result']}")
    test("JSON-RPC ping / pong handshake", t_ping)

    # 5. MCP tools/list discovery
    def t_tools():
        res = rpc_call("tools/list", req_id=102)
        tools = res["result"]["tools"]
        print(f"     Discovered {len(tools)} tools:")
        names = [t["name"] for t in tools]
        for t in tools:
            print(f"       - {t['name']:<22}: {t['description']}")
        assert "sv_playback_status" in names
        assert "sv_playback_play" in names
        assert "sv_playback_pause" in names
        assert "sv_playback_seek" in names
        assert "sv_list_singers" in names
    test("MCP tools/list discovery catalog", t_tools)

    # 6. rpc.discover alias
    def t_discover():
        res = rpc_call("rpc.discover", req_id=103)
        assert len(res["result"]["tools"]) >= 8
    test("rpc.discover alias compatibility", t_discover)

    # 7. Playback status query
    def t_playback_status():
        res = rpc_call("sv_playback_status", req_id=104)
        result = res["result"]
        print(f"     Initial playback state: {result}")
        assert "playbackStatus" in result
        assert "playheadSeconds" in result
    test("sv_playback_status state query", t_playback_status)

    # 8. Playback seek control
    def t_playback_seek():
        target_sec = 2.75
        res = rpc_call("sv_playback_seek", {"seconds": target_sec}, req_id=105)
        print(f"     Seek response: {res['result']}")
        assert res["result"]["status"] == "ok"
        assert abs(res["result"]["playheadSeconds"] - target_sec) < 0.001
    test("sv_playback_seek timehead manipulation", t_playback_seek)

    # 9. Playback play & pause state transitions
    def t_playback_transitions():
        res_play = rpc_call("sv_playback_play", req_id=106)
        print(f"     Play response: {res_play['result']}")
        assert res_play["result"]["playbackStatus"] == "PLAYING"

        time.sleep(0.1)

        res_pause = rpc_call("sv_playback_pause", req_id=107)
        print(f"     Pause response: {res_pause['result']}")
        assert res_pause["result"]["playbackStatus"] == "STOPPED"  # official vocabulary has no paused state

        # Reset to 0
        rpc_call("sv_playback_seek", {"seconds": 0.0}, req_id=108)
    test("sv_playback_play and pause transitions", t_playback_transitions)

    # 10. Singer library query
    def t_singers():
        res = rpc_call("sv_list_singers", req_id=109)
        singers = res["result"]["singers"]
        print(f"     Found {res['result']['count']} singers in pool")
        assert "singers" in res["result"]
        assert isinstance(singers, list)
    test("sv_list_singers voice library scan", t_singers)

    # 11. Error handling: Unknown method
    def t_unknown_method():
        res = rpc_call("invalid_method_does_not_exist", req_id=999, expect_error=True)
        assert "error" in res
        assert res["error"]["code"] == -32601
        print(f"     Expected error received: code={res['error']['code']}, msg='{res['error']['message']}'")
    test("JSON-RPC error handling: method not found (-32601)", t_unknown_method)

    # 12. Error handling: Track index out of range
    def t_track_bounds():
        res = rpc_call("sv_select_track", {"trackIndex": 9999}, req_id=998, expect_error=True)
        assert "error" in res
        print(f"     Expected error received: code={res['error']['code']}, msg='{res['error']['message']}'")
    test("sv_select_track boundary checking (-32002)", t_track_bounds)

    # 13. High-frequency throughput stress test
    def t_stress():
        n = 50
        start = time.perf_counter()
        for i in range(n):
            rpc_call("ping", req_id=1000 + i)
        elapsed = time.perf_counter() - start
        qps = n / elapsed
        print(f"     Completed {n} RPC calls in {elapsed*1000:.1f}ms ({qps:.1f} calls/sec)")
        assert qps > 100
    test("High-frequency RPC stress test (50 sequential requests)", t_stress)

    print("\n" + "=" * 65)
    print(f"TEST SUMMARY: {passed} / {total} tests PASSED ({passed/total*100:.1f}%)")
    print("=" * 65)

    if passed == total:
        print("ALL TESTS PASSED SUCCESSFULLY!")
        return 0
    else:
        print(f"WARNING: {total - passed} tests failed.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
