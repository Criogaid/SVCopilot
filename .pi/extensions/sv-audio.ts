import { randomUUID } from "node:crypto";
import { basename, resolve } from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { type Static, Type } from "typebox";
import { Value } from "typebox/value";

const limit = 60;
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

const messageType = "sv-audio";
const preview = Type.Object(
	{
		waveform: Type.String({ pattern: "^[·▁▂▃▄▅▆▇█]{48}$" }),
		duration: Type.Number({ exclusiveMinimum: 0, maximum: limit }),
		digest: Type.String({ pattern: "^[0-9a-f]{64}$" }),
	},
	{ additionalProperties: false },
);
const cardSchema = Type.Object(
	{
		clips: Type.Array(
			Type.Object({ ...clip.properties, ...preview.properties }, { additionalProperties: false }),
			{ minItems: 1, maxItems: 2 },
		),
		question: Type.String(),
	},
	{ additionalProperties: false },
);
type Card = Static<typeof cardSchema>;

function caption(c: Card["clips"][number], i: number) {
	const start = c.startSeconds ?? 0;
	return `${i === 0 ? "A" : "B"}  ${basename(c.path)}  ·  ${start.toFixed(2)}–${(start + c.duration).toFixed(2)} s`;
}

function renderCard(data: unknown, expanded: boolean, pad: number) {
	if (!Value.Check(cardSchema, data)) return;
	const rows = data.clips.flatMap((c, i) => [
		`♫  ${caption(c, i)}`,
		c.waveform,
		...(expanded ? [c.path] : []),
	]);
	if (data.question) rows.push(data.question);
	rows.push("24 kHz · 单声道    /audio-replay 重听");
	return new Text(rows.join("\n"), pad, 0);
}

export default function audio(pi: ExtensionAPI) {
	pi.registerMessageRenderer(messageType, (message, options) =>
		renderCard(message.details, options.expanded, options.outputPad),
	);
	// Only a new attachment or an explicit replay may populate the one-request audio buffer.
	let pending: { marker: string; audio: readonly string[]; endpoint: string; injected: boolean } | undefined;
	let busy = false;
	const lifetime = new AbortController();
	pi.on("session_shutdown", () => {
		lifetime.abort();
		pending = undefined;
	});
	pi.on("model_select", () => {
		pending = undefined;
	});
	pi.on("agent_settled", () => {
		pending = undefined;
	});
	pi.on("message_end", (event) => {
		if (pending?.injected && event.message.role === "assistant" && event.message.stopReason !== "error")
			pending = undefined;
	});

	pi.on("before_provider_request", (event, ctx) => {
		const p = pending,
			body = event.payload;
		if (
			!p ||
			!supported(ctx) ||
			ctx.model?.baseUrl !== p.endpoint ||
			!object(body) ||
			body.model !== ctx.model.id ||
			!Array.isArray(body.input)
		)
			return;
		const input: unknown[] = body.input;
		const matched = input.some((item) => {
			if (!object(item)) return false;
			if (item.type === "function_call_output")
				return typeof item.output === "string" && item.output.startsWith(p.marker);
			return (
				item.role === "user" &&
				Array.isArray(item.content) &&
				item.content.some(
					(part: unknown) =>
						object(part) &&
						part.type === "input_text" &&
						typeof part.text === "string" &&
						part.text.startsWith(p.marker),
				)
			);
		});
		if (!matched) return;
		const blocks = p.audio.flatMap((data, i) => [
			{ type: "input_text", text: `Audio ${i === 0 ? "A" : "B"}` },
			{ type: "input_audio", audio_url: `data:audio/wav;base64,${data}` },
		]);
		// Tool outputs cannot contain input_audio. Close the entire tool batch before adding a user item.
		p.injected = true;
		return { ...body, input: [...input, { role: "user", content: blocks }] };
	});

	async function attach(ctx: ExtensionContext, clips: readonly Clip[], signal?: AbortSignal) {
		if (!ctx.hasUI || !ctx.model || !supported(ctx))
			throw new Error("需要使用本地交互式 Pi 和 openai/gpt-6.3-astra（Responses）。");
		if (busy || pending) throw new Error("已有音频待处理，请等当前回复结束。");
		const abort = signal ? AbortSignal.any([signal, lifetime.signal]) : lifetime.signal;
		const endpoint = ctx.model.baseUrl;
		const files = clips.map(({ path, startSeconds = 0, endSeconds }) => {
			const file = resolve(ctx.cwd, path.replace(/^@/, ""));
			if (
				file.startsWith("\\\\") ||
				!Number.isFinite(startSeconds) ||
				startSeconds < 0 ||
				(endSeconds !== undefined &&
					!(endSeconds > startSeconds && endSeconds - startSeconds <= limit + 1e-9))
			)
				throw new Error(`请选择本地文件，起点非负，终点晚于起点，每段最多 ${limit} 秒。`);
			return { file, startSeconds, endSeconds };
		});
		busy = true;
		try {
			if (abort.aborted) return;
			const audio: string[] = [];
			const metadata: Card["clips"] = [];
			for (const f of files) {
				const result = await pi.exec(
					"python",
					[
						"-B",
						"-X",
						"utf8",
						"-m",
						"tools.audio_input",
						f.file,
						String(f.startSeconds),
						String(f.endSeconds ?? ""),
						String(limit),
					],
					{ cwd: ctx.cwd, signal: abort, maxBuffer: 5 * 1024 * 1024 },
				);
				if (abort.aborted) return;
				const [info, data, extra] = result.stdout.trim().split(/\r?\n/);
				if (result.code !== 0) throw new Error(result.stderr.trim().slice(0, 400) || "未能生成音频片段。");
				const summary: unknown = JSON.parse(info);
				if (!Value.Check(preview, summary) || !data?.startsWith("UklGR") || extra !== undefined)
					throw new Error("音频预览格式不正确。");
				const source = clips[metadata.length];
				if ("digest" in source && source.digest !== summary.digest)
					throw new Error(`片段内容已改变，未发送：${f.file}。请用 /audio 选择新版本。`);
				metadata.push({ ...summary, path: f.file, startSeconds: f.startSeconds, endSeconds: f.endSeconds });
				audio.push(data);
			}
			const marker = `[audio:${randomUUID()}]`;
			pending = { marker, audio, endpoint, injected: false };
			return { label: `${marker} ${metadata.map(caption).join("; ")}`, clips: metadata };
		} finally {
			busy = false;
		}
	}

	pi.registerTool({
		name: "listen_audio",
		label: "听音频",
		parameters: params,
		executionMode: "sequential",
		exposure: "model-only",
		description: `Attach one or two local audio excerpts to your next Responses request directly. Max ${limit} seconds each, default start 0, end EOF. Mono 24 kHz WAV, no level matching. Never claim to hear audio based on a text marker alone.`,
		promptSnippet: "Listen to a local audio file or compare two excerpts in this conversation",
		promptGuidelines: [
			"Use listen_audio for requested listening with known local files. Only report listening if actual audio accompanies the request.",
		],
		renderResult(result, options) {
			return (
				renderCard(result.details, options.expanded, 0) ??
				new Text(result.content.map((c) => (c.type === "text" ? c.text : "")).join("\n"), 0, 0)
			);
		},
		async execute(_id, input, signal, _update, ctx) {
			try {
				const attached = await attach(ctx, input.clips, signal);
				return {
					content: [{ type: "text", text: attached?.label ?? "User cancelled audio attachment." }],
					details: attached ? { clips: attached.clips, question: "" } : undefined,
				};
			} catch (error) {
				ctx.ui.notify(String(error), "error");
				throw new Error(
					`Cannot attach audio. Check the file, FFmpeg, clip range (up to ${limit}s) and current model.`,
					{ cause: error },
				);
			}
		},
	});

	async function manual(ctx: ExtensionContext, clips: readonly Clip[], question: string) {
		if (!ctx.isIdle()) {
			ctx.ui.notify("请等当前回复结束后再发音频。", "warning");
			return;
		}
		try {
			const attachment = await attach(ctx, clips);
			if (!attachment) return;
			const prompt = question || "请听这段音频，描述你听到的内容。";
			pi.sendMessage(
				{
					customType: messageType,
					display: true,
					content: `${attachment.label}\n${prompt}`,
					details: { clips: attachment.clips, question: prompt },
				},
				{ triggerTurn: true },
			);
		} catch (error) {
			ctx.ui.notify(String(error), "error");
		}
	}

	pi.registerCommand("audio", {
		description: '发送音频：/audio "文件路径" [起点秒-终点秒] [问题]',
		async handler(args, ctx) {
			if (!ctx.hasUI) return;
			const request = parse(args);
			if (!request) {
				ctx.ui.notify('用法：/audio "文件路径" 10-16 这句听起来怎么样？', "warning");
				return;
			}
			await manual(ctx, [request.clip], request.question);
		},
	});

	pi.registerCommand("audio-replay", {
		description: "从当前对话选择音频让模型重听，可在命令后写新问题",
		async handler(args, ctx) {
			if (!ctx.hasUI) return;
			const history: Card[] = [];
			for (const entry of ctx.sessionManager.getBranch()) {
				const data: unknown =
					entry.type === "custom_message" && entry.customType === messageType
						? entry.details
						: entry.type === "message" &&
								entry.message.role === "toolResult" &&
								entry.message.toolName === "listen_audio"
							? entry.message.details
							: undefined;
				if (Value.Check(cardSchema, data)) history.push(data);
			}
			if (!history.length) {
				ctx.ui.notify("当前分支还没有可重听的音频卡片。", "info");
				return;
			}
			const labels = history.reverse().map((card, i) => `${i + 1}. ${card.clips.map(caption).join(" / ")}`);
			const choice = await ctx.ui.select("选择片段重新发送给模型（最近的在前）", labels);
			if (!choice) return;
			const card = history[labels.indexOf(choice)];
			if (card)
				await manual(ctx, card.clips, args.trim() || card.question || "请重听所选音频，描述听到的内容。");
		},
	});

	pi.on("input", async (event, ctx) => {
		if (event.source !== "interactive" || !ctx.hasUI || !supported(ctx) || event.images?.length) return;
		const request = parse(event.text);
		if (!request || !/^[a-z]:[\\/]/i.test(request.clip.path)) return;
		// A bare path may just be a filename mentioned in conversation.
		const ok = await ctx.ui.confirm("发送音频给当前模型？", event.text, { signal: lifetime.signal });
		if (!ok) return { action: "handled" };
		await manual(ctx, [request.clip], request.question);
		return { action: "handled" };
	});
}
