#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""무달 & 친구들 PC 펫 — 효과음(SFX) 생성기.

외부 오디오 파일·저작권 음원을 전혀 쓰지 않고, 파이썬 표준 라이브러리
(wave · math · struct · random)만으로 귀엽고 포근한 짧은 .wav 파일 12개를
`sfx/` 폴더에 직접 합성합니다.

생성 목록 (22050Hz · 16-bit · mono PCM):
    chest_thump.wav  고도리 전용! 포근한 낮은 북소리 "퉁-퉁!"
    curl_ball.wav    가비 전용! 사르르 돌아 말려지는 소리 + 통통 튀는 마무리
    fluff_shake.wav  몽글 전용! 구름 털이 몽글몽글 흔들리는 보송소리 + 반짝 마무리
    eat.wav          아삭아삭 냠냠 (3번 씹기)
    play.wav         신나는 팡·보잉 (통통 튀는 소리)
    sleep.wav        오르골 자장가 (4개 음)
    yawn.wav         부드럽게 내려가는 하아암~
    tea.wav          따뜻한 찻잔 차임 + 호호 부는 소리
    pout.wav         앙칼진 저음 "흥!"
    dance.wav        신나는 4음 통통 멜로디
    work.wav         타닥타닥 작은 키보드 소리
    greet.wav        반가운 인사 짹짹 (2번 울림)

사용:
    python tools/generate_sfx.py            # sfx/*.wav 생성
    python tools/generate_sfx.py --out DIR  # 다른 폴더에 생성

같은 입력이면 항상 같은 결과가 나오도록 난수 시드를 고정했습니다.
"""
from __future__ import annotations

import argparse
import math
import random
import struct
import wave
from pathlib import Path

RATE = 22050
HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE.parent / "sfx"


# --------------------------------------------------------------------------- #
# 기본 도우미
# --------------------------------------------------------------------------- #
def _samples(duration: float) -> list[float]:
    return [0.0] * max(1, int(round(RATE * duration)))


def _mix(buf: list[float], start: float, part: list[float], gain: float = 1.0) -> None:
    """buf의 start초 지점부터 part를 더한다."""
    offset = int(round(RATE * start))
    for i, v in enumerate(part):
        j = offset + i
        if 0 <= j < len(buf):
            buf[j] += v * gain


def _fade(buf: list[float], fade_in: float = 0.004, fade_out: float = 0.03) -> None:
    n = len(buf)
    fi = min(n, int(RATE * fade_in))
    fo = min(n, int(RATE * fade_out))
    for i in range(fi):
        buf[i] *= i / max(1, fi)
    for i in range(fo):
        buf[n - 1 - i] *= i / max(1, fo)


def _normalize(buf: list[float], peak: float) -> list[float]:
    m = max((abs(v) for v in buf), default=0.0)
    if m <= 1e-9:
        return buf
    k = peak / m
    return [v * k for v in buf]


def _write_wav(path: Path, buf: list[float]) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()
    for v in buf:
        s = int(round(max(-1.0, min(1.0, v)) * 32767.0))
        frames += struct.pack("<h", s)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(frames))
    dur = len(buf) / RATE
    rms = math.sqrt(sum(v * v for v in buf) / max(1, len(buf)))
    return {"file": path.name, "seconds": round(dur, 3), "peak": round(max(abs(v) for v in buf), 3),
            "rms": round(rms, 3), "bytes": path.stat().st_size}


# --------------------------------------------------------------------------- #
# 10가지 효과음 합성
# --------------------------------------------------------------------------- #
def synth_chest_thump() -> list[float]:
    """고도리의 시그니처! 부드러운 이중 저음 북소리 "퉁-퉁!" (0.66초)."""
    buf = _samples(0.66)
    rng = random.Random(101)
    for idx, (start, gain, f_top, f_bot) in enumerate(
        ((0.0, 0.82, 72.0, 52.0), (0.185, 1.0, 78.0, 55.0))
    ):
        n = int(RATE * 0.26)
        part = [0.0] * n
        phase = 0.0
        lp = 0.0
        for i in range(n):
            t = i / RATE
            # 낮은 북소리: 살짝 높은 데서 시작해 빠르게 가라앉는 피치
            f = f_bot + f_top * math.exp(-t / 0.045)
            phase += 2.0 * math.pi * f / RATE
            env = min(1.0, t / 0.005) * math.exp(-t / 0.058)
            body = math.sin(phase) + 0.22 * math.sin(phase * 2.0 + 0.4) * math.exp(-t / 0.03)
            # 손바닥이 닿는 부드러운 '톡' 질감 (아주 짧은 저역 잡음)
            lp += 0.18 * (rng.uniform(-1.0, 1.0) - lp)
            pat = lp * math.exp(-t / 0.009) * 0.9
            part[i] = (body * 0.9 + pat) * env
        _mix(buf, start, part, gain)
    _fade(buf, 0.002, 0.05)
    return _normalize(buf, 0.58)


def synth_curl_ball() -> list[float]:
    """가비의 시그니처! 사르르 돌아 말려지는 소리 + 통통 튀어 오르는 마무리 (0.72초)."""
    buf = _samples(0.72)
    rng = random.Random(606)
    # 1) 돌돌 감기는 바람 소리 — 부드러운 대역 잡음이 위로 스윕
    n = int(RATE * 0.44)
    part = [0.0] * n
    lp = 0.0
    bp = 0.0
    for i in range(n):
        t = i / RATE
        p = t / 0.44
        x = rng.uniform(-1.0, 1.0)
        k = min(0.9, 2.0 * math.pi * (850.0 + 1450.0 * p) / RATE)
        lp += k * (x - lp)
        bp += 0.25 * ((x - lp) - bp)
        env = math.sin(math.pi * p) ** 0.8 if 0.0 < p < 1.0 else 0.0
        part[i] = bp * env
    _mix(buf, 0.0, part, 1.05)
    # 2) 사르르 네 번 감기는 소리
    for start, gain, freq in ((0.0, 0.5, 1450.0), (0.07, 0.44, 1730.0), (0.14, 0.38, 2010.0), (0.21, 0.32, 2290.0)):
        m = int(RATE * 0.05)
        small = [0.0] * m
        for i in range(m):
            t = i / RATE
            env = min(1.0, t / 0.004) * math.exp(-t / 0.014)
            small[i] = math.sin(2.0 * math.pi * freq * t) * env
        _mix(buf, start, small, gain * 0.5)
    # 3) 통통 튀어 오르는 마무리 음 세 개
    for start, f0, f1, dur, gain in ((0.24, 330.0, 640.0, 0.18, 0.7), (0.33, 660.0, 880.0, 0.22, 0.55), (0.44, 880.0, 1174.66, 0.28, 0.5)):
        m = int(RATE * dur)
        tone = [0.0] * m
        phase = 0.0
        for i in range(m):
            t = i / RATE
            f = f0 + (f1 - f0) * (t / dur)
            phase += 2.0 * math.pi * f / RATE
            env = min(1.0, t / 0.005) * math.exp(-t / (dur * 0.55))
            tone[i] = math.sin(phase) * env
        _mix(buf, start, tone, gain * 0.45)
    _fade(buf, 0.003, 0.05)
    return _normalize(buf, 0.40)


def synth_fluff_shake() -> list[float]:
    """몽글의 시그니처! 구름 털이 몽글몽글 부풀며 흔들리는 보송소리 + 반짝 마무리 (0.76초)."""
    buf = _samples(0.76)
    rng = random.Random(707)
    # 1) 보송보송 부풀어 오르는 공기 소리
    n = int(RATE * 0.52)
    part = [0.0] * n
    lp = 0.0
    bp = 0.0
    for i in range(n):
        t = i / RATE
        p = t / 0.52
        x = rng.uniform(-1.0, 1.0)
        k = min(0.9, 2.0 * math.pi * (520.0 + 980.0 * p) / RATE)
        lp += k * (x - lp)
        bp += 0.18 * ((x - lp) - bp)
        env = (min(1.0, p / 0.17) if p < 0.17 else 1.0) * (1.0 - max(0.0, (p - 0.7) / 0.3)) if p < 1.0 else 0.0
        part[i] = bp * env
    _mix(buf, 0.0, part, 0.95)
    # 2) 몽글몽글 다섯 번 흔들리는 소리
    for idx, d in enumerate((0.0, 0.06, 0.12, 0.18, 0.24)):
        m = int(RATE * 0.075)
        puff = [0.0] * m
        for i in range(m):
            t = i / RATE
            env = math.sin(math.pi * t / 0.075) ** 1.2
            puff[i] = math.sin(2.0 * math.pi * (1100.0 + idx * 170.0) * t) * env
        _mix(buf, d, puff, 0.42 - idx * 0.05)
    # 3) 반짝 마무리 음 세 개
    for start, f0, f1, dur, gain in ((0.16, 440.0, 660.0, 0.22, 0.7), (0.30, 660.0, 880.0, 0.24, 0.55), (0.46, 880.0, 1318.5, 0.30, 0.5)):
        m = int(RATE * dur)
        tone = [0.0] * m
        phase = 0.0
        for i in range(m):
            t = i / RATE
            f = f0 + (f1 - f0) * (t / dur)
            phase += 2.0 * math.pi * f / RATE
            env = min(1.0, t / 0.005) * math.exp(-t / (dur * 0.6))
            tone[i] = math.sin(phase) * env
        _mix(buf, start, tone, gain * 0.45)
    _fade(buf, 0.003, 0.05)
    return _normalize(buf, 0.36)


def synth_eat() -> list[float]:
    """아삭아삭 냠냠냠 — 작은 3번의 씹기 (0.62초)."""
    buf = _samples(0.62)
    rng = random.Random(202)
    for start, gain, tone in ((0.0, 0.85, 205.0), (0.19, 1.0, 185.0), (0.38, 0.9, 165.0)):
        n = int(RATE * 0.17)
        part = [0.0] * n
        lp = 0.0
        phase = 0.0
        for i in range(n):
            t = i / RATE
            env = min(1.0, t / 0.004) * math.exp(-t / 0.032)
            # 아삭한 잡음 (한 번 거른 부드러운 크런치)
            x = rng.uniform(-1.0, 1.0)
            lp += 0.32 * (x - lp)
            crunch = (x - lp) * 0.35 + lp * 0.45
            # 냠냠 톤
            f = tone * (1.0 - 0.35 * t / 0.17)
            phase += 2.0 * math.pi * f / RATE
            part[i] = (crunch * 0.55 + math.sin(phase) * 0.35) * env
        _mix(buf, start, part, gain)
    _fade(buf, 0.002, 0.04)
    return _normalize(buf, 0.42)


def synth_play() -> list[float]:
    """신나는 폴짝·보잉! — 톡 튀어 오르는 팝 + 올라가는 보잉 (0.52초)."""
    buf = _samples(0.52)
    # 시작 팝
    n_pop = int(RATE * 0.05)
    pop = [0.0] * n_pop
    for i in range(n_pop):
        t = i / RATE
        pop[i] = math.sin(2 * math.pi * 1250.0 * t) * math.exp(-t / 0.010)
    _mix(buf, 0.0, pop, 0.35)
    # 올라가는 보잉
    n = int(RATE * 0.38)
    boing = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / RATE
        f = 310.0 + 520.0 * (t / 0.30) + 20.0 * math.sin(2 * math.pi * 24.0 * t)
        phase += 2.0 * math.pi * f / RATE
        env = min(1.0, t / 0.008) * math.exp(-t / 0.16)
        boing[i] = (math.sin(phase) + 0.15 * math.sin(phase * 2.0)) * env
    _mix(buf, 0.02, boing, 0.9)
    _fade(buf, 0.002, 0.05)
    return _normalize(buf, 0.46)


def synth_sleep() -> list[float]:
    """포근한 오르골 자장가 — 도-미-솔-미 4음 (1.85초)."""
    buf = _samples(1.85)
    for start, freq in ((0.0, 523.25), (0.42, 659.25), (0.84, 783.99), (1.26, 659.25)):
        n = int(RATE * 0.55)
        part = [0.0] * n
        phase = 0.0
        for i in range(n):
            t = i / RATE
            phase += 2.0 * math.pi * freq / RATE
            env = min(1.0, t / 0.004) * math.exp(-t / 0.30)
            # 오르골: 기본음 + 반짝이는 2·3배음
            v = (math.sin(phase)
                 + 0.26 * math.sin(phase * 2.0) * math.exp(-t / 0.09)
                 + 0.08 * math.sin(phase * 3.0) * math.exp(-t / 0.05))
            part[i] = v * env
        _mix(buf, start, part, 0.75 if start > 0 else 0.85)
    _fade(buf, 0.002, 0.06)
    return _normalize(buf, 0.30)


def synth_yawn() -> list[float]:
    """하아암~ 부드럽게 내려가는 포근한 톤 (0.95초)."""
    buf = _samples(0.95)
    rng = random.Random(303)
    n = len(buf)
    phase = 0.0
    lp = 0.0
    for i in range(n):
        t = i / RATE
        p = t / 0.95
        f = 560.0 - 300.0 * p + 5.0 * math.sin(2 * math.pi * 4.5 * t)
        phase += 2.0 * math.pi * f / RATE
        env = math.sin(math.pi * min(1.0, p)) ** 1.35
        lp += 0.10 * (rng.uniform(-1.0, 1.0) - lp)
        buf[i] = (math.sin(phase) * 0.9 + lp * 0.55) * env
    _fade(buf, 0.02, 0.08)
    return _normalize(buf, 0.30)


def synth_tea() -> list[float]:
    """따뜻한 찻잔 차임 + 호호 부는 소리 (0.98초)."""
    buf = _samples(0.98)
    rng = random.Random(404)
    # 호호~ 부드러운 바람
    n_sip = int(RATE * 0.26)
    sip = [0.0] * n_sip
    bp = 0.0
    for i in range(n_sip):
        t = i / RATE
        x = rng.uniform(-1.0, 1.0)
        bp += 0.28 * (x - bp)
        env = math.sin(math.pi * t / 0.26) ** 1.2
        sip[i] = (x - bp) * env * 0.5
    _mix(buf, 0.0, sip, 0.35)
    # 차임 2음
    for start, freq, gain in ((0.05, 659.25, 0.85), (0.29, 880.0, 1.0)):
        n = int(RATE * 0.55)
        part = [0.0] * n
        phase = 0.0
        for i in range(n):
            t = i / RATE
            phase += 2.0 * math.pi * freq / RATE
            env = min(1.0, t / 0.005) * math.exp(-t / 0.22)
            v = (math.sin(phase)
                 + 0.22 * math.sin(phase * 2.0) * math.exp(-t / 0.07)
                 + 0.06 * math.sin(phase * 3.0) * math.exp(-t / 0.04))
            part[i] = v * env
        _mix(buf, start, part, gain)
    _fade(buf, 0.004, 0.06)
    return _normalize(buf, 0.30)


def synth_pout() -> list[float]:
    """흥! 앙칼진 저음 (0.42초)."""
    buf = _samples(0.42)
    n = len(buf)
    phase = 0.0
    for i in range(n):
        t = i / RATE
        p = t / 0.42
        f = 172.0 - 48.0 * p + 4.0 * math.sin(2 * math.pi * 6.5 * t)
        phase += 2.0 * math.pi * f / RATE
        env = min(1.0, t / 0.03) * math.exp(-t / 0.18)
        v = math.sin(phase) + 0.24 * math.sin(phase * 2.0 + 0.3) + 0.08 * math.sin(phase * 3.0)
        buf[i] = v * env
    _fade(buf, 0.006, 0.04)
    return _normalize(buf, 0.30)


def synth_dance() -> list[float]:
    """신나는 4음 통통 멜로디 — 도-미-솔-높은도 (0.98초)."""
    buf = _samples(0.98)
    for start, freq in ((0.0, 523.25), (0.17, 659.25), (0.34, 783.99), (0.51, 1046.50)):
        n = int(RATE * 0.32)
        part = [0.0] * n
        phase = 0.0
        for i in range(n):
            t = i / RATE
            # 살짝 위로 스쿱하는 통통한 발음
            f = freq * (0.94 + 0.06 * min(1.0, t / 0.02))
            phase += 2.0 * math.pi * f / RATE
            env = min(1.0, t / 0.005) * math.exp(-t / 0.095)
            v = math.sin(phase) + 0.22 * math.sin(phase * 3.0) * math.exp(-t / 0.05)
            part[i] = v * env
        _mix(buf, start, part, 0.9)
    _fade(buf, 0.002, 0.05)
    return _normalize(buf, 0.36)


def synth_work() -> list[float]:
    """타닥타닥 작은 키보드 소리 — 5번 두드리기 (0.50초)."""
    buf = _samples(0.50)
    rng = random.Random(505)
    for k in range(5):
        start = 0.0 + 0.09 * k
        n = int(RATE * 0.05)
        part = [0.0] * n
        for i in range(n):
            t = i / RATE
            click = rng.uniform(-1.0, 1.0) * math.exp(-t / 0.0035) * 0.5
            tone = math.sin(2 * math.pi * (980.0 + 70.0 * k) * t) * math.exp(-t / 0.012)
            part[i] = click + tone * 0.8
        _mix(buf, start, part, 0.8 + 0.05 * (k % 2))
    _fade(buf, 0.001, 0.03)
    return _normalize(buf, 0.26)


def synth_greet() -> list[float]:
    """반가운 인사 짹짹! — 살짝 올라가는 2번의 작은 울음 (0.42초)."""
    buf = _samples(0.42)
    for start, gain in ((0.0, 0.9), (0.17, 1.0)):
        n = int(RATE * 0.11)
        part = [0.0] * n
        phase = 0.0
        for i in range(n):
            t = i / RATE
            p = t / 0.11
            f = 720.0 + 420.0 * p
            phase += 2.0 * math.pi * f / RATE
            env = math.sin(math.pi * min(1.0, p)) ** 0.9
            part[i] = (math.sin(phase) + 0.15 * math.sin(phase * 2.0)) * env
        _mix(buf, start, part, gain)
    _fade(buf, 0.003, 0.04)
    return _normalize(buf, 0.34)


GENERATORS = [
    ("chest_thump", synth_chest_thump),
    ("curl_ball", synth_curl_ball),
    ("fluff_shake", synth_fluff_shake),
    ("eat", synth_eat),
    ("play", synth_play),
    ("sleep", synth_sleep),
    ("yawn", synth_yawn),
    ("tea", synth_tea),
    ("pout", synth_pout),
    ("dance", synth_dance),
    ("work", synth_work),
    ("greet", synth_greet),
]


def generate_all(out_dir: Path | None = None) -> list[dict]:
    out = Path(out_dir) if out_dir is not None else DEFAULT_OUT
    out.mkdir(parents=True, exist_ok=True)
    report = []
    for name, fn in GENERATORS:
        info = _write_wav(out / f"{name}.wav", fn())
        info["name"] = name
        report.append(info)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="무달 & 친구들 PC 펫 효과음 생성기")
    ap.add_argument("--out", default=None, help="출력 폴더 (기본: 패키지의 sfx/)")
    args = ap.parse_args(argv)
    report = generate_all(Path(args.out) if args.out else None)
    for r in report:
        print(f"  {r['file']:<16} {r['seconds']:.2f}s  peak {r['peak']:.2f}  rms {r['rms']:.3f}  {r['bytes']:,} bytes")
    print(f"완료: {len(report)}개 효과음을 생성했습니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
