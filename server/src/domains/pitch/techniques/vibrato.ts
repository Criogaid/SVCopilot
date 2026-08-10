// T07 时变颤音的生产模块入口（seconds 域）。
//
// 类型化导出继续指向 model.js 的同一函数对象，不增加调用层或改变数值路径。
import {
  integratedLinearFrequencyPhase as modelIntegratedLinearFrequencyPhase,
  timeVaryingVibrato as modelTimeVaryingVibrato,
} from "./model.js";

export interface LinearFrequencyPhaseParameters {
  durationSeconds: number;
  rateStartHz: number;
  rateEndHz: number;
  phaseRad?: number;
}

export interface TimeVaryingVibratoParameters {
  startSeconds: number;
  endSeconds: number;
  rateStartHz: number;
  rateEndHz: number;
  depthStartSemitone: number;
  depthEndSemitone: number;
  centerStartSemitone?: number;
  centerEndSemitone?: number;
  phaseRad?: number;
  fadeInSeconds?: number;
  fadeOutSeconds?: number;
}

export const integratedLinearFrequencyPhase: (
  localSeconds: number,
  parameters: LinearFrequencyPhaseParameters
) => number = modelIntegratedLinearFrequencyPhase;

export const timeVaryingVibrato: (
  timeSeconds: number,
  parameters: TimeVaryingVibratoParameters
) => number = modelTimeVaryingVibrato;
