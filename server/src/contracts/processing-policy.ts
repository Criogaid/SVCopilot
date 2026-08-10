export const PROCESSING_KINDS = Object.freeze([
  "phonemes",
  "computedAttributes",
  "computedPitch",
]);
export const PROCESSING_WAIT_KINDS = Object.freeze(["none", ...PROCESSING_KINDS]);
export const MUTATION_PROCESSING_WAIT_KINDS = Object.freeze([
  "none",
  "phonemes",
  "computedAttributes",
]);
export const COMPUTED_PITCH_WAIT_KINDS = Object.freeze(["none", "computedPitch"]);
export const PROCESSING_WAIT_TIMING_POLICY = Object.freeze({
  timeoutMs: Object.freeze({ minimum: 0, maximum: 30_000, defaultValue: 10_000 }),
  pollIntervalMs: Object.freeze({ minimum: 20, maximum: 2_000, defaultValue: 100 }),
});
