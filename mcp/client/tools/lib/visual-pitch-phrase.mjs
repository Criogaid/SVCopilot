// 四个音符按工程四分音符拍位排列。第二个音留在选区之外，用来核对目标定位。
export const visualPhrase = {
  notes: [
    { beat: 2, duration: 1, midi: 62, detuneCents: 0 },
    { beat: 3, duration: 0.25, midi: 58, detuneCents: 0 },
    { beat: 3.5, duration: 1, midi: 64, detuneCents: 15 },
    { beat: 5, duration: 2, midi: 66, detuneCents: 0 },
  ],
  selectedNativeIndices: [4, 1, 3],
  existing: { beat: 3.75, midi: 64.15, points: [[0, 0], [0.125, 0.15], [0.25, 0]] },
};
