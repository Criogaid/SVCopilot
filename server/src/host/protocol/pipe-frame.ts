// PIPE 帧上限（bridge transport 的物理约束）。
//
// 为什么它需要自己的叶子模块，而不是留在 transport-pipe.js 里：
//   - SurfaceIoPolicy 注册表需要同一个数字来给 bridge opcode 登记 frame 上限，但它是
//     审计用的，一条门禁禁止任何 handler 导入它——所以常量的家不能在那边。
//   - transport-pipe.js 也不能当家：它 import node:net 和 node:events，让审计注册表
//     和 resources.ts 的 limits 表为了一个整数去拉一整套 socket 实现是不划算的。
//   - 因此照 response-budget.js 已经确立的形状办：零依赖叶子模块，由 transport 实现、
//     审计注册表、public limits 表三方各自导入同一个值。
//
// 这条边界漂移的后果是静默的帧截断（写侧拒绝的阈值与读侧缓冲的阈值不一致），
// 所以三处必须是同一个绑定，而不是三个恰好相等的字面量。

/** 单条 bridge 帧的最大 UTF-8 字节数。读写双向、命令与结果同限。 */
export const MAX_PIPE_FRAME_BYTES = 64 * 1024;
