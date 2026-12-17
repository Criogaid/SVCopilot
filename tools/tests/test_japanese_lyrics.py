import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".agents/skills/sv2-lyrics/scripts/kana.py"
spec = importlib.util.spec_from_file_location("sv2_lyrics_kana", SCRIPT)
assert spec is not None and spec.loader is not None
kana = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kana)


class JapaneseLyricsTests(unittest.TestCase):
    def test_small_kana_geminate_nasal_and_long_vowel(self):
        self.assertEqual(kana.moras("ｷｬｯﾄ、ショーン"), ["きゃ", "っ", "と", "しょ", "ー", "ん"])
        self.assertEqual(kana.moras("きょう"), ["きょ", "う"])
        for raw in ("花", "が ゃ", "ーゅ", "+", "…"):
            with self.assertRaises(ValueError):
                kana.moras(raw)

    def test_melisma_particle_and_unresolved_underlay(self):
        notes = [
            {"onset": 30, "lyrics": "は", "phonemes": "w a"},
            {"onset": 34, "lyrics": "きっ"},
            {"onset": 37, "lyrics": "と"},
            {"onset": 40, "lyrics": "-"},
            {"onset": 44, "lyrics": "br"},
        ]
        group = {"track": "歌", "id": "g", "offset": 30, "name": "A", "notes": notes}
        target = {"track": "歌", "id": "g", "offset": 30, "reading": "わきっと", "underlay": [1, 2, 2, 3]}
        self.assertEqual(kana.audit([group], [target])[0]["status"], "match")
        other = {**target, "underlay": [1, 2, 3, 3]}
        self.assertEqual(kana.audit([group], [other])[0]["status"], "shifted")
        notes[2]["lyrics"] = "戸"
        self.assertEqual(kana.audit([group], [target])[0]["status"], "review")
        self.assertEqual(kana.audit([group], [{**target, "readings": {"3": "と"}}])[0]["status"], "match")

    def test_extension_cannot_cross_a_breath(self):
        target = {"track": "歌", "id": "g", "offset": 30, "reading": "あ"}
        for line, expected in [(("あ", "-", "-"), "match"), (("あ", "br", "-"), "review"), (("-", "あ"), "review")]:
            with self.subTest(line=line):
                group = {
                    **target,
                    "name": "A",
                    "notes": [{"onset": 30 + i, "lyrics": text} for i, text in enumerate(line)],
                }
                self.assertEqual(kana.audit([group], [target])[0]["status"], expected)

    def test_repeat_is_matched_by_occurrence_and_reports_owner(self):
        first = {"track": "歌", "id": "g", "offset": 30, "name": "A", "notes": [{"onset": 32, "lyrics": "はな"}]}
        second = {**first, "offset": 90, "notes": [{"onset": 92, "lyrics": "はね"}]}
        target = {"track": "歌", "id": "g", "offset": 90, "reading": "はな"}
        result = kana.audit([first, second], [target])[0]
        self.assertEqual(result["status"], "mismatch")
        self.assertEqual(result["differences"][0]["notes"], [1])
        with self.assertRaises(ValueError):
            kana.audit([first, first], [target])
        with self.assertRaises(KeyError):
            kana.audit([first], [target])
