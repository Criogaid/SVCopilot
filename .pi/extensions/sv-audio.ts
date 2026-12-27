import { randomUUID } from "node:crypto";
import { basename, resolve } from "node:path";
import type {
	ExtensionAPI,
	ExtensionContext,
	KeybindingHints,
	Theme,
} from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { type Static, Type } from "typebox";
import { Value } from "typebox/value";

const limit = 300;
// The API accepts 64 MiB of decoded audio per request: 1200 s works, 1500 s fails. Lower sample
// rates and compression do not change that.
const maxRequest = 1200;
const maxKept = 600;
const messageType = "sv-audio";
const clip = Type.Object(
	{
		path: Type.String({ minLength: 1, description: "Local WAV, MP3, FLAC, M4A, AAC, Ogg or Opus file" }),
		startSeconds: Type.Optional(Type.Number({ minimum: 0 })),
		endSeconds: Type.Optional(Type.Number({ exclusiveMinimum: 0 })),
	},
	{ additionalProperties: false },
);
const params = Type.Object(
	{
		clips: Type.Array(clip, { minItems: 1, maxItems: 4 }),
		keep: Type.Optional(
			Type.Boolean({ description: `Resend only at the user's explicit request, at most ${maxKept} s kept in total. Default false` }),
		),
	},
	{ additionalProperties: false },
);
export type ListenInput = Static<typeof params>;
type Clip = Static<typeof clip>;

const preview = Type.Object({ waveform: Type.String(), duration: Type.Number(), sha256: Type.Optional(Type.String()) });
// Cards are drawn from saved details, including those of older sessions.
const cardSchema = Type.Object({
	clips: Type.Array(Type.Object({ ...clip.properties, ...preview.properties })),
	question: Type.String(),
	keep: Type.Optional(Type.Boolean()),
});
type Card = Static<typeof cardSchema>;
type Original = { id: string; text: string; tool: boolean; card: Card };

function seconds(stamp: string) {
	const parts = stamp.split(":");
	if (parts.slice(1).some((s) => !/^[0-5]\d(?:\.\d+)?$/.test(s))) return NaN;
	return parts.reduce((time, part) => time * 60 + Number(part), 0);
}

const words = new Intl.Segmenter("ja", { granularity: "word" });
const units = new Set([
	"ns", "μs", "us", "ms", "msec", "s", "sec", "m", "min", "h", "hr",
	"nanosecond", "microsecond", "millisecond", "second", "minute", "hour",
	"frame", "sample", "beat", "bar", "measure", "bpm", "hz", "khz", "db", "dbfs",
	"分", "時", "时", "帧", "幀", "拍", "小節", "小节",
]);

// Both forms accept the same final argument: plain prose, optionally headed by
// a verse label. Never interpret another quantity as part of the question.
function plainQuestion(text: string) {
	if (!text) return true;
	const prose = text.normalize("NFKC").replace(/\p{Cf}/gu, "").trim();
	if (!/^(?:\p{Nd}+番の|第\p{Nd}+[句段])?[^\p{N}]+$/u.test(prose) || !/\p{L}/u.test(prose)) return false;
	if (/\.(?:wav|mp3|flac|m4a|aac|ogg|opus)/i.test(prose)) return false;
	// A unit still belongs to the range after whitespace or an opening bracket.
	// Use the first word so 拍だけ starts with a unit, but 拍子 and 分析 do not.
	const head = prose.match(/\p{L}+/u)?.[0] ?? "";
	const first = words.segment(head).containing(0)?.segment.toLowerCase() ?? "";
	if (units.has(first) || units.has(first.replace(/s$/, ""))) return false;
	// A written-out duration can still narrow the requested excerpt.
	return !/秒|分[钟鐘間半]|[一二两兩三四五六七八九十半](?:分|拍|[个個]?小[節节])|^(?:nan|infinity)\b/iu.test(prose)
		&& !/\b(?:minutes?|seconds|m?secs?|(?:a|one|half) second)\b|\b(?:start|end|range)\s*[:=]/i.test(prose)
		&& !/\b(?:first|last|only)\s+\w+\s+(?:bars?|beats?|measures?)\b/i.test(prose);
}

function parse(text: string): { clip: Clip; question: string } | undefined {
	// Windows Terminal pastes quoted paths when they contain spaces.
	const match = /^(?:"([^"]+)"|'([^']+)'|(.+?\.(?:wav|mp3|flac|m4a|aac|ogg|opus)))(?:\s+([\s\S]*))?$/i.exec(
		text.trim(),
	);
	if (!match) return;
	// A malformed quoted path must never fall through to the bare-path alternative.
	if (match[3] && /\p{Quotation_Mark}/u.test(match[3])) return;
	const path = match[1] ?? match[2] ?? match[3].replace(/^@/, "");
	if (!/\.(?:wav|mp3|flac|m4a|aac|ogg|opus)$/i.test(path)) return;
	const tail = match[4]?.trim() ?? "";
	const range = /^((?:\d+:){0,2}\d+(?:\.\d+)?)\s*[\p{Pd}−]\s*((?:\d+:){0,2}\d+(?:\.\d+)?)(?:\s+([\s\S]*))?$/u.exec(tail);
	const question = range ? range[3] ?? "" : tail;
	if (!plainQuestion(question)) return;
	if (!range) return { clip: { path }, question };
	const startSeconds = seconds(range[1]), endSeconds = seconds(range[2]);
	if (!(endSeconds > startSeconds && endSeconds - startSeconds <= limit + 1e-9)) return;
	return { clip: { path, startSeconds, endSeconds }, question };
}

function object(value: unknown): value is Record<string, unknown> {
	return typeof value === "object" && value !== null;
}

function markerOf(text: unknown) {
	return typeof text === "string" ? /^\[audio:[0-9a-f-]{36}\]/.exec(text)?.[0] : undefined;
}

function isModelOutput(item: unknown) {
	return object(item) && (item.role === "assistant" || item.type === "reasoning" || item.type === "function_call");
}

function duration(clips: Card["clips"]) {
	return clips.reduce((sum, c) => sum + c.duration, 0);
}

function supported(ctx: ExtensionContext) {
	return (
		ctx.model?.provider === "openai" &&
		ctx.model.api === "openai-responses" &&
		ctx.model.id === "gpt-6.3-astra"
	);
}

function caption(c: Card["clips"][number], i: number, name = basename(c.path)) {
	const start = c.startSeconds ?? 0;
	const end = c.endSeconds ?? start + c.duration;
	return `${String.fromCharCode(65 + i)}  ${name}  ·  ${Number(start.toFixed(6))}–${Number(end.toFixed(6))} s`;
}

function renderCard(data: unknown, expanded: boolean, theme: Theme, hints: KeybindingHints, pad: number) {
	if (!Value.Check(cardSchema, data)) return;
	const rows = data.clips.flatMap((c, i) => [
		theme.fg("toolTitle", `♫  ${caption(c, i)}`),
		theme.fg("accent", c.waveform),
		...(expanded ? [theme.fg("dim", c.path)] : []),
	]);
	if (data.keep) rows.push(theme.fg("dim", data.question ? "Legacy /audio card" : "Sent with keep"));
	if (data.question) rows.push(data.question);
	if (!expanded) rows.push(theme.fg("dim", hints.keyHint("app.tools.expand", "to show full path")));
	return new Text(rows.join("\n"), pad, 0);
}

export default function audio(pi: ExtensionAPI) {
	// Pi messages cannot hold audio, so it is attached by marker when a request is sent. By default
	// only until the model has answered: removing it right away costs almost no prompt cache, while
	// removing it later would lose the cache of all text written since. Summaries release kept audio.
	// undefined: the source is gone or changed.
	const attached = new Map<string, object[] | undefined>();
	// Seconds of audio the next request will hold: what is kept, plus what was attached since the last one.
	let keptSeconds = 0;
	let totalSeconds = 0;
	const lifetime = new AbortController();
	pi.on("session_shutdown", () => {
		lifetime.abort();
		attached.clear();
	});
	pi.registerMessageRenderer(messageType, (message, options, theme) =>
		renderCard(message.details, options.expanded, theme, options, options.outputPad),
	);

	async function load(ctx: ExtensionContext, { path, startSeconds = 0, endSeconds }: Clip, signal: AbortSignal) {
		signal.throwIfAborted();
		const file = resolve(ctx.cwd, path);
		const result = await pi.exec(
			"python",
			[
				"-B",
				"-X",
				"utf8",
				"-m",
				"tools.audio_input",
				file,
				String(startSeconds),
				String(endSeconds ?? ""),
				String(limit),
			],
			{ cwd: ctx.cwd, signal, maxBuffer: 24 * 1024 * 1024 },
		);
		signal.throwIfAborted();
		if (result.code !== 0)
			throw new Error(`${file}: ${result.stderr.trim().slice(-400) || "Could not prepare the audio excerpt."}`);
		const [info, data] = result.stdout.trim().split(/\r?\n/);
		const summary: unknown = JSON.parse(info);
		if (!Value.Check(preview, summary) || !data) throw new Error("Unexpected audio preview format.");
		return { card: { ...summary, path: file, startSeconds, endSeconds }, data };
	}

	function toBlocks(data: readonly string[]) {
		return data.flatMap((d, i) => [
			{ type: "input_text", text: `Audio ${String.fromCharCode(65 + i)}` },
			{ type: "input_audio", audio_url: `data:audio/ogg;base64,${d}` },
		]);
	}

	// After a reload or resume, prepare the clips again. Only identical bytes are attached: they
	// match what the model heard, and they keep the provider's prompt cache valid.
	async function restore(ctx: ExtensionContext, clips: Card["clips"]) {
		try {
			const data: string[] = [];
			for (const c of clips) {
				const loaded = await load(ctx, c, lifetime.signal);
				if (loaded.card.sha256 !== c.sha256) return;
				data.push(loaded.data);
			}
			return toBlocks(data);
		} catch {
			return;
		}
	}

	function savedCards(ctx: ExtensionContext) {
		const cards = new Map<string, Original>();
		const edited = new Set<string>();
		let answered = false;
		// The provider payload may omit an answer or contain user quotations.
		// Only the current session branch establishes an original card's lifetime.
		for (const entry of ctx.sessionManager.getBranch().toReversed()) {
			if (entry.type === "compaction" || entry.type === "branch_summary") break;
			if (entry.type === "context_edit") {
				edited.add(entry.targetId);
				continue;
			}
			if (entry.type === "message" && entry.message.role === "assistant") answered = true;
			const message = entry.type === "custom_message" && entry.customType === messageType ? entry
				: entry.type === "message" && entry.message.role === "toolResult" && entry.message.toolName === "listen_audio"
					? entry.message : undefined;
			if (!message || edited.has(entry.id) || !Value.Check(cardSchema, message.details)) continue;
			const tool = entry.type === "message";
			// Older /audio cards defaulted to keep=true without an explicit request. Never replay them.
			if (message.details.keep ? !tool : answered) continue;
			if (!tool && !plainQuestion(message.details.question)) continue;
			const content = message.content;
			const text = typeof content === "string" ? content : content.find((c) => c.type === "text")?.text;
			const marker = markerOf(text);
			// Cards from before hashes were saved cannot be restored.
			if (marker && text && message.details.clips.every((c) => c.sha256))
				cards.set(marker, { id: entry.id, text, tool, card: message.details });
		}
		return cards;
	}

	pi.on("before_provider_request", async (event, ctx) => {
		const body = event.payload;
		if (lifetime.signal.aborted || !supported(ctx) || !object(body) || !Array.isArray(body.input)) return;
		const lastOutput = body.input.findLastIndex(isModelOutput);
		const found = new Map<string, Original & { unanswered: boolean }>();
		let cards: Map<string, Original> | undefined;
		const locate = (text: unknown, tool: boolean, index: number) => {
			const marker = markerOf(text);
			if (!marker || found.has(marker)) return;
			const original = (cards ??= savedCards(ctx)).get(marker);
			if (original && original.tool === tool && original.text === text)
				found.set(marker, { ...original, unanswered: index > lastOutput });
		};
		body.input.forEach((item: unknown, index: number) => {
			if (!object(item)) return;
			if (item.type === "function_call_output") locate(item.output, true, index);
			else if (item.role === "user" && Array.isArray(item.content))
				for (const part of item.content)
					if (object(part) && part.type === "input_text") locate(part.text, false, index);
		});
		const active = new Set<string>();
		const ready = async (marker: string, { clips }: Card) => {
			if (!attached.has(marker)) attached.set(marker, await restore(ctx, clips));
			return attached.get(marker) !== undefined;
		};
		// Oldest first, so that later messages never change which kept audio is attached.
		let kept = 0;
		for (const [marker, { card }] of found) {
			if (!card.keep || kept + duration(card.clips) > maxKept || !(await ready(marker, card))) continue;
			active.add(marker);
			kept += duration(card.clips);
		}
		// Newest first: after aborted replies, several messages can still wait for an answer.
		let total = kept;
		for (const [marker, { card, unanswered }] of Array.from(found).reverse()) {
			if (card.keep || !unanswered) continue;
			if (total + duration(card.clips) > maxRequest || !(await ready(marker, card))) continue;
			active.add(marker);
			total += duration(card.clips);
		}
		// A restore can span an answer, a summary, a branch change, or shutdown.
		if (lifetime.signal.aborted || !supported(ctx)) return;
		if (active.size) {
			const current = savedCards(ctx);
			for (const [marker, original] of found) {
				const now = current.get(marker);
				if (now && now.id === original.id && now.text === original.text && now.tool === original.tool
					&& now.card.keep === original.card.keep) continue;
				if (active.delete(marker) && original.card.keep) kept -= duration(original.card.clips);
			}
		}
		totalSeconds = keptSeconds = kept; // One-shot audio is gone by the next request.
		// Remember failed restores, so that they are not tried again for every request.
		for (const [marker, blocks] of attached) if (blocks && !active.has(marker)) attached.delete(marker);
		if (!active.size) return;
		const blocksFor = (text: unknown, tool: boolean) => {
			const marker = markerOf(text);
			if (!marker) return;
			const original = found.get(marker);
			if (original && original.tool === tool && original.text === text && active.delete(marker))
				return attached.get(marker);
		};
		const input = body.input.map((item: unknown) => {
			if (!object(item)) return item;
			if (item.type === "function_call_output") {
				const blocks = blocksFor(item.output, true);
				return blocks ? { ...item, output: [{ type: "input_text", text: item.output }, ...blocks] } : item;
			}
			if (item.role !== "user" || !Array.isArray(item.content)) return item;
			return {
				...item,
				content: item.content.flatMap((part: unknown) => [
					part,
					...((object(part) && part.type === "input_text" && blocksFor(part.text, false)) || []),
				]),
			};
		});
		return { ...body, input };
	});

	async function attach(ctx: ExtensionContext, clips: readonly Clip[], wantKeep: boolean, signal?: AbortSignal) {
		if (!supported(ctx)) throw new Error("Listening requires openai/gpt-6.3-astra (Responses).");
		const abort = signal ? AbortSignal.any([signal, lifetime.signal]) : lifetime.signal;
		const cards: Card["clips"] = [];
		const data: string[] = [];
		for (const c of clips) {
			const loaded = await load(ctx, c, abort);
			cards.push(loaded.card);
			data.push(loaded.data);
		}
		const seconds = duration(cards);
		if (totalSeconds + seconds > maxRequest)
			throw new Error(
				`One request can hold ${maxRequest} s of audio; ${Math.round(totalSeconds)} s are already attached. Listen to less now, then call again after your next reply.`,
			);
		const keep = wantKeep && keptSeconds + seconds <= maxKept;
		totalSeconds += seconds;
		if (keep) keptSeconds += seconds;
		const status = keep
			? `Kept attached (${Math.round(keptSeconds)} of ${maxKept} s used).`
			: `Attached once, for your next reply${wantKeep ? `: keeping it would exceed ${maxKept} s` : ""}.`;
		const marker = `[audio:${randomUUID()}]`;
		attached.set(marker, toBlocks(data));
		const label = cards.map((c, i) => caption(c, i, c.path)).join("; ");
		return {
			text: `${marker} ${label}\n${status} Only claim listening when this message includes audio.`,
			details: { clips: cards, keep },
		};
	}

	pi.registerTool({
		name: "listen_audio",
		label: "Listen",
		parameters: params,
		executionMode: "sequential",
		exposure: "model-only",
		description: `Hear one to four authorized local excerpts once. Max ${limit} s each and ${maxRequest} s per request. Times are file seconds, default start 0, end EOF. Mono 24 kHz, no level matching. Costs about 20 tokens per second.`,
		promptSnippet: "Listen to a local audio file or compare up to four excerpts",
		promptGuidelines: [
			"Honor the active audio policy, user restrictions and calibration budget. Listen only on explicit request or for a consequential question measurements cannot resolve. State the question and times first, then use the shortest necessary clip or A/B pair.",
			"Only credit audio actually attached. Record findings by version and time. Do not reattach after a summary. Use keep only if explicitly requested and permitted.",
		],
		renderResult(result, options, theme, context) {
			return (
				renderCard(result.details, options.expanded, theme, context, 0) ??
				new Text(result.content.map((c) => (c.type === "text" ? c.text : "")).join("\n"), 0, 0)
			);
		},
		async execute(_id, input, signal, _update, ctx) {
			const clips = input.clips.map((c) => ({ ...c, path: c.path.replace(/^@/, "") }));
			const { text, details } = await attach(ctx, clips, input.keep ?? false, signal);
			return { content: [{ type: "text", text }], details: { ...details, question: "" } };
		},
	});

	async function manual(ctx: ExtensionContext, { clip, question }: { clip: Clip; question: string }) {
		if (!ctx.isIdle()) {
			ctx.ui.notify("Wait for the current reply to finish before sending audio.", "warning");
			return;
		}
		try {
			const { text, details } = await attach(ctx, [clip], false);
			const prompt = question || "Listen to this audio and describe what you hear.";
			pi.sendMessage(
				{
					customType: messageType,
					display: true,
					content: `${text}\n${prompt}`,
					details: { ...details, question: prompt },
				},
				{ triggerTurn: true },
			);
		} catch (error) {
			if (!lifetime.signal.aborted)
				ctx.ui.notify(error instanceof Error ? error.message : String(error), "error");
		}
	}

	pi.registerCommand("audio", {
		description: 'Send once with /audio "file path" [start-end in seconds or m:ss] [question]',
		async handler(args, ctx) {
			const request = parse(args);
			if (request) await manual(ctx, request);
			else ctx.ui.notify('Nothing sent. Use one range in seconds or m:ss with no unit suffix, as in /audio "file.wav" 0-0.030 [question] for 30 ms. Convert bars and beats to file times first.', "warning");
		},
	});
}
