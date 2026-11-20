#!/usr/bin/env node
import path from "node:path";
import { Ajv } from "ajv";
import type { Tool } from "@modelcontextprotocol/sdk/types.js";
import type { DirectHostSession } from "../host/direct/direct-session.js";
import { renderPitchChart, type PitchChart } from "./chart.js";
import { editSelectedPitch } from "./edit.js";
import { GESTURES, type GestureRequest } from "./gesture.js";

export const editSelectedPitchTool: Tool = {
  name: "edit_selected_pitch",
  description: `Edit the selected vocal phrase in Synthesizer V and return a PNG of the host-read control points. For a gentle fall on the last selected note, use tail_fall (${GESTURES.tail_fall.depthCents} cents over the final ${GESTURES.tail_fall.fraction} of its duration). For a short scoop on the first selected note use onset_scoop (${GESTURES.onset_scoop.depthCents} cents over the first ${GESTURES.onset_scoop.fraction}). Reuse the gesture on follow-up edits. Read-back supplies omitted dimensions. To start the same fall later and halve its depth, use spanScale=0.5 and depthScale=0.5. Show the returned image, identify the target note and give the measured timing and depth in the user's language.`,
  inputSchema: {
    type: "object", additionalProperties: false, required: ["gesture"],
    allOf: [
      { not: { required: ["depthCents", "depthScale"] } },
      { not: { required: ["noteFraction", "spanScale"] } },
    ],
    properties: {
      gesture: { type: "string", enum: Object.keys(GESTURES) },
      depthCents: { type: "number", exclusiveMinimum: 0, description: "Depth below the target note in cents." },
      depthScale: { type: "number", exclusiveMinimum: 0, description: "Multiply the existing gesture's observed depth by this factor. Use 0.5 to halve it." },
      spanScale: { type: "number", exclusiveMinimum: 0, description: "Multiply the existing gesture's observed duration. Shortening a tail keeps its end fixed and moves its start later." },
      noteFraction: { type: "number", exclusiveMinimum: 0, maximum: 1, description: "Fraction of the target note occupied by the gesture." },
    },
  },
};
const valid = new Ajv().compile<GestureRequest>(editSelectedPitchTool.inputSchema);

export async function handleEditSelectedPitch(session: DirectHostSession, args: unknown, source: PitchChart["source"], ownedGroupUuid?: string) {
  try {
    if (!valid(args)) throw new Error(`Invalid pitch gesture: ${valid.errors?.map((e) => e.instancePath + " " + e.message).join(", ")}`);
    const result = await editSelectedPitch(session, args, source, ownedGroupUuid);
    const text = `${result.chart.title}。 ${result.chart.summary} 已核对 ${result.verifiedNotes} 个选中音符和 ${result.preservedControls} 个其他控件。`;
    const png = renderPitchChart(result.chart);
    return { structuredContent: result, content: [
      { type: "text" as const, text }, { type: "image" as const, mimeType: "image/png", data: png.toString("base64") },
    ] };
  } catch (error) {
    return { isError: true, content: [{ type: "text" as const, text: error instanceof Error ? error.message : String(error) }] };
  }
}

if (import.meta.filename === path.resolve(process.argv[1] ?? "")) {
  void import("../index.js").then(({ main }) => main()).catch((error) => {
    console.error("[sv-copilot] fatal:", error);
    process.exit(1);
  });
}
