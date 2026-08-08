// 共享 NoteGroup 的工程级扫描与显式确认默认值由此模块统一持有。
export const SHARED_TARGET_CONFIRMATION_POLICY = Object.freeze({ default: false });

export async function scanTargetOccurrences(capture, project, targetUuid) {
  const occurrences = [];
  const trackCount = await capture.call(project, "getNumTracks");
  for (let trackIndex = 0; trackIndex < trackCount; trackIndex += 1) {
    const track = await capture.call(project, "getTrack", [trackIndex + 1], {
      inferredType: "Track",
    });
    const groupCount = await capture.call(track, "getNumGroups");
    for (let groupIndex = 0; groupIndex < groupCount; groupIndex += 1) {
      const reference = await capture.call(track, "getGroupReference", [groupIndex + 1], {
        inferredType: "NoteGroupReference",
      });
      if (await capture.call(reference, "isInstrumental")) continue;
      const target = await capture.call(reference, "getTarget", [], {
        inferredType: "NoteGroup",
      });
      if ((await capture.call(target, "getUUID")) !== targetUuid) continue;
      occurrences.push({
        trackIndex,
        groupIndex,
        timeOffsetBlick: await capture.call(reference, "getTimeOffset"),
      });
    }
  }
  return occurrences;
}
