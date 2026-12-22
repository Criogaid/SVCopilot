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
			Type.Boolean({ description: `Keep attached for repeated reference, at most ${maxKept} s in total. Default false` }),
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

function parse(text: string): { clip: Clip; question: string } | undefined {
	// Windows Terminal pastes quoted paths when they contain spaces.
	const match = /^(?:"([^"]+)"|'([^']+)'|(.+?\.(?:wav|mp3|flac|m4a|aac|ogg|opus)))(?:\s+([\s\S]*))?$/i.exec(
		text.trim(),
	);
	if (!match) return;
	const path = match[1] ?? match[2] ?? match[3];
	if (!/\.(?:wav|mp3|flac|m4a|aac|ogg|opus)$/i.test(path)) return;
	const question = match[4]?.trim() ?? "";
	const range = /^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)(?:\s+([\s\S]*))?$/.exec(question);
	if (!range) return { clip: { path }, question };
	return {
		clip: { path, startSeconds: Number(range[1]), endSeconds: Number(range[2]) },
		question: range[3] ?? "",
	};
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
	return `${String.fromCharCode(65 + i)}  ${name}  ·  ${start.toFixed(2)}–${(start + c.duration).toFixed(2)} s`;
}

function renderCard(data: unknown, expanded: boolean, theme: Theme, hints: KeybindingHints, pad: number) {
	if (!Value.Check(cardSchema, data)) return;
	const rows = data.clips.flatMap((c, i) => [
		theme.fg("toolTitle", `♫  ${caption(c, i)}`),
		theme.fg("accent", c.waveform),
		...(expanded ? [theme.fg("dim", c.path)] : []),
	]);
	if (data.keep) rows.push(theme.fg("dim", "Kept attached"));
	if (data.question) rows.push(data.question);
	if (!expanded) rows.push(theme.fg("dim", hints.keyHint("app.tools.expand", "to show full path")));
	return new Text(rows.join("\n"), pad, 0);
}

export default function audio(pi: ExtensionAPI) {
	// Pi messages cannot hold audio, so it is attached by marker when a request is sent. By default
	// only until the model has answered: removing it right away costs almost no prompt cache, while
	// removing it later would lose the cache of all text written since. Kept audio is never removed.
	// undefined: the source is gone or changed.
	const attached = new Map<string, object[] | undefined>();
	// Seconds of audio the next request will hold: what is kept, plus what was attached since the last one.
	let keptSeconds = 0;
	let totalSeconds = 0;
	const lifetime = new AbortController();
	pi.on("session_shutdown", () => lifetime.abort());
	pi.registerMessageRenderer(messageType, (message, options, theme) =>
		renderCard(message.details, options.expanded, theme, options, options.outputPad),
	);

	async function load(ctx: ExtensionContext, { path, startSeconds = 0, endSeconds }: Clip, signal: AbortSignal) {
		const file = resolve(ctx.cwd, path.replace(/^@/, ""));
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
			return; // The message tells the model to call listen_audio again.
		}
	}

	function savedCards(ctx: ExtensionContext) {
		const cards = new Map<string, Card>();
		for (const entry of ctx.sessionManager.getBranch()) {
			const message = entry.type === "message" ? entry.message : entry.type === "custom_message" ? entry : undefined;
			if (!message || !("details" in message) || !Value.Check(cardSchema, message.details)) continue;
			const content = message.content;
			const marker = markerOf(typeof content === "string" ? content : content.find((c) => c.type === "text")?.text);
			// Cards from before hashes were saved cannot be restored.
			if (marker && message.details.clips.every((c) => c.sha256)) cards.set(marker, message.details);
		}
		return cards;
	}

	pi.on("before_provider_request", async (event, ctx) => {
		const body = event.payload;
		if (!supported(ctx) || !object(body) || !Array.isArray(body.input)) return;
		const lastOutput = body.input.findLastIndex(isModelOutput);
		const found = body.input.flatMap((item: unknown, index: number) => {
			let texts: unknown[] = [];
			if (object(item) && item.type === "function_call_output") texts = [item.output];
			else if (object(item) && item.role === "user" && Array.isArray(item.content))
				texts = item.content.map((part: unknown) => (object(part) ? part.text : undefined));
			return texts.flatMap((text) => {
				const marker = markerOf(text);
				return marker ? [{ marker, unanswered: index > lastOutput }] : [];
			});
		});
		keptSeconds = 0;
		const cards = found.length ? savedCards(ctx) : new Map<string, Card>();
		const active = new Set<string>();
		const ready = async (marker: string, { clips }: Card) => {
			if (!attached.has(marker)) attached.set(marker, await restore(ctx, clips));
			return attached.get(marker) !== undefined;
		};
		// Oldest first, so that later messages never change which kept audio is attached.
		for (const { marker } of found) {
			const card = cards.get(marker);
			if (!card?.keep || keptSeconds + duration(card.clips) > maxKept || !(await ready(marker, card))) continue;
			active.add(marker);
			keptSeconds += duration(card.clips);
		}
		// Newest first: after aborted replies, several messages can still wait for an answer.
		totalSeconds = keptSeconds; // Audio heard once is gone by the next request.
		let total = keptSeconds;
		for (const { marker, unanswered } of found.toReversed()) {
			const card = cards.get(marker);
			if (!card || !unanswered || active.has(marker)) continue;
			if (total + duration(card.clips) > maxRequest || !(await ready(marker, card))) continue;
			active.add(marker);
			total += duration(card.clips);
		}
		// Remember failed restores, so that they are not tried again for every request.
		for (const [marker, blocks] of attached) if (blocks && !active.has(marker)) attached.delete(marker);
		if (!active.size) return;
		const blocksFor = (text: unknown) => {
			const marker = markerOf(text);
			return marker && active.has(marker) ? attached.get(marker) : undefined;
		};
		const input = body.input.map((item: unknown) => {
			if (!object(item)) return item;
			if (item.type === "function_call_output") {
				const blocks = blocksFor(item.output);
				return blocks ? { ...item, output: [{ type: "input_text", text: item.output }, ...blocks] } : item;
			}
			if (item.role !== "user" || !Array.isArray(item.content)) return item;
			return {
				...item,
				content: item.content.flatMap((part: unknown) => [
					part,
					...((object(part) && part.type === "input_text" && blocksFor(part.text)) || []),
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
			text: `${marker} ${label}\n${status} If no audio follows here, you cannot hear it now: call listen_audio again before saying anything new about how it sounds.`,
			details: { clips: cards, keep },
		};
	}

	pi.registerTool({
		name: "listen_audio",
		label: "Listen",
		parameters: params,
		executionMode: "sequential",
		exposure: "model-only",
		description: `Hear one to four local audio excerpts directly. Max ${limit} s each and ${maxRequest} s per request, default start 0, end EOF. Mono 24 kHz, no level matching. You hear them once, in your next reply; call again to hear them again. Set keep only for references you will need many times. Costs about 20 tokens per second.`,
		promptSnippet: "Listen to a local audio file or compare up to four excerpts",
		promptGuidelines: [
			"Use listen_audio directly, without asking first, when the user gives an audio file and asks how it sounds. Only report listening if actual audio accompanies the listen_audio result.",
			"When you hear audio, write down your findings with times in that reply. Put versions to compare in one listen_audio call. Earlier notes can be quoted, but listen again before any new claim about the sound.",
		],
		renderResult(result, options, theme, context) {
			return (
				renderCard(result.details, options.expanded, theme, context, 0) ??
				new Text(result.content.map((c) => (c.type === "text" ? c.text : "")).join("\n"), 0, 0)
			);
		},
		async execute(_id, input, signal, _update, ctx) {
			const { text, details } = await attach(ctx, input.clips, input.keep ?? false, signal);
			return { content: [{ type: "text", text }], details: { ...details, question: "" } };
		},
	});

	async function manual(ctx: ExtensionContext, { clip, question }: { clip: Clip; question: string }) {
		if (!ctx.isIdle()) {
			ctx.ui.notify("Wait for the current reply to finish before sending audio.", "warning");
			return;
		}
		try {
			// The user is likely to ask more about it.
			const { text, details } = await attach(ctx, [clip], true);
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
		description: 'Send audio: /audio "file path" [start-end seconds] [question]',
		async handler(args, ctx) {
			const request = parse(args);
			if (request) await manual(ctx, request);
			else ctx.ui.notify('Usage: /audio "file path" 10-16 How does this phrase sound?', "warning");
		},
	});
}
