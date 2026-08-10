import {
  COMPUTED_PITCH_WAIT_KINDS,
  MUTATION_PROCESSING_WAIT_KINDS,
  PROCESSING_WAIT_TIMING_POLICY,
} from "../contracts/processing-policy.js";

type OptionSchema = Readonly<Record<string, unknown>>;
type ToolOptionSchemas = Readonly<Record<string, OptionSchema>>;

const TIMING_OPTION_SCHEMAS = Object.freeze({
  timeoutMs: Object.freeze({
    type: "integer",
    minimum: PROCESSING_WAIT_TIMING_POLICY.timeoutMs.minimum,
    maximum: PROCESSING_WAIT_TIMING_POLICY.timeoutMs.maximum,
  }),
  pollIntervalMs: Object.freeze({
    type: "integer",
    minimum: PROCESSING_WAIT_TIMING_POLICY.pollIntervalMs.minimum,
    maximum: PROCESSING_WAIT_TIMING_POLICY.pollIntervalMs.maximum,
  }),
});

const TIMED_MUTATION_OPTION_SCHEMAS = Object.freeze({
  atomic: Object.freeze({ type: "boolean" }),
  waitFor: Object.freeze({ enum: MUTATION_PROCESSING_WAIT_KINDS }),
  ...TIMING_OPTION_SCHEMAS,
});

const PLAN_EXECUTION_OPTIONS_BY_TOOL: Readonly<Record<string, ToolOptionSchemas>> = Object.freeze({
  sv_patch_notes: TIMED_MUTATION_OPTION_SCHEMAS,
  sv_patch_parameter_curves: Object.freeze({
    atomic: Object.freeze({ type: "boolean" }),
    undoLabel: Object.freeze({ type: "string", maxLength: 200 }),
  }),
  sv_patch_pitch_controls: Object.freeze({
    atomic: Object.freeze({ const: true }),
    waitFor: Object.freeze({ enum: COMPUTED_PITCH_WAIT_KINDS }),
    ...TIMING_OPTION_SCHEMAS,
  }),
  sv_restructure_notes: TIMED_MUTATION_OPTION_SCHEMAS,
});

const EMPTY_OPTIONS: ToolOptionSchemas = Object.freeze({});

// PlanRef 的 resolver 与公开 schema 共用此目标策略；业务服务仍负责最终语义校验。
export function planExecutionOptionsFor(targetTool: string): ToolOptionSchemas {
  return PLAN_EXECUTION_OPTIONS_BY_TOOL[targetTool] ?? EMPTY_OPTIONS;
}
