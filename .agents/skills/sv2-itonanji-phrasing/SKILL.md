---
name: sv2-itonanji-phrasing
description: Use when studying イトナンジ_ITONANJI (itonanji_music) or adapting phrasing from their videos to a Japanese SynthV performance, including Kasane Teto fast diction, crying-voice (哭腔) pitch gestures and repeated lines.
---

# イトナンジの歌い回し

Take a named reference or desired effect and a target phrase if supplied. Return a time-coded observation, one transferable musical decision, and a way to reject it. For study alone, stop there. When the user requests an edit, audition the smallest authorized change on a separate candidate.

## Choose the musical decision

Use the linked upload’s clock. When working from the notes alone, attribute the observations to the case study and say what remains unheard or unseen. For a new recording, check the uploader and credits, listen at normal speed and look at adjacent frames before proposing a transfer.

Start with [上行、词尾、短音起伏与呼吸](references/phrases.md) for the first four cases. For consonants and closures use [快句与促音](references/articulation.md). For repetition, duet entries or a complete song use [重复词与分句](references/contrasts.md).
For a crying or wailing line (哭腔), or when the notes are right but the emotion is missing, use [《熱異常》的哭腔音高动作](references/crying.md).
When the user asks to replicate a whole passage rather than borrow one decision, follow [复刻流程与坑](references/replicate.md): it adds score import, pitch extraction, sparse curve fitting, per-note comparison and layer-by-layer listening.

| Intent | Inspect first | First experiment on the target |
|---|---|---|
| One rising cry, many notated steps | 「歪なわけ、教えてあげる」 opening. Count attacks separately from notes. | Preserve one consonant and carry the vowel through the existing ascent. Check that the next fast word can start cleanly. |
| Repetition that moves forward | Both 「遠い」 in 「夜明けと蛍」. Compare time available before the next word. | Give one ending room and let the other run into the next consonant. Use existing durations before considering a score change. |
| A catch on a high syllable | 「ロウワー」. Compare the two short れ vowels with the longer に. | On a stable target vowel, test a brief pitch gesture inside its voiced part. Keep the attack and the next syllable as controls. |
| Same line, different landing | The two ね endings in 「いますぐ輪廻」. Locate the release, gap, breath and next attack separately. | Try one change to the release inside the available time. Keep the following attack fixed. |
| A dense run loses words | 「初音ミクの消失」 and 「秒針を噛む」. Compare し before a stop, a liquid and a closure. | Protect the consonant and the following release. Shorten a voiced portion only where the target actually has one. |
| A pause and a geminate in the same breath | 「三日月ステップ」. Compare the gap before いっぽ with the closure inside it. | Diagnose the two intervals separately. Leave the one that already works alone. |
| A repeated word builds insistence | 「ローリンガール」 changes the entry, 「プロポーズ」 redistributes the final group. | Keep the next downbeat. Test one entry or one sustained vowel on the chosen occurrence. |
| A crying line sounds correct but flat | 「熱異常」 0–22 s. Classify each note by its melodic relation: leap up, step down, fast neighbour. | Add one gesture type as sparse `pitchDelta` points on one phrase, such as a lower-appoggiatura approach and collapsing tail on the leap. |
| Switching voices or a bigger last chorus | 「チューリングラブ」 and 「満月みたいに魅せて」. Check unison, changed text and the preceding silence. | Listen with and without the lead-in. Resolve a lyric, scoring or arrangement difference before attributing it to a vocal setting. |

## Transfer and check

1. Mark the last audible vowel before the gesture, the important vowel, and the next consonant. Match the target by **role and available duration**. When the word or singer changes, check the new pronunciation, slot mapping and neighboring notes. If the target is missing, name the track, word or occurrence needed before writing.
2. Label what the screen shows, what the recording supports, and what is your own experiment. Note boxes describe the score. A visible curve may include generated pitch or an unlabeled lane. A mix or separated vocal cannot identify a parameter preset, a manual edit, or a voicebank version. Credit the original song separately from the interpretation.
3. Keep the target's words, notes, voice, takes, existing automation, mixer and export settings outside the agreed change. A request about singing leaves gain, pan, channel count and loudness untouched unless specifically requested. If the effect needs a different melody or note split, describe the dependency and give a score-preserving trial first.
4. For [listening only](../sv2-phrase-critique/SKILL.md), report the most useful contrast and the unresolved alternative. For authorized work, use the existing [phoneme](../sv2-phoneme-edit/SKILL.md) or [pitch](../sv2-pitch-editing/SKILL.md) procedure, then [verify the candidate](../sv2-render-review/SKILL.md). Compare the same words at unchanged gain, including a neighboring unedited phrase and two baseline renders. Keep the baseline if diction, pitch landing or the next entry gets worse, or if the apparent improvement falls within baseline variation.

A useful handoff names the reference time, target word and occurrence, one variable, what must stay fixed, and what to listen for. Offer a concrete test even when no source project is public.
