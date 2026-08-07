// T07 时变颤音的生产模块入口（seconds 域）。
//
// 业务定义唯一集中在 model.js；这里只做转出，不再逐层包一次同名函数——包装层除了
// 多一跳调用没有任何领域价值。文件路径与导出名保持不变：T07 evidence 按名点到
// integratedLinearFrequencyPhase 与 timeVaryingVibrato，测试也按此路径导入。
export {
  integratedLinearFrequencyPhase,
  timeVaryingVibrato,
} from "./model.js";
