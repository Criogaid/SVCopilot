// T06 二阶瞬态的生产模块入口。
//
// 业务定义唯一集中在 model.js。三个同名原语直接转出，不再逐层包一次——包装层除了
// 多一跳调用没有领域价值。文件路径与导出名保持不变：T06 evidence 按名点到
// secondOrderImpulse / secondOrderImpulseDerivative / firstPeakAngularFactor /
// transientFromFirstPeak，测试也按此路径导入。
export {
  firstPeakAngularFactor,
  secondOrderImpulse,
  secondOrderImpulseDerivative,
  TRANSIENT_TAPER_RATIO,
} from "./model.js";

import { compileFirstPeakTransient } from "./model.js";

/**
 * 首峰参数化的瞬态编译。
 *
 * 保留独立包装而非 export alias：alias 之后函数的 .name 会变成
 * compileFirstPeakTransient，而 T06 evidence 与调用方都以 transientFromFirstPeak
 * 这个领域命名为准。多一层调用换取零可见变化，这里是划算的。
 *
 */
export function transientFromFirstPeak(
  parameters: Parameters<typeof compileFirstPeakTransient>[0],
) {
  return compileFirstPeakTransient(parameters);
}

