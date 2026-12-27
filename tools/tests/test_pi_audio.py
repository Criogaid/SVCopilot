"""Exercise the actual Pi extension offline with its runtime's built-ins and fake API.

No Pi session, codec, provider or audio data. The TypeBox and UI stubs stand in for
Pi's bundled modules. All messages and tool calls stay in the test process.
"""

import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")
PROBE = r"""
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
const shims = {
    "@earendil-works/pi-tui": "export class Text {}",
    "typebox": "export const Type = new Proxy({}, { get: () => properties => ({ properties }) });",
    "typebox/value": "export const Value = { Check: () => true };",
};
registerHooks({resolve(name, context, next) {
    if (Object.hasOwn(shims, name)) return {url: "data:text/javascript," + encodeURIComponent(shims[name]), shortCircuit: true};
    return next(name, context);
}});
const {default: activate} = await import("./.pi/extensions/sv-audio.ts");

async function run(test) {
    let handler, hook, shutdown, message, tool;
    const calls = [], notices = [], branch = [];
    const answer = {type: "message", message: {role: "assistant", content: []}};
    const pi = {
        registerCommand(name, spec) { if (name === "audio") handler = spec.handler; },
        registerMessageRenderer() {},
        registerTool(spec) { tool = spec; },
        on(name, fn) {
            if (name === "before_provider_request") hook = fn;
            if (name === "session_shutdown") shutdown = fn;
        },
        sendMessage(data) { message = {type: "custom_message", ...data}; },
        async exec(name, args) {
            const [path, a, b, limit] = args.slice(-4);
            calls.push([path, a, b, limit]);
            if (test.fail) return { code: 1, stderr: "End is past the end of the audio." };
            const info = {duration: b ? Number(b) - Number(a) : 3, waveform: ".", sha256: "mock"};
            if (test.during && calls.length > 1) {
                await Promise.resolve();
                if (test.during === "shutdown") shutdown();
                else if (test.during === "changed") info.sha256 = "changed";
                else if (test.during === "branch") branch.splice(0, branch.length, {...message, id: "other"});
                else branch.push(test.during === "answer" ? answer : {type: test.during});
            }
            return {code: 0, stdout: JSON.stringify(info) + "\nplaceholder"};
        },
    };
    const ctx = {
        cwd: process.cwd(), isIdle: () => !test.busy,
        model: {provider: "openai", api: "openai-responses", id: test.model ?? "gpt-6.3-astra"},
        sessionManager: {getBranch: () => branch}, ui: {notify: text => notices.push(text)},
    };
    activate(pi);
    if (test.tool) {
        const result = await tool.execute("test", test.tool, undefined, undefined, ctx);
        message = {type: "message", message: {role: "toolResult", toolName: tool.name, ...result}};
    } else {
        await handler(test.args, ctx);
    }
    if (!message) return {calls, notices};
    if (test.oldQuestion) {
        // Reopen an unanswered manual card that an older command parser accepted.
        message.content = message.content.slice(0, -message.details.question.length) + test.oldQuestion;
        message.details.question = test.oldQuestion;
        activate(pi);
    }
    message.id = "origin";
    branch.push({type: "compaction"}, answer, message);
    const item = test.tool ? {type: "function_call_output", output: message.message.content[0].text}
        : {role: "user", content: [{type: "input_text", text: message.content}]};
    const details = (message.message ?? message).details;
    async function counts(input) {
        const data = await hook({payload: {input}}, ctx);
        return (data?.input ?? input).map(row => {
            const parts = row.content ?? row.output;
            return Array.isArray(parts) ? parts.filter(part => part.type === "input_audio").length : 0;
        });
    }
    const pending = (await counts([item]))[0] > 0;
    if (test.summary) branch.push({type: test.summary});
    if (test.legacy) details.keep = true; // Old /audio cards opted users in automatically.
    if (test.branchAnswer) branch.push(answer);
    if (test.edit) branch.push({type: "context_edit", targetId: message.id, replacement: null});
    if (test.reload || test.legacy || test.during) activate(pi);
    if (test.shutdown) shutdown();
    const full = test.tool ? item.output : item.content[0].text;
    const text = test.fullQuote ? full : full.split(" ")[0] + " 前一条的文字";
    const quote = {role: "user", content: [{type: "input_text", text}]};
    const variants = {quote: [item, answer.message, quote], onlyQuote: [quote], omitted: [item], duplicate: [item, item]};
    const second = await counts(variants[test.variant] ?? [item, answer.message]);
    return {calls, notices, pending, second, answered: second[0] > 0, keep: details.keep, question: details.question};
}
const incoming = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify(await Promise.all(incoming.map(run))));
"""


@unittest.skipUnless(NODE, "Pi extension tests need the optional Node runtime")
class ManualAudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        check = "process.exit(process.features.typescript && require('node:module').registerHooks ? 0 : 1)"
        if subprocess.run([NODE, "-e", check]).returncode:
            raise unittest.SkipTest("Need Node with native TypeScript and module hooks")

    def invoke(self, *cases):
        data = [dict(args=c) if isinstance(c, str) else c for c in cases]
        result = subprocess.run([NODE, "--input-type=module", "--eval", PROBE], cwd=ROOT,
                                input=json.dumps(data), capture_output=True, encoding="utf-8", timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr[-800:])
        return json.loads(result.stdout)

    def test_seconds_clocks_and_pasted_ranges_keep_the_question_and_precision(self):
        cases = [
            ('"vocal A.wav" 2.55-3.92', "2.55", "3.92"),
            ("'vocal A.wav' 2.55–3.92", "2.55", "3.92"),
            ("vocal A.wav 2.55\u202f—\u30003.92", "2.55", "3.92"),
            ("vocal A.wav 0:02.55 - 0:03.92", "2.55", "3.92"),
            ("vocal A.wav 02:38\t-\t02:42", "158", "162"),
            ("vocal A.wav 2.551234-3.923456", "2.551234", "3.923456"),
        ]
        question = "这里怎么收？\n第二行"
        results = self.invoke(*(c[0] + " " + question for c in cases))
        for (command, a, b), row in zip(cases, results, strict=True):
            with self.subTest(command=command):
                self.assertEqual(row["calls"], [[str(ROOT / "vocal A.wav"), a, b, "300"]])
                self.assertEqual(row["question"], question)

    def test_range_like_errors_never_degrade_to_the_whole_file(self):
        bad = ["2.55–", "2.55 − ?", "0:02-0:60", "2:00", "3-2", "3-3", "0-301", "2.55–3.92s",
               "2.55→3.92", "2,55-3,92", "2.55 3.92", "2.55---3.92", "-1-4", "2.55", "2.55-3.92听听",
               "2.55\u200b–3.92", "听 2.55–3.92", "NaN-3.92", "range 2.55-", "(2.55-)", "（2.55）",
               "听 −3.92", "2min - 3min", "只听前5秒", "听2.55…3.92", "听 2.55 3.92", "2min", "start=2.5",
               "2分钟到3分钟", "—", "copy.wav 音色呢", '"copy.wav" 音色呢', "听2番的前5秒",
               "just the first five seconds", "the last half minute", "end=", "range:", "请只听前一分半"]
        results = self.invoke(*("a.wav " + s for s in bad))
        for text, row in zip(bad, results, strict=True):
            with self.subTest(text=text):
                self.assertFalse(row["calls"])
                self.assertNotIn("pending", row)
                self.assertIn("/audio", row["notices"][0])

    def test_units_or_another_interval_cannot_be_swallowed_by_the_question(self):
        tails = ["ms", "毫秒", "msec 听听", "milliseconds", "㎳", "(ms) Is this clear?", "m\u200bs", "s",
                 "sec", "秒", "min", "分钟", "hours", "samples", "frames", "拍", "小節", "40-50",
                 "拍だけ", "小节请听", "分だけ", "μs", "ms这里是吸气吗？", "ms.听听", "Hz", "dB",
                 "和 0:45–0:50", "再听 2.55 3.92", "只听前2小节", "只听3拍-4拍", "前2拍だけ"]
        cases = [f"a.wav 0-30 {tail}" for tail in tails] + ["a.wav 0:00–0:30\tms 这一句呢？"]
        cases.extend(f"a.wav {part}" for part in ("只听前2小节", "只听3拍-4拍", "前2拍だけ", "2拍", "第2小節から",
                                                  "前二拍だけ", "只听前两个小节", "first two bars", "the last four beats"))
        for arg, row in zip(cases, self.invoke(*cases), strict=True):
            with self.subTest(arg=arg):
                self.assertEqual(row["calls"], [])
                self.assertNotIn("pending", row)
                self.assertIn("/audio", row["notices"][0])

    def test_plain_prose_with_or_without_an_interval_and_a_short_explicit_range(self):
        questions = ["2番の歌い方は？", "Is the second word late?", "分析一下尾音", "拍子合吗？", "音色呢"]
        commands = [f"a.wav {scope}{q}" for scope in ("", "0-0.030 ") for q in questions]
        rows = self.invoke(*commands)
        for i, row in enumerate(rows):
            self.assertEqual(row["calls"][0][1:3], ["0", "" if i < len(questions) else "0.03"])
            self.assertEqual(row["question"], questions[i % len(questions)])
            self.assertTrue(row["pending"])
            self.assertFalse(row["answered"])

    def test_restore_cannot_send_an_old_unanswered_card_with_misparsed_scope(self):
        rows = self.invoke(dict(args="a.wav 0-30", oldQuestion="ms"), dict(args="a.wav", oldQuestion="只听前2小节"))
        for row in rows:
            self.assertFalse(row["pending"])
            self.assertEqual(len(row["calls"]), 1)

    def test_quoted_paths_are_literal_and_incomplete_quotes_fail_closed(self):
        for row in self.invoke('"a.wav', "'a.wav", '“a.wav', '@"a.wav', 'a.wav" copy.wav', "a.wav 'copy.wav"):
            self.assertFalse(row["calls"])
            self.assertTrue(row["notices"])
        rows = self.invoke('"@a.wav" 1-2', "'@a.wav' 1-2", "@a.wav 1-2", '"a.wav copy.wav" 音色呢',
                           dict(tool=dict(clips=[dict(path="@a.wav")])))
        self.assertEqual([Path(r["calls"][0][0]).name for r in rows],
                         ["@a.wav", "@a.wav", "a.wav", "a.wav copy.wav", "a.wav"])

    def test_manual_once_including_whole_file_and_old_answered_cards(self):
        rows = self.invoke("a.wav", "a.wav 2番の歌い方は？", "a.wav 1-2", {"args": "a.wav 1-2", "legacy": True})
        for row in rows:
            self.assertTrue(row["pending"])
            self.assertFalse(row["answered"])
            self.assertEqual(len(row["calls"]), 1)
        self.assertEqual(rows[1]["question"], "2番の歌い方は？")
        self.assertEqual(rows[1]["calls"][0][1:3], ["0", ""])
        self.assertFalse(rows[2]["keep"])

    def test_explicit_tool_keep_remains_distinct_from_one_request(self):
        clips = [dict(path="a.wav", startSeconds=2, endSeconds=3)]
        for keep, row in zip((True, False), self.invoke({"tool": dict(clips=clips, keep=True)},
                                                       {"tool": dict(clips=clips)}), strict=True):
            self.assertTrue(row["pending"])
            self.assertEqual((row["keep"], row["answered"]), (keep, keep))

    def test_summary_releases_kept_audio_even_if_the_marker_survives(self):
        tool = dict(clips=[dict(path="a.wav", startSeconds=2, endSeconds=3)], keep=True)
        for row in self.invoke(dict(tool=tool, summary="compaction"), dict(tool=tool, summary="branch_summary")):
            self.assertTrue(row["pending"])
            self.assertFalse(row["answered"])

    def test_a_marker_quote_cannot_reactivate_or_duplicate_audio(self):
        cases = [dict(args="a.wav", variant="quote", fullQuote=full, reload=reload)
                 for full in (True, False) for reload in (True, False)]
        for row in self.invoke(*cases):
            self.assertEqual(row["second"], [0, 0, 0])
            self.assertEqual(len(row["calls"]), 1)
        tool = dict(clips=[dict(path="a.wav")], keep=True)
        for row in self.invoke(dict(tool=tool, variant="quote"), dict(tool=tool, variant="quote", fullQuote=True,
                                                                    reload=True, branchAnswer=True)):
            self.assertEqual(row["second"], [1, 0, 0])
        quote, = self.invoke(dict(tool=tool, variant="onlyQuote", fullQuote=True))
        self.assertEqual(quote["second"], [0])
        for row in self.invoke(dict(args="a.wav", variant="duplicate"), dict(tool=tool, variant="duplicate")):
            self.assertEqual(row["second"], [1, 0])

    def test_branch_answer_or_edited_card_prevents_replay_if_request_omits_the_answer(self):
        cases = [dict(args="a.wav", variant="omitted", branchAnswer=True, reload=reload) for reload in (True, False)]
        cases += [dict(args="a.wav", variant="omitted", edit=True), dict(args="a.wav", variant="onlyQuote")]
        for row in self.invoke(*cases):
            self.assertTrue(row["pending"])
            self.assertEqual(row["second"], [0])
            self.assertEqual(len(row["calls"]), 1)

    def test_only_an_unchanged_pending_card_can_be_restored(self):
        cases = [dict(args="a.wav", variant="omitted", reload=True, during=event)
                 for event in (None, "answer", "changed", "shutdown")]
        rows = self.invoke(*cases)
        self.assertEqual([r["second"] for r in rows], [[1], [0], [0], [0]])
        self.assertTrue(all(len(r["calls"]) == 2 for r in rows))

    def test_shutdown_and_summary_during_restore_cancel_even_kept_audio(self):
        tool = dict(clips=[dict(path="a.wav")], keep=True)
        cases = [dict(tool=tool, during=kind) for kind in ("branch_summary", "compaction", "branch", "shutdown")]
        cases.append(dict(tool=tool, shutdown=True))
        for row in self.invoke(*cases):
            self.assertTrue(row["pending"])
            self.assertEqual(row["second"], [0, 0])

    def test_failed_decode_busy_and_unsupported_contexts_do_not_send(self):
        rows = self.invoke({"args": "a.wav 2-4", "fail": True}, {"args": "a.wav", "busy": True},
                           {"args": "a.wav", "model": "other"})
        self.assertEqual([len(row["calls"]) for row in rows], [1, 0, 0])
        for row in rows:
            self.assertTrue(row["notices"])
            self.assertNotIn("pending", row)
