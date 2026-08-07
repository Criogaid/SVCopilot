// 和声规划与分析共享同一套升号拼写和调式半音集合，避免 schema 与算法各自维护。
export const SHARP_PITCH_CLASS_NAMES = Object.freeze([
  "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
]);

// 七种调式 + harmonic/melodic minor + 五声、blues、whole-tone、chromatic。
// 半音集合由标准乐理独立给出；外部脚本只佐证目录存在，不作为正确性来源。
export const HARMONY_SCALE_TYPES = Object.freeze({
  ionian: Object.freeze([0, 2, 4, 5, 7, 9, 11]),
  dorian: Object.freeze([0, 2, 3, 5, 7, 9, 10]),
  phrygian: Object.freeze([0, 1, 3, 5, 7, 8, 10]),
  lydian: Object.freeze([0, 2, 4, 6, 7, 9, 11]),
  mixolydian: Object.freeze([0, 2, 4, 5, 7, 9, 10]),
  aeolian: Object.freeze([0, 2, 3, 5, 7, 8, 10]),
  locrian: Object.freeze([0, 1, 3, 5, 6, 8, 10]),
  harmonic_minor: Object.freeze([0, 2, 3, 5, 7, 8, 11]),
  melodic_minor: Object.freeze([0, 2, 3, 5, 7, 9, 11]),
  major_pentatonic: Object.freeze([0, 2, 4, 7, 9]),
  minor_pentatonic: Object.freeze([0, 3, 5, 7, 10]),
  blues: Object.freeze([0, 3, 5, 6, 7, 10]),
  whole_tone: Object.freeze([0, 2, 4, 6, 8, 10]),
  chromatic: Object.freeze([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]),
});

export const HARMONY_SCALE_NAMES = Object.freeze(Object.keys(HARMONY_SCALE_TYPES));
