/**
 * WAV copies of audio files that Synthesizer V Studio 2 Pro 2.3.1.0 places wrongly, refuses or crashes on.
 *
 * Nothing here touches the host. MP3 goes through dr_mp3, which skips the encoder delay named in the file's
 * Xing/Info tag. The other formats go through Windows' own Media Foundation, loaded on demand because the N
 * editions of Windows come without it.
 */

#define COBJMACROS
#include <windows.h>
#include <shlwapi.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include "sv_audio.h"
#include "sv_project.h"

#define DR_MP3_IMPLEMENTATION
#define DR_MP3_FLOAT_OUTPUT      /* decode to float throughout, so peaks above full scale survive */
#include "dr_mp3.h"

#define ERROR_DECODE  "The audio file could not be decoded; it may be damaged or not the format its extension names."
#define ERROR_WRITE   "Could not write the WAV copy beside the audio file. Check the free space, or copy the file to a " \
                      "folder that can be written to."
#define ERROR_WINDOWS "Windows could not decode this audio file. Convert it to WAV or FLAC first."
#define ERROR_OPUS    "This Ogg file holds Opus audio, which the host imports as silence. Convert it to WAV or FLAC first."
#define ERROR_MEMORY  "Out of memory."
#define NOTE_START    "Imported a WAV copy. The source does not say how much silence its encoder put in front, so the " \
                      "audio may start some tens of ms off; check it against the vocal."

/* ---- WAV writing ---- */

#define WAV_HEADER_BYTES 58
#define WAV_MAX_DATA     (0xFFFFFFFFull - WAV_HEADER_BYTES)

typedef struct {
    HANDLE file;
    uint32_t channels, rate;
    uint64_t frames;
} WavWriter;

static bool write_all(HANDLE file, const void* data, size_t size) {
    DWORD written = 0;
    return size <= MAXDWORD && WriteFile(file, data, (DWORD)size, &written, NULL) && written == size;
}

static void put32(uint8_t* at, uint32_t value) {
    memcpy(at, &value, 4);
}

/* Written with zero frames first, and again with the real count at the end. */
static bool wav_header(const WavWriter* wav) {
    uint32_t frame = wav->channels * 4, data = (uint32_t)(wav->frames * frame);
    uint8_t h[WAV_HEADER_BYTES] = "RIFF....WAVEfmt ....................fact........data....";
    put32(h + 4, WAV_HEADER_BYTES - 8 + data);
    put32(h + 16, 18);
    put32(h + 20, WAVE_FORMAT_IEEE_FLOAT | wav->channels << 16);
    put32(h + 24, wav->rate);
    put32(h + 28, wav->rate * frame);
    put32(h + 32, frame | 32u << 16);
    h[36] = h[37] = 0;                       /* no extra format bytes */
    memcpy(h + 38, "fact", 4);
    put32(h + 42, 4);
    put32(h + 46, (uint32_t)wav->frames);
    memcpy(h + 50, "data", 4);
    put32(h + 54, data);
    LARGE_INTEGER start = { .QuadPart = 0 };
    return SetFilePointerEx(wav->file, start, NULL, FILE_BEGIN) && write_all(wav->file, h, sizeof(h));
}

static bool wav_begin(WavWriter* wav, uint32_t channels, uint32_t rate) {
    wav->channels = channels;
    wav->rate = rate;
    wav->frames = 0;
    return wav_header(wav);
}

static bool wav_write(WavWriter* wav, const float* samples, uint64_t frames) {
    uint32_t frame = wav->channels * 4;
    if ((wav->frames + frames) * frame > WAV_MAX_DATA || !write_all(wav->file, samples, (size_t)(frames * frame))) return false;
    wav->frames += frames;
    return true;
}

/* ---- Decoding ---- */

#define MP3_BLOCK_FRAMES 4096

static const char* decode_mp3(const wchar_t* source, WavWriter* wav, const char** note) {
    drmp3 mp3;
    if (!drmp3_init_file_w(&mp3, source, NULL)) return ERROR_DECODE;
    const char* error = wav_begin(wav, mp3.channels, mp3.sampleRate) ? NULL : ERROR_WRITE;
    float block[MP3_BLOCK_FRAMES * 2];       /* MP3 has at most two channels */
    while (!error) {
        drmp3_uint64 got = drmp3_read_pcm_frames_f32(&mp3, MP3_BLOCK_FRAMES, block);
        if (got == 0) break;
        if (!wav_write(wav, block, got)) error = ERROR_WRITE;
    }
    if (mp3.delayInPCMFrames == 0) *note = NOTE_START;
    drmp3_uninit(&mp3);
    return error;
}

#define AUDIO_STREAM ((DWORD)MF_SOURCE_READER_FIRST_AUDIO_STREAM)
#define MP4_ALAC     0x616C6163u     /* "alac", the first field of the subtype an MP4 file reports */

typedef HRESULT (WINAPI* MFStartupFn)(ULONG version, DWORD flags);
typedef HRESULT (WINAPI* MFShutdownFn)(void);
typedef HRESULT (WINAPI* MFCreateMediaTypeFn)(IMFMediaType** out);
typedef HRESULT (WINAPI* MFCreateSourceReaderFromURLFn)(LPCWSTR url, IMFAttributes* attributes, IMFSourceReader** out);

typedef struct {
    MFStartupFn startup;
    MFShutdownFn shutdown;
    MFCreateMediaTypeFn create_type;
    MFCreateSourceReaderFromURLFn create_reader;
} MediaFoundation;

static bool media_foundation(MediaFoundation* mf) {
    HMODULE platform = LoadLibraryExW(L"mfplat.dll", NULL, LOAD_LIBRARY_SEARCH_SYSTEM32);
    HMODULE reader = LoadLibraryExW(L"mfreadwrite.dll", NULL, LOAD_LIBRARY_SEARCH_SYSTEM32);
    if (!platform || !reader) return false;
    mf->startup = (MFStartupFn)(void*)GetProcAddress(platform, "MFStartup");
    mf->shutdown = (MFShutdownFn)(void*)GetProcAddress(platform, "MFShutdown");
    mf->create_type = (MFCreateMediaTypeFn)(void*)GetProcAddress(platform, "MFCreateMediaType");
    mf->create_reader = (MFCreateSourceReaderFromURLFn)(void*)GetProcAddress(reader, "MFCreateSourceReaderFromURL");
    return mf->startup && mf->shutdown && mf->create_type && mf->create_reader;
}

/* A reader that hands out the first audio stream as float samples; NULL if Windows cannot decode the file. */
static IMFSourceReader* open_reader(const MediaFoundation* mf, const wchar_t* source, bool* lossless) {
    IMFSourceReader* reader = NULL;
    IMFMediaType* native = NULL;
    IMFMediaType* wanted = NULL;
    GUID subtype = { 0 };
    bool ok = SUCCEEDED(mf->create_reader(source, NULL, &reader))
        && SUCCEEDED(IMFSourceReader_SetStreamSelection(reader, (DWORD)MF_SOURCE_READER_ALL_STREAMS, FALSE))
        && SUCCEEDED(IMFSourceReader_SetStreamSelection(reader, AUDIO_STREAM, TRUE))
        && SUCCEEDED(IMFSourceReader_GetNativeMediaType(reader, AUDIO_STREAM, 0, &native))
        && SUCCEEDED(IMFMediaType_GetGUID(native, &MF_MT_SUBTYPE, &subtype))
        && SUCCEEDED(mf->create_type(&wanted))
        && SUCCEEDED(IMFMediaType_SetGUID(wanted, &MF_MT_MAJOR_TYPE, &MFMediaType_Audio))
        && SUCCEEDED(IMFMediaType_SetGUID(wanted, &MF_MT_SUBTYPE, &MFAudioFormat_Float))
        && SUCCEEDED(IMFSourceReader_SetCurrentMediaType(reader, AUDIO_STREAM, NULL, wanted));
    *lossless = subtype.Data1 == MP4_ALAC;
    if (wanted) IMFMediaType_Release(wanted);
    if (native) IMFMediaType_Release(native);
    if (!ok && reader) {
        IMFSourceReader_Release(reader);
        reader = NULL;
    }
    return reader;
}

static bool reader_format(IMFSourceReader* reader, UINT32* channels, UINT32* rate) {
    IMFMediaType* type = NULL;
    bool ok = SUCCEEDED(IMFSourceReader_GetCurrentMediaType(reader, AUDIO_STREAM, &type))
        && SUCCEEDED(IMFMediaType_GetUINT32(type, &MF_MT_AUDIO_NUM_CHANNELS, channels))
        && SUCCEEDED(IMFMediaType_GetUINT32(type, &MF_MT_AUDIO_SAMPLES_PER_SECOND, rate))
        && *channels > 0 && *rate > 0;
    if (type) IMFMediaType_Release(type);
    return ok;
}

/* The next packet as one buffer; *buffer=NULL at the end of the stream. */
static bool next_packet(IMFSourceReader* reader, IMFMediaBuffer** buffer, LONGLONG* time) {
    *buffer = NULL;
    for (;;) {
        DWORD flags = 0;
        IMFSample* sample = NULL;
        if (FAILED(IMFSourceReader_ReadSample(reader, AUDIO_STREAM, 0, NULL, &flags, time, &sample))) return false;
        if (sample) {
            bool ok = SUCCEEDED(IMFSample_ConvertToContiguousBuffer(sample, buffer));
            IMFSample_Release(sample);
            return ok;
        }
        if (flags & (MF_SOURCE_READERF_ENDOFSTREAM | MF_SOURCE_READERF_ERROR)) return !(flags & MF_SOURCE_READERF_ERROR);
    }
}

/* Read up to the first packet with a time above zero, which settles the format and the frames to skip. Media
   Foundation applies an MP4 edit list to the packet times but not to the samples: packets before the edit's start
   all come with time 0 and later ones run behind the sample count by the encoder delay. A packet running ahead of
   the count says nothing reliable (seen with WMA and WebM), so that is ignored. */
static bool probe_start(IMFSourceReader* reader, UINT32* channels, UINT32* rate, uint64_t* skip) {
    uint64_t frames = 0;
    *skip = 0;
    for (;;) {
        IMFMediaBuffer* buffer = NULL;
        LONGLONG time = 0;
        DWORD bytes = 0;
        if (!next_packet(reader, &buffer, &time)) return false;
        if (!buffer) return frames > 0;
        bool ok = SUCCEEDED(IMFMediaBuffer_GetCurrentLength(buffer, &bytes)) && reader_format(reader, channels, rate);
        IMFMediaBuffer_Release(buffer);
        if (!ok) return false;
        if (time > 0) {
            uint64_t at = (uint64_t)llround((double)time * *rate / 1e7);
            if (at + 1 < frames) *skip = frames - at;     /* one frame of slack for the 100 ns clock */
            return true;
        }
        frames += bytes / (4 * *channels);
    }
}

static const char* decode_packets(IMFSourceReader* reader, WavWriter* wav, uint64_t skip) {
    for (;;) {
        IMFMediaBuffer* buffer = NULL;
        LONGLONG time = 0;
        if (!next_packet(reader, &buffer, &time)) return ERROR_WINDOWS;
        if (!buffer) return NULL;
        const char* error = ERROR_WINDOWS;
        UINT32 channels = 0, rate = 0;
        BYTE* data = NULL;
        DWORD bytes = 0;
        if (reader_format(reader, &channels, &rate) && channels == wav->channels && rate == wav->rate
            && SUCCEEDED(IMFMediaBuffer_Lock(buffer, &data, NULL, &bytes))) {
            uint64_t frames = bytes / (4 * channels), drop = skip < frames ? skip : frames;
            skip -= drop;
            error = wav_write(wav, (const float*)data + drop * channels, frames - drop) ? NULL : ERROR_WRITE;
            IMFMediaBuffer_Unlock(buffer);
        }
        IMFMediaBuffer_Release(buffer);
        if (error) return error;
    }
}

static const char* decode_windows(const wchar_t* source, WavWriter* wav, const char** note) {
    MediaFoundation mf;
    if (!media_foundation(&mf)) return ERROR_WINDOWS;
    HRESULT com = CoInitializeEx(NULL, COINIT_MULTITHREADED);
    const char* error = ERROR_WINDOWS;
    if (SUCCEEDED(mf.startup(MF_VERSION, MFSTARTUP_LITE))) {
        bool lossless = false;
        UINT32 channels = 0, rate = 0;
        uint64_t skip = 0;
        IMFSourceReader* reader = open_reader(&mf, source, &lossless);
        bool probed = reader && probe_start(reader, &channels, &rate, &skip);
        if (reader) IMFSourceReader_Release(reader);
        reader = probed ? open_reader(&mf, source, &lossless) : NULL;
        if (reader) {
            error = wav_begin(wav, channels, rate) ? decode_packets(reader, wav, skip) : ERROR_WRITE;
            IMFSourceReader_Release(reader);
        }
        if (skip == 0 && !lossless) *note = NOTE_START;
        mf.shutdown();
    }
    if (SUCCEEDED(com)) CoUninitialize();
    return error;
}

/* ---- Files ---- */

static HANDLE open_shared(const wchar_t* path) {
    return CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                       FILE_ATTRIBUTE_NORMAL, NULL);
}

/* An Ogg page header is 27 bytes plus one length byte for the single packet of the first page. */
static bool holds_opus(const wchar_t* path) {
    char head[36];
    DWORD got = 0;
    HANDLE file = open_shared(path);
    bool ok = file != INVALID_HANDLE_VALUE && ReadFile(file, head, sizeof(head), &got, NULL) && got == sizeof(head);
    if (file != INVALID_HANDLE_VALUE) CloseHandle(file);
    return ok && memcmp(head, "OggS", 4) == 0 && memcmp(head + 28, "OpusHead", 8) == 0;
}

static bool same_contents(const wchar_t* a, const wchar_t* b) {
    enum { BLOCK = 1 << 16 };
    uint8_t* blocks = malloc(2 * BLOCK);
    HANDLE fa = open_shared(a), fb = open_shared(b);
    LARGE_INTEGER sa, sb;
    bool same = blocks && fa != INVALID_HANDLE_VALUE && fb != INVALID_HANDLE_VALUE && GetFileSizeEx(fa, &sa)
                && GetFileSizeEx(fb, &sb) && sa.QuadPart == sb.QuadPart;
    while (same) {
        DWORD ga = 0, gb = 0;
        same = ReadFile(fa, blocks, BLOCK, &ga, NULL) && ReadFile(fb, blocks + BLOCK, BLOCK, &gb, NULL) && ga == gb
               && memcmp(blocks, blocks + BLOCK, ga) == 0;
        if (ga == 0) break;
    }
    if (fa != INVALID_HANDLE_VALUE) CloseHandle(fa);
    if (fb != INVALID_HANDLE_VALUE) CloseHandle(fb);
    free(blocks);
    return same;
}

#define NAME_ATTEMPTS 99

/* Move temp to STEM.wav or the first free "STEM (n).wav"; an identical file already there is used instead. */
static bool settle_name(const wchar_t* temp, const wchar_t* stem, wchar_t* target, size_t capacity, bool* created) {
    for (int n = 1; n <= NAME_ATTEMPTS; n++) {
        int length = n == 1 ? swprintf(target, capacity, L"%ls.wav", stem) : swprintf(target, capacity, L"%ls (%d).wav", stem, n);
        if (length < 0) return false;
        *created = MoveFileExW(temp, target, 0);
        if (*created) return true;
        DWORD problem = GetLastError();
        if (problem != ERROR_ALREADY_EXISTS && problem != ERROR_FILE_EXISTS) return false;
        if (same_contents(temp, target)) {
            DeleteFileW(temp);
            return true;
        }
    }
    return false;
}

static char* to_utf8(const wchar_t* text) {
    int size = WideCharToMultiByte(CP_UTF8, 0, text, -1, NULL, 0, NULL, NULL);
    char* out = size > 0 ? malloc((size_t)size) : NULL;
    if (out) WideCharToMultiByte(CP_UTF8, 0, text, -1, out, size, NULL, NULL);
    return out;
}

typedef const char* (*DecodeFn)(const wchar_t* source, WavWriter* wav, const char** note);

static DecodeFn decoder_for(const wchar_t* extension) {
    static const wchar_t* const windows[] = { L".wma", L".wmv", L".asf", L".wm", L".m4a", L".mp4", L".aac", L".webm" };
    if (CompareStringOrdinal(extension, -1, L".mp3", -1, TRUE) == CSTR_EQUAL) return decode_mp3;
    for (size_t i = 0; i < sizeof(windows) / sizeof(windows[0]); i++) {
        if (CompareStringOrdinal(extension, -1, windows[i], -1, TRUE) == CSTR_EQUAL) return decode_windows;
    }
    return NULL;
}

/* full, stem, temp and target are buffers of SV_PATH_CHARS. */
static void copy_checked(const char* path, wchar_t* full, wchar_t* stem, wchar_t* temp, wchar_t* target, SvAudioCopy* out) {
    if (sv_path_absolute(path, full, temp, "") != NULL) return;
    DWORD attributes = GetFileAttributesW(full);
    if (attributes == INVALID_FILE_ATTRIBUTES || (attributes & FILE_ATTRIBUTE_DIRECTORY)) return;
    const wchar_t* extension = PathFindExtensionW(full);
    DecodeFn decode = decoder_for(extension);
    if (!decode) {
        if (holds_opus(full)) out->error = ERROR_OPUS;
        return;
    }

    wmemcpy(stem, full, (size_t)(extension - full));
    stem[extension - full] = L'\0';
    out->error = ERROR_WRITE;
    if (swprintf(temp, SV_PATH_CHARS, L"%ls.%lu-%lu.tmp", stem, GetCurrentProcessId(), GetCurrentThreadId()) < 0) return;
    WavWriter wav = { .file = CreateFileW(temp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL) };
    if (wav.file == INVALID_HANDLE_VALUE) return;
    out->error = decode(full, &wav, &out->note);
    if (!out->error && wav.frames == 0) out->error = ERROR_DECODE;
    if (!out->error && !wav_header(&wav)) out->error = ERROR_WRITE;
    CloseHandle(wav.file);
    if (!out->error && !settle_name(temp, stem, target, SV_PATH_CHARS, &out->created)) out->error = ERROR_WRITE;
    if (out->error) {
        DeleteFileW(temp);
        return;
    }
    out->path = to_utf8(target);
    if (!out->path) {
        if (out->created) DeleteFileW(target);
        out->error = ERROR_MEMORY;
    }
}

SvAudioCopy sv_audio_copy(const char* path) {
    SvAudioCopy out = { 0 };
    wchar_t* buffers = malloc(sizeof(wchar_t) * SV_PATH_CHARS * 4);
    if (!buffers) {
        out.error = ERROR_MEMORY;
        return out;
    }
    copy_checked(path, buffers, buffers + SV_PATH_CHARS, buffers + 2 * SV_PATH_CHARS, buffers + 3 * SV_PATH_CHARS, &out);
    free(buffers);
    return out;
}

void sv_audio_release(SvAudioCopy* copy, bool discard) {
    if (discard && copy->created && copy->path) {
        wchar_t* wide = malloc(sizeof(wchar_t) * SV_PATH_CHARS);
        if (wide && MultiByteToWideChar(CP_UTF8, 0, copy->path, -1, wide, SV_PATH_CHARS)) DeleteFileW(wide);
        free(wide);
    }
    free(copy->path);
    copy->path = NULL;
}
