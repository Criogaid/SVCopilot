# dr_mp3 0.7.5 (unreleased)

Unmodified upstream single-file MP3 decoder from
<https://github.com/mackron/dr_libs/blob/7f032b984ae5dd3ab8a58721375aca9200f91965/dr_mp3.h>.
Choice of public domain (Unlicense) or MIT-0; both texts are at the end of the file.

Verified upstream Git blob ID (`git hash-object dr_mp3.h`): `9cd8fcae6cefe6fed2e59960612d199ed539aa2b`.

`server/src/sv_audio.c` compiles the implementation with `DR_MP3_FLOAT_OUTPUT` and reads files with
`drmp3_init_file_w` / `drmp3_read_pcm_frames_f32`, which skip the encoder delay and padding named in the
Xing/Info tag. It reads one field directly, `delayInPCMFrames`, to tell whether the file had such a tag.
There are no local patches.
