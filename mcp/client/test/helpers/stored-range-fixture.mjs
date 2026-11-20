export function createStoredRange(store, {
  noteFingerprints,
  uuid,
  quarterBlick,
  timeOffsetBlick = 0,
  meterMarks = [{ position: 0, positionBlick: 0, numerator: 4, denominator: 4 }],
  extraOccurrenceWithNotes = false,
}) {
  const stored = store.create({
    epoch: 1,
    scope: { kind: "range" },
    observedAt: new Date(1000).toISOString(),
    context: { kind: "range", occurrences: [] },
  });
  const primary = {
    occurrence: 0,
    trackIndex: 0,
    groupIndex: 0,
    targetGroupUuid: uuid,
    timeOffsetBlick,
    pitchOffsetSemitone: 0,
    sharedTargetOccurrences: [0],
    noteFingerprints,
  };
  stored.context.occurrences.push(primary);
  if (extraOccurrenceWithNotes) {
    stored.context.occurrences.push({
      ...primary,
      occurrence: 1,
      groupIndex: 1,
      sharedTargetOccurrences: [0, 1],
      noteFingerprints: noteFingerprints.map((fingerprint) => ({ ...fingerprint })),
    });
  }
  stored.context.quarterBlick = quarterBlick;
  stored.context.meterMarks = meterMarks;
  stored.context.tempoMarks = [{ positionBlick: 0, positionSeconds: 0, bpm: 120 }];
  return stored;
}
