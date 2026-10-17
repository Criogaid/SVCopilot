"""Verify real voice-database descriptors: readback, undoable bind, restore.

The live host must already run the sample project (ui.open_project). Values are
compared against the .svp file parsed read-only; the source file is never
written. Bind cycles end with undo so the original binding survives; undo
history remains. Stops on the first failure.
"""
from test_bridge_live import BridgeTest, main, object_value

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class VoicesTest(BridgeTest):
    def run(self):
        svp = json.loads((ROOT / "Synthesizer V Studio 2 Pro - Sample Project.svp")
                         .read_text(encoding="utf-8"))
        expected = {}
        for index, track in enumerate(svp["tracks"]):
            database = track.get("mainRef", {}).get("database", {})
            name = database.get("name", "")
            if name:
                expected[name] = {
                    "language": database.get("language", ""),
                    "phoneset": database.get("phoneset", ""),
                    "backend": database.get("backendType", ""),
                    "version": database.get("version", ""),
                }
        assert expected, "fixture has no named bindings"

        project_tracks = object_value(self.result("sv_get_project_info", {}))["trackCount"]
        bindings = {}
        for index in range(project_tracks):
            voice = object_value(self.result("sv_get_voice", {"trackIndex": index}))
            name = voice.get("database", {}).get("name", "")
            if not name:
                continue
            assert voice["vdbUri"] == name, f"identity mismatch: {voice['vdbUri']} vs {name}"
            if name in expected:
                for field, want in expected[name].items():
                    got = voice["database"][field]
                    assert got == want, f"track {index} {name}.{field}: {got!r} != {want!r}"
            bindings.setdefault(name, index)
        covered = set(bindings) & set(expected)
        print(f"descriptor readback verified for {sorted(covered)}", flush=True)
        assert covered, "no binding matched the project file"

        donors = sorted(covered)
        donor_name = donors[-1]
        other_name = next(n for n in donors if n != donor_name)
        target = bindings[other_name]
        assert donor_name != other_name

        commits = object_value(self.result("session.status", {}))["commits"]
        result = object_value(self.result("sv_bind_singer", {"trackIndex": target, "name": donor_name}))
        assert result["name"] == donor_name and result["language"] == expected[donor_name]["language"], result
        status = object_value(self.result("session.status", {}))
        assert status["commits"] > commits and not status["active"], status
        after = object_value(self.result("sv_get_voice", {"trackIndex": target}))["database"]
        assert after["name"] == donor_name, after
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        restored = object_value(self.result("sv_get_voice", {"trackIndex": target}))["database"]
        assert restored["name"] == other_name, restored
        assert object_value(self.result("sv_redo", {}))["redone"] is True
        assert object_value(self.result("sv_get_voice", {"trackIndex": target}))["database"]["name"] == donor_name
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        final = object_value(self.result("sv_get_voice", {"trackIndex": target}))["database"]
        assert final["name"] == other_name, final

        # Acoustic params with undo parity (official track-level bracket):
        # set tension, read back, Ctrl+Z must restore the original value.
        track0 = 0
        before = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        base_tension = before["tension"]
        base_singers, base_spacing = before["singers"], before["spacing"]
        new_tension = -0.5 if abs(base_tension) < 0.25 else base_tension / 2.0
        changed = object_value(self.result(
            "sv_set_voice", {"trackIndex": track0, "tension": new_tension}))
        assert changed["vdbUri"] == before["database"]["name"], changed
        mid = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(mid["tension"] - new_tension) < 1e-4, mid
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        back = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(back["tension"] - base_tension) < 1e-4, (base_tension, back)
        assert object_value(self.result("sv_redo", {}))["redone"] is True
        fwd = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(fwd["tension"] - new_tension) < 1e-4, fwd
        assert object_value(self.result("sv_undo", {}))["undone"] is True

        # singers/spacing round-trip via the masked write path
        spaced = object_value(self.result(
            "sv_set_voice", {"trackIndex": track0, "singers": 2, "spacing": 0.4}))
        assert spaced["status"] == "ok", spaced
        sp_get = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert sp_get["singers"] == 2 and abs(sp_get["spacing"] - 0.4) < 1e-4, sp_get
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        restored = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert restored["singers"] == base_singers, (base_singers, restored)
        assert abs(restored["spacing"] - base_spacing) < 1e-4, (base_spacing, restored)

        # consonantStrength round-trip (offset +0x10C, no bounds - host default NaN)
        cs = object_value(self.result(
            "sv_set_voice", {"trackIndex": track0, "consonantStrength": 0.3}))
        assert cs["status"] == "ok", cs
        cs_get = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(cs_get["consonantStrength"] - 0.3) < 1e-4, cs_get
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        cs_back = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(cs_back["consonantStrength"] - before.get("consonantStrength", 0.0)) < 1e-4, cs_back

        # chained undos revert per-set records in LIFO order
        object_value(self.result("sv_set_voice", {"trackIndex": track0, "tension": -0.3}))
        object_value(self.result("sv_set_voice", {"trackIndex": track0, "tension": -0.6}))
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        chain = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(chain["tension"] - (-0.3)) < 1e-4, chain
        assert object_value(self.result("sv_undo", {}))["undone"] is True
        origin = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
        assert abs(origin["tension"] - base_tension) < 1e-4, origin

        # per-track independence: two tracks set, one undo reverts only the last
        if project_tracks >= 4:
            other = 3
            object_value(self.result("sv_set_voice", {"trackIndex": track0, "tension": 0.8}))
            object_value(self.result("sv_set_voice", {"trackIndex": other, "tension": -0.8}))
            assert object_value(self.result("sv_undo", {}))["undone"] is True
            t_other = object_value(self.result("sv_get_voice", {"trackIndex": other}))
            t_self = object_value(self.result("sv_get_voice", {"trackIndex": track0}))
            assert abs(t_other["tension"]) < 1e-4, t_other
            assert abs(t_self["tension"] - 0.8) < 1e-4, t_self
            assert object_value(self.result("sv_undo", {}))["undone"] is True

        bad = object_value(self.request(
            "sv_set_voice", {"trackIndex": track0, "tension": 2.5}).get("error") or {})
        assert bad.get("code") == -32602, bad
        nofield = object_value(self.request(
            "sv_set_voice", {"trackIndex": track0}).get("error") or {})
        assert nofield.get("code") == -32602, nofield

        missing = object_value(self.request(
            "sv_bind_singer", {"trackIndex": target, "name": "No Such Voice 999"}).get("error") or {})
        assert missing.get("code") == -32602, missing
        self.report.fixture_cleanup_verified = True


if __name__ == "__main__":
    raise SystemExit(main(VoicesTest, "sdk-voices-live"))
