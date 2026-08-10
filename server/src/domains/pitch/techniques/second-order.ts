// T06 二阶瞬态的生产模块入口。
//
// 业务定义唯一集中在 model.js。类型化导出仍指向原函数对象，不增加调用层；文件路径与
// 导出名保持不变，T06 evidence 继续按名定位。
import {
  compileFirstPeakTransient,
  firstPeakAngularFactor as modelFirstPeakAngularFactor,
  secondOrderImpulse as modelSecondOrderImpulse,
  secondOrderImpulseDerivative as modelSecondOrderImpulseDerivative,
  TRANSIENT_TAPER_RATIO as modelTransientTaperRatio,
} from "./model.js";

export interface SecondOrderImpulseParameters {
  naturalAngularFrequencyRadPerSecond: number;
  dampingRatio: number;
  numeratorRatePerSecond: number;
  onsetSeconds?: number;
}

export type TransientTailPolicy = "reject" | "continuous_taper";

export interface FirstPeakTransientParameters {
  peakSemitone: number;
  peakTimeSeconds: number;
  dampingRatio: number;
  onsetSeconds?: number;
  spanSeconds: number;
  tailPolicy?: TransientTailPolicy;
  maxFitErrorCent?: number;
  sampleIntervalSeconds?: number;
}

export interface CompiledFirstPeakTransient {
  modelParameters: SecondOrderImpulseParameters;
  onsetSeconds: number;
  peakTimeSeconds: number;
  spanSeconds: number;
  tailPolicy: TransientTailPolicy;
  tailLimits: {
    maxTailSemitone: number;
    maxTailSlopeSemitonePerSecond: number;
    maxFitErrorCent: number;
    sampleIntervalSeconds: number;
  };
  taper: {
    family: string;
    ratio: number;
    startSeconds: number;
  } | null;
  valueAt: (timeSeconds: number) => number;
}

export const firstPeakAngularFactor: (dampingRatio: number) => number =
  modelFirstPeakAngularFactor;
export const secondOrderImpulse: (
  timeSeconds: number,
  parameters: SecondOrderImpulseParameters
) => number = modelSecondOrderImpulse;
export const secondOrderImpulseDerivative: (
  timeSeconds: number,
  parameters: SecondOrderImpulseParameters
) => number = modelSecondOrderImpulseDerivative;
export const TRANSIENT_TAPER_RATIO: number = modelTransientTaperRatio;

/**
 * 首峰参数化的瞬态编译。
 *
 * 保留独立包装而非 export alias：alias 之后函数的 .name 会变成
 * compileFirstPeakTransient，而 T06 evidence 与调用方都以 transientFromFirstPeak
 * 这个领域命名为准。
 */
export function transientFromFirstPeak(
  parameters: FirstPeakTransientParameters
): CompiledFirstPeakTransient {
  return compileFirstPeakTransient(parameters);
}
