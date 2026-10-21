/* Windows process-loopback diagnostic only. No host injection or device-wide
 * fallback. Activation structs below are documented Windows SDK OS contracts,
 * supplied locally because the installed MinGW headers omit them. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <objidl.h>
#include <propidl.h>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cwchar>
#include <cerrno>
#include <filesystem>
#include <new>

struct ProcessLoopbackParams { DWORD targetProcessId; int processLoopbackMode; };
struct AudioActivationParams { int activationType; ProcessLoopbackParams processLoopback; };
static_assert(sizeof(AudioActivationParams) == 12);
static constexpr int activation_process_loopback = 1;
static constexpr int include_target_process_tree = 0;
static constexpr wchar_t process_loopback_device[] = L"VAD\\Process_Loopback";

class Completion final : public IActivateAudioInterfaceCompletionHandler, public IAgileObject {
    std::atomic<ULONG> refs{1};
public:
    HANDLE event = CreateEventW(nullptr, TRUE, FALSE, nullptr);
    AudioActivationParams activation{};
    PROPVARIANT parameters{};
    HRESULT result = E_PENDING;
    IUnknown* activated = nullptr;
    explicit Completion(DWORD pid) {
        activation.activationType = activation_process_loopback;
        activation.processLoopback = {pid, include_target_process_tree};
        parameters.vt = VT_BLOB;
        parameters.blob.cbSize = sizeof(activation);
        parameters.blob.pBlobData = reinterpret_cast<BYTE*>(&activation);
    }
    ~Completion() {
        if (activated) activated->Release();
        if (event) CloseHandle(event);
    }
    HRESULT STDMETHODCALLTYPE QueryInterface(REFIID iid, void** value) override {
        if (!value) return E_POINTER;
        *value = nullptr;
        if (IsEqualIID(iid, IID_IUnknown) ||
            IsEqualIID(iid, __uuidof(IActivateAudioInterfaceCompletionHandler)))
            *value = static_cast<IActivateAudioInterfaceCompletionHandler*>(this);
        else if (IsEqualIID(iid, __uuidof(IAgileObject)))
            *value = static_cast<IAgileObject*>(this);
        else return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    ULONG STDMETHODCALLTYPE AddRef() override { return ++refs; }
    ULONG STDMETHODCALLTYPE Release() override {
        ULONG remaining = --refs;
        if (!remaining) delete this;
        return remaining;
    }
    HRESULT STDMETHODCALLTYPE ActivateCompleted(IActivateAudioInterfaceAsyncOperation* operation) override {
        HRESULT activation_result = E_FAIL;
        HRESULT call = operation->GetActivateResult(&activation_result, &activated);
        result = FAILED(call) ? call : activation_result;
        SetEvent(event);
        return S_OK;
    }
};

static bool parse_u64(const wchar_t* text, unsigned long long& value) {
    if (!text || !*text || *text == L'-' || *text == L'+') return false;
    for (const wchar_t* at = text; *at; ++at) if (*at < L'0' || *at > L'9') return false;
    wchar_t* end = nullptr;
    errno = 0;
    value = std::wcstoull(text, &end, 10);
    return !errno && end && !*end;
}
static unsigned long long creation_time(HANDLE process, bool& valid) {
    FILETIME created{}, exited{}, kernel{}, user{};
    valid = GetProcessTimes(process, &created, &exited, &kernel, &user) != FALSE;
    return (static_cast<unsigned long long>(created.dwHighDateTime) << 32) | created.dwLowDateTime;
}
static bool write_all(HANDLE file, const void* buffer, DWORD bytes) {
    DWORD written = 0;
    return WriteFile(file, buffer, bytes, &written, nullptr) && written == bytes;
}
static void put16(BYTE* at, unsigned value) {
    at[0] = static_cast<BYTE>(value); at[1] = static_cast<BYTE>(value >> 8);
}
static void put32(BYTE* at, unsigned value) {
    put16(at, value); put16(at + 2, value >> 16);
}
static bool write_header(HANDLE file, DWORD bytes) {
    BYTE header[44] = {'R','I','F','F',0,0,0,0,'W','A','V','E','f','m','t',' '};
    put32(header + 4, bytes + 36); put32(header + 16, 16);
    put16(header + 20, WAVE_FORMAT_PCM); put16(header + 22, 2);
    put32(header + 24, 48000); put32(header + 28, 192000);
    put16(header + 32, 4); put16(header + 34, 16);
    header[36]='d'; header[37]='a'; header[38]='t'; header[39]='a';
    put32(header + 40, bytes);
    LARGE_INTEGER zero{};
    return SetFilePointerEx(file, zero, nullptr, FILE_BEGIN) && write_all(file, header, sizeof(header));
}

int wmain(int argc, wchar_t** argv) {
    DWORD pid = 0;
    unsigned seconds = 0;
    unsigned long long expected_time = 0;
    const wchar_t* output = nullptr;
    bool arguments = argc == 9;
    bool seen_pid=false, seen_time=false, seen_seconds=false, seen_output=false;
    for (int i = 1; arguments && i + 1 < argc; i += 2) {
        unsigned long long number = 0;
        if (!std::wcscmp(argv[i], L"--pid") && !seen_pid && parse_u64(argv[i+1], number) && number && number <= MAXDWORD) {
            pid=static_cast<DWORD>(number); seen_pid=true;
        } else if (!std::wcscmp(argv[i], L"--filetime") && !seen_time && parse_u64(argv[i+1], number) && number) {
            expected_time=number; seen_time=true;
        } else if (!std::wcscmp(argv[i], L"--seconds") && !seen_seconds && parse_u64(argv[i+1], number) && number >= 1 && number <= 15) {
            seconds=static_cast<unsigned>(number); seen_seconds=true;
        } else if (!std::wcscmp(argv[i], L"--out") && !seen_output) {
            output=argv[i+1]; seen_output=true;
        } else arguments=false;
    }
    arguments = arguments && seen_pid && seen_time && seen_seconds && seen_output;
    if (!arguments || !std::filesystem::path(output ? output : L"").is_absolute()) {
        std::puts("{\"event\":\"final\",\"status\":\"error\",\"stage\":\"arguments\"}");
        return 2;
    }
    HANDLE process=nullptr, file=INVALID_HANDLE_VALUE, samples_event=nullptr;
    IAudioClient* client=nullptr;
    IAudioCaptureClient* capture=nullptr;
    IActivateAudioInterfaceAsyncOperation* operation=nullptr;
    Completion* completion=nullptr;
    HRESULT status=S_OK, stop_result=S_FALSE;
    const char* stage="identity";
    bool com=false, started=false, ready=false, identity=false, final_identity=false;
    bool header_written=false, file_closed=true, process_closed=true, event_closed=true;
    unsigned long long observed_time=0, frames=0, bytes=0, packets=0;
    unsigned long long silent_packets=0, silent_frames=0, discontinuities=0, timestamp_errors=0;
    DWORD packet_flags=0;
    ULONGLONG start_ticks=0;
    do {
        process=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, FALSE, pid);
        if (!process) { status=HRESULT_FROM_WIN32(GetLastError()); break; }
        bool valid=false;
        observed_time=creation_time(process, valid);
        identity=valid && observed_time==expected_time && WaitForSingleObject(process,0)==WAIT_TIMEOUT;
        if (!identity) { status=E_INVALIDARG; break; }
        stage="output-create";
        file=CreateFileW(output, GENERIC_WRITE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
        if (file==INVALID_HANDLE_VALUE) { status=HRESULT_FROM_WIN32(GetLastError()); break; }
        if (!write_header(file,0)) { status=E_FAIL; break; }
        stage="com";
        status=CoInitializeEx(nullptr,COINIT_MULTITHREADED);
        if (FAILED(status)) break;
        com=true;
        completion=new(std::nothrow) Completion(pid);
        if (!completion) { status=E_OUTOFMEMORY; break; }
        if (!completion->event) { status=HRESULT_FROM_WIN32(GetLastError()); break; }
        stage="activation";
        status=ActivateAudioInterfaceAsync(process_loopback_device,__uuidof(IAudioClient),
                                          &completion->parameters,completion,&operation);
        if (FAILED(status)) break;
        DWORD wait=WaitForSingleObject(completion->event,5000);
        if (wait!=WAIT_OBJECT_0) { status=wait==WAIT_TIMEOUT?HRESULT_FROM_WIN32(WAIT_TIMEOUT):HRESULT_FROM_WIN32(GetLastError()); break; }
        status=completion->result;
        if (FAILED(status)) break;
        if (!completion->activated) { status=E_NOINTERFACE; break; }
        status=completion->activated->QueryInterface(__uuidof(IAudioClient),reinterpret_cast<void**>(&client));
        if (FAILED(status)) break;
        stage="initialize";
        WAVEFORMATEX format{};
        format.wFormatTag=WAVE_FORMAT_PCM; format.nChannels=2; format.nSamplesPerSec=48000;
        format.nAvgBytesPerSec=192000; format.nBlockAlign=4; format.wBitsPerSample=16;
        status=client->Initialize(AUDCLNT_SHAREMODE_SHARED,
                                 AUDCLNT_STREAMFLAGS_LOOPBACK | AUDCLNT_STREAMFLAGS_EVENTCALLBACK,
                                 200000,0,&format,nullptr);
        if (FAILED(status)) break;
        samples_event=CreateEventW(nullptr,FALSE,FALSE,nullptr);
        if (!samples_event) { status=HRESULT_FROM_WIN32(GetLastError()); break; }
        status=client->SetEventHandle(samples_event);
        if (FAILED(status)) break;
        status=client->GetService(__uuidof(IAudioCaptureClient),reinterpret_cast<void**>(&capture));
        if (FAILED(status)) break;
        stage="start";
        if (WaitForSingleObject(process,0)!=WAIT_TIMEOUT) { status=HRESULT_FROM_WIN32(ERROR_PROCESS_ABORTED); break; }
        status=client->Start();
        if (FAILED(status)) break;
        started=true; ready=true; start_ticks=GetTickCount64();
        std::printf("{\"event\":\"ready\",\"pid\":%lu,\"filetime\":%llu,\"captureRate\":48000,\"channels\":2,\"bits\":16,\"mode\":\"include_target_process_tree\",\"startTicks\":%llu}\n",
                    static_cast<unsigned long>(pid),observed_time,static_cast<unsigned long long>(start_ticks));
        std::fflush(stdout);
        stage="capture";
        const ULONGLONG duration=static_cast<ULONGLONG>(seconds)*1000;
        const unsigned long long target_frames=static_cast<unsigned long long>(seconds)*48000;
        while (SUCCEEDED(status) && frames<target_frames && GetTickCount64()-start_ticks<duration) {
            HANDLE waits[2]={samples_event,process};
            ULONGLONG age=GetTickCount64()-start_ticks;
            if (age>=duration) break;
            DWORD remaining=static_cast<DWORD>(duration-age);
            DWORD result=WaitForMultipleObjects(2,waits,FALSE,remaining>50?50:remaining);
            if (result==WAIT_OBJECT_0+1) { status=HRESULT_FROM_WIN32(ERROR_PROCESS_ABORTED); break; }
            if (result==WAIT_FAILED) { status=HRESULT_FROM_WIN32(GetLastError()); break; }
            UINT32 next=0;
            status=capture->GetNextPacketSize(&next);
            while (SUCCEEDED(status) && next && frames<target_frames && GetTickCount64()-start_ticks<duration) {
                BYTE* data=nullptr; UINT32 count=0; DWORD flags=0;
                status=capture->GetBuffer(&data,&count,&flags,nullptr,nullptr);
                if (FAILED(status) || status==AUDCLNT_S_BUFFER_EMPTY) break;
                ++packets; packet_flags|=flags;
                if (flags&AUDCLNT_BUFFERFLAGS_SILENT) ++silent_packets;
                if (flags&AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY) ++discontinuities;
                if (flags&AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR) ++timestamp_errors;
                UINT32 kept=static_cast<UINT32>(target_frames-frames<count?target_frames-frames:count);
                DWORD amount=kept*4;
                bool saved=true;
                if (flags&AUDCLNT_BUFFERFLAGS_SILENT) {
                    const BYTE zeros[4096]={0}; DWORD left=amount;
                    while (left && saved) { DWORD part=left>sizeof(zeros)?sizeof(zeros):left; saved=write_all(file,zeros,part); left-=part; }
                } else saved=data && write_all(file,data,amount);
                if (!saved) status=E_FAIL;
                else { frames+=kept; bytes+=amount; if (flags&AUDCLNT_BUFFERFLAGS_SILENT) silent_frames+=kept; }
                HRESULT released=capture->ReleaseBuffer(count);
                if (SUCCEEDED(status)) status=released;
                if (FAILED(status)) break;
                status=capture->GetNextPacketSize(&next);
            }
        }
    } while (false);
    if (started) { stop_result=client->Stop(); if (SUCCEEDED(status) && FAILED(stop_result)) {status=stop_result; stage="stop";} }
    ULONGLONG elapsed=ready?GetTickCount64()-start_ticks:0;
    if (process) {
        bool valid=false;
        final_identity=creation_time(process,valid)==expected_time && valid && WaitForSingleObject(process,0)==WAIT_TIMEOUT;
        if (ready && !final_identity && SUCCEEDED(status)) { status=HRESULT_FROM_WIN32(ERROR_PROCESS_ABORTED); stage="identity-final"; }
    }
    bool activation_complete=completion && WaitForSingleObject(completion->event,0)==WAIT_OBJECT_0;
    bool activation_pending=operation && !activation_complete;
    if (capture) capture->Release();
    if (client) client->Release();
    if (operation) operation->Release();
    // OS activation retains the agile handler if the bounded wait timed out.
    // Its heap-owned parameters/event survive until the completion is released.
    if (completion) completion->Release();
    if (com) CoUninitialize();
    if (samples_event) event_closed=CloseHandle(samples_event)!=FALSE;
    if (file!=INVALID_HANDLE_VALUE) {
        LARGE_INTEGER end{}; end.QuadPart=static_cast<LONGLONG>(bytes+44);
        header_written=write_header(file,static_cast<DWORD>(bytes)) &&
                       SetFilePointerEx(file,end,nullptr,FILE_BEGIN) && SetEndOfFile(file) && FlushFileBuffers(file);
        file_closed=CloseHandle(file)!=FALSE;
        if ((!header_written || !file_closed) && SUCCEEDED(status)) {status=E_FAIL; stage="wav-finalize";}
    }
    if (process) process_closed=CloseHandle(process)!=FALSE;
    bool cleanup=file_closed && process_closed && event_closed && !activation_pending && (!started || SUCCEEDED(stop_result));
    if (!cleanup && SUCCEEDED(status)) {status=E_FAIL; stage="cleanup";}
    std::printf("{\"event\":\"final\",\"status\":\"%s\",\"stage\":\"%s\",\"hresult\":%ld,\"pid\":%lu,\"filetime\":%llu,\"identityMatched\":%s,\"identityAliveFinal\":%s,\"ready\":%s,\"frames\":%llu,\"bytes\":%llu,\"packets\":%llu,\"packetFlagsOr\":%lu,\"silentPackets\":%llu,\"silentFrames\":%llu,\"discontinuities\":%llu,\"timestampErrors\":%llu,\"elapsedMs\":%llu,\"stopHresult\":%ld,\"activationCompleted\":%s,\"activationPending\":%s,\"wavFinalized\":%s,\"cleanup\":%s}\n",
                SUCCEEDED(status)?"captured":"error",stage,static_cast<long>(status),static_cast<unsigned long>(pid),observed_time,
                identity?"true":"false",final_identity?"true":"false",ready?"true":"false",frames,bytes,packets,
                static_cast<unsigned long>(packet_flags),silent_packets,silent_frames,discontinuities,timestamp_errors,
                static_cast<unsigned long long>(elapsed),static_cast<long>(stop_result),activation_complete?"true":"false",
                activation_pending?"true":"false",header_written?"true":"false",cleanup?"true":"false");
    std::fflush(stdout);
    return SUCCEEDED(status)?0:1;
}
