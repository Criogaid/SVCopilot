import { codedError } from "../../foundation/coded-error.js";

interface PhraseNote {
  absOnsetBlick: number;
  absEndBlick: number;
  targetSemitone: number;
  durationBlick: number;
}

export const PHRASE_GAP_QUARTER_POLICY = Object.freeze({
  minimum: 0.25,
  maximum: 8,
  default: 1,
});

export function normalizePhraseGapQuarter(value: unknown): number {
  const normalized = value ?? PHRASE_GAP_QUARTER_POLICY.default;
  if (
    typeof normalized !== "number"
    || !Number.isFinite(normalized)
    || normalized < PHRASE_GAP_QUARTER_POLICY.minimum
    || normalized > PHRASE_GAP_QUARTER_POLICY.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `phraseGapQuarter must be a number between ${PHRASE_GAP_QUARTER_POLICY.minimum} and ${PHRASE_GAP_QUARTER_POLICY.maximum}`
    );
  }
  return normalized;
}

// 休止达到阈值即切分；climax 取最高目标音，并列时取更长音符。
export function segmentPhrases<T extends PhraseNote>(
  notes: readonly T[],
  phraseGapBlick: number
): Array<{ notes: T[]; climax: T }> {
  const phrases: T[][] = [];
  let current: T[] = [];
  for (const note of notes) {
    const previous = current[current.length - 1];
    if (previous && note.absOnsetBlick - previous.absEndBlick >= phraseGapBlick) {
      phrases.push(current);
      current = [];
    }
    current.push(note);
  }
  if (current.length > 0) phrases.push(current);
  return phrases.map((phraseNotes) => ({
    notes: phraseNotes,
    climax: phraseNotes.reduce((best, note) =>
      note.targetSemitone > best.targetSemitone
      || (note.targetSemitone === best.targetSemitone && note.durationBlick > best.durationBlick)
        ? note
        : best
    ),
  }));
}
