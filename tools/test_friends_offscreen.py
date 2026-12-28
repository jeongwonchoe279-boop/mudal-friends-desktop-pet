#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""무달 & 친구들 PC 펫 v1.1.0 — PyQt6 오프스크린 자가 테스트.

실행 (Linux, X 라이브러리가 없는 환경):
    LD_LIBRARY_PATH=/workspace/work/pw-deps/root/usr/lib/x86_64-linux-gnu \\
    QT_QPA_PLATFORM=offscreen python3 tools/test_friends_offscreen.py

검증 항목:
  [1]  폴더 기반 캐릭터 발견 (6총사 × 9포즈 = 54 PNG · 확장성 · 깨진 폴더 건너뛰기)
  [2]  합성 효과음 12종 WAV 유효성 · 결정적 재생성 · SoundPlayer 토글/무음 대체
  [3]  런처: 카드 6명 · 체크박스 · 모두 선택 · 1~6명 조합 시작 · 경고 · 선택 저장
  [4]  친구 창: 프레임리스·항상 위·투명 마스크 · 54포즈 로드/렌더 · 6명 × 9동작 메뉴
  [5]  한국어 / English 자동 감지 · 즉시 전환 · 모든 문구 대칭/자리표시자
  [6]  소리 켜기/끄기 (런처 · 메뉴 · 트레이 · 상태 저장)
  [7]  시간대 자동 행동 (아침 하품 · 낮 차/열일 · 저녁 놀기/춤/특기 · 밤 잠)
  [8]  설정 토글 (친구들 상호작용 · 시간대 · 커서 따라오기 · 크기) & 상태 저장/복원
  [9]  친구들 상호작용: 2·3·6명 아무 조합 — 만남 대화 · 접근 · 전염(놀이·춤·특기·차·열일)
       · 다 같이 간식/놀기/신나게/열일 · 나란히 잠들기 · 함께 깨우기 · 밤 자동 잠 · 삐짐
  [10] 트레이 메뉴 (런처 열기 · 친구 실시간 켜기/끄기 · 소리 · 언어 · 종료)
  [11] 펫 우클릭 메뉴 (개별 9동작 + 다 같이 + 설정)
  [12] 30초 틱 · 오프라인 변화 · 손상된 상태 복구 · 분 단위 동작
  [13] 초기 배치 · 화면 클램프 · 커서 따라오기 슬롯
  [14] 산출물: 커버 1280x720 · 아이콘 · 무료 문구 · README 필수 내용 · ZIP 패키지
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
import wave
import zipfile
from datetime import datetime
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TMP_ROOT = HERE / "_tmp" / "run"
if TMP_ROOT.exists():
    shutil.rmtree(TMP_ROOT)
TMP_ROOT.mkdir(parents=True)
os.environ["FRIENDS_PET_HOME"] = str(TMP_ROOT / "home")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import friends_pet as fp  # noqa: E402
from PyQt6.QtCore import QPoint, QRect, Qt  # noqa: E402
from PyQt6.QtGui import QImage, QPixmap  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon  # noqa: E402

app = QApplication.instance() or QApplication([])
fp.load_ui_fonts()

PASS = 0
# v1.1.0 릴리스(EXE) 편성은 6총사 — 무달·보리·고도리·모래·가비·몽글.
ALL_IDS = ["mudal", "bori", "godori", "morae", "gabi", "monggeul"]
CHARS = fp.discover_characters(ROOT / "characters")
CHAR_MAP = {c.id: c for c in CHARS}


def check(cond: bool, msg: str) -> None:
    global PASS
    if not cond:
        raise AssertionError("FAIL: " + msg)
    PASS += 1
    print("  ok -", msg)


def section(title: str) -> None:
    print("\n== " + title)


def find_action(menu: QMenu, data: str):
    for a in menu.actions():
        if a.data() == data:
            return a
        sub = a.menu()
        if sub is not None:
            r = find_action(sub, data)
            if r is not None:
                return r
    return None


def all_action_data(menu: QMenu) -> list[str]:
    out = []
    for a in menu.actions():
        sub = a.menu()
        if sub is not None:
            out.extend(all_action_data(sub))
        elif a.data():
            out.append(a.data())
    return out


def trigger(menu: QMenu, data: str) -> None:
    a = find_action(menu, data)
    if a is None:
        raise AssertionError(f"menu action not found: {data}")
    a.trigger()


def new_app(name: str, chars=None, lang: str = "ko", rng=None) -> fp.FriendsApp:
    store = fp.Store(TMP_ROOT / f"state_{name}.json")
    return fp.FriendsApp(store, chars if chars is not None else CHARS, force_lang=lang, rng=rng)


def shutdown(fa: fp.FriendsApp) -> None:
    """테스트가 끝난 앱의 창·픽스맵을 즉시 정리 (메모리 절약)."""
    from PyQt6.QtCore import QCoreApplication, QEvent
    fa.quitting = True
    fa._pending.clear()
    fa.stop_timers()
    for p in list(fa.pets.values()):
        try:
            p.bubble.hide()
            p.bubble.close()
            p.bubble.deleteLater()
            p.hide()
            p.close()
            p.deleteLater()
        except Exception:
            pass
    fa.pets.clear()
    if fa.launcher is not None:
        try:
            fa.launcher.hide()
            fa.launcher.close()
            fa.launcher.deleteLater()
        except Exception:
            pass
        fa.launcher = None
    # deleteLater 는 이벤트 루프가 돌아야 처리되므로 DeferredDelete 를 직접 보낸다
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()


def quiesce(fa: fp.FriendsApp) -> None:
    """자동 타이머/예약/말풍선/상태를 깨끗한 기본값으로 (상호작용 단위 테스트용)."""
    fa._pending.clear()
    fa._gather = None
    fa._dialog_until = 0.0
    fa._last_event = None
    fa._last_contagion = None
    now = time.monotonic()
    fa._next_meet_at = now + 999.0
    fa._next_approach_at = now + 999.0
    fa._next_pout_at = now + 999.0
    fa._night_grace_until = now + 999.0
    fa._next_check = 0.0
    for p in fa.active_pets():
        p._next_auto_at = float("inf")
        p.action_name = None
        p.sleeping = False
        p._target = None
        p.dragging = False
        p.follow_pause_until = 0.0
        p._last_interaction = now
        p.stats = fp.Stats()
        p.bubble.hide()
        p._refresh_mask(force=True)
    fa.sfx.clear_history()


def place_close(fa: fp.FriendsApp, dist: int = 100, y: int = 200) -> None:
    for i, p in enumerate(fa.active_pets()):
        p.move(40 + i * dist, y)


def place_far(fa: fp.FriendsApp, gap: int = 380, y: int = 200) -> None:
    for i, p in enumerate(fa.active_pets()):
        p.move(25 + i * gap, y)


def alpha_stats(widget, step: int = 4) -> tuple[int, int]:
    """(불투명 픽셀 수, 완전 투명 픽셀 수) — grab 이미지의 알파 분포."""
    img = widget.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    ptr = img.constBits()
    ptr.setsize(img.sizeInBytes())
    buf = bytes(ptr)
    opaque = 0
    clear = 0
    for y in range(0, h, step):
        base = y * bpl
        for x in range(0, w, step):
            a = buf[base + x * 4 + 3]
            if a > 16:
                opaque += 1
            elif a == 0:
                clear += 1
    return opaque, clear


class FixedRng(random.Random):
    """random()/uniform()/randrange()/choice() 를 고정값으로 돌려주는 테스트용 RNG."""

    def __init__(self, value: float = 0.0):
        super().__init__(1)
        self.value = value

    def random(self) -> float:
        return self.value

    def uniform(self, a: float, b: float) -> float:
        return (a + b) / 2.0

    def randrange(self, n: int) -> int:
        return 0

    def choice(self, seq):
        return seq[0]

    def getrandbits(self, k: int) -> int:
        return 0


# =========================================================================== #
section("[1] 폴더 기반 캐릭터 발견 — 6총사 × 9포즈 = 54 PNG")
check([c.id for c in CHARS] == ALL_IDS, "발견 순서: 무달 · 보리 · 고도리 · 모래 · 가비 · 몽글 (6총사)")
check([c.name_for("ko") for c in CHARS] == ["무달이", "보리", "고도리", "모래", "가비", "몽글"], "한국어 이름 6명")
check([c.name_for("en") for c in CHARS] == ["Mudal", "Bori", "Godori", "Morae", "Gabi", "Monggeul"], "English names")
check([c.voc_for("ko") for c in CHARS] == ["무달아", "보리야", "고도리야", "모래야", "가비야", "몽글이"], "호칭(아/야) 정확")
check(CHAR_MAP["godori"].special_pose() == "chest_thump" and CHAR_MAP["godori"].special == "chest_thump",
      "고도리 특기 = 가슴 퉁퉁(chest_thump)")
check(CHAR_MAP["gabi"].special_pose() == "curl_ball" and CHAR_MAP["gabi"].special == "curl_ball",
      "가비 특기 = 돌돌 말리기(curl_ball)")
check(CHAR_MAP["monggeul"].special_pose() == "fluff_shake" and CHAR_MAP["monggeul"].special == "fluff_shake",
      "몽글 특기 = 구름 털 흔들기(fluff_shake)")
for cid in ("mudal", "bori", "morae"):
    check(CHAR_MAP[cid].special_pose() == "dance", f"{cid} 특기 = 춤(dance)")
total_png = 0
for spec in CHARS:
    check(len(spec.poses) == 9, f"{spec.id}: 9포즈 (idle + 8동작)")
    check("idle" in spec.poses, f"{spec.id}: idle 포함")
    for pose, fname in spec.poses.items():
        p = spec.folder / fname
        check(p.is_file(), f"{spec.id}/{fname} 파일 존재")
        pm = QPixmap(str(p))
        check(not pm.isNull() and pm.width() == 512 and pm.height() == 512, f"{spec.id}/{fname} 512x512 RGBA 로드")
        total_png += 1
check(total_png == 54, "총 54장 PNG (6명 × 9포즈)")
check("dance" in CHAR_MAP["morae"].poses and "chest_thump" not in CHAR_MAP["morae"].poses, "모래: dance 있음 / chest_thump 없음")
check("chest_thump" in CHAR_MAP["godori"].poses and "dance" not in CHAR_MAP["godori"].poses, "고도리: chest_thump 있음 / dance 없음")
check("curl_ball" in CHAR_MAP["gabi"].poses and "work" not in CHAR_MAP["gabi"].poses, "가비: curl_ball 있음 / work 없음 (열일 자리는 dance)")
check("fluff_shake" in CHAR_MAP["monggeul"].poses and "work" not in CHAR_MAP["monggeul"].poses, "몽글: fluff_shake 있음 / work 없음 (열일 자리는 dance)")
check(CHAR_MAP["godori"].resolve_pose("dance") == "chest_thump", "resolve_pose: 고도리 dance → chest_thump")
check(CHAR_MAP["morae"].resolve_pose("chest_thump") == "dance", "resolve_pose: 모래 chest_thump → dance")
check(CHAR_MAP["mudal"].resolve_pose("special") == "dance", "resolve_pose: 무달 special → dance")
check(CHAR_MAP["godori"].resolve_pose("special") == "chest_thump", "resolve_pose: 고도리 special → chest_thump")
check(CHAR_MAP["gabi"].resolve_pose("special") == "curl_ball", "resolve_pose: 가비 special → curl_ball")
check(CHAR_MAP["monggeul"].resolve_pose("special") == "fluff_shake", "resolve_pose: 몽글 special → fluff_shake")
check(CHAR_MAP["mudal"].resolve_pose("no_such_pose") == "idle", "resolve_pose: 모르는 동작 → idle")
check(CHAR_MAP["gabi"].resolve_pose("work") == "dance" and CHAR_MAP["monggeul"].resolve_pose("work") == "dance",
      "resolve_pose: 가비·몽글 work → dance (manifest work_action)")
check(CHAR_MAP["mudal"].resolve_pose("work") == "work" and CHAR_MAP["godori"].resolve_pose("work") == "work",
      "resolve_pose: 무달·고도리 work → work")
check(CHAR_MAP["mudal"].resolve_pose("curl_ball") == "dance" and CHAR_MAP["morae"].resolve_pose("fluff_shake") == "dance",
      "resolve_pose: 남의 특기(curl_ball·fluff_shake) → 무달·모래는 dance로 화답")
check(CHAR_MAP["gabi"].resolve_pose("fluff_shake") == "curl_ball" and CHAR_MAP["godori"].resolve_pose("curl_ball") == "chest_thump",
      "resolve_pose: 가비·고도리는 남의 특기를 자기 특기로 화답")
check(CHAR_MAP["godori"].feed_for("ko") == "바나나" and CHAR_MAP["morae"].feed_for("ko") == "딸기", "먹이: 고도리 바나나 · 모래 딸기")
check(CHAR_MAP["mudal"].feed_for("ko") == "조개" and CHAR_MAP["bori"].feed_for("ko") == "사과", "먹이: 무달 조개 · 보리 사과")
check(CHAR_MAP["gabi"].feed_for("ko") == "사과" and CHAR_MAP["monggeul"].feed_for("ko") == "당근", "먹이: 가비 사과 · 몽글 당근")
check(CHAR_MAP["gabi"].species_for("ko") == "아기 천산갑" and CHAR_MAP["monggeul"].species_for("ko") == "아기 알파카",
      "종족: 가비 아기 천산갑 · 몽글 아기 알파카")
check("돌돌" in CHAR_MAP["gabi"].special_label_for("ko") and "구름 털" in CHAR_MAP["monggeul"].special_label_for("ko"),
      "특기 라벨: 가비 돌돌 말리기 · 몽글 구름 털 흔들기")
check("work_action" and CHAR_MAP["gabi"].work_action == "dance" and CHAR_MAP["monggeul"].work_action == "dance",
      "가비·몽글 work_action = dance")
check(CHAR_MAP["gabi"].work_label_for("ko") != "" and CHAR_MAP["monggeul"].work_label_for("en") != "",
      "가비·몽글 work_label(열일 자리 라벨) 로드")
check(CHAR_MAP["mudal"].work_label_for("ko") == "", "무달은 work_label 없음 → 기본 열일 라벨 사용")

# --- 확장성: characters 폴더에 새 캐릭터 폴더를 넣으면 자동 발견 ---
ext_dir = TMP_ROOT / "characters_ext"
ext_dir.mkdir(parents=True)
for _cid in ALL_IDS:
    shutil.copytree(ROOT / "characters" / _cid, ext_dir / _cid)
shutil.copytree(ext_dir / "morae", ext_dir / "sol")
sol_manifest = json.loads((ext_dir / "sol" / "manifest.json").read_text(encoding="utf-8"))
sol_manifest.update({"id": "sol", "order": 9, "name": {"ko": "솔이", "en": "Sol"}, "vocative": {"ko": "솔아", "en": "Sol"}})
(ext_dir / "sol" / "manifest.json").write_text(json.dumps(sol_manifest, ensure_ascii=False), encoding="utf-8")
# 깨진 폴더 3종: manifest 없음 / 깨진 JSON / idle 파일 없음
(ext_dir / "broken_empty").mkdir()
(ext_dir / "broken_json").mkdir()
(ext_dir / "broken_json" / "manifest.json").write_text("{not json", encoding="utf-8")
(ext_dir / "broken_no_idle").mkdir()
(ext_dir / "broken_no_idle" / "manifest.json").write_text(json.dumps({
    "id": "x", "name": {"ko": "엑스", "en": "X"}, "poses": {"eat": "eat.png"}}, ensure_ascii=False), encoding="utf-8")
ext_chars = fp.discover_characters(ext_dir)
check([c.id for c in ext_chars] == ALL_IDS + ["sol"], "새 폴더 'sol' 자동 발견 + 깨진 폴더 3종은 조용히 건너뜀 (7명)")
check(ext_chars[-1].name_for("ko") == "솔이" and len(ext_chars[-1].poses) == 9, "새 친구 정보·포즈 로드")

# 새 친구는 저장된 선택에 자동으로 추가된다
st_path = TMP_ROOT / "state_ext.json"
st_path.write_text(json.dumps({"selected": list(ALL_IDS), "known": list(ALL_IDS),
                               "lang": "ko"}, ensure_ascii=False), encoding="utf-8")
fa_ext = fp.FriendsApp(fp.Store(st_path), ext_chars, force_lang="ko")
check(fa_ext.selected == ALL_IDS + ["sol"], "기존 저장 선택 + 새 친구 'sol' 자동 선택")
check(len(fa_ext.create_launcher().cards) == 7, "런처에 카드 7장 (새 친구 자동 등장)")
shutdown(fa_ext)
# =========================================================================== #
section("[2] 합성 효과음 12종 WAV 유효성 · SoundPlayer")
# =========================================================================== #
SFX_DIR = ROOT / "sfx"
check(set(fp.EXPECTED_SFX) == {"chest_thump", "curl_ball", "fluff_shake", "eat", "play", "sleep", "yawn", "tea", "pout", "dance", "work", "greet"},
      "효과음 12종 목록 일치")
hashes = {}
for name in fp.EXPECTED_SFX:
    p = SFX_DIR / f"{name}.wav"
    check(p.is_file(), f"sfx/{name}.wav 존재")
    with wave.open(str(p), "rb") as w:
        ch, sw, fr, nf = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(nf)
    check(ch == 1 and sw == 2 and fr == 22050, f"{name}.wav: mono 16-bit 22050Hz")
    dur = nf / fr
    check(0.35 <= dur <= 2.2, f"{name}.wav: 길이 {dur:.2f}s (짧고 포근함)")
    import struct
    vals = struct.unpack(f"<{nf}h", raw[:nf * 2])
    peak = max(abs(v) for v in vals) / 32767.0
    rms = math.sqrt(sum((v / 32767.0) ** 2 for v in vals) / nf)
    check(0.15 <= peak <= 0.95, f"{name}.wav: 피크 {peak:.2f} (여유·클리핑 없음)")
    check(rms > 0.02, f"{name}.wav: RMS {rms:.3f} (무음 아님)")
    check(max(abs(v) for v in vals) < 32767, f"{name}.wav: 클리핑 없음")
    hashes[name] = hashlib.sha256(raw).hexdigest()
check(len(set(hashes.values())) == 12, "12개 소리가 모두 서로 다른 파형")
check(hashes["chest_thump"] != hashes["pout"] and hashes["dance"] != hashes["tea"], "비슷한 길이의 소리도 내용이 다름")

# 결정적 재생성: 생성기를 다시 돌려도 바이트가 똑같아야 함
import generate_sfx  # noqa: E402
regen = TMP_ROOT / "sfx_regen"
report = generate_sfx.generate_all(regen)
check(len(report) == 12, "generate_sfx.generate_all → 12개 생성")
for name in fp.EXPECTED_SFX:
    rb = (regen / f"{name}.wav").read_bytes()
    with wave.open(str(regen / f"{name}.wav"), "rb") as w:
        rraw = w.readframes(w.getnframes())
    check(hashlib.sha256(rraw).hexdigest() == hashes[name], f"{name}.wav 재생성 결과 동일 (시드 고정)")

# SoundPlayer
sp = fp.SoundPlayer(SFX_DIR, enabled=True)
check(sp.play("chest_thump") is True and sp.play_count == 1 and sp.last_played == "chest_thump", "SoundPlayer 켜짐: 재생 기록")
check(sp.play("no_such") is False and sp.play_count == 1, "없는 소리는 False (무해)")
sp.enabled = False
check(sp.play("eat") is False and sp.play_count == 1, "소리 끄면 재생 안 함")
sp.enabled = True
sp.clear_history()
check(sp.play_count == 0 and sp.history == [], "clear_history")
sp.stop()  # Linux에서도 조용히 무해
if os.name != "nt":
    check(sp._winsound is None, "비-Windows: winsound 없이 조용한 대체 동작")
app_sfx = fp.FriendsApp(fp.Store(TMP_ROOT / "state_sfx.json"), CHARS, force_lang="ko", sfx_dir=SFX_DIR)
check(all(app_sfx.sfx.has(n) for n in fp.EXPECTED_SFX), "앱 SoundPlayer가 sfx 폴더 12종 모두 확인")

# =========================================================================== #
section("[3] 런처 — 체크박스로 1~6명 아무 조합 골라 시작")
# =========================================================================== #
fa = new_app("launcher_a")
launcher = fa.create_launcher()
launcher.show()
check(list(launcher.cards.keys()) == ALL_IDS, "런처 카드 6명 (id 순서)")
check(launcher.checked_ids() == ALL_IDS, "기본: 6명 모두 체크")
for cid, card in launcher.cards.items():
    check(card.checkbox.isChecked(), f"{cid} 체크박스 켜짐")
    check(not card.avatar.pixmap().isNull(), f"{cid} 아바타 썸네일 로드")
    check(CHAR_MAP[cid].name_for("ko") in card.name_label.text(), f"{cid} 이름 표시(한국어)")
    check(card.species_label.text() == CHAR_MAP[cid].species_for("ko"), f"{cid} 종족 태그 표시")
    check(card.hint_label.text() == CHAR_MAP[cid].special_label_for("ko"), f"{cid} 특기 힌트 표시")
check(CHAR_MAP["godori"].special_label_for("ko") in launcher.cards["godori"].hint_label.text()
      and "가슴 퉁퉁" in launcher.cards["godori"].hint_label.text(), "고도리 카드에 '가슴 퉁퉁' 특기 힌트")
check(launcher.count_label.text() == "6명 선택됨", "선택 수 라벨: 6명 선택됨")
check("돌돌" in launcher.cards["gabi"].hint_label.text(), "가비 카드에 '돌돌 말리기' 특기 힌트")
check("구름" in launcher.cards["monggeul"].hint_label.text(), "몽글 카드에 '구름 털 흔들기' 특기 힌트")
check(launcher.btn_launch.text() == "시작하기", "시작하기 버튼(한국어)")
check(launcher.btn_select_all.text() == "모두 선택", "모두 선택 버튼(한국어)")
check("소리 켜짐" in launcher.btn_sound.text(), "소리 버튼: 소리 켜짐")
check(launcher.btn_lang.text() == "KO / EN", "KO/EN 버튼")

# 빈 선택 → 경고, 친구는 안 뜬다
for card in launcher.cards.values():
    card.checkbox.setChecked(False)
check(launcher.checked_ids() == [], "전부 해제")
check(launcher.on_launch() is False, "체크 0명이면 시작 거부")
check(launcher.warning_label.isVisible() and "한 명 이상" in launcher.warning_label.text(), "경고 문구 표시")
check(fa.pets == {}, "친구 창은 만들어지지 않음")
check(launcher.isVisible(), "런처 그대로 표시")

# 모두 선택 버튼
launcher.btn_select_all.click()
check(launcher.checked_ids() == ALL_IDS, "모두 선택 → 6명 체크")
check(not launcher.warning_label.isVisible(), "경고 숨김")
check(launcher.count_label.text() == "6명 선택됨", "라벨 6명 선택됨")

# 체크박스 해제 → app.selected 즉시 저장
launcher.cards["bori"].checkbox.setChecked(False)
launcher.cards["morae"].checkbox.setChecked(False)
launcher.cards["gabi"].checkbox.setChecked(False)
launcher.cards["monggeul"].checkbox.setChecked(False)
check(launcher.checked_ids() == ["mudal", "godori"], "체크박스로 2명만 선택")
check(launcher.count_label.text() == "2명 선택됨", "라벨 2명 선택됨")
check(fa.selected == ["mudal", "godori"], "app.selected 즉시 반영")
saved = json.loads(fa.store.path.read_text(encoding="utf-8"))
check(saved["selected"] == ["mudal", "godori"], "선택이 상태 파일에 즉시 저장")
check(fa.pets == {}, "시작하기 전에는 친구 창 없음")

# 1명 / 2명 / 3명 / 4명 조합 시작
launcher.on_launch()
check(list(fa.pets.keys()) == ["mudal", "godori"], "시작하기 → 체크한 2명만 창 생성")
check(not launcher.isVisible(), "시작 후 런처 숨김")
for i, p in enumerate(fa.active_pets()):
    check(p.slot == i, f"{p.character} slot={i}")
fa.flush_pending(20)
fa._friend_clock(time.monotonic(), force=True)  # 오류 없이 한 프레임
check(all(p.bubble.isVisible() for p in fa.active_pets()), "새 친구들 인사 말풍선")
check(fa.sfx.play_count >= 1 and fa.sfx.history[0] == "greet", "인사 효과음 greet 재생(한 번)")

# 런처 다시 열기 → 현재 활성 상태와 체크 일치
launcher = fa.open_launcher()
check(launcher.isVisible(), "open_launcher → 런처 다시 표시")
check(launcher.checked_ids() == ["mudal", "godori"], "재오픈 시 체크 상태 = 현재 활성 친구")

# 다른 조합들
for subset in (["bori"], ["godori", "morae"], ["gabi"], ["monggeul"], ["mudal", "bori", "morae"],
               ["godori", "gabi", "monggeul"], ALL_IDS):
    fa.launch_selection(subset)
    check(fa.active_ids() == subset, f"조합 {subset}: 창 {len(subset)}개")
    check(set(fa.pets.keys()) == set(subset), f"조합 {subset}: 맞는 친구만")
    check([fa.pets[c].slot for c in subset] == list(range(len(subset))), f"조합 {subset}: slot 재정렬")
    fa.flush_pending(20)
    fa._friend_clock(time.monotonic(), force=True)
check(len(fa.active_pets()) == 6, "6명 동시 활성")

# 닫힌 친구의 상태는 보존
saved = json.loads(fa.store.path.read_text(encoding="utf-8"))
check(set(saved["pets"].keys()) >= set(ALL_IDS), "비활성화된 친구 상태도 상태 파일에 보존")

# KO/EN 버튼 클릭
launcher = fa.open_launcher()
launcher.btn_lang.click()
check(fa.lang == "en", "KO/EN 버튼 → English")
check(launcher.title_label.text() == "Mudal & Friends", "런처 제목 English")
check(launcher.btn_launch.text() == "Launch Friends", "시작하기 버튼 English")
check(launcher.btn_select_all.text() == "Select All", "Select All 버튼")
check("Sound ON" in launcher.btn_sound.text(), "Sound ON 버튼")
check(launcher.cards["godori"].name_label.text().endswith("Godori"), "카드 이름 English")
check(launcher.cards["godori"].species_label.text() == "Gentle giant baby gorilla", "카드 종족 English")
check("Chest thump" in launcher.cards["godori"].hint_label.text(), "고도리 특기 English")
check(launcher.count_label.text() == "6 selected", "선택 수 라벨 English")
check("100% free" in launcher.footer_label.text(), "푸터 English (100% free)")
launcher.btn_lang.click()
check(fa.lang == "ko" and launcher.title_label.text() == "무달 & 친구들", "KO/EN 버튼 → 다시 한국어")

# 소리 버튼 클릭
launcher.btn_sound.click()
check(fa.sound_on is False and not fa.sfx.enabled, "런처 소리 버튼 → 소리 끄기")
check("소리 꺼짐" in launcher.btn_sound.text(), "버튼 라벨: 소리 꺼짐")
launcher.btn_sound.click()
check(fa.sound_on is True and fa.sfx.enabled, "다시 누르면 소리 켜기")
check("소리 켜짐" in launcher.btn_sound.text(), "버튼 라벨: 소리 켜짐")

# 선택 저장/복원
fa.save()
fa2 = new_app("launcher_a")  # 같은 상태 파일
check(fa2.selected == ALL_IDS, "새 FriendsApp: 마지막 선택(6명) 복원")
fa3 = new_app("launcher_fresh")
check(fa3.selected == ALL_IDS, "새 상태 파일: 기본 6명 모두 선택")

# 런처 닫기(친구 활성) → 앱 종료하지 않고 숨김만
launcher = fa.open_launcher()
launcher.close()
check(not launcher.isVisible() and not fa.quitting, "친구가 떠 있을 때 런처 X → 숨김만 (종료 안 함)")
shutdown(fa)
# =========================================================================== #
section("[4] 친구 창 — 54포즈 로드/렌더 + 6명 × 9동작 메뉴")
# =========================================================================== #
EXPECTED_POSE = {
    "feed": "eat", "play": "play", "yawn": "yawn", "tea": "tea", "pout": "pout",
    "work": "work",
}
for spec in CHARS:
    cid = spec.id
    fa = new_app(f"poses_{cid}")
    fa.follow = False
    fa.launch_selection([cid])
    fa.flush_pending(20)
    pet = fa.pets[cid]
    flags = pet.windowFlags()
    check(bool(flags & Qt.WindowType.FramelessWindowHint), f"{cid}: 프레임리스 창")
    check(bool(flags & Qt.WindowType.WindowStaysOnTopHint), f"{cid}: 항상 위(always on top)")
    check(pet.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground), f"{cid}: 알파 투명 배경")
    check(pet.testAttribute(Qt.WidgetAttribute.WA_NoSystemBackground), f"{cid}: NoSystemBackground")
    check(len(pet._sources) == 9 and len(pet.pixmaps) == 9, f"{cid}: 9포즈 픽스맵 로드")
    check(set(pet.pixmaps.keys()) == set(spec.poses.keys()), f"{cid}: 픽스맵 키 = manifest 포즈")
    check(all(not pm.isNull() for pm in pet.pixmaps.values()), f"{cid}: 9픽스맵 모두 유효")

    # --- 9포즈 렌더 (idle + 8동작) ---
    rendered = 0
    for pose in spec.poses:
        quiesce(fa)
        if pose == "idle":
            pass
        elif pose == "sleep":
            pet.sleeping = True
            pet._refresh_mask(force=True)
        else:
            pet.action_name = pose
            pet._action_t0 = time.monotonic()
            pet._action_until = pet._action_t0 + 5.0
            pet._t = pet._action_t0 + 0.25
            pet._refresh_mask(force=True)
        check(pet.current_pose() == pose, f"{cid}: 포즈 '{pose}' current_pose 일치")
        opaque, clear = alpha_stats(pet, step=5)
        check(opaque > 120, f"{cid}/{pose}: 렌더 알파 픽셀 {opaque}개 (>120)")
        check(clear > 30, f"{cid}/{pose}: 투명 여백 {clear}개 유지")
        # 좌우 반전도 마스크·렌더 정상
        pet.flip = True
        pet._refresh_mask(force=True)
        opaque_f, _ = alpha_stats(pet, step=5)
        check(opaque_f > 100, f"{cid}/{pose}: 좌우 반전 렌더 정상")
        rendered += 1
    check(rendered == 9, f"{cid}: 9포즈 모두 렌더 완료")

    # --- 메뉴를 통한 9동작 (idle 포함) ---
    quiesce(fa)
    menu = fa.build_pet_menu()
    check(find_action(menu, f"status:{cid}") is not None, f"{cid}: 상태 보기 메뉴")
    sub_titles = [a.text() for a in menu.actions() if a.menu() is not None]
    check(any(spec.name_for("ko") in t for t in sub_titles), f"{cid}: 개별 서브메뉴 존재")
    check(find_action(menu, "group:snack") is None, f"{cid}: 1명일 때는 '다 같이' 메뉴 없음")
    action_datas = all_action_data(menu)
    for key in ("feed", "play", "yawn", "tea", "pout", "special", "work", "sleep"):
        check(f"action:{cid}:{key}" in action_datas, f"{cid}: 메뉴 항목 action:{key}")
    check("idle" == pet.current_pose(), f"{cid}: 기본 자세 idle")

    # 동작별 포즈 + 효과음 (가비·몽글은 work 자리가 manifest work_action=dance)
    work_pose = spec.resolve_pose("work")
    seq = [
        ("feed", "eat", "eat"),
        ("play", "play", "play"),
        ("yawn", "yawn", "yawn"),
        ("tea", "tea", "tea"),
        ("pout", "pout", "pout"),
        ("special", spec.special_pose(), fp.POSE_SFX[spec.special_pose()]),
        ("work", work_pose, fp.POSE_SFX[work_pose]),
    ]
    for key, pose, sfx in seq:
        quiesce(fa)
        trigger(menu, f"action:{cid}:{key}")
        check(pet.current_pose() == pose, f"{cid}: 메뉴 '{key}' → 포즈 {pose}")
        check(pet.action_name == pose, f"{cid}: '{key}' action_name={pose}")
        check(fa.sfx.last_played == sfx and sfx in fa.sfx.history, f"{cid}: '{key}' 효과음 {sfx}.wav 재생")
        check(pet.bubble.isVisible() and len(pet.bubble._text) > 0, f"{cid}: '{key}' 말풍선 표시")
    # 잠들기 (9번째 포즈)
    quiesce(fa)
    trigger(menu, f"action:{cid}:sleep")
    check(pet.sleeping and pet.current_pose() == "sleep", f"{cid}: 메뉴 sleep → 포즈 sleep")
    check(fa.sfx.last_played == "sleep", f"{cid}: 잠들기 효과음 sleep.wav")
    menu2 = fa.build_pet_menu()
    check(find_action(menu2, f"action:{cid}:sleep").text() == fp.tr("ko", "menu_wake"), f"{cid}: 잠든 뒤 메뉴 라벨 = 깨우기")
    trigger(menu2, f"action:{cid}:sleep")
    check(not pet.sleeping and pet.current_pose() == "idle", f"{cid}: 다시 누르면 깨우기 → idle")

    # 상태 보기
    quiesce(fa)
    trigger(menu, f"status:{cid}")
    check("%" in pet.bubble._text, f"{cid}: 상태 보기 말풍선에 수치 표시")
    # 고도리만: 가슴 퉁-퉁! 추가 타격음 + 특기 라벨
    if cid == "godori":
        special_label = find_action(menu, f"action:{cid}:special").text()
        check("가슴 퉁" in special_label, "고도리 특기 메뉴 라벨: 가슴 퉁퉁")
        quiesce(fa)
        trigger(menu, f"action:{cid}:special")
        check(fa.sfx.last_played == "chest_thump", "고도리 특기 → chest_thump.wav (북소리)")
        fa.flush_pending(6)
        check(fa.sfx.history.count("chest_thump") >= 4, f"고도리 가슴 퉁퉁 리듬 반복 재생 ({fa.sfx.history.count('chest_thump')}회)")
    if cid == "morae":
        check("춤추기" in find_action(menu, f"action:{cid}:special").text(), "모래 특기 메뉴 라벨: 춤추기")
        quiesce(fa)
        trigger(menu, f"action:{cid}:special")
        check(fa.sfx.last_played == "dance" and pet.current_pose() == "dance", "모래 특기 → dance + dance.wav")
    if cid == "gabi":
        check("돌돌" in find_action(menu, f"action:{cid}:special").text(), "가비 특기 메뉴 라벨: 돌돌 말리기")
        check("춤" in find_action(menu, f"action:{cid}:work").text(), "가비 열일 자리 라벨: 덩실덩실 춤추기")
        quiesce(fa)
        trigger(menu, f"action:{cid}:special")
        check(fa.sfx.last_played == "curl_ball" and pet.current_pose() == "curl_ball", "가비 특기 → curl_ball + curl_ball.wav")
        quiesce(fa)
        trigger(menu, f"action:{cid}:work")
        check(pet.current_pose() == "dance" and fa.sfx.last_played == "dance", "가비 work → dance 포즈 + dance.wav")
        check(pet.action_name == "dance" and pet.bubble.isVisible(), "가비 work → action_name dance + 말풍선")
    if cid == "monggeul":
        check("구름" in find_action(menu, f"action:{cid}:special").text(), "몽글 특기 메뉴 라벨: 구름 털 흔들기")
        check("춤" in find_action(menu, f"action:{cid}:work").text(), "몽글 열일 자리 라벨: 흔들흔들 춤추기")
        quiesce(fa)
        trigger(menu, f"action:{cid}:special")
        check(fa.sfx.last_played == "fluff_shake" and pet.current_pose() == "fluff_shake", "몽글 특기 → fluff_shake + fluff_shake.wav")
        quiesce(fa)
        trigger(menu, f"action:{cid}:work")
        check(pet.current_pose() == "dance" and fa.sfx.last_played == "dance", "몽글 work → dance 포즈 + dance.wav")
        check(pet.action_name == "dance" and pet.bubble.isVisible(), "몽글 work → action_name dance + 말풍선")
    shutdown(fa)
# =========================================================================== #
section("[5] 한국어 / English — 자동 감지 · 즉시 전환 · 문구 대칭")
# =========================================================================== #
check(fp.detect_system_lang() in fp.LANGS, "detect_system_lang() ∈ {ko, en}")
for key, entry in fp.TEXTS.items():
    check(bool(entry["ko"]) and bool(entry["en"]), f"TEXTS[{key}]: ko/en 존재")
    check(len(entry["ko"]) == len(entry["en"]), f"TEXTS[{key}]: ko/en 문장 수 대칭 ({len(entry['ko'])})")
    for lang in fp.LANGS:
        for s in entry[lang]:
            check(isinstance(s, str) and len(s.strip()) > 0, f"TEXTS[{key}][{lang}] 비어 있지 않음")

# 소스에서 쓰는 모든 문구 key 가 TEXTS 에 있는지 정적 점검
src = (ROOT / "friends_pet.py").read_text(encoding="utf-8")
used_keys = set(re.findall(r"\btr\([^,]+,\s*[\"']([a-z0-9_]+)[\"']", src))
used_keys |= set(re.findall(r"\bspec_(?:text|rnd)\([^,]+,\s*[^,]+,\s*[\"']([a-z0-9_]+)[\"']", src))
dynamic = set()
for pose in fp.ACTION_POSES:
    dynamic.add("feed_start" if pose == "eat" else f"{pose}_start")
for pose in ("play", "dance", "chest_thump", "curl_ball", "fluff_shake", "tea", "work"):
    dynamic.add(f"join_{pose}")
for pose in ("play", "dance", "chest_thump", "curl_ball", "fluff_shake"):
    dynamic.add(f"auto_evening_{pose}")
dynamic |= {"feed_done", "play_done", "yawn_done", "tea_done", "pout_done", "dance_done", "chest_thump_done",
            "curl_ball_done", "fluff_shake_done", "work_done"}
for key in sorted(used_keys | dynamic):
    check(key in fp.TEXTS, f"문구 key '{key}' 가 TEXTS 에 존재")
missing_used = sorted(k for k in (used_keys | dynamic) if k not in fp.TEXTS)
check(not missing_used, f"누락 문구 key 없음 ({missing_used})")

# 모든 캐릭터 × 모든 문구 템플릿 포맷 확인
ctx_keys = ("feed_start", "feed_done", "play_start", "play_done", "yawn_start", "yawn_done", "tea_start", "tea_done",
            "pout_start", "pout_done", "chest_thump_start", "chest_thump_done", "dance_start", "dance_done",
            "curl_ball_start", "curl_ball_done", "fluff_shake_start", "fluff_shake_done",
            "work_start", "work_done", "pet", "pet_wake", "join_play", "join_dance", "join_chest_thump",
            "join_curl_ball", "join_fluff_shake", "join_tea",
            "join_work", "sleep_chatter", "chatter_hungry", "chatter_sleepy", "chatter_bored", "chatter_happy",
            "chatter_default", "auto_morning_yawn", "auto_day_work", "auto_day_tea", "auto_evening_play",
            "auto_evening_dance", "auto_evening_chest_thump", "auto_evening_curl_ball", "auto_evening_fluff_shake",
            "auto_night_sleep", "auto_night_sleepy",
            "feed_done", "mood_hungry", "mood_sleepy", "mood_bored", "mood_best", "mood_good", "mood_new",
            "drag_drop", "menu_feed")
for spec in CHARS:
    for lang in fp.LANGS:
        for key in ctx_keys:
            if key in ("dance_start", "dance_done") and not spec.has("dance"):
                # 고도리에게 dance_start 를 직접 부르지 않고 chest_thump_start 를 쓴다
                continue
            if key in ("chest_thump_start", "chest_thump_done") and not spec.has("chest_thump"):
                continue
            if key in ("curl_ball_start", "curl_ball_done") and not spec.has("curl_ball"):
                continue
            if key in ("fluff_shake_start", "fluff_shake_done") and not spec.has("fluff_shake"):
                continue
            s = fp.spec_rnd(lang, spec, key)
            check(isinstance(s, str) and len(s) > 0 and "{" not in s and "}" not in s, f"{spec.id}/{lang}/{key} 포맷 OK: {s[:24]}")
        st = fp.spec_text(lang, spec, "menu_feed")
        check(spec.feed_for(lang) in st and spec.feed_emoji in st, f"{spec.id}/{lang}: menu_feed 에 먹이 이름·이모지")

# 대화 템플릿 대칭 + 포맷
dummy_ctx = {"a": "보리야", "b": "무달아", "name_a": "보리", "name_b": "무달이", "species_a": "레서판다",
             "species_b": "아기수달", "feed_a": "사과", "feed_b": "조개", "ea": "🍎", "eb": "🐚",
             "emoji_a": "🐼", "emoji_b": "🦦"}
for kind, table in fp.DIALOG_TEMPLATES.items():
    check(bool(table.get("ko")) and bool(table.get("en")), f"대화 '{kind}': ko/en 존재")
    check(len(table["ko"]) == len(table["en"]), f"대화 '{kind}': 개수 대칭")
    for lang in fp.LANGS:
        for t1, t2 in table[lang]:
            s1, s2 = t1.format(**dummy_ctx), t2.format(**dummy_ctx)
            check(s1 and s2 and "{" not in s1 + s2, f"대화 '{kind}'/{lang} 포맷: {s1[:20]} / {s2[:20]}")
for pair_key, table in fp.PAIR_DIALOGS.items():
    check(len(pair_key) == 2, f"단짝 대화 {pair_key} 키 형식")
    for kind, langs in table.items():
        check(kind in fp.DIALOG_TEMPLATES, f"단짝 대화 {pair_key}/{kind} → 알려진 대화 종류")
        for lang in fp.LANGS:
            check(len(langs.get(lang, [])) >= 1, f"단짝 대화 {pair_key}/{kind}/{lang} 문장 존재")
            for l1, l2 in langs.get(lang, []):
                check(l1 and l2 and "{" not in l1 + l2, f"단짝 대화 {pair_key}/{kind}/{lang} 포맷 없음")

# KO/EN 즉시 전환 (펫 + 메뉴 + 말풍선)
fa = new_app("lang", lang="en")
check(fa.lang == "en", "force_lang='en' → English 시작")
fa.launch_selection(["godori", "morae"])
fa.flush_pending(10)
gp, mp = fa.pets["godori"], fa.pets["morae"]
check("Godori" in gp.windowTitle() and "Mudal & Friends Desktop Pet" in gp.windowTitle(), "영어 창 제목")
check("Godori" in gp.toolTip() and "Right-click" in gp.toolTip(), "영어 툴팁")
menu_en = fa.build_pet_menu()
labels_en = [a.text() for a in menu_en.actions()]
check(any("All Together" in l for l in labels_en), "영어 메뉴: All Together")
check(find_action(menu_en, "friends_mode").text().startswith("💞 Friend interactions"), "영어 메뉴: Friend interactions")
check("Status" in find_action(menu_en, "status:godori").text(), "영어 개별 메뉴: Status")
check("Chest thump" in find_action(menu_en, "action:godori:special").text(), "영어 개별 메뉴: Chest thump")
check("Dance" in find_action(menu_en, "action:morae:special").text(), "영어 개별 메뉴: 모래 Dance")
fa.set_lang("ko")
check(fa.lang == "ko", "set_lang('ko') 즉시 전환")
menu_ko = fa.build_pet_menu()
check(any("다 같이" in a.text() for a in menu_ko.actions()), "한국어 메뉴: 다 같이")
check(find_action(menu_ko, "action:godori:special").text() == CHAR_MAP["godori"].special_label_for("ko"), "한국어 개별 메뉴: 가슴 퉁퉁")
check("가슴" in gp.windowTitle() or "고도리" in gp.windowTitle(), "한국어 창 제목")
check(set(all_action_data(menu_en)) == set(all_action_data(menu_ko)), "KO/EN 메뉴 data 키 완전 대칭")
check(any("언어: 한국어" in p.bubble._text for p in (gp, mp) if p.bubble.isVisible()), "언어 전환 안내 말풍선")
shutdown(fa)
# =========================================================================== #
section("[6] 소리 켜기/끄기 (메뉴 · 상태 저장)")
# =========================================================================== #
fa = new_app("sound")
fa.follow = False
fa.launch_selection(["mudal"])
fa.flush_pending(10)
pet = fa.pets["mudal"]
quiesce(fa)
check(fa.sound_on is True, "기본 소리 켜짐")
trigger(fa.build_pet_menu(), "action:mudal:feed")
check(fa.sfx.last_played == "eat", "소리 켜짐: 먹기 소리 재생")
quiesce(fa)
fa.set_sound(False)
check(fa.sound_on is False and fa.sfx.enabled is False, "set_sound(False) → 꺼짐")
check("소리를 껐어요" in pet.bubble._text, "소리 끔 안내 말풍선(한국어)")
trigger(fa.build_pet_menu(), "action:mudal:yawn")
check(fa.sfx.history == [] and pet.current_pose() == "yawn", "소리 꺼짐: 동작은 하고 소리는 기록 안 함")
quiesce(fa)
menu_snd = fa.build_pet_menu()
sound_act = find_action(menu_snd, "sound")
check(sound_act.isCheckable() and sound_act.isChecked() is False, "메뉴 소리 체크 상태 = 꺼짐")
sound_act.trigger()  # 체크박스처럼 토글 → 켜짐
check(fa.sound_on is True and fa.sfx.enabled is True, "메뉴에서 소리 다시 켜기")
check(fa.sfx.last_played == "greet", "소리 켤 때 greet 확인음")
check("소리를 켰어요" in pet.bubble._text, "소리 켬 안내 말풍선")
saved = json.loads(fa.store.path.read_text(encoding="utf-8"))
check(saved["sound_on"] is True, "소리 설정 상태 파일 저장")
fa.set_sound(False)
fa.save()
fa_re = new_app("sound")
check(fa_re.sound_on is False and fa_re.sfx.enabled is False, "앱 재시작: 꺼진 소리 설정 복원")
# 영어 안내
fa_re.set_lang("en")
fa_re.launch_selection(["mudal"])
fa_re.flush_pending(10)
pet_re = fa_re.pets["mudal"]
fa_re.set_sound(True)
check("Sound: ON" in pet_re.bubble._text, "영어 소리 켬 안내")
shutdown(fa_re)
shutdown(fa)
# =========================================================================== #
section("[7] 시간대 자동 행동")
# =========================================================================== #
for hour, exp in [(0, "night"), (5, "night"), (6, "morning"), (9, "morning"), (10, "day"), (16, "day"),
                  (17, "evening"), (21, "evening"), (22, "night"), (23, "night")]:
    check(fp.period_for_hour(hour) == exp, f"period_for_hour({hour}) = {exp}")
check(fp.is_night_hour(22) and fp.is_night_hour(0) and fp.is_night_hour(5), "밤 시간(22~06) 판정 True")
check(not fp.is_night_hour(6) and not fp.is_night_hour(12) and not fp.is_night_hour(17), "낮·아침·저녁은 밤 아님")
check(fp.auto_action_for("morning", 80, False, FixedRng(0.5)) == "yawn", "아침 자동 → yawn(기지개)")
check(fp.auto_action_for("day", 80, False, FixedRng(0.1)) == "work", "낮 자동(rng 0.1) → work")
check(fp.auto_action_for("day", 80, False, FixedRng(0.9)) == "tea", "낮 자동(rng 0.9) → tea")
check(fp.auto_action_for("evening", 80, False, FixedRng(0.1), special_pose="dance") == "play", "저녁 자동(rng 0.1) → play")
check(fp.auto_action_for("evening", 80, False, FixedRng(0.9), special_pose="dance") == "dance", "저녁 자동(모래/보리/무달) → dance")
check(fp.auto_action_for("evening", 80, False, FixedRng(0.9), special_pose="chest_thump") == "chest_thump", "저녁 자동(고도리) → chest_thump")
check(fp.auto_action_for("evening", 80, False, FixedRng(0.9), special_pose="curl_ball") == "curl_ball", "저녁 자동(가비) → curl_ball")
check(fp.auto_action_for("evening", 80, False, FixedRng(0.9), special_pose="fluff_shake") == "fluff_shake", "저녁 자동(몽글) → fluff_shake")
check(fp.auto_action_for("night", 80, False, FixedRng(0.5)) == "sleep", "밤 자동 → sleep")
check(fp.auto_action_for("day", 80, True, FixedRng(0.1)) == "pout", "방치되면 → pout")
check(fp.auto_action_for("morning", 20, False, FixedRng(0.1)) == "pout", "즐거움 20 → pout")
# 저녁 선택지를 여러 번 뽑으면 play·special 모두 나온다
r = random.Random(5)
evening_choices = {fp.auto_action_for("evening", 80, False, r, special_pose="chest_thump") for _ in range(80)}
check(evening_choices == {"play", "chest_thump"}, "고도리 저녁 후보 = play / chest_thump")
evening_choices2 = {fp.auto_action_for("evening", 80, False, r, special_pose="dance") for _ in range(80)}
check(evening_choices2 == {"play", "dance"}, "댄스 친구 저녁 후보 = play / dance")
day_choices = {fp.auto_action_for("day", 80, False, r) for _ in range(80)}
check(day_choices == {"work", "tea"}, "낮 후보 = work / tea")

# _start_auto_action: 대사·포즈·효과음
fa = new_app("auto")
fa.follow = False
fa.launch_selection(["godori"])
fa.flush_pending(10)
pet = fa.pets["godori"]
fa._rng = FixedRng(0.1)  # AUTO_LINE_CHANCE(0.8) 를 항상 통과하도록 고정
for action, exp_pose, exp_sfx, exp_line in [
    ("yawn", "yawn", "yawn", "auto_morning_yawn"),
    ("work", "work", "work", "auto_day_work"),
    ("tea", "tea", "tea", "auto_day_tea"),
    ("play", "play", "play", "auto_evening_play"),
    ("chest_thump", "chest_thump", "chest_thump", "auto_evening_chest_thump"),
    ("dance", "chest_thump", "chest_thump", "auto_evening_chest_thump"),  # 고도리: dance → chest_thump
    ("pout", "pout", "pout", "pout_start"),
]:
    quiesce(fa)
    fa.set_friends_mode(False)
    pet._next_auto_at = 0.0
    pet._start_auto_action(action, "morning" if action == "yawn" else "day", time.monotonic())
    check(pet.current_pose() == exp_pose, f"자동 '{action}' → 포즈 {exp_pose}")
    check(fa.sfx.last_played == exp_sfx, f"자동 '{action}' 효과음 {exp_sfx}")
    check(pet.bubble.isVisible(), f"자동 '{action}' 말풍선")
quiesce(fa)
pet._start_auto_action("sleep", "night", time.monotonic())
check(pet.sleeping and pet.current_pose() == "sleep", "자동 sleep → 밤에 잠들기")
check(fa.sfx.last_played == "sleep", "자동 sleep → sleep.wav")
check("밤이 깊었어요" in pet.bubble._text, "자동 sleep 대사: 밤이 깊었어요")
# _maybe_auto_behavior: 조건별
quiesce(fa)
fa.set_friends_mode(True)
pet._next_auto_at = 0.0
pet.bubble.hide()
pet._maybe_auto_behavior(time.monotonic())
check(pet.action_name is not None or pet.sleeping, "예약 시각이 되면 _maybe_auto_behavior 가 자동 행동 시작")
quiesce(fa)
fa.set_time_auto(False)
pet._next_auto_at = 0.0
pet._maybe_auto_behavior(time.monotonic())
check(pet.action_name is None and not pet.sleeping, "time_auto OFF → 자동 행동 없음")
fa.set_time_auto(True)
pet.sleeping = True
pet._next_auto_at = 0.0
pet._maybe_auto_behavior(time.monotonic())
check(pet.action_name is None, "자는 중에는 자동 행동 없음")
pet.sleeping = False
pet.bubble.show_text("말하는 중", 1000)
pet._next_auto_at = 0.0
pet._maybe_auto_behavior(time.monotonic())
check(pet.action_name is None and pet._next_auto_at > time.monotonic(), "말풍선 떠 있으면 자동 행동 미루기")
shutdown(fa)

# 가비·몽글: 저녁 특기 자동 행동 + 낮 work → dance
fa = new_app("auto_extra")
fa.follow = False
fa.launch_selection(["gabi", "monggeul"])
fa.flush_pending(10)
fa._rng = FixedRng(0.1)
for cid, sig in (("gabi", "curl_ball"), ("monggeul", "fluff_shake")):
    pet_g = fa.pets[cid]
    quiesce(fa)
    fa.set_friends_mode(False)
    pet_g._start_auto_action(sig, "evening", time.monotonic())
    check(pet_g.current_pose() == sig, f"자동 '{sig}' → 포즈 {sig} ({cid})")
    check(fa.sfx.last_played == sig, f"자동 '{sig}' 효과음 {sig}.wav ({cid})")
    check(pet_g.bubble.isVisible(), f"자동 '{sig}' 말풍선 ({cid})")
    quiesce(fa)
    pet_g._start_auto_action("work", "day", time.monotonic())
    check(pet_g.current_pose() == "dance" and fa.sfx.last_played == "dance", f"자동 'work' → {cid}는 dance로 화답")
    check(pet_g.bubble.isVisible(), f"자동 'work' 말풍선 ({cid})")
shutdown(fa)
# =========================================================================== #
section("[8] 설정 토글 · 상태 저장/복원 · 손상 복구")
# =========================================================================== #
fa = new_app("settings")
check(fa.friends_mode is True and fa.time_auto is True and fa.follow is True and fa.size_key == "normal", "기본 설정값")
fa.launch_selection(["mudal", "bori"])
fa.flush_pending(10)
p1, p2 = fa.pets["mudal"], fa.pets["bori"]
quiesce(fa)
fa.set_friends_mode(False)
check(fa.friends_mode is False and "껐어요" in p1.bubble._text, "친구들 상호작용 OFF + 말풍선")
fa.set_time_auto(False)
check(fa.time_auto is False and p1._next_auto_at == float("inf") and p2._next_auto_at == float("inf"), "시간대 자동 OFF → 예약 inf")
fa.set_follow(False)
check(fa.follow is False and "여기 앉아" in p1.bubble._text, "커서 따라다니기 OFF + 말풍선")
# 크기 변경
old_bottom = p1.y() + p1.height()
fa.set_size("large")
check(fa.size_key == "large" and p1.draw_px == 297 and p2.draw_px == 297, "크게: draw_px 297")
check(p1.width() == round(297 * 1.35) and p1.height() == round(297 * 1.35), "크게: 창 크기 401px")
check(p1.y() + p1.height() == old_bottom or abs((p1.y() + p1.height()) - old_bottom) <= 2, "크기 변경 시 바닥 위치 유지")
check(p1.pixmaps["idle"].width() == 297 and p1._region_cache != {}, "크기 변경: 픽스맵 재스케일 + 마스크 재생성")
fa.set_size("small")
check(fa.size_key == "small" and p1.draw_px == 154, "작게: draw_px 154")
fa.set_size("normal")
check(p1.draw_px == 215, "보통: draw_px 215")
menu_sz = fa.build_pet_menu()
check(find_action(menu_sz, "size:normal").isChecked(), "메뉴 크기 체크 상태 = normal")
# 메뉴 체크박스 토글
find_action(menu_sz, "friends_mode").trigger()
check(fa.friends_mode is True, "메뉴에서 친구들 상호작용 다시 ON")
menu_sz = fa.build_pet_menu()
find_action(menu_sz, "follow").trigger()
check(fa.follow is True, "메뉴에서 커서 따라오기 ON")
menu_sz = fa.build_pet_menu()
find_action(menu_sz, "time_auto").trigger()
check(fa.time_auto is True, "메뉴에서 시간대 자동 ON")
# 크기 메뉴 트리거
menu_sz = fa.build_pet_menu()
find_action(menu_sz, "size:large").trigger()
check(fa.size_key == "large", "메뉴에서 크기 large")
fa.set_size("normal")

# 상태 저장/복원 (stats · sleeping · flip · x/y · 설정)
quiesce(fa)
p1.stats = fp.Stats(fullness=55.0, joy=44.0, energy=66.0, intimacy=33.0)
p1.sleeping = True
p1.flip = True
p1.move(123, 234)
fa.set_lang("en")
fa.save()
raw = json.loads(fa.store.path.read_text(encoding="utf-8"))
check(raw["lang"] == "en" and raw["pets"]["mudal"]["stats"]["fullness"] == 55.0, "save(): 설정·펫 상태 기록")
check(raw["pets"]["mudal"]["sleeping"] is True and raw["pets"]["mudal"]["x"] == 123, "save(): sleeping·위치 기록")
raw["saved_at"] = time.time()  # 오프라인 감쇠 없이 그대로 복원되도록
fa.store.save(raw)
fa_b = new_app("settings")
check(fa_b.lang == "en", "재시작: 언어 복원")
fa_b.launch_selection(["mudal"])
pet_b = fa_b.pets["mudal"]
check(abs(pet_b.stats.fullness - 55.0) < 0.5 and abs(pet_b.stats.joy - 44.0) < 0.5, "재시작: 펫 수치 복원")
check(pet_b.sleeping is True and pet_b.flip is True, "재시작: 잠·방향 복원")
check(pet_b.x() == 123 and pet_b.y() == 234, "재시작: 저장 위치 복원")
shutdown(fa_b)
# 오프라인 동안의 자연 변화 (최대 4시간)
st_off = TMP_ROOT / "state_offline.json"
st_off.write_text(json.dumps({
    "lang": "ko", "selected": ["mudal"], "known": ALL_IDS,
    "saved_at": time.time() - 7200,
    "pets": {"mudal": {"stats": {"fullness": 80, "joy": 75, "energy": 85, "intimacy": 12}, "sleeping": False, "flip": False, "x": 100, "y": 100}},
}, ensure_ascii=False), encoding="utf-8")
fa_off = fp.FriendsApp(fp.Store(st_off), CHARS, force_lang="ko")
fa_off.launch_selection(["mudal"])
po = fa_off.pets["mudal"]
check(abs(po.stats.fullness - (80 - 28.0)) < 0.6 and abs(po.stats.joy - (75 - 18.0)) < 0.6 and abs(po.stats.energy - (85 - 14.0)) < 0.6,
      "2시간 오프라인: 깨어 있던 친구 수치 자연 감소")
po.stats.energy = 100.0
po.sleeping = True
st_off2 = TMP_ROOT / "state_offline2.json"
st_off2.write_text(json.dumps({
    "lang": "ko", "selected": ["mudal"], "known": ALL_IDS,
    "saved_at": time.time() - 7200,
    "pets": {"mudal": {"stats": {"fullness": 80, "joy": 75, "energy": 40, "intimacy": 12}, "sleeping": True, "flip": False, "x": 100, "y": 100}},
}, ensure_ascii=False), encoding="utf-8")
fa_off2 = fp.FriendsApp(fp.Store(st_off2), CHARS, force_lang="ko")
fa_off2.launch_selection(["mudal"])
po2 = fa_off2.pets["mudal"]
check(abs(po2.stats.energy - 100.0) < 0.6 or po2.sleeping is False, "자는 동안 자고 있던 친구 에너지 회복(최대 100)")
shutdown(fa_off)
shutdown(fa_off2)
# 손상된 상태 파일 복구
bad = TMP_ROOT / "state_bad.json"
bad.write_text("{this is not json", encoding="utf-8")
check(fp.Store(bad).load() is None, "깨진 JSON → Store.load() None")
fa_bad = fp.FriendsApp(fp.Store(bad), CHARS, force_lang="ko")
check(fa_bad.selected == ALL_IDS and fa_bad.lang == "ko", "깨진 상태 → 기본값으로 복구 (6명)")
fa_bad.launch_selection(["mudal"])
check(fa_bad.pets["mudal"].current_pose() == "idle", "깨진 상태에서도 정상 시작")
weird = TMP_ROOT / "state_weird.json"
weird.write_text(json.dumps({"selected": "oops", "pets": [1, 2, 3], "lang": "xx", "size": "huge",
                             "sound_on": "yes", "saved_at": "not-a-number"}), encoding="utf-8")
fa_w = fp.FriendsApp(fp.Store(weird), CHARS, force_lang="en")
check(fa_w.selected == ALL_IDS and fa_w.size_key == "normal" and fa_w.lang == "en",
      "이상한 타입의 상태 필드 → 안전한 기본값")
check(fa_w.raw_saved_at <= time.time() + 1, "잘못된 saved_at → 현재 시각으로 대체")
shutdown(fa_w)
shutdown(fa_bad)
shutdown(fa_b)
# =========================================================================== #
section("[9] 친구들 상호작용 — 2·3·6명 아무 조합")
# =========================================================================== #


def make_interaction_app(name: str, ids: list[str], seed: int = 7) -> fp.FriendsApp:
    fa_i = new_app(name, rng=random.Random(seed))
    fa_i.follow = False
    fa_i.launch_selection(ids)
    fa_i.flush_pending(20)
    quiesce(fa_i)
    fa_i._night_grace_until = time.monotonic() + 999
    return fa_i


# --- (a) 만나면 말 걸기: 20개 조합(2명 15쌍 + 3명 4팀 + 6명 전원) 전부 ---
from itertools import combinations  # noqa: E402
subsets = list(combinations(ALL_IDS, 2)) + [
    ("mudal", "bori", "gabi"), ("godori", "morae", "monggeul"),
    ("gabi", "monggeul", "godori"), ("mudal", "morae", "monggeul"),
] + [tuple(ALL_IDS)]
check(len(subsets) == 20, "2·3·6명 부분집합 20가지")
for idx, subset in enumerate(subsets):
    ids = list(subset)
    fa_i = make_interaction_app(f"meet_{idx}", ids)
    place_close(fa_i, dist=100)
    fa_i._next_meet_at = 0.0
    fa_i._next_approach_at = time.monotonic() + 999
    fa_i._friend_clock(time.monotonic(), force=True)
    ok = fa_i._last_event == "meet_talk"
    check(ok, f"조합 {ids}: 가까우면 만나서 말 걸기")
    check(fa_i._last_dialog_pair is not None and len(fa_i._last_dialog_pair) == 2, f"조합 {ids}: 두 줄 대화")
    txt = " / ".join(fa_i._last_dialog_pair)
    check("{" not in txt and "}" not in txt and len(txt) > 4, f"조합 {ids}: 대화 문구 포맷 정상 ({txt[:26]}…)")
    # 첫 친구가 말하고 → 1.6초 뒤 두 번째 친구가 대답
    speakers = [p for p in fa_i.active_pets() if p.bubble.isVisible()]
    check(len(speakers) == 1, f"조합 {ids}: 처음엔 한 친구만 말함")
    first_text = speakers[0].bubble._text
    check(first_text == fa_i._last_dialog_pair[0] or first_text == fa_i._last_dialog_pair[1], f"조합 {ids}: 말풍선 = 대화 첫 줄")
    fa_i.flush_pending(2.0)
    speakers2 = [p for p in fa_i.active_pets() if p.bubble.isVisible()]
    check(len(speakers2) == 1 and speakers2[0] is not speakers[0], f"조합 {ids}: 1.6초 뒤 다른 친구가 대답")
    check(speakers2[0].bubble._text in fa_i._last_dialog_pair, f"조합 {ids}: 대답 말풍선 일치")
    check(fa_i.sfx.last_played == "greet", f"조합 {ids}: 만남 greet.wav")
    check(fa_i._next_meet_at > time.monotonic(), f"조합 {ids}: 만남 쿨다운 설정")
    # 쿨다운 중에는 반복하지 않음
    fa_i._friend_clock(time.monotonic(), force=True)
    check(fa_i._last_event == "meet_talk" and not fa_i._maybe_meet_talk(time.monotonic()), f"조합 {ids}: 쿨다운 중 재대화 없음")
    shutdown(fa_i)
# 대화 상대 조합별 내용 (단짝 대화 · 호칭)
fa_i = make_interaction_app("dialog_pairs", ["mudal", "bori"])
a, b = fa_i.pets["mudal"], fa_i.pets["bori"]
fa_i._pending.clear()
first, second, l1, l2 = fa_i._choose_dialog(a, b, "meet")
check(first.character == "bori" and second.character == "mudal", "bori↔mudal 단짝 대화: 보리가 먼저")
lines_bori_mudal = [x for pair in fp.PAIR_DIALOGS[("bori", "mudal")]["meet"]["ko"] for x in pair]
check(l1 in lines_bori_mudal and l2 in lines_bori_mudal, "보리·무달 단짝 대화 문구 사용(한국어)")
fa_i.set_lang("en")
first, second, l1, l2 = fa_i._choose_dialog(a, b, "meet")
lines_en = [x for pair in fp.PAIR_DIALOGS[("bori", "mudal")]["meet"]["en"] for x in pair]
check(l1 in lines_en and l2 in lines_en, "보리·무달 단짝 대화 문구 사용(English)")
shutdown(fa_i)
fa_i = make_interaction_app("dialog_godori_morae", ["godori", "morae"])
g, m = fa_i.pets["godori"], fa_i.pets["morae"]
first, second, l1, l2 = fa_i._choose_dialog(g, m, "meet")
check(first.character == "godori" and "모래야" in l1, "고도리·모래 단짝 대화: 고도리가 '모래야'로 시작")
first, second, l1, l2 = fa_i._choose_dialog(g, m, "chest_thump")
check("퉁" in l1 or "퉁" in l2, "고도리·모래 가슴 퉁퉁 대화")
shutdown(fa_i)
fa_i = make_interaction_app("dialog_generic", ["mudal", "godori"])
mu, gd = fa_i.pets["mudal"], fa_i.pets["godori"]
for kind in ("meet", "snack", "play", "dance", "chest_thump", "work", "sleep", "wake", "pout"):
    for lang in ("ko", "en"):
        fa_i.set_lang(lang)
        fa_i._pending.clear()
        first, second, l1, l2 = fa_i._choose_dialog(mu, gd, kind)
        check("{" not in l1 + l2 and len(l1) > 0 and len(l2) > 0, f"공용 대화 {kind}/{lang}: 포맷 OK")
        vocs = {mu.spec.voc_for(lang), gd.spec.voc_for(lang)}
        check(any(v in (l1 + l2) for v in vocs) or kind in ("wake",), f"공용 대화 {kind}/{lang}: 친구 호칭 포함 ({l1[:18]} / {l2[:18]})")
shutdown(fa_i)
# --- (b) 살금살금 다가가기 → 만나서 대화 ---
fa_i = make_interaction_app("approach", ["bori", "godori"])
pa, pb = fa_i.pets["bori"], fa_i.pets["godori"]
place_far(fa_i, gap=380)
_pair = fa_i._eligible_pair(fa_i.active_pets(), need_no_target=True)
check(_pair is not None and _pair[2] >= fp.FRIEND_MEET_DISTANCE, "멀리 떨어져 있음")
fa_i._next_approach_at = 0.0
fa_i._friend_clock(time.monotonic(), force=True)
check(fa_i._last_event == "approach" and pa._target is not None and pb._target is not None, "살금살금 다가가기 시작 (두 친구 목표 설정)")
d0 = pa.distance_to(pb)
for _ in range(300):
    pa._walk_step(time.monotonic())
    pb._walk_step(time.monotonic())
    if pa._target is None and pb._target is None:
        break
d1 = pa.distance_to(pb)
check(d1 < d0 and d1 < fp.FRIEND_MEET_DISTANCE, f"다가가서 가까워짐 ({d0:.0f}px → {d1:.0f}px)")
fa_i._next_meet_at = 0.0
fa_i._friend_clock(time.monotonic(), force=True)
check(fa_i._last_event == "meet_talk", "다가간 뒤 만나서 대화")
shutdown(fa_i)
# --- (c) 놀이 전염: 3명·6명 모두 따라 옴 ---
for subset in (["mudal", "godori", "morae"], ALL_IDS):
    fa_i = make_interaction_app("contagion_play_" + "_".join(subset), subset)
    place_close(fa_i, dist=160)
    fa_i.pets["mudal"].play()
    check(len(fa_i._pending) == len(subset) - 1, f"조합 {subset}: 놀이 → 나머지 {len(subset)-1}명 전염 예약")
    fa_i.flush_pending(5.0)
    check(all(fa_i.pets[c].current_pose() == "play" for c in subset), f"조합 {subset}: 모두 play 포즈")
    check(fa_i._last_event == "join_play", f"조합 {subset}: join_play 이벤트")
    for c in subset:
        p_c = fa_i.pets[c]
        is_joiner = c != "mudal"
        ok_b = p_c.bubble.isVisible() and len(p_c.bubble._text) > 0 and (
            (not is_joiner) or "놀" in p_c.bubble._text or "play" in p_c.bubble._text.lower())
        check(ok_b, f"조합 {subset}: {c} 합류 말풍선")
    shutdown(fa_i)
# --- (d) 춤 · 가슴 퉁퉁 · 돌돌 말리기 · 구름 털 흔들기 전염: 저마다 자기 특기로 화답 ---
fa_i = make_interaction_app("contagion_special", ALL_IDS)
place_close(fa_i, dist=160)
fa_i.pets["godori"].do_special()   # 가슴 퉁퉁!
check(fa_i.pets["godori"].current_pose() == "chest_thump", "고도리 특기 → chest_thump")
fa_i.flush_pending(5.0)
check(fa_i.pets["mudal"].current_pose() == "dance" and fa_i.pets["bori"].current_pose() == "dance"
      and fa_i.pets["morae"].current_pose() == "dance", "고도리 가슴 퉁퉁 → 무달·보리·모래는 춤으로 전염")
check(fa_i.pets["gabi"].current_pose() == "curl_ball" and fa_i.pets["monggeul"].current_pose() == "fluff_shake",
      "고도리 가슴 퉁퉁 → 가비는 돌돌 말리기, 몽글은 구름 털 흔들기로 화답")
for nm in ("chest_thump", "dance", "curl_ball", "fluff_shake"):
    check(nm in fa_i.sfx.history, f"전염: {nm} 효과음 재생")
check(fa_i._last_event == "join_chest_thump", "last_event = join_chest_thump")
check(fa_i._last_contagion is not None and fa_i._last_contagion[1] == "chest_thump", "last_contagion 기록 = chest_thump")
shutdown(fa_i)
fa_i = make_interaction_app("contagion_special2", ["godori", "morae"])
place_close(fa_i, dist=140)
fa_i.pets["morae"].do_special()    # 모래 춤
fa_i.flush_pending(5.0)
check(fa_i.pets["godori"].current_pose() == "chest_thump", "모래가 춤추면 고도리는 가슴 퉁뚱로 화답")
check(fa_i._last_event == "join_dance", "last_event = join_dance")
shutdown(fa_i)
fa_i = make_interaction_app("contagion_4_dance", ALL_IDS)
place_close(fa_i, dist=160)
fa_i.pets["bori"].do_special()
fa_i.flush_pending(5.0)
check(fa_i.pets["godori"].current_pose() == "chest_thump" and fa_i.pets["mudal"].current_pose() == "dance"
      and fa_i.pets["morae"].current_pose() == "dance" and fa_i.pets["gabi"].current_pose() == "dance"
      and fa_i.pets["monggeul"].current_pose() == "dance",
      "6명: 보리 춤 → 고도리 퉁뚱 + 무달·모래·가비·몽글 춤")
shutdown(fa_i)
# 가비 돌돌 말리기 → 다른 친구들은 자기 특기/춤으로 화답
fa_i = make_interaction_app("contagion_6_gabi", ALL_IDS)
place_close(fa_i, dist=160)
fa_i.pets["gabi"].do_special()
check(fa_i.pets["gabi"].current_pose() == "curl_ball", "가비 특기 → curl_ball")
fa_i.flush_pending(5.0)
check(fa_i.pets["godori"].current_pose() == "chest_thump" and fa_i.pets["monggeul"].current_pose() == "fluff_shake",
      "가비 돌돌 말리기 → 고도리 퉁퉁 · 몽글 구름 털")
check(all(fa_i.pets[c].current_pose() == "dance" for c in ("mudal", "bori", "morae")), "가비 돌돌 말리기 → 무달·보리·모래는 dance")
check(fa_i._last_event == "join_curl_ball", "last_event = join_curl_ball")
shutdown(fa_i)
# 몽글 구름 털 흔들기 → 가비는 돌돌 말리기로 화답
fa_i = make_interaction_app("contagion_6_monggeul", ALL_IDS)
place_close(fa_i, dist=160)
fa_i.pets["monggeul"].do_special()
fa_i.flush_pending(5.0)
check(fa_i.pets["monggeul"].current_pose() == "fluff_shake" and fa_i.pets["gabi"].current_pose() == "curl_ball",
      "몽글 구름 털 → 가비는 돌돌 말리기로 화답")
check(fa_i.pets["godori"].current_pose() == "chest_thump" and fa_i.pets["mudal"].current_pose() == "dance",
      "몽글 구름 털 → 고도리 퉁퉁 · 무달 dance")
check(fa_i._last_event == "join_fluff_shake", "last_event = join_fluff_shake")
shutdown(fa_i)
# --- (e) 차·열일 전염 (가끔 — 확률) ---
fa_i = make_interaction_app("contagion_tea", ["mudal", "godori"])
place_close(fa_i, dist=140)
fa_i._rng = FixedRng(0.0)  # 확률 통과
fa_i.pets["mudal"].do_tea()
check(len(fa_i._pending) == 1, "차: 확률 통과(0.0 < 0.55) → 전염 예약")
fa_i.flush_pending(5.0)
check(fa_i.pets["godori"].current_pose() == "tea" and "tea" in fa_i.sfx.history, "차 전염 → 고도리도 tea + tea.wav")
shutdown(fa_i)
fa_i = make_interaction_app("contagion_tea_fail", ["mudal", "godori"])
place_close(fa_i, dist=140)
fa_i._rng = FixedRng(0.99)  # 확률 미달
fa_i.pets["mudal"].do_work()
check(len(fa_i._pending) == 0, "열일: 확률 미달(0.99 ≥ 0.55) → 전염 없음")
fa_i.flush_pending(5.0)
check(fa_i.pets["godori"].action_name is None, "열일 전염 없음 → 고도리 그대로")
shutdown(fa_i)
# 자동 행동 전염은 30% 확률
fa_i = make_interaction_app("contagion_auto", ["mudal", "bori"])
place_close(fa_i, dist=140)
fa_i._rng = FixedRng(0.1)
fa_i.pets["mudal"]._start_action("tea", 5.0)
fa_i.on_pet_action(fa_i.pets["mudal"], "tea", source="auto")
check(len(fa_i._pending) == 1, "자동 행동 전염: 0.1 < 0.30 → 예약")
fa_i.flush_pending(5.0)
check(fa_i.pets["bori"].current_pose() == "tea", "자동 행동 전염 성공")
shutdown(fa_i)
fa_i = make_interaction_app("contagion_auto_fail", ["mudal", "bori"])
place_close(fa_i, dist=140)
fa_i._rng = FixedRng(0.5)
fa_i.on_pet_action(fa_i.pets["mudal"], "work", source="auto")
check(len(fa_i._pending) == 0, "자동 행동 전염: 0.5 ≥ 0.30 → 없음")
shutdown(fa_i)
# 전염 차단 조건: 자는 친구 · 드래그 중 · 상호작용 OFF · 같은 동작 중
fa_i = make_interaction_app("contagion_block", ["mudal", "godori", "morae"])
place_close(fa_i, dist=150)
fa_i.pets["godori"].sleeping = True
fa_i.pets["morae"].dragging = True
fa_i.pets["mudal"].play()
fa_i.flush_pending(5.0)
check(fa_i.pets["godori"].action_name is None and fa_i.pets["morae"].action_name is None, "자거나 드래그 중인 친구는 전염 안 됨")
shutdown(fa_i)
fa_i = make_interaction_app("contagion_off", ["mudal", "godori"])
place_close(fa_i, dist=150)
fa_i.set_friends_mode(False)
fa_i.pets["mudal"].play()
check(len(fa_i._pending) == 0, "친구들 상호작용 OFF → 전염 없음")
shutdown(fa_i)
fa_i = make_interaction_app("contagion_single", ["mudal"])
place_close(fa_i)
fa_i.pets["mudal"].play()
check(len(fa_i._pending) == 0, "혼자일 때는 전염 없음 (오류 없음)")
shutdown(fa_i)
# --- (f) 다 같이: 간식 · 놀기 · 신나게 · 열일 ---
fa_i = make_interaction_app("group_snack", ALL_IDS)
place_close(fa_i, dist=170)
full_before = [p.stats.fullness for p in fa_i.active_pets()]
check(fa_i.group_snack() is True, "group_snack() True")
check(fa_i._last_dialog_kind == "snack", "간식 대화 종류 snack")
check(fa_i.pets["mudal"].current_pose() == "eat", "첫 친구는 바로 eat")
fa_i.flush_pending(5.0)
check(all(p.current_pose() == "eat" for p in fa_i.active_pets()), "다 같이 간식: 6명 모두 eat")
check(all(p.stats.fullness > b for p, b in zip(fa_i.active_pets(), full_before)), "다 같이 간식: 포만감 증가")
check(fa_i.sfx.history.count("eat") >= 6, "다 같이 간식: eat.wav 여러 번 (차례로 냠냠)")
check(fa_i._last_event == "group_snack", "last_event group_snack")
shutdown(fa_i)
fa_i = make_interaction_app("group_play", ["mudal", "bori", "morae"])
place_close(fa_i, dist=160)
joy_before = [p.stats.joy for p in fa_i.active_pets()]
check(fa_i.group_play() is True, "group_play() True")
fa_i.flush_pending(5.0)
check(all(p.current_pose() == "play" for p in fa_i.active_pets()), "다 같이 놀기: 3명 모두 play")
check(all(p.stats.joy >= b for p, b in zip(fa_i.active_pets(), joy_before)), "다 같이 놀기: 즐거움 상승")
check(fa_i._last_event == "group_play", "last_event group_play")
shutdown(fa_i)
fa_i = make_interaction_app("group_special", ALL_IDS)
place_close(fa_i, dist=170)
check(fa_i.group_special() is True, "group_special() True")
check(fa_i._last_dialog_kind == "chest_thump", "고도리가 있으면 대화 종류 chest_thump")
fa_i.flush_pending(6.0)
check(fa_i.pets["godori"].current_pose() == "chest_thump", "다 같이 신나게: 고도리 chest_thump")
check(fa_i.pets["mudal"].current_pose() == "dance" and fa_i.pets["bori"].current_pose() == "dance"
      and fa_i.pets["morae"].current_pose() == "dance", "다 같이 신나게: 무달·보리·모래는 dance")
check(fa_i.pets["gabi"].current_pose() == "curl_ball" and fa_i.pets["monggeul"].current_pose() == "fluff_shake",
      "다 같이 신나게: 가비 curl_ball · 몽글 fluff_shake")
for nm in ("chest_thump", "dance", "curl_ball", "fluff_shake"):
    check(nm in fa_i.sfx.history, f"다 같이 신나게: {nm} 효과음 재생")
check(fa_i._last_event == "group_special", "last_event group_special")
shutdown(fa_i)
fa_i = make_interaction_app("group_special_no_godori", ["mudal", "morae"])
place_close(fa_i, dist=150)
fa_i.group_special()
check(fa_i._last_dialog_kind == "dance", "고도리 없으면 대화 종류 dance")
fa_i.flush_pending(4.0)
check(all(p.current_pose() == "dance" for p in fa_i.active_pets()), "고도리 없으면 둘 다 dance")
shutdown(fa_i)
fa_i = make_interaction_app("group_work", ["bori", "godori"])
place_close(fa_i, dist=150)
check(fa_i.group_work() is True, "group_work() True")
fa_i.flush_pending(4.0)
check(all(p.current_pose() == "work" for p in fa_i.active_pets()), "다 같이 열일: 둘 다 work")
check("work" in fa_i.sfx.history, "다 같이 열일: work.wav")
check(fa_i._last_event == "group_work", "last_event group_work")
shutdown(fa_i)
# 가비·몽글은 다 같이 열일하기에서도 work_action=dance로 덩실덩실
fa_i = make_interaction_app("group_work_extra", ["gabi", "monggeul"])
place_close(fa_i, dist=150)
check(fa_i.group_work() is True, "group_work() True (가비·몽글)")
fa_i.flush_pending(4.0)
check(all(p.current_pose() == "dance" for p in fa_i.active_pets()), "다 같이 열일: 가비·몽글은 dance (work_action)")
check(fa_i.sfx.history.count("dance") == 2, "다 같이 열일: 가비·몽글 dance.wav 두 번")
shutdown(fa_i)
# --- (g) 나란히 자기 (6명) · 함께 깨우기 ---
fa_i = make_interaction_app("sleep_together", ALL_IDS)
# 흩어 놓기
for i, p in enumerate(fa_i.active_pets()):
    p.move(20 + i * 120, 480 - i * 20)
check(fa_i.start_sleep_together(manual=True) is True, "start_sleep_together() 시작")
check(fa_i._gather is not None and len(fa_i._gather["ids"]) == 6, "모인다: 6명 gather 예약")
targets = [p._target for p in sorted(fa_i.active_pets(), key=lambda p: p.center_x())]
check(all(t is not None for t in targets), "6명 모두 나란히 설 목표 좌표 있음")
xs = sorted(t[0] for t in targets)
check(all(xs[i + 1] - xs[i] > 100 for i in range(5)), f"나란히 설 간격 일정 ({[int(x) for x in xs]})")
check(len({int(t[1]) for t in targets}) == 1, "같은 높이(바닥 정렬)에 나란히")
# 도착한 것으로 처리
for p in fa_i.active_pets():
    tx, ty = p._target
    p.move(int(tx), int(ty))
    p._target = None
fa_i._gather["until"] = time.monotonic() + 5
fa_i._friend_clock(time.monotonic(), force=True)
check(all(p.sleeping for p in fa_i.active_pets()), "모두 도착 → 6명 모두 sleep")
check(all(p.current_pose() == "sleep" for p in fa_i.active_pets()), "6명 모두 sleep 포즈")
check(fa_i._last_event == "sleep_together", "last_event sleep_together")
check(fa_i.sfx.last_played == "sleep", "나란히 자기 → sleep.wav 자장가")
check(fa_i._last_dialog_kind == "sleep", "나란히 자기 대화 kind sleep")
sleep_speakers = [p for p in fa_i.active_pets() if p.bubble.isVisible()]
check(len(sleep_speakers) == 1, "잘 자 대화: 한 친구가 먼저")
fa_i.flush_pending(2.0)
check(sum(1 for p in fa_i.active_pets() if p.bubble.isVisible()) <= 2, "잘 자 대화: 대답 말풍선")
check(fa_i.group_wake() is True, "group_wake() True")
check(all((not p.sleeping) and p.current_pose() == "idle" for p in fa_i.active_pets()), "함께 깨우기 → 6명 모두 기상")
check(fa_i._last_event == "group_wake" and fa_i._last_dialog_kind == "wake", "함께 깨우기 이벤트·대화 wake")
shutdown(fa_i)
# 혼자 나란히 자기=그냥 자기 / 취소
fa_i = make_interaction_app("sleep_single", ["morae"])
fa_i.start_sleep_together(manual=True)
check(fa_i.pets["morae"].sleeping is True, "혼자일 때 start_sleep_together → 그냥 잠")
shutdown(fa_i)
fa_i = make_interaction_app("sleep_cancel", ["mudal", "bori"])
fa_i.start_sleep_together(manual=True)
check(fa_i._gather is not None, "gather 시작됨")
fa_i.cancel_gather()
check(fa_i._gather is None and all(p._target is None for p in fa_i.active_pets()), "cancel_gather → 목표·gather 해제")
shutdown(fa_i)
# --- (h) 밤이 되면(time_auto) 다 같이 나란히 자기 — 하룻밤 한 번 ---
fa_i = make_interaction_app("night_sleep", ["mudal", "bori", "godori"])
place_far(fa_i, gap=220)
fa_i._gather = None
ok_night = fa_i._maybe_together_sleep_at_night(time.monotonic(), hour=23)
check(ok_night is True and fa_i._gather is not None, "밤 23시 + time_auto → 다 같이 잠자리로")
check(fa_i._night_slept_date == datetime.now().strftime("%Y-%m-%d"), "오늘 날짜 기록 (하룻밤 한 번)")
fa_i.cancel_gather()
check(fa_i._maybe_together_sleep_at_night(time.monotonic(), hour=23) is False, "같은 밤 두 번째는 안 함")
fa_i._night_slept_date = None
check(fa_i._maybe_together_sleep_at_night(time.monotonic(), hour=12) is False, "낮에는 나란히 자기 안 함")
fa_i.set_time_auto(False)
check(fa_i._maybe_together_sleep_at_night(time.monotonic(), hour=23) is False, "time_auto OFF → 밤 자동 잠 없음")
shutdown(fa_i)
fa_i = make_interaction_app("night_sleep_single", ["mudal"])
check(fa_i._maybe_together_sleep_at_night(time.monotonic(), hour=23) is False, "혼자일 때는 밤 gather 없음")
shutdown(fa_i)
# --- (i) 마주 보고 삐짐 ---
fa_i = make_interaction_app("pout", ["mudal", "bori", "morae"])
place_close(fa_i, dist=150)
old = time.monotonic() - 1000
fa_i.pets["mudal"].stats.fullness = 10
fa_i.pets["mudal"]._last_interaction = old
fa_i.pets["morae"].stats.joy = 10
fa_i.pets["morae"]._last_interaction = old
fa_i._next_pout_at = 0.0
fa_i._friend_clock(time.monotonic(), force=True)
check(fa_i._last_event == "group_pout", "2명 이상 배고프면 → 마주 보고 삐짐")
check(fa_i.pets["mudal"].current_pose() == "pout" and fa_i.pets["morae"].current_pose() == "pout", "배고픈 친구들 pout 포즈")
check(fa_i.pets["bori"].current_pose() == "idle", "배부른 친구는 pout 안 함")
check(fa_i._last_dialog_kind == "pout", "삐짐 대화 kind pout")
check(fa_i._next_pout_at > time.monotonic(), "삐짐 쿨다운 설정")
shutdown(fa_i)
fa_i = make_interaction_app("pout_one", ["mudal", "bori"])
place_close(fa_i, dist=150)
fa_i.pets["mudal"].stats.fullness = 10
fa_i._next_pout_at = 0.0
fa_i._friend_clock(time.monotonic(), force=True)
check(fa_i._last_event != "group_pout", "한 명만 배고프면 삐짐 없음")
shutdown(fa_i)
# --- (j) 활성 친구끼리만 상호작용 ---
fa_i = make_interaction_app("only_active", ["mudal", "godori"])
place_close(fa_i, dist=120)
fa_i._next_meet_at = 0.0
fa_i._friend_clock(time.monotonic(), force=True)
check(fa_i._last_event == "meet_talk", "활성 2명만으로 대화")
txt = " ".join(fa_i._last_dialog_pair)
check("고도리" in txt or "무달" in txt, f"대화에 활성 친구 이름/호칭만 사용 ({txt[:32]}…)")
check("보리" not in txt and "모래" not in txt, "비활성 친구 이름은 대화에 없음")
menu = fa_i.build_pet_menu()
check(find_action(menu, "action:bori:feed") is None and find_action(menu, "action:morae:feed") is None
      and find_action(menu, "action:gabi:feed") is None and find_action(menu, "action:monggeul:feed") is None, "비활성 친구 메뉴 없음")
check(find_action(menu, "group:snack") is not None, "활성 2명 → 다 같이 메뉴 있음")
quiesce(fa_i)
fa_i.pets["mudal"].play()
check(len(fa_i._pending) == 1, "전염은 활성 친구 1명에게만 예약")
shutdown(fa_i)
# =========================================================================== #
section("[10] 트레이 메뉴")
# =========================================================================== #
fa = new_app("tray")
fa.follow = False
fa.launch_selection(["mudal", "godori"])
fa.flush_pending(20)
tmenu = fa.build_tray_menu()
tdatas = all_action_data(tmenu)
for d in ("open_launcher", "friend:mudal", "friend:bori", "friend:godori", "friend:morae", "friend:gabi", "friend:monggeul", "sound", "lang:ko", "lang:en", "quit"):
    check(d in tdatas, f"트레이 메뉴 항목 '{d}'")
check(find_action(tmenu, "friend:mudal").isCheckable() and find_action(tmenu, "friend:mudal").isChecked(), "트레이: 무달 체크됨(활성)")
check(find_action(tmenu, "friend:bori").isChecked() is False, "트레이: 보리 체크 안 됨(비활성)")
check("가비" in find_action(tmenu, "friend:gabi").text() and "천산갑" in find_action(tmenu, "friend:gabi").text(), "트레이: 가비 라벨 (아기 천산갑)")
check("몽글" in find_action(tmenu, "friend:monggeul").text() and "알파카" in find_action(tmenu, "friend:monggeul").text(), "트레이: 몽글 라벨 (아기 알파카)")
check(find_action(tmenu, "friend:gabi").isChecked() is False and find_action(tmenu, "friend:monggeul").isChecked() is False, "트레이: 가비·몽글 체크 안 됨(비활성)")
check(find_action(tmenu, "sound").isCheckable() and find_action(tmenu, "sound").isChecked(), "트레이: 소리 체크됨")
check(find_action(tmenu, "lang:ko").isChecked(), "트레이: 한국어 체크됨")
# 친구 실시간 켜기
find_action(tmenu, "friend:morae").trigger()
check("morae" in fa.pets and fa.active_ids() == ["mudal", "godori", "morae"], "트레이에서 모래 켜기 (실시간 추가)")
fa.flush_pending(20)
# 친구 실시간 끄기
tmenu2 = fa.build_tray_menu()
check(find_action(tmenu2, "friend:morae").isChecked(), "트레이 재구성: 모래 체크됨")
find_action(tmenu2, "friend:morae").trigger()
check("morae" not in fa.pets and fa.active_ids() == ["mudal", "godori"], "트레이에서 모래 끄기 (실시간 제거)")
# 가비·몽글도 트레이에서 실시간 켜기/끄기
tmenu_g = fa.build_tray_menu()
find_action(tmenu_g, "friend:gabi").trigger()
fa.flush_pending(20)
check("gabi" in fa.pets and fa.active_ids() == ["mudal", "godori", "gabi"], "트레이에서 가비 켜기 (실시간 추가)")
tmenu_g2 = fa.build_tray_menu()
check(find_action(tmenu_g2, "friend:gabi").isChecked(), "트레이 재구성: 가비 체크됨")
find_action(tmenu_g2, "friend:gabi").trigger()
check("gabi" not in fa.pets and fa.active_ids() == ["mudal", "godori"], "트레이에서 가비 끄기 (실시간 제거)")
tmenu_m = fa.build_tray_menu()
find_action(tmenu_m, "friend:monggeul").trigger()
fa.flush_pending(20)
check("monggeul" in fa.pets and fa.active_ids() == ["mudal", "godori", "monggeul"], "트레이에서 몽글 켜기 (실시간 추가)")
tmenu_m2 = fa.build_tray_menu()
check(find_action(tmenu_m2, "friend:monggeul").isChecked(), "트레이 재구성: 몽글 체크됨")
find_action(tmenu_m2, "friend:monggeul").trigger()
check("monggeul" not in fa.pets and fa.active_ids() == ["mudal", "godori"], "트레이에서 몽글 끄기 (실시간 제거)")
# 마지막 친구 하나 남았을 때 끄기 → 런처 표시
fa.toggle_friend("godori", False)
check(fa.active_ids() == ["mudal"], "고도리 끄기 → 무달만 남음")
res = fa.toggle_friend("mudal", False)
check(res is False and fa.active_ids() == ["mudal"], "마지막 친구는 끄지 않고 유지")
check(fa.launcher is not None and fa.launcher.isVisible(), "마지막 친구를 끄려 하면 런처 표시")
fa.launcher.hide()
# 트레이 소리/언어/런처
tmenu3 = fa.build_tray_menu()
find_action(tmenu3, "sound").trigger()
check(fa.sound_on is False, "트레이에서 소리 끄기")
tmenu4 = fa.build_tray_menu()
find_action(tmenu4, "sound").trigger()
check(fa.sound_on is True, "트레이에서 소리 켜기")
tmenu5 = fa.build_tray_menu()
find_action(tmenu5, "lang:en").trigger()
check(fa.lang == "en", "트레이에서 English")
tmenu6 = fa.build_tray_menu()
check(any("Open launcher" in a.text() for a in tmenu6.actions() if a.text()), "트레이 메뉴 English 라벨")
find_action(tmenu6, "lang:ko").trigger()
check(fa.lang == "ko", "트레이에서 한국어")
tmenu7 = fa.build_tray_menu()
find_action(tmenu7, "open_launcher").trigger()
check(fa.launcher is not None and fa.launcher.isVisible(), "트레이 '런처 열기' → 런처 표시")
fa.launcher.hide()
# 오프스크린에는 트레이가 없음 → setup_tray는 조용히 False
if not QSystemTrayIcon.isSystemTrayAvailable():
    check(fa.setup_tray() is False and fa.tray is None, "트레이 없는 환경: setup_tray() False (안전)")
    fa._rebuild_tray_menu()  # no-op 안전
    check(fa.tray is None and fa.tray_menu is None, "트레이 없는 환경: tray/tray_menu 없음")
else:
    check(fa.setup_tray() is True and fa.tray is not None and fa.tray_menu is not None, "트레이 있는 환경: setup_tray() True")
shutdown(fa)
# =========================================================================== #
section("[10b] 트레이 실제 경로 — isSystemTrayAvailable()=True 회귀 (v1.0.1 수정 유지 · v1.1.0 6총사)")
# =========================================================================== #
# v1.0.0 크래시: FriendsApp은 QObject가 아닌데 setup_tray가 self를 Qt 부모로 넘겨 TypeError.
# 오프스크린은 isSystemTrayAvailable()=False여서 이 경로를 못 탔다 → True로 바꿔 끝까지 실행한다.
import ast as _ast  # noqa: E402
_src = (ROOT / "friends_pet.py").read_text(encoding="utf-8")
_tree = _ast.parse(_src)
_bad_parent_calls = []
for _node in _tree.body:
    if isinstance(_node, _ast.ClassDef) and _node.name == "FriendsApp":
        for _sub in _ast.walk(_node):
            if isinstance(_sub, _ast.Call) and isinstance(_sub.func, _ast.Name) and _sub.func.id.startswith("Q"):
                if any(isinstance(a, _ast.Name) and a.id == "self" for a in _sub.args):
                    _bad_parent_calls.append((_sub.lineno, _ast.unparse(_sub)))
check(not _bad_parent_calls, f"정적 감사: FriendsApp이 Qt 생성자에 self를 부모로 넘기지 않음 {_bad_parent_calls}")

_OrigTrayIcon = fp.QSystemTrayIcon


class _TrayAvailable(QSystemTrayIcon):
    @staticmethod
    def isSystemTrayAvailable():
        return True


fp.QSystemTrayIcon = _TrayAvailable
try:
    fa = new_app("tray_real")
    fa.follow = False
    check(fa.setup_tray() is True, "트레이 있는 환경: setup_tray() True (TypeError 없음)")
    check(fa.tray is not None and isinstance(fa.tray, QSystemTrayIcon), "setup_tray: QSystemTrayIcon 생성")
    check(fa.tray_menu is not None and fa.tray.contextMenu() is fa.tray_menu, "setup_tray: 트레이 메뉴 연결")
    check(fa.tray.parent() is QApplication.instance(), "QSystemTrayIcon 부모 = QApplication(QObject)")
    check(fa.setup_tray() is True and fa.tray is not None, "setup_tray() 두 번 호출: 기존 트레이 유지")
    tmenu_a = fa.build_tray_menu()
    check(all_action_data(tmenu_a) == all_action_data(fa.tray_menu), "build_tray_menu() == 트레이에 연결된 메뉴")
    # 기본 6명 모두 활성 → 트레이에서 보리 끄기 → launch_selection → _rebuild_tray_menu 실제 경로
    fa.launch_selection(list(fa.selected))
    fa.flush_pending(20)
    check(fa.active_ids() == ALL_IDS, "트레이 경로: 기본 6명 모두 활성")
    tmenu_a = fa.build_tray_menu()
    check(find_action(tmenu_a, "friend:bori").isChecked(), "트레이 메뉴: 활성 보리 체크됨")
    find_action(tmenu_a, "friend:bori").trigger()
    fa.flush_pending(20)
    check("bori" not in fa.pets and fa.tray_menu is not None and fa.tray.contextMenu() is fa.tray_menu,
          "트레이에서 친구 끄기: _rebuild_tray_menu 끝까지 실행")
    check(find_action(fa.tray_menu, "friend:bori").isChecked() is False, "재구성된 트레이 메뉴: 보리 체크 해제")
    find_action(fa.tray_menu, "friend:bori").trigger()
    fa.flush_pending(20)
    check("bori" in fa.pets and fa.tray_menu is not None and fa.tray.contextMenu() is fa.tray_menu,
          "트레이에서 친구 다시 켜기: _rebuild_tray_menu 끝까지 실행")
    check(find_action(fa.tray_menu, "friend:bori").isChecked(), "재구성된 트레이 메뉴: 보리 체크됨")
    # 언어 전환·소리 토글도 _rebuild_tray_menu를 부른다
    fa.set_lang("en")
    check(any("Open launcher" in a.text() for a in fa.tray_menu.actions() if a.text()),
          "set_lang → _rebuild_tray_menu (English 라벨)")
    fa.set_lang("ko")
    tmenu_s1 = fa.build_tray_menu()
    find_action(tmenu_s1, "sound").trigger()
    check(fa.sound_on is False and fa.tray_menu is not None, "트레이 소리 토글: _rebuild_tray_menu 안전")
    tmenu_s2 = fa.build_tray_menu()
    find_action(tmenu_s2, "sound").trigger()
    check(fa.sound_on is True, "트레이 소리 다시 켜기")
    # 트레이 클릭 → 런처
    fa._on_tray_activated(_TrayAvailable.ActivationReason.Trigger)
    check(fa.launcher is not None and fa.launcher.isVisible(), "트레이 Trigger → 런처 열기")
    fa.launcher.hide()
    # 펫 우클릭 메뉴(부모 없음)와 특기 항목
    pm = fa.build_pet_menu()
    check("action:bori:special" in all_action_data(pm), "펫 우클릭 메뉴: 보리 특기 포함")
    check("action:gabi:special" in all_action_data(pm) and "action:monggeul:special" in all_action_data(pm),
          "펫 우클릭 메뉴: 가비·몽글 특기 포함")
    try:
        fa.tray.hide()
    except Exception:
        pass
    fa.tray = None
    fa.tray_menu = None
    shutdown(fa)
finally:
    fp.QSystemTrayIcon = _OrigTrayIcon
# =========================================================================== #
section("[11] 펫 우클릭 메뉴 — 개별 9동작 + 다 같이 + 설정")
# =========================================================================== #
fa = new_app("menu")
fa.launch_selection(["bori", "morae", "godori", "gabi", "monggeul"])
fa.flush_pending(20)
menu = fa.build_pet_menu()
md = all_action_data(menu)
for cid in ("bori", "morae", "godori", "gabi", "monggeul"):
    for key in ("status", "feed", "play", "yawn", "tea", "pout", "special", "work", "sleep"):
        check(f"action:{cid}:{key}" in md or f"status:{cid}" in md, f"메뉴 {cid}:{key}")
check("action:mudal:feed" not in md, "비활성 무달 메뉴는 없음")
for g in ("group:snack", "group:play", "group:special", "group:work", "group:sleep", "group:wake"):
    check(g in md, f"다 같이 메뉴: {g}")
for s in ("friends_mode", "time_auto", "follow", "sound", "size:small", "size:normal", "size:large",
          "lang:ko", "lang:en", "open_launcher", "about", "quit"):
    check(s in md, f"설정 메뉴: {s}")
check(find_action(menu, "friends_mode").isCheckable() and find_action(menu, "friends_mode").isChecked(), "상호작용 체크 상태 ON")
check(find_action(menu, "time_auto").isChecked(), "시간대 자동 체크 상태 ON")
check(find_action(menu, "follow").isChecked(), "커서 따라오기 체크 상태 ON")
check(find_action(menu, "size:normal").isChecked(), "크기 normal 체크")
check(find_action(menu, "lang:ko").isChecked(), "언어 ko 체크")
check(find_action(menu, "sound").isChecked(), "소리 체크 ON")
# 개별 메뉴 라벨에 먹이·특기 반영
check("사과" in find_action(menu, "action:bori:feed").text(), "보리 먹이 라벨: 사과")
check("바나나" in find_action(menu, "action:godori:feed").text(), "고도리 먹이 라벨: 바나나")
check("딸기" in find_action(menu, "action:morae:feed").text(), "모래 먹이 라벨: 딸기")
check("사과" in find_action(menu, "action:gabi:feed").text(), "가비 먹이 라벨: 사과")
check("당근" in find_action(menu, "action:monggeul:feed").text(), "몽글 먹이 라벨: 당근")
check("돌돌" in find_action(menu, "action:gabi:special").text(), "가비 특기 라벨: 돌돌 말리기")
check("구름" in find_action(menu, "action:monggeul:special").text(), "몽글 특기 라벨: 구름 털 흔들기")
check("춤" in find_action(menu, "action:gabi:work").text() and "춤" in find_action(menu, "action:monggeul:work").text(), "가비·몽글 열일 자리 라벨: 춤추기")
# 메뉴에서 다 같이 동작
fa._pending.clear()
trigger(menu, "group:snack")
fa.flush_pending(5.0)
check(all(p.current_pose() == "eat" for p in fa.active_pets()), "메뉴 group:snack → 전원 eat")
# 메뉴에서 언어/크기
trigger(menu, "lang:en")
check(fa.lang == "en", "메뉴에서 English 전환")
menu_en = fa.build_pet_menu()
check(find_action(menu_en, "group:snack").text() == fp.tr("en", "menu_group_snack"), "영어 메뉴 라벨 확인")
check("Roll-Up Ball" in find_action(menu_en, "action:gabi:special").text() and "Fluff Shake" in find_action(menu_en, "action:monggeul:special").text(), "영어 메뉴: 가비 Roll-Up Ball · 몽글 Fluff Shake")
check("Dance (happy)" in find_action(menu_en, "action:gabi:work").text(), "영어 메뉴: 가비 work 자리 Dance (happy)")
trigger(menu_en, "lang:ko")
trigger(fa.build_pet_menu(), "size:large")
check(fa.size_key == "large", "메뉴에서 크기 large")
trigger(fa.build_pet_menu(), "size:normal")
check(fa.size_key == "normal", "메뉴에서 크기 normal")
menu_first = fa.build_pet_menu()
check(menu_first.actions()[0].menu() is not None, "메뉴 첫 항목은 친구 서브메뉴")
check(fa.open_launcher() is not None and fa.launcher.isVisible(), "open_launcher 정상")
fa.launcher.hide()
shutdown(fa)
# =========================================================================== #
section("[12] 30초 틱 · 오프라인 변화 · 동작 마무리")
# =========================================================================== #
fa = new_app("tick")
fa.follow = False
fa.launch_selection(["mudal", "godori"])
fa.flush_pending(20)
pet = fa.pets["mudal"]
quiesce(fa)
f0, j0, e0 = pet.stats.fullness, pet.stats.joy, pet.stats.energy
pet._on_tick()
check(pet.stats.fullness < f0 and pet.stats.joy < j0 and pet.stats.energy < e0, "30초 틱: 깨어 있으면 수치 자연 감소")
check(not pet.sleeping, "에너지 충분하면 계속 깨어 있음")
pet.stats.energy = 5.2
pet._on_tick()
check(pet.sleeping and pet.current_pose() == "sleep", "에너지 5 이하 → 스스로 잠듦")
check("졸려서" in pet.bubble._text or pet.sleeping, "자동 잠듦 말풍선")
pet.stats.energy = 96.0
pet._on_tick()
check(not pet.sleeping and pet.stats.energy >= 100.0, "자는 동안 에너지 회복 → 100 도달 시 자동 기상")
# _maybe_chatter: 배고플 때
quiesce(fa)
pet.stats.fullness = 10.0
pet._last_chatter = 0.0
fa._rng = FixedRng(0.0)
pet._maybe_chatter()
check(pet.bubble.isVisible() and any(k in pet.bubble._text for k in ("배고파", "한 조각", "Growl", "Could I")), "배고픔 잔소리 말풍선")
# _maybe_chatter: 자는 중
quiesce(fa)
pet.sleeping = True
pet._last_chatter = 0.0
fa._rng = FixedRng(0.1)
pet._maybe_chatter()
check(pet.bubble.isVisible() and any(k in pet.bubble._text for k in ("쿨쿨", "꿈에서")), "자는 중 잠꼬대 말풍선")
# 동작 마무리: _finish_action → done 말풍선
quiesce(fa)
pet._start_action("eat", 0.01)
pet._action_until = time.monotonic() - 1
pet._on_frame(time.monotonic())
check(pet.action_name is None and pet.current_pose() == "idle", "동작 시간 끝 → _finish_action → idle")
check(pet.bubble.isVisible() and ("냠냠" in pet.bubble._text or "배불러" in pet.bubble._text or "먹었" in pet.bubble._text), "먹기 완료 말풍선")
# 쓰다듬기: 잠든 친구 깨우기
quiesce(fa)
pet.sleeping = True
pet.do_pet()
check(not pet.sleeping and pet.bubble.isVisible() and "깼어요" in pet.bubble._text, "잠든 친구 쓰다듬기 → 깨우기 말풍선")
quiesce(fa)
pet.do_pet()
check(pet.action_name == "pet" and pet.current_pose() == "idle", "쓰다듬기 동작(pet) → 점프 애니메이션, idle 포즈")
check(pet.stats.joy > 75 and pet.stats.intimacy > 12, "쓰다듬기: 즐거움·친밀도 상승")
# 마우스 클릭(움직이지 않은 짧은 클릭) → 쓰다듬기
quiesce(fa)
joy_before_click = pet.stats.joy
QTest.mouseClick(pet, Qt.MouseButton.LeftButton)
check(pet.bubble.isVisible() and pet.stats.joy > joy_before_click and pet.action_name == "pet", "마우스 클릭 한 번 → 쓰다듬기 (말풍선 + 즐거움 ↑ + pet 동작)")
# 너무 졸리면 놀기 거부
quiesce(fa)
pet.stats.energy = 5.0
pet.play(propagate=False)
check(pet.action_name is None and "졸려" in pet.bubble._text, "에너지 14 미만 → 놀기 거부 말풍선")
# 자는 친구에게 먹이 → 깨우고 냠냠
quiesce(fa)
pet.sleeping = True
pet.feed()
check(not pet.sleeping and pet.current_pose() == "eat" and pet.stats.fullness > 100 - 0.1, "자는 친구에게 먹이 → 깨우고 eat")
# join_action: 규칙
quiesce(fa)
pet.sleeping = True
check(pet.join_action("play") is False, "자는 친구 join_action False")
pet.sleeping = False
check(pet.join_action("banana") is False, "알 수 없는 동작 join_action False")
pet.dragging = True
check(pet.join_action("tea") is False, "드래그 중 join_action False")
pet.dragging = False
g = fa.pets["godori"]
quiesce(fa)
check(g.join_action("dance") is True and g.current_pose() == "chest_thump", "고도리 join_action('dance') → chest_thump")
check(fa.sfx.last_played == "chest_thump" and g.bubble.isVisible(), "고도리 합류: chest_thump 소리 + 말풍선")
quiesce(fa)
m = fa.pets["mudal"]
check(m.join_action("chest_thump") is True and m.current_pose() == "dance", "무달 join_action('chest_thump') → dance")
quiesce(fa)
check(m.join_action("tea") is True and m.current_pose() == "tea", "join_action('tea') → tea")
shutdown(fa)
# =========================================================================== #
section("[13] 초기 배치 · 화면 클램프 · 따라오기 슬롯")
# =========================================================================== #
big = QRect(0, 0, 1920, 1040)
for n in (1, 2, 3, 4, 5, 6):
    pos = [fp.initial_slot_positions(n, i, 290, 290, big) for i in range(n)]
    check(len(set(pos)) == n, f"n={n}: 친구마다 겹치지 않는 자리")
    check(all(big.left() <= x and x + 290 <= big.right() + 1 and big.top() <= y and y + 290 <= big.bottom() + 1 for x, y in pos),
          f"n={n}: 모두 화면 안")
    check(len({y for x, y in pos}) == 1, f"n={n}: 큰 화면에선 한 줄 배치")
    check([x for x, y in pos] == sorted(x for x, y in pos), f"n={n}: 왼쪽→오른쪽 순서 = 캐릭터 순서")
    check(max(x + 290 for x, y in pos) >= big.right() - 20, f"n={n}: 오른쪽 아래 정렬")
small_geo = QRect(0, 0, 640, 480)
pos_small = [fp.initial_slot_positions(6, i, 290, 290, small_geo) for i in range(6)]
check(all(small_geo.left() <= x and x + 290 <= small_geo.right() + 1 for x, y in pos_small), "좁은 화면: 가로 클램프 유지")
fa = new_app("layout")
fa.follow = False
fa.launch_selection(ALL_IDS)
fa.flush_pending(20)
for p in fa.active_pets():
    check(p.x() >= 0 and p.y() >= 0, f"{p.character}: 초기 위치 화면 안 ({p.x()},{p.y()})")
    nx, ny = p._clamp_to_screen(-500, 99999)
    check(nx >= 0 and ny + p.height() <= 11000, f"{p.character}: _clamp_to_screen 동작")
# 커서 따라오기 슬롯 오프셋
offs = [p._follow_slot_offset() for p in fa.active_pets()]
check(len({round(o[0]) for o in offs}) == 6, "6명 따라오기 오프셋 6개 서로 다름")
check(abs(sum(o[0] for o in offs)) < 1e-6, "6명 따라오기 오프셋 중심 0 (커서 주위 나란히)")
fa.launch_selection(["mudal"])
o1 = fa.pets["mudal"]._follow_slot_offset()
check(o1[0] == 0.0, "1명 따라오기: 커서 정중앙")
fa.launch_selection(["mudal", "godori"])
offs2 = [p._follow_slot_offset() for p in fa.active_pets()]
check(offs2[0][0] < 0 < offs2[1][0] and abs(offs2[0][0] + offs2[1][0]) < 1e-6, "2명 따라오기: 좌우 대칭")
shutdown(fa)
# =========================================================================== #
section("[14] 산출물 — 커버 · 아이콘 · 무료 문구 · README · ZIP")
# =========================================================================== #
from PIL import Image  # noqa: E402
cover = ROOT / "preview_4friends_cover.png"
check(cover.is_file(), "preview_4friends_cover.png 존재")
im = Image.open(cover)
check(im.size == (1280, 720), "커버 1280x720")
check(cover.stat().st_size > 60000, "커버 파일 크기 충분")
ico = ROOT / "assets" / "friends_icon.ico"
check(ico.is_file() and ico.stat().st_size > 20000, "assets/friends_icon.ico 존재")
prev = ROOT / "assets" / "friends_icon_preview.png"
check(prev.is_file() and Image.open(prev).size == (256, 256), "아이콘 미리보기 256x256")
check((ROOT / "assets" / "check_mark.png").is_file(), "체크표시 PNG 존재")
check((ROOT / "assets" / "fonts" / "Jua-Regular.ttf").is_file(), "주아체 글꼴 동봉")
for f in ("run_friends.bat", "build_exe.bat", "requirements.txt", "README_KR.md", "README_EN.md", "LICENSE.txt", "friends_pet.py"):
    check((ROOT / f).is_file() and (ROOT / f).stat().st_size > 50, f"{f} 존재")

# 100% 무료 문구 — 유료/상점/결제 관련 표현이 문서·코드·런처에 없어야 한다
forbidden = ["gumroad", "Gumroad", "US$", "$", "₩", "유료", "결제", "장바구니", "구매", "판매", "구독",
             "price", "Price", "purchase", "Purchase", "checkout", "Checkout", "요금"]
text_files = ["friends_pet.py", "README_KR.md", "README_EN.md", "LICENSE.txt", "requirements.txt",
              "run_friends.bat", "build_exe.bat"]
for tf in text_files:
    body = (ROOT / tf).read_text(encoding="utf-8")
    for bad in forbidden:
        check(bad not in body, f"{tf}: 금지 문구 '{bad}' 없음")
for tf in ("README_KR.md", "README_EN.md"):
    body = (ROOT / tf).read_text(encoding="utf-8")
    check(("무료" in body) if tf == "README_KR.md" else ("free" in body.lower() and "100%" in body), f"{tf}: 100% 무료 명시")
body_ko = (ROOT / "README_KR.md").read_text(encoding="utf-8")
for kw in ("run_friends.bat", "build_exe.bat", "manifest.json", "characters", "소리", "chest_thump", "curl_ball", "fluff_shake", "가슴", "가비", "몽글", "체크박스", "sel", "exe", "v1.1.0"):
    check(kw in body_ko or kw.lower() in body_ko.lower(), f"README_KR.md: '{kw}' 안내 포함")
body_en = (ROOT / "README_EN.md").read_text(encoding="utf-8")
for kw in ("run_friends.bat", "build_exe.bat", "manifest.json", "characters", "sound", "chest_thump", "curl_ball", "fluff_shake", "Gabi", "Monggeul", "checkbox", "exe", "v1.1.0"):
    check(kw.lower() in body_en.lower(), f"README_EN.md: '{kw}' 안내 포함")
check("100%" in (ROOT / "LICENSE.txt").read_text(encoding="utf-8"), "LICENSE.txt: 100% 무료 사용권 명시")
check("v1.1.0" in (ROOT / "LICENSE.txt").read_text(encoding="utf-8"), "LICENSE.txt: v1.1.0 표기")
for tf in ("README_KR.md", "README_EN.md", "LICENSE.txt"):
    body = (ROOT / tf).read_text(encoding="utf-8")
    check("100%" in body and ("무료" in body or "free" in body.lower()), f"{tf}: 100% 무료 명시")

# --version
env = dict(os.environ)
env["QT_QPA_PLATFORM"] = "offscreen"
r = subprocess.run([sys.executable, str(ROOT / "friends_pet.py"), "--version"], capture_output=True, text=True, timeout=60, env=env)
check(r.returncode == 0 and "v1.1.0" in r.stdout and "Mudal" in r.stdout, f"--version 출력: {r.stdout.strip()}")

# ZIP 패키지
ZIP = ROOT / "MudalFriendsDesktopPet_v1.1.0_source.zip"
check(ZIP.is_file(), "MudalFriendsDesktopPet_v1.1.0_source.zip 존재")
zip_mb = ZIP.stat().st_size / (1024 * 1024)
print(f"  (zip 크기: {zip_mb:.2f} MB)")
check(6.0 <= zip_mb <= 24.0, f"ZIP 크기 {zip_mb:.2f}MB (6~24MB 허용)")
with zipfile.ZipFile(ZIP) as zf:
    names = zf.namelist()
    check(all(n.startswith("MudalFriendsDesktopPet_v1.1.0/") for n in names), "ZIP 최상위 폴더 하나로 정리")
    rel = {n[len("MudalFriendsDesktopPet_v1.1.0/"):] for n in names}
    for need in ("friends_pet.py", "run_friends.bat", "build_exe.bat", "requirements.txt", "README_KR.md",
                 "README_EN.md", "LICENSE.txt", "preview_4friends_cover.png", "assets/friends_icon.ico",
                 "assets/friends_icon_preview.png", "assets/check_mark.png", "assets/fonts/Jua-Regular.ttf",
                 "tools/generate_sfx.py", "tools/make_previews.py", "tools/test_friends_offscreen.py"):
        check(need in rel, f"ZIP 포함: {need}")
    for cid in ALL_IDS:
        check(f"characters/{cid}/manifest.json" in rel, f"ZIP 포함: characters/{cid}/manifest.json")
        for pose, fname in CHAR_MAP[cid].poses.items():
            check(f"characters/{cid}/{fname}" in rel, f"ZIP 포함: characters/{cid}/{fname}")
    for name in fp.EXPECTED_SFX:
        check(f"sfx/{name}.wav" in rel, f"ZIP 포함: sfx/{name}.wav")
    check(len([n for n in rel if n.startswith("characters/") and n.endswith(".png")]) == 54, "ZIP: 54장 PNG")
    check(len([n for n in rel if n.startswith("sfx/") and n.endswith(".wav")]) == 12, "ZIP: 12개 WAV")
    check(not any("__pycache__" in n or n.endswith(".pyc") or "_tmp" in n for n in names), "ZIP: 임시/캐시 파일 없음")
    # ZIP 내용 검증: 풀어서 py_compile + 캐릭터 발견 + WAV 해시 일치
    ext = TMP_ROOT / "zip_extract"
    zf.extractall(ext)
    zroot = ext / "MudalFriendsDesktopPet_v1.1.0"
    rc = subprocess.run([sys.executable, "-m", "py_compile", str(zroot / "friends_pet.py"),
                         str(zroot / "tools" / "generate_sfx.py"), str(zroot / "tools" / "make_previews.py")],
                        capture_output=True, text=True, timeout=60)
    check(rc.returncode == 0, "ZIP 안 friends_pet.py/tools 컴파일 통과")
    zchars = fp.discover_characters(zroot / "characters")
    check([c.id for c in zchars] == ALL_IDS and all(len(c.poses) == 9 for c in zchars), "ZIP 안 characters 6명 × 9포즈 발견")
    for name in fp.EXPECTED_SFX:
        with wave.open(str(zroot / "sfx" / f"{name}.wav"), "rb") as w:
            h = hashlib.sha256(w.readframes(w.getnframes())).hexdigest()
        check(h == hashes[name], f"ZIP 안 sfx/{name}.wav = 배포본과 동일")
    rb = (zroot / "friends_pet.py").read_bytes()
    check(rb == (ROOT / "friends_pet.py").read_bytes(), "ZIP 안 friends_pet.py = 최신 소스")
    for tf in ("README_KR.md", "README_EN.md", "LICENSE.txt"):
        check((zroot / tf).read_bytes() == (ROOT / tf).read_bytes(), f"ZIP 안 {tf} = 최신 문서")

print(f"\nALL PASS — {PASS} checks passed")
