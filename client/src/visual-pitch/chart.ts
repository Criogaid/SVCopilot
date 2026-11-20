import { CENTS_PER_SEMITONE } from "./gesture.js";
import { createCanvas, GlobalFonts } from "@napi-rs/canvas";
import type { SKRSContext2D } from "@napi-rs/canvas";
import { BasicPlatform, Chart, LineController, LineElement, LinearScale, PointElement } from "chart.js";
import type { ChartDataset, Plugin } from "chart.js";

export type PitchChartNote = {
  readonly indexInGroup: number;
  readonly fromBeat: number;
  readonly toBeat: number;
  readonly midi: number;
};

export type PitchChartPoint = { readonly beat: number; readonly midi: number };

export type PitchChart = {
  readonly source: "offline" | "host";
  readonly title: string;
  readonly notes: readonly PitchChartNote[];
  readonly targetIndex: number;
  readonly before: readonly PitchChartPoint[];
  readonly after: readonly PitchChartPoint[];
  readonly unchanged: readonly (readonly PitchChartPoint[])[];
  readonly summary: string;
};

Chart.register(LineController, LineElement, LinearScale, PointElement);

const WIDTH_PX = 832;
const PIXEL_RATIO = 2;
const MARGIN_PX = 26;
const PANEL_WIDTH_PX = WIDTH_PX - 2 * MARGIN_PX;
const PANEL_HEIGHT_PX = 254;


const color = {
  page: "#f1f5f9",
  panel: "#ffffff",
  ink: "#131f32",
  muted: "#415368",
  grid: "#e1e7ef",
  boundary: "#7a8ca2",
  target: "#eaf4ff",
  sourceBg: "#dcebf8",
  sourceInk: "#24476b",
};

const style = {
  reference: { ink: "#566e8c", dash: [2, 4], width: 2, order: 4 },
  unchanged: { ink: "#505b68", dash: [], width: 2, order: 3, marker: "circle", radius: 2.6 },
  before: { ink: "#9b4014", dash: [7, 4], width: 2.5, order: 2, marker: "rectRot", radius: 5 },
  after: { ink: "#0759ab", dash: [], width: 2.5, order: 1, marker: "circle", radius: 3 },
} satisfies Record<string, {
  ink: string;
  dash: number[];
  width: number;
  order: number;
  marker?: "circle" | "rectRot";
  radius?: number;
}>;

type SeriesStyle = (typeof style)[keyof typeof style];
type PlotPoint = { x: number; y: number };
type Series = ChartDataset<"line", PlotPoint[]>;
type Bounds = { min: number; max: number };

function segments(points: readonly PitchChartPoint[], appearance: SeriesStyle, y: (midi: number) => number): Series {
  const hasKnots = "marker" in appearance;
  return {
    data: points.map(({ beat, midi }) => ({ x: beat, y: y(midi) })).sort((a, b) => a.x - b.x),
    order: appearance.order,
    borderColor: appearance.ink,
    borderDash: appearance.dash,
    borderWidth: appearance.width,
    pointStyle: hasKnots ? appearance.marker : false,
    pointRadius: hasKnots ? appearance.radius : 0,
    pointBorderColor: appearance.ink,
    pointBorderWidth: 1.4,
    pointBackgroundColor: appearance === style.before ? color.panel : appearance.ink,
    tension: 0,
    spanGaps: false,
    clip: 0,
  };
}

const beatAxis = "项目绝对拍位（四分音符为 1 拍，零基）";
const beatLabels = new Intl.NumberFormat("en-US", { maximumFractionDigits: 6, useGrouping: false });
const boundaryDash = [4, 4];

function renderPanel(
  data: PitchChart,
  target: PitchChartNote,
  x: Bounds,
  y: Bounds,
  font: string,
  detail: boolean,
) {
  const canvas = createCanvas(PANEL_WIDTH_PX, PANEL_HEIGHT_PX);
  const toY = detail ? (midi: number) => (midi - target.midi) * CENTS_PER_SEMITONE : (midi: number) => midi;
  const notes = detail ? [target] : data.notes;
  const boundaries = new Set(notes.flatMap(({ fromBeat, toBeat }) => [fromBeat, toBeat]));
  const noteGuides: Plugin<"line"> = {
    id: "pitch-note-guides",
    beforeDraw({ ctx, chartArea, scales }) {
      const { top, bottom } = chartArea;
      const from = scales.x.getPixelForValue(target.fromBeat);
      const to = scales.x.getPixelForValue(target.toBeat);
      ctx.save();
      ctx.fillStyle = color.target;
      ctx.fillRect(from, top, to - from, bottom - top);
      ctx.restore();
    },
    beforeDatasetsDraw({ ctx, chartArea, scales }) {
      const { top, bottom } = chartArea;
      ctx.save();
      ctx.strokeStyle = color.boundary;
      ctx.lineWidth = 1;
      ctx.setLineDash(boundaryDash);
      ctx.beginPath();
      for (const beat of boundaries) {
        const px = scales.x.getPixelForValue(beat);
        ctx.moveTo(px, top);
        ctx.lineTo(px, bottom);
      }
      ctx.stroke();
      ctx.restore();
    },
  };
  const datasets = [
    ...notes.map(({ fromBeat, toBeat, midi }) => segments([
      { beat: fromBeat, midi }, { beat: toBeat, midi },
    ], style.reference, toY)),
    ...data.unchanged.map((points) => segments(points, style.unchanged, toY)),
    ...(data.before.length ? [segments(data.before, style.before, toY)] : []),
    segments(data.after, style.after, toY),
  ];
  const tick = { color: color.muted, font: { family: font, size: 13 }, padding: 7 };
  const axisTitle = { display: true, color: color.ink, font: { family: font, size: 14 } };
  const grid = { color: color.grid, tickLength: 4 };
  const border = { color: color.boundary };
  // BasicPlatform 只需原生画布的 2D 接口；Chart.js 的入口类型限定为 DOM 画布。
  const item = canvas as unknown as ConstructorParameters<typeof Chart<"line">>[0];
  const chart = new Chart<"line", PlotPoint[]>(item, {
    type: "line",
    platform: BasicPlatform,
    plugins: [noteGuides],
    data: { datasets },
    options: {
      animation: false,
      responsive: false,
      devicePixelRatio: PIXEL_RATIO,
      events: [],
      parsing: false,
      layout: { autoPadding: false, padding: { top: 36, right: 20, bottom: 4, left: 9 } },
      scales: {
        x: {
          type: "linear", ...x, grid, border,
          ticks: {
            ...tick, align: "inner", maxRotation: 0, maxTicksLimit: 9,
            callback: (value) => typeof value === "number" ? beatLabels.format(value) : value,
          },
          title: { ...axisTitle, text: beatAxis },
        },
        y: {
          type: "linear", ...y, grid, border,
          afterFit: (scale) => { scale.width = 72; },
          ticks: detail ? {
            ...tick, count: 7,
            callback: (value) => typeof value === "number" && value > 0 ? `+${value}` : value,
          } : { ...tick, maxTicksLimit: 8 },
          title: { ...axisTitle, text: detail ? "相对目标音符（音分）" : "绝对 MIDI 音高（半音）" },
        },
      },
    },
  });
  // destroy 会清空图层，先合成到输出画布。
  return { canvas, chart };
}

function fitLines(ctx: SKRSContext2D, text: string, width: number): string[] {
  return text.split(/\r?\n/).flatMap((paragraph) => {
    const lines: string[] = [];
    let line = "";
    for (const char of paragraph) {
      if (line && ctx.measureText(line + char).width > width) {
        lines.push(line.trimEnd());
        line = "";
      }
      if (line || char.trim()) line += char;
    }
    return [...lines, line];
  });
}

function legend(ctx: SKRSContext2D, font: string, top: number, hasBefore: boolean) {
  const items = [
    { label: "音符边界", ink: color.boundary, dash: boundaryDash },
    { label: "音符基准", ...style.reference },
    { label: "未改控制", ...style.unchanged },
    { label: hasBefore ? "改前控制" : "改前未设控制（见音符基准）", ...(hasBefore ? style.before : style.reference) },
    { label: "改后控制", ...style.after },
  ];
  let x = MARGIN_PX;
  ctx.font = `14px ${font}`;
  for (const item of items) {
    const center = top + 8;
    ctx.save();
    ctx.strokeStyle = item.ink;
    ctx.lineWidth = "width" in item ? item.width : 1;
    ctx.setLineDash(item.dash);
    ctx.beginPath();
    if ("width" in item) {
      ctx.moveTo(x, center);
      ctx.lineTo(x + 27, center);
    } else {
      ctx.moveTo(x + 13.5, center - 8);
      ctx.lineTo(x + 13.5, center + 8);
    }
    ctx.stroke();
    if ("marker" in item) {
      ctx.setLineDash([]);
      ctx.beginPath();
      const mid = x + 13.5;
      if (item.marker === "circle") {
        ctx.arc(mid, center, item.radius, 0, 2 * Math.PI);
        ctx.fillStyle = item.ink;
      } else {
        ctx.moveTo(mid, center - item.radius);
        ctx.lineTo(mid + item.radius, center);
        ctx.lineTo(mid, center + item.radius);
        ctx.lineTo(mid - item.radius, center);
        ctx.closePath();
        ctx.fillStyle = color.page;
      }
      ctx.fill();
      ctx.stroke();
    }
    ctx.restore();
    ctx.fillStyle = color.ink;
    ctx.fillText(item.label, x + 33, top);
    x += 33 + ctx.measureText(item.label).width + 21;
  }
}

/** 将读回的音高控制点渲染为内存 PNG；目标索引对应音符的 indexInGroup。 */
export function renderPitchChart(data: PitchChart): Buffer {
  const target = data.notes.find((note) => note.indexInGroup === data.targetIndex);
  if (!target) throw new RangeError("目标音符不在绘图数据中");

  const overviewX = { min: data.notes[0].fromBeat, max: data.notes[0].toBeat };
  const pitchPadding = 1.5;
  const overviewY = { min: Infinity, max: -Infinity };
  for (const note of data.notes) {
    overviewX.min = Math.min(overviewX.min, note.fromBeat);
    overviewX.max = Math.max(overviewX.max, note.toBeat);
    overviewY.min = Math.min(overviewY.min, note.midi - pitchPadding);
    overviewY.max = Math.max(overviewY.max, note.midi + pitchPadding);
  }
  const detailX = { min: target.fromBeat, max: target.toBeat };
  let detailDepth = pitchPadding * CENTS_PER_SEMITONE;
  for (const series of [data.before, data.after, ...data.unchanged]) {
    for (const { beat, midi } of series) {
      if (beat < overviewX.min || beat > overviewX.max) continue;
      overviewY.min = Math.min(overviewY.min, midi);
      overviewY.max = Math.max(overviewY.max, midi);
      if (beat >= detailX.min && beat <= detailX.max) {
        detailDepth = Math.max(detailDepth, Math.ceil(Math.abs(midi - target.midi) * CENTS_PER_SEMITONE));
      }
    }
  }
  const detailY = { min: -detailDepth, max: detailDepth };
  const font = ["Microsoft YaHei", "Noto Sans SC", "Microsoft JhengHei", "SimHei", "PingFang SC"]
    .find((family) => GlobalFonts.has(family)) ?? "sans-serif";

  const canvas = createCanvas(WIDTH_PX * PIXEL_RATIO, 1);
  const ctx = canvas.getContext("2d");
  ctx.font = `bold 28px ${font}`;
  const title = fitLines(ctx, data.title, PANEL_WIDTH_PX);
  ctx.font = `16px ${font}`;
  const summary = fitLines(ctx, data.summary, PANEL_WIDTH_PX);
  const titleTop = 56;
  const summaryTop = titleTop + title.length * 36 + 6;
  const legendTop = summaryTop + summary.length * 23 + 16;
  const overviewTop = legendTop + 30;
  const detailTop = overviewTop + PANEL_HEIGHT_PX + 12;
  const footerTop = detailTop + PANEL_HEIGHT_PX + 14;
  const height = footerTop + 34;
  canvas.height = height * PIXEL_RATIO;
  ctx.scale(PIXEL_RATIO, PIXEL_RATIO);
  ctx.textBaseline = "top";
  ctx.fillStyle = color.page;
  ctx.fillRect(0, 0, WIDTH_PX, height);

  const source = data.source === "host" ? "实机读回 · SynthV" : "离线夹具 · Lua 读回";
  ctx.font = `bold 13px ${font}`;
  ctx.fillStyle = color.sourceBg;
  ctx.beginPath();
  ctx.roundRect(MARGIN_PX, 20, ctx.measureText(source).width + 20, 25, 5);
  ctx.fill();
  ctx.fillStyle = color.sourceInk;
  ctx.fillText(source, MARGIN_PX + 10, 24);
  ctx.font = `bold 28px ${font}`;
  ctx.fillStyle = color.ink;
  title.forEach((line, i) => ctx.fillText(line, MARGIN_PX, titleTop + i * 36));
  ctx.font = `16px ${font}`;
  ctx.fillStyle = color.muted;
  summary.forEach((line, i) => ctx.fillText(line, MARGIN_PX, summaryTop + i * 23));
  legend(ctx, font, legendTop, data.before.length > 0);

  for (const panel of [
    { top: overviewTop, title: "全局音高 · 浅蓝区为目标音符", x: overviewX, y: overviewY, detail: false },
    { top: detailTop, title: "目标音符放大 · 0 音分为音符基准", x: detailX, y: detailY, detail: true },
  ]) {
    ctx.fillStyle = color.panel;
    ctx.fillRect(MARGIN_PX, panel.top, PANEL_WIDTH_PX, PANEL_HEIGHT_PX);
    const layer = renderPanel(data, target, panel.x, panel.y, font, panel.detail);
    try {
      ctx.drawImage(layer.canvas, MARGIN_PX, panel.top, PANEL_WIDTH_PX, PANEL_HEIGHT_PX);
    } finally {
      layer.chart.destroy();
    }
    ctx.fillStyle = color.ink;
    ctx.font = `bold 15px ${font}`;
    ctx.fillText(panel.title, MARGIN_PX + 15, panel.top + 10);
  }
  ctx.font = `13px ${font}`;
  ctx.fillStyle = color.muted;
  ctx.fillText("标记为读回的控件坐标，连线显示每个控件的形状。", MARGIN_PX, footerTop);
  return canvas.toBuffer("image/png");
}
