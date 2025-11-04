import numpy as np
import sounddevice as sd
import math


def gen_fsk_signal(bits, f0=4000, f1=6000, bit_dur=0.05, sr=44100, amp=0.5):
    t_bit = np.linspace(0, bit_dur, int(sr * bit_dur), endpoint=False)
    sig = np.empty(0, dtype=np.float32)
    for b in bits:
        f = f1 if b == "1" else f0
        tone = amp * np.sin(2 * np.pi * f * t_bit)
        sig = np.concatenate((sig, tone))
    return sig


def goertzel(samples, sr, freq):
    n = len(samples)
    k = int(0.5 + (n * freq) / sr)
    omega = (2.0 * math.pi * k) / n
    coeff = 2.0 * math.cos(omega)
    s_prev = 0.0
    s_prev2 = 0.0
    for sample in samples:
        s = sample + coeff * s_prev - s_prev2
        s_prev2 = s_prev
        s_prev = s
    power = s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2
    return power


def tx_text_via_fsk(text, f0=4000, f1=6000, bit_dur=0.05, sr=44100):
    data = text.encode("utf-8")
    bits = "".join(f"{b:08b}" for b in data)
    bits = "10101010" + bits + "00000000"
    sig = gen_fsk_signal(bits, f0=f0, f1=f1, bit_dur=bit_dur, sr=sr)
    sd.play(sig, sr)
    sd.wait()


def rx_listen_and_decode(
    duration, f0=4000, f1=6000, bit_dur=0.05, sr=44100, threshold_ratio=2.0
):
    frames = sd.rec(int(duration * sr), samplerate=sr, channels=1, dtype="float32")
    sd.wait()
    samples = frames.flatten()
    n_per_bit = int(sr * bit_dur)
    bits = ""
    for i in range(0, len(samples), n_per_bit):
        chunk = samples[i : i + n_per_bit]
        if len(chunk) < n_per_bit:
            break
        p0 = goertzel(chunk, sr, f0)
        p1 = goertzel(chunk, sr, f1)
        bit = "1" if p1 > p0 * threshold_ratio else "0"
        bits += bit

    start = bits.find("10101010")
    if start == -1:
        return ""
    payload = bits[start + 8 :]
    end = payload.find("00000000")
    if end == -1:
        end = len(payload)
    payload = payload[:end]
    bytes_out = [int(payload[i : i + 8], 2) for i in range(0, len(payload), 8)]
    print(bytes_out)
    return bytes(bytes_out).decode("utf-8", errors="ignore")


if __name__ == "__main__":
    tx_text_via_fsk("hello", f0=4000, f1=6000, bit_dur=0.05)
    rx = rx_listen_and_decode(duration=5.0, f0=4000, f1=6000, bit_dur=0.05)
    print(rx)
