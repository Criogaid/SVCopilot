"""
wasapi_recorder.py - Windows 原生 WASAPI Loopback 录音与声学特征提取原型服务
突破 Synthesizer V Studio "perception: human_only" 听觉盲区
"""
import soundcard as sc
import soundfile as sf
import numpy as np
import scipy.signal
import os
import time

def capture_wasapi_loopback(duration_sec=3.0, sample_rate=44100, output_wav=None):
    """
    通过 Windows WASAPI Loopback 录制当前声卡扬声器输出的混音 PCM 音频
    """
    speaker = sc.default_speaker()
    loopback_mic = sc.get_microphone(id=str(speaker.id), include_loopback=True)
    num_frames = int(duration_sec * sample_rate)

    print(f"[WASAPI] 正在通过 [{speaker.name}] 回环录音 {duration_sec} 秒...")
    pcm_data = loopback_mic.record(numframes=num_frames, samplerate=sample_rate)

    # pcm_data 为 float32，形状为 (num_frames, channels)
    mono_audio = np.mean(pcm_data, axis=1)

    # 提取基本声学特征
    rms_energy = np.sqrt(np.mean(mono_audio ** 2))
    peak_amplitude = np.max(np.abs(mono_audio))

    print(f"[Acoustics] RMS 能量: {rms_energy:.6f}, 峰值: {peak_amplitude:.6f}")

    if output_wav:
        os.makedirs(os.path.dirname(os.path.abspath(output_wav)), exist_ok=True)
        sf.write(output_wav, pcm_data, sample_rate)
        print(f"[Output] 音频已保存至: {output_wav}")

    return {
        "sample_rate": sample_rate,
        "duration_sec": duration_sec,
        "rms_energy": float(rms_energy),
        "peak_amplitude": float(peak_amplitude),
        "has_sound": bool(peak_amplitude > 1e-4)
    }

if __name__ == "__main__":
    out_file = os.path.join(os.path.dirname(__file__), "test_capture.wav")
    report = capture_wasapi_loopback(duration_sec=1.0, output_wav=out_file)
    print("Feature Report:", report)
