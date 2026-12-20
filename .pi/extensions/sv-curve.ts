import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { type Static, Type } from "typebox";

const parameters = Type.Object(
	{
		capture: Type.String({
			minLength: 1,
			description: "Local groups JSON from project.py capture, not an SVP.",
		}),
		track: Type.String({ minLength: 1, description: "Exact vocal track name in the capture." }),
		startSeconds: Type.Number({ minimum: 0 }),
		endSeconds: Type.Number({ exclusiveMinimum: 0 }),
		question: Type.Optional(
			Type.String({ maxLength: 100, description: "Short cue about the phrase to draw, in the user's language." }),
		),
	},
	{ additionalProperties: false },
);
export type PitchCurveInput = Static<typeof parameters>;

export default function (pi: ExtensionAPI) {
	let active: AbortController | undefined;
	pi.on("session_shutdown", () => active?.abort());

	async function draw(ctx: ExtensionContext, args: string[], signal?: AbortSignal) {
		if (!ctx.hasUI) throw new Error("Pitch sketches require an interactive local Pi session.");
		if (signal?.aborted) return;
		if (active) throw new Error("A pitch sketch is already open.");
		const controller = new AbortController();
		const cancel = signal ? AbortSignal.any([controller.signal, signal]) : controller.signal;
		active = controller;
		try {
			ctx.ui.setStatus("sv-curve", "Waiting for sketch · send or cancel in the Pitch Sketch window");
			const result = await pi.exec("python", ["-B", "-X", "utf8", "-m", "tools.curve_window", ...args], {
				cwd: ctx.cwd,
				signal: cancel,
				maxBuffer: 2 * 1024 * 1024,
			});
			if (cancel.aborted) return;
			if (result.code !== 0)
				throw new Error(result.stderr.trim() || `Sketch window exited with code ${result.code}`);
			const output = result.stdout.trim();
			if (output === "cancelled") return;
			const [text, data, extra] = output.split(/\r?\n/);
			if (!text || !data?.startsWith("iVBORw0KGgo") || extra !== undefined) {
				throw new Error("Expected one sketch description and a PNG from the drawing window.");
			}
			const summary: unknown = JSON.parse(text);
			if (
				!summary ||
				typeof summary !== "object" ||
				!("comment" in summary) ||
				typeof summary.comment !== "string"
			) {
				throw new Error("Missing sketch comment field.");
			}
			return {
				text,
				comment: summary.comment,
				image: { type: "image", mimeType: "image/png", data } as const,
			};
		} finally {
			active = undefined;
			if (!controller.signal.aborted) ctx.ui.setStatus("sv-curve", undefined);
		}
	}

	pi.registerTool({
		name: "ask_pitch_curve",
		label: "Pitch sketch",
		description:
			"Invite the user to draw a pitch gesture over real SynthV computed pitch and timed lyrics. Pick one short phrase (up to 12 project seconds and 32 notes) from the relevant capture. Returns the canvas and sparse gesture samples, never edits a project.",
		promptSnippet: "Ask the user to sketch a vocal gesture over a SynthV phrase and its lyrics",
		promptGuidelines: [
			"Use ask_pitch_curve for a requested singing sketch or to clarify an ambiguous vocal gesture. Identify the capture version and phrase first. Interpret orange strokes as intent, not exact edits or permission to write. Do not reopen on cancellation.",
		],
		exposure: "model-only",
		executionMode: "sequential",
		parameters,
		async execute(_id, input, signal, _update, ctx) {
			const sketch = await draw(
				ctx,
				[
					`--capture=${input.capture.replace(/^@/, "")}`,
					`--track=${input.track}`,
					`--start=${input.startSeconds}`,
					`--end=${input.endSeconds}`,
					`--question=${input.question ?? ""}`,
				],
				signal,
			);
			if (!sketch)
				return {
					content: [{ type: "text", text: "User cancelled. No drawing submitted." }],
					details: undefined,
				};
			const text = `Orange: user's gesture. Teal: captured pitch. Lyrics: [text,start,end]. Unmarked areas are unspecified.\n${sketch.text}`;
			return { content: [{ type: "text", text }, sketch.image], details: undefined };
		},
		renderResult(result, options, theme, ctx) {
			const text = result.content.find((part) => part.type === "text")?.text ?? "";
			if (ctx.isError || options.expanded) return new Text(text, 0, 0);
			const sent = result.content.some((part) => part.type === "image");
			return new Text(sent ? theme.fg("success", "Sketch received") : theme.fg("muted", "Sketch cancelled"), 0, 0);
		},
	});

	pi.registerCommand("sv-curve", {
		description: "Draw a vocal gesture for Pi. Optionally add lyrics, with spaces between syllables.",
		async handler(args, ctx) {
			if (!ctx.hasUI) return;
			if (active) {
				ctx.ui.notify("A sketch is already open. Send or cancel it first.", "warning");
				return;
			}
			try {
				const sketch = await draw(ctx, [`--lyrics=${args.trim()}`]);
				if (!sketch) return;
				const caption = ["Vocal gesture sketch (direction only, no project edits)", args.trim(), sketch.comment]
					.filter(Boolean)
					.join(" · ");
				const text = ctx.model?.input.includes("image") ? caption : sketch.text;
				pi.sendUserMessage([{ type: "text", text }, sketch.image], { deliverAs: "steer" });
			} catch (error) {
				ctx.ui.notify(
					`Could not open or send the sketch: ${error instanceof Error ? error.message : String(error)}`,
					"error",
				);
			}
		},
	});
}
