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
	{ clips: Type.Array(clip, { minItems: 1, maxItems: 2 }) },
	{ additionalProperties: false },
);
export type ListenInput = Static<typeof params>;
type Clip = Static<typeof clip>;

const preview = Type.Object({ waveform: Type.String(), duration: Type.Number() });
// Cards are drawn from saved details, including those of older sessions.
const cardSchema = Type.Object({
	clips: Type.Array(Type.Object({ ...clip.properties, ...preview.properties })),
	question: Type.String(),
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

function supported(ctx: ExtensionContext) {
	return (
		ctx.model?.provider === "openai" &&
		ctx.model.api === "openai-responses" &&
		ctx.model.id === "gpt-6.3-astra"
	);
}

function caption(c: Card["clips"][number], i: number, name = basename(c.path)) {
	const start = c.startSeconds ?? 0;
	return `${i === 0 ? "A" : "B"}  ${name}  ·  ${start.toFixed(2)}–${(start + c.duration).toFixed(2)} s`;
}

function renderCard(data: unknown, expanded: boolean, theme: Theme, hints: KeybindingHints, pad: number) {
	if (!Value.Check(cardSchema, data)) return;
	const rows = data.clips.flatMap((c, i) => [
		theme.fg("toolTitle", `♫  ${caption(c, i)}`),
		theme.fg("accent", c.waveform),
		...(expanded ? [theme.fg("dim", c.path)] : []),
	]);
	if (data.question) rows.push(data.question);
	if (!expanded) rows.push(theme.fg("dim", hints.keyHint("app.tools.expand", "to show full path")));
	return new Text(rows.join("\n"), pad, 0);
}

export default function audio(pi: ExtensionAPI) {
	// Pi messages cannot hold audio. Keep it here and attach it by marker to every request that
	// still contains the message, so follow-up questions hear the same clip.
	const attached = new Map<string, { seconds: number; blocks: object[] }>();
	const lifetime = new AbortController();
	pi.on("session_shutdown", () => lifetime.abort());
	pi.registerMessageRenderer(messageType, (message, options, theme) =>
		renderCard(message.details, options.expanded, theme, options, options.outputPad),
	);

	function blocksFor(text: unknown) {
		const marker = typeof text === "string" && /^\[audio:[0-9a-f-]{36}\]/.exec(text)?.[0];
		return marker ? attached.get(marker)?.blocks : undefined;
	}

	pi.on("before_provider_request", (event, ctx) => {
		const body = event.payload;
		if (!attached.size || !supported(ctx) || !object(body) || !Array.isArray(body.input)) return;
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

	async function attach(ctx: ExtensionContext, clips: readonly Clip[], signal?: AbortSignal) {
		if (!supported(ctx)) throw new Error("Listening requires openai/gpt-6.3-astra (Responses).");
		const abort = signal ? AbortSignal.any([signal, lifetime.signal]) : lifetime.signal;
		const cards: Card["clips"] = [];
		const blocks: object[] = [];
		for (const { path, startSeconds = 0, endSeconds } of clips) {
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
				{ cwd: ctx.cwd, signal: abort, maxBuffer: 24 * 1024 * 1024 },
			);
			abort.throwIfAborted();
			if (result.code !== 0)
				throw new Error(`${file}: ${result.stderr.trim().slice(-400) || "Could not prepare the audio excerpt."}`);
			const [info, data] = result.stdout.trim().split(/\r?\n/);
			const summary: unknown = JSON.parse(info);
			if (!Value.Check(preview, summary) || !data) throw new Error("Unexpected audio preview format.");
			blocks.push(
				{ type: "input_text", text: `Audio ${cards.length === 0 ? "A" : "B"}` },
				{ type: "input_audio", audio_url: `data:audio/wav;base64,${data}` },
			);
			cards.push({ ...summary, path: file, startSeconds, endSeconds });
		}
		const marker = `[audio:${randomUUID()}]`;
		attached.set(marker, { seconds: cards.reduce((sum, c) => sum + c.duration, 0), blocks });
		// Every request resends all kept audio. Two full clips always fit, then the oldest goes first.
		let total = 0;
		for (const { seconds } of attached.values()) total += seconds;
		for (const [key, { seconds }] of attached) {
			if (total <= 2 * limit) break;
			attached.delete(key);
			total -= seconds;
		}
		const label = cards.map((c, i) => caption(c, i, c.path)).join("; ");
		return {
			text: `${marker} ${label}\nIf no audio follows, it is no longer attached: call listen_audio again to hear it.`,
			clips: cards,
		};
	}

	pi.registerTool({
		name: "listen_audio",
		label: "Listen",
		parameters: params,
		executionMode: "sequential",
		exposure: "model-only",
		description: `Hear one or two local audio excerpts directly. Max ${limit} seconds each, default start 0, end EOF. Mono 24 kHz WAV, no level matching. Audio stays available for follow-up questions until this Pi process reloads or more than ${2 * limit} seconds are attached.`,
		promptSnippet: "Listen to a local audio file or compare two excerpts in this conversation",
		promptGuidelines: [
			"Use listen_audio directly, without asking first, when the user gives an audio file and asks how it sounds. Only report listening if actual audio accompanies the listen_audio result.",
		],
		renderResult(result, options, theme, context) {
			return (
				renderCard(result.details, options.expanded, theme, context, 0) ??
				new Text(result.content.map((c) => (c.type === "text" ? c.text : "")).join("\n"), 0, 0)
			);
		},
		async execute(_id, input, signal, _update, ctx) {
			const { text, clips } = await attach(ctx, input.clips, signal);
			return { content: [{ type: "text", text }], details: { clips, question: "" } };
		},
	});

	async function manual(ctx: ExtensionContext, { clip, question }: { clip: Clip; question: string }) {
		if (!ctx.isIdle()) {
			ctx.ui.notify("Wait for the current reply to finish before sending audio.", "warning");
			return;
		}
		try {
			const { text, clips } = await attach(ctx, [clip]);
			const prompt = question || "Listen to this audio and describe what you hear.";
			pi.sendMessage(
				{
					customType: messageType,
					display: true,
					content: `${text}\n${prompt}`,
					details: { clips, question: prompt },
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
