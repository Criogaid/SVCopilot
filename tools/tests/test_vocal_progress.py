"""Offline SV1 progress and delivery checks. Only temporary scores and silent PCM."""

import json
import os
import sys
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".agents/skills/sv-vocal-tuning/scripts"
original_path = sys.path[:]
try:
    sys.path.insert(0, str(SCRIPTS))
    import progress
    import publish
finally:
    sys.path[:] = original_path

Q = 705600000


def ref(group, offset=0):
    return dict(groupID=group, blickOffset=offset, pitchOffset=0, database=dict(name="Example"),
                isInstrumental=False, voice=dict(vocalModeInherited=False))


def score():
    track = dict(name="Lead", mainGroup=dict(uuid="root", notes=[]),
                 mainRef=ref("root"), groups=[ref("verse", Q)])
    group = dict(uuid="verse", notes=[dict(onset=i*Q, duration=Q, pitch=60+i, lyrics="a") for i in range(3)],
                 parameters=dict(pitchDelta=dict(points=[])))
    return dict(tracks=[track], library=[group],
                time=dict(tempo=[dict(position=0, bpm=120), dict(position=2*Q, bpm=60)]))


class Progress(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.job = self.root / "work.json"
        self.target = self.root / "Public.svp"
        self.mix = self.root / "Take.wav"
        self.public = self.target.with_suffix(".wav")
        self.record = dict(baseline="Base.svp", project="Take.svp", mix=self.mix.name, track="Lead",
                           scope=[dict(id="x", window=[.5, 1]), dict(id="y", window=[1, 2]),
                                  dict(id="z", window=[2, 3])])
        self.save()
        self.save_score(score(), "Base.svp")
        self.change(30)
        self.enterContext(patch("tools.host_session.host_processes", return_value=[]))

    def save(self):
        self.job.write_text(json.dumps(self.record, ensure_ascii=False), encoding="utf-8-sig")

    def save_score(self, value, name="Take.svp"):
        (self.root / name).write_bytes(json.dumps(value).encode() + b"\0")

    def change(self, cents):
        project = score()
        project["library"][0]["parameters"]["pitchDelta"]["points"] = [Q, 0, Q + Q//2, cents, 2*Q, 0]
        self.save_score(project)
        with wave.open(str(self.mix), "wb") as stream:
            stream.setparams((2, 3, 48000, 0, "NONE", ""))
            stream.writeframes(bytes((3*48000 + cents)*6))

    def report(self):
        return progress.inspect(self.job)

    def apply(self):
        preview = publish.publish(self.job, self.target)
        return publish.publish(self.job, self.target, preview["preview"])

    def test_tempo_offset_and_release_guard(self):
        a, b, c = self.record["scope"]
        a.update(intent="Clear onset", choice="kept", reason="Already clear")
        b.update(intent="Late rise", choice="adopted", reason="Leaves room", anchors=[
            dict(note=1, lyrics="a", pitch=63)])
        self.save()
        r = self.report()
        self.assertEqual(r["counts"], dict(scoped=3, designed=2, adopted=1, kept=1, written=1, heard=0))
        self.assertEqual(r["phrases"]["y"]["written"], ["pitchDelta"])
        self.assertEqual(r["phrases"]["z"]["boundary"], ["pitchDelta"])
        self.assertEqual(r["phrases"]["x"]["anchors"]["uncovered"], dict(lyrics=1, pitch=1))
        self.assertEqual(r["phrases"]["y"]["anchors"]["conflicts"],
                         [dict(note=1, field="pitch", actual=61, expected=63)])

    def test_same_point_count_and_inherited_mode(self):
        self.save_score(json.loads((self.root/"Take.svp").read_bytes()[:-1]), "Base.svp")
        self.change(45)
        a = score()
        a["tracks"][0]["groups"][0]["voice"]["vocalModeInherited"] = True
        a["library"][0]["vocalModes"] = {"Soft": dict(points=[0, 30])}
        self.assertEqual(self.report()["phrases"]["y"]["written"], ["pitchDelta"])
        self.save_score(a)
        self.assertFalse(self.report()["phrases"]["x"]["written"])
        a["tracks"][0]["groups"][0]["voice"]["vocalModeInherited"] = False
        self.save_score(a)
        self.assertEqual(self.report()["phrases"]["x"]["written"], ["vocalMode_Soft"])

    def test_moved_occurrence_and_recast_invalidate_mapping(self):
        for field, value in (("blickOffset", Q*2), ("database", {"name":"Other"})):
            project = score()
            project["tracks"][0]["groups"][0][field] = value
            self.save_score(project)
            with self.assertRaises(ValueError):
                self.report()

    def test_mix_coverage_and_changed_recording(self):
        k = self.report()["key"]
        spans = self.record["listening"] = [dict(key=k, window=w, heard="Checked") for w in
                                            ([2, 3], [0, 1], [1.01, 2])]
        self.save()
        self.assertEqual(self.report()["counts"]["heard"], 2)
        self.assertFalse(self.report()["full_mix_heard"])
        spans.append(dict(key=k, window=[.9, 1.1], heard="Joined"))
        self.save()
        self.assertEqual(self.report()["counts"]["heard"], 3)
        self.assertFalse(self.report()["full_mix_heard"])  # The post-roll still needs listening.
        spans.append(dict(key=k, window=[3, 3+30/48000], heard="End"))
        self.save()
        self.assertTrue(self.report()["full_mix_heard"])
        with self.mix.open("r+b") as stream:
            stream.seek(-1, 2)
            stream.write(b"\x01")
        with self.assertRaises(ValueError):
            self.report()

    def test_reject_ambiguous_scope_and_invalid_anchors(self):
        for update in (dict(id="y"), dict(window=[1, 1.2]), dict(window=[-1, 1]),
                       dict(window=[0, float("nan")]), dict(anchors=[dict(note=True, pitch=60)]),
                       dict(anchors=[dict(note=1, pitch=60)]*2), dict(choice="kept")):
            with self.subTest(update=update):
                first = self.record["scope"][0]
                self.record["scope"][0] = dict(first, **update)
                self.save()
                with self.assertRaises(ValueError):
                    self.report()
                self.record["scope"][0] = first

    def test_truncated_mix(self):
        self.mix.write_bytes(self.mix.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            self.report()

    def test_read_only_preview_and_stale_request(self):
        result = publish.publish(self.job, self.target)
        self.assertEqual(result["state"], "unpublished")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.public.exists())
        self.change(42)
        with self.assertRaises(ValueError):
            publish.publish(self.job, self.target, result["preview"])
        self.assertFalse(self.target.exists())

    def test_cannot_replace_existing_or_manually_edited_files(self):
        self.target.write_bytes(b"user project")
        preview = publish.publish(self.job, self.target)
        self.assertEqual(preview["state"], "external_change")
        with self.assertRaises(ValueError):
            publish.publish(self.job, self.target, "force")
        self.assertEqual(self.target.read_bytes(), b"user project")
        self.target.unlink()
        self.apply()
        self.change(41)
        plan = publish.publish(self.job, self.target)
        self.assertEqual(plan["state"], "behind")
        self.public.write_bytes(b"user mix")
        with self.assertRaises(ValueError):
            publish.publish(self.job, self.target, plan["preview"])
        self.assertEqual(self.public.read_bytes(), b"user mix")

    def test_prevent_live_replacement_and_alias(self):
        with patch("tools.host_session.host_processes", return_value=[42]), self.assertRaises(ValueError):
            self.apply()
        with self.assertRaises(ValueError):
            publish.publish(self.job, self.root/"Base.svp")
        self.assertFalse(self.target.exists())

    def test_partial_pair_resumes_only_with_unchanged_selection(self):
        self.apply()
        self.change(42)
        replace = os.replace

        def interrupt(tmp, destination):
            if destination == self.public:
                raise OSError("Connection lost")
            replace(tmp, destination)

        with patch("os.replace", side_effect=interrupt), self.assertRaises(OSError):
            self.apply()
        self.assertNotEqual(self.mix.read_bytes(), self.public.read_bytes())
        self.assertEqual(publish.publish(self.job, self.target)["state"], "interrupted")
        self.change(43)
        with self.assertRaises(ValueError):
            self.apply()
        self.change(42)
        self.assertEqual(self.apply()["state"], "current")
        self.assertEqual(self.public.read_bytes(), self.mix.read_bytes())
        self.assertEqual(self.target.read_bytes(), (self.root/"Take.svp").read_bytes())

    def test_changed_relative_backing(self):
        data = score()
        data["tracks"].append(dict(name="Backing", mainRef=dict(isInstrumental=True,
                                      audio=dict(filename="bed.wav")), groups=[]))
        self.save_score(data)
        delivery = self.root/"delivery"
        delivery.mkdir()
        for path in (delivery, self.root):
            (path/"bed.wav").write_bytes(b"test")
        with self.assertRaises(ValueError):
            publish.publish(self.job, delivery/"Voice.svp")


if __name__ == "__main__":
    unittest.main()
