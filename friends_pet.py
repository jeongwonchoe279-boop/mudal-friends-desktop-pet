#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
무달 & 친구들 — 6총사 통합 선택형 데스크톱 펫 (Mudal & Friends Desktop Pet) v1.1.0
==========================================================================================
아기수달 무달이 · 레서판다 보리 · 덩치 큰 아기고릴라 고도리 · 아기 사막여우 모래 ·
아기 천산갑 가비 · 아기 알파카 몽글, 여섯 친구가 **한 프로그램**에서 체크박스로 골라
함께 사는 Windows 데스크톱 펫이에요.
(Python 3.10+ · PyQt6 · 100% 무료)

- **런처 창**: `characters/*/manifest.json` 을 자동으로 찾아 카드(아바타·이름·종족)를 만들고,
  체크박스로 1~6명 아무 조합이나 골라 띄울 수 있어요. 마지막 선택은 자동 저장됩니다.
- **확장 가능한 폴더 구조**: 새 친구는 `characters/{id}/manifest.json` + 9장의 투명 PNG만 넣으면
  코드 수정 없이 런처와 펫에 자동으로 나타납니다.
- **귀여운 합성 효과음**: `sfx/*.wav` 를 파이썬만으로 합성해 Windows 에서 `winsound` 비동기 재생.
  고도리의 '가슴 퉁-퉁!' 북소리(`chest_thump.wav`), 가비의 '돌돌 말리기'(`curl_ball.wav`),
  몽글의 '구름 털 흔들기'(`fluff_shake.wav`) 포함. 소리 켜기/끄기 토글.
- **한국어 / English**: OS 표시 언어로 자동 시작, 런처·트레이·메뉴·말풍선 즉시 전환.
- **친구들 상호작용**: 2명 이상이면 누구와 누구든 — 가까워지면 대화, 놀이·춤·가슴 퉁퉁·돌돌 말리기·구름 털 흔들기 전염,
  함께 차·열일, 다 같이 간식, 나란히 낮잠, 마주 보고 삐짐. 밤에는 다 같이 모여 잠들어요.
- **시간대 자동 행동**: 아침 하품·기지개, 낮 차·열일, 저녁 놀기·춤·특기, 늦은 밤 잠.
- **시스템 트레이**: 런처 열기, 친구별 켜기/끄기, 소리·언어 토글, 종료.

실행:
    python friends_pet.py            # 런처 창 → 친구 선택 → 시작하기
    python friends_pet.py --autostart  # 저장된 선택으로 바로 시작
    python friends_pet.py --version

상태 파일: Windows %APPDATA%\\MudalFriendsPet\\friends_state.json (macOS/Linux ~/.mudal_friends_pet)
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

try:
    from PyQt6.QtCore import Qt, QTimer, QPoint, QPointF, QRect, QRectF, QLocale
    from PyQt6.QtGui import (
        QActionGroup,
        QColor,
        QCursor,
        QFont,
        QFontDatabase,
        QFontMetrics,
        QGuiApplication,
        QIcon,
        QImage,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
        QRegion,
    )
    from PyQt6.QtWidgets import (
        QApplication,
        QCheckBox,
        QFrame,
        QHBoxLayout,
        QLabel,
        QMenu,
        QMessageBox,
        QPushButton,
        QSystemTrayIcon,
        QVBoxLayout,
        QWidget,
    )
except ImportError:  # pragma: no cover - 실행 환경 안내
    sys.stderr.write(
        "\n[친구들] PyQt6가 설치되어 있지 않습니다.\n"
        "          명령 프롬프트에서  pip install -r requirements.txt  를 먼저 실행해 주세요.\n\n"
    )
    raise

APP_ID = "MudalFriendsPet"
VERSION = "1.1.0"
APP_TITLE_KO = "무달 & 친구들 PC 펫"
APP_TITLE_EN = "Mudal & Friends Desktop Pet"

# --- 포즈·동작 -----------------------------------------------------------------
# 캐릭터마다 9포즈: idle + eat, play, yawn, tea, pout, special(dance|chest_thump|curl_ball|fluff_shake),
#   work(또는 manifest의 work_action — 가비·몽글은 dance), sleep
ALL_POSE_KEYS = ("idle", "eat", "play", "sleep", "yawn", "tea", "pout", "dance", "chest_thump",
                 "curl_ball", "fluff_shake", "work")
ACTION_POSES = ("eat", "play", "yawn", "tea", "pout", "dance", "chest_thump", "curl_ball", "fluff_shake", "work")
SPECIAL_POSES = ("dance", "chest_thump", "curl_ball", "fluff_shake")
SIGNATURE_POSES = ("chest_thump", "curl_ball", "fluff_shake")  # dance 없이 가진 친구의 특기
HAPPY_POSES = ("dance", "chest_thump", "curl_ball", "fluff_shake")  # 신나서 즐거움을 올려 주는 동작
POSE_DURATIONS = {
    "eat": 4.8, "play": 5.2, "yawn": 4.4, "tea": 5.0,
    "pout": 4.6, "dance": 5.4, "chest_thump": 5.0, "curl_ball": 5.4, "fluff_shake": 5.4,
    "work": 6.2, "pet": 0.62,
}
POSE_SFX = {
    "eat": "eat", "play": "play", "yawn": "yawn", "tea": "tea",
    "pout": "pout", "dance": "dance", "chest_thump": "chest_thump",
    "curl_ball": "curl_ball", "fluff_shake": "fluff_shake", "work": "work",
}
EXPECTED_SFX = ("chest_thump", "curl_ball", "fluff_shake", "eat", "play", "sleep", "yawn", "tea", "pout", "dance", "work", "greet")

BASE_PX = 512  # characters/{id}/*.png 원본 캔버스 크기
SIZE_SCALES = {"small": 0.30, "normal": 0.42, "large": 0.58}  # 154 / 215 / 297 px
SIZE_KEYS = ("small", "normal", "large")
ANIM_CANVAS = 1.35  # 창은 그림보다 이 배수만큼 크게 잡는다 (점프·기울기·걷기 여백)
JUMP_PEAK = 62.0

# --- 30초마다 변하는 수치 (0~100) ------------------------------------------------
TICK_MS = 30_000
AWAKE_DECAY = {"fullness": -0.8, "joy": -0.5, "energy": -0.4}
SLEEP_RECOVERY = {"fullness": -0.5, "joy": -0.2, "energy": 5.5}
OFFLINE_HOURS_CAP = 4.0
OFFLINE_AWAKE_PER_HOUR = {"fullness": -14.0, "joy": -9.0, "energy": -7.0}
OFFLINE_SLEEP_PER_HOUR = {"fullness": -4.0, "joy": -1.0, "energy": 30.0}

# --- 시간대 자동 행동 ------------------------------------------------------------
AUTO_INTERVAL = (60.0, 140.0)
AUTO_POUT_INTERVAL = (150.0, 240.0)
NEGLECT_SECONDS = 300.0
AUTO_LINE_CHANCE = 0.8

# --- 친구들 상호작용 튜닝 (2·3·4명 아무 조합에 공통) ------------------------------
FRIEND_MEET_DISTANCE = 190.0        # 이 거리(px) 안으로 가까워지면 만나서 대화
FRIEND_MEET_COOLDOWN = (22.0, 36.0) # 만남 대화 다음까지 쉬는 시간
FRIEND_DIALOG_GAP = 1.6             # 번갈아 말하는 간격(초)
FRIEND_CONTAGION_DELAY = (1.0, 1.6) # 전염이 옮겨붙는 간격(초)
FRIEND_CONTAGION_STEP = 0.4         # 여러 친구가 차례로 따라붙을 때 간격
FRIEND_TEA_WORK_CHANCE = 0.55       # 한 친구가 tea/work → 옆 친구도 따라서 (메뉴)
FRIEND_AUTO_CHANCE = 0.30           # 자동 행동에서 옮겨붙을 확률
FRIEND_POUT_COOLDOWN = 50.0         # 마주 보고 삐짐 다음까지 쉬는 시간
FRIEND_APPROACH_RANGE = 560.0       # 이 안에 있으면 살금살금 다가가 만남 대화
FRIEND_APPROACH_COOLDOWN = (18.0, 32.0)
FRIEND_APPROACH_TIMEOUT = 4.5
FRIEND_GATHER_TIMEOUT = 5.0
FRIEND_GATHER_GAP_RATIO = 1.02      # 나란히 잠들 때 몸 중심 사이 거리 = draw_px * 이 비율
FRIEND_WALK_MIN_SPEED = 120.0
FRIEND_WALK_MAX_SPEED = 560.0

LANG_KO = "ko"
LANG_EN = "en"
LANGS = (LANG_KO, LANG_EN)

FONT_FAMILIES = [
    "Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans CJK KR", "Noto Sans KR",
    "NanumGothic", "Segoe UI", "Sans Serif",
]
JUA_FAMILY: Optional[str] = None  # load_ui_fonts() 가 채운다

MENU_QSS = """
QMenu {
    background-color: #FFFBF4;
    border: 1px solid #D9A27E;
    border-radius: 10px;
    padding: 6px;
    color: #4A2C1B;
}
QMenu::item {
    padding: 7px 26px 7px 14px;
    border-radius: 6px;
    background-color: transparent;
}
QMenu::item:selected {
    background-color: #F8DFCB;
}
QMenu::item:disabled {
    color: #B9A493;
}
QMenu::separator {
    height: 1px;
    background: #EAD3C2;
    margin: 5px 8px;
}
QMenu::indicator {
    width: 14px;
    height: 14px;
}
"""

LAUNCHER_QSS = """
QWidget#launcher {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fcf7ef, stop:1 #efdcc4);
}
QLabel#launcherTitle { color: #5a2e10; }
QLabel#muted { color: #7a6049; }
QLabel#warning { color: #b3411e; }
QPushButton#secondary {
    background-color: #fffcf6;
    color: #4a2c1b;
    border: 1px solid #d9bfa4;
    border-radius: 12px;
    padding: 8px 14px;
}
QPushButton#secondary:hover { background-color: #fff5e8; border-color: #c98a55; }
QPushButton#primary {
    background-color: #9c4f13;
    color: #fffcf6;
    border: none;
    border-radius: 14px;
    padding: 10px 24px;
}
QPushButton#primary:hover { background-color: #b8612e; }
QPushButton#primary:pressed { background-color: #7e3f0e; }
QFrame#card {
    background-color: #fffcf6;
    border: 2px solid #ead7c0;
    border-radius: 16px;
}
QFrame#card:hover { border-color: #c98a55; }
QFrame#card[selected="true"] { border: 2px solid #9c4f13; background-color: #fff8ee; }
"""


# =========================================================================== #
# 캐릭터 발견 (폴더 기반 확장 구조) — characters/{id}/manifest.json
# =========================================================================== #
@dataclass
class CharacterSpec:
    id: str
    order: int
    name: dict
    vocative: dict
    species: dict
    emoji: str
    feed: dict
    special: str
    special_label: dict
    work_action: str
    work_label: dict
    greeting: dict
    avatar_background: str
    bubble_border: tuple
    bubble_text: tuple
    poses: dict
    folder: Path

    # ---- 언어별 텍스트 ----
    def name_for(self, lang: str) -> str:
        return str(self.name.get(lang) or self.name.get("ko") or self.id)

    def voc_for(self, lang: str) -> str:
        return str(self.vocative.get(lang) or self.name_for(lang))

    def species_for(self, lang: str) -> str:
        return str(self.species.get(lang) or self.species.get("ko") or "")

    def feed_for(self, lang: str) -> str:
        return str(self.feed.get(lang) or self.feed.get("ko") or "")

    @property
    def feed_emoji(self) -> str:
        return str(self.feed.get("emoji") or "🍽")

    def special_label_for(self, lang: str) -> str:
        return str(self.special_label.get(lang) or self.special_label.get("ko") or self.special)

    def work_label_for(self, lang: str) -> str:
        """'열일하기' 메뉴 라벨. work_label이 있는 친구(가비·몽글)는 자기 동작 이름을 쓴다."""
        if self.work_label:
            return str(self.work_label.get(lang) or self.work_label.get("ko") or self.work_action)
        return ""

    def greeting_for(self, lang: str) -> str:
        return str(self.greeting.get(lang) or self.greeting.get("ko") or self.name_for(lang))

    # ---- 포즈 해석 ----
    def has(self, pose: str) -> bool:
        return pose in self.poses

    def pose_path(self, pose: str) -> Path:
        fname = self.poses.get(pose) or self.poses["idle"]
        return self.folder / fname

    def special_pose(self) -> str:
        if self.special in self.poses:
            return self.special
        for sig in SIGNATURE_POSES:
            if sig in self.poses:
                return sig
        if "dance" in self.poses:
            return "dance"
        return "play" if "play" in self.poses else "idle"

    def work_pose(self) -> str:
        """이 친구의 '열일하기'(work) 자리에 실제로 할 포즈.

        자기 포즈가 있으면 그대로, 없으면 manifest의 work_action(가비·몽글은 dance),
        그것도 없으면 dance/play 순으로 대신한다."""
        if "work" in self.poses:
            return "work"
        if self.work_action and self.work_action in self.poses:
            return self.work_action
        if "dance" in self.poses:
            return "dance"
        if "play" in self.poses:
            return "play"
        return "idle"

    def resolve_pose(self, name: str) -> str:
        """요청한 동작 이름을 이 친구가 가진 포즈로 바꾼다.

        예: 고도리에게 'dance' → 'chest_thump' / 모래에게 'chest_thump' → 'dance' /
        가비·몽글에게 'work' → 'dance' / 남의 특기(curl_ball·fluff_shake)는 'dance'로."""
        if name == "special":
            return self.special_pose()
        if name in self.poses:
            return name
        if name == "work":
            return self.work_pose()
        if name == "dance":
            for sig in SIGNATURE_POSES:
                if sig in self.poses:
                    return sig
            if "play" in self.poses:
                return "play"
        if name in SIGNATURE_POSES:
            # 다른 친구의 특기를 따라 할 때는 자기 특기, 없으면 춤으로 화답한다.
            if self.special_pose() not in ("idle", name):
                return self.special_pose()
            if "dance" in self.poses:
                return "dance"
            if "play" in self.poses:
                return "play"
        return "idle"


def _loc_pair(val, field: str, cid: str) -> dict:
    if isinstance(val, dict):
        ko = str(val.get("ko") or val.get("en") or "").strip()
        en = str(val.get("en") or val.get("ko") or "").strip()
        if ko or en:
            return {"ko": ko or en, "en": en or ko}
    elif isinstance(val, str) and val.strip():
        return {"ko": val.strip(), "en": val.strip()}
    raise ValueError(f"manifest '{cid}': '{field}' must be a non-empty string or {{ko, en}} object")


def _rgb_tuple(val, default) -> tuple:
    try:
        if isinstance(val, (list, tuple)) and len(val) in (3, 4):
            return tuple(int(v) for v in val)
    except Exception:
        pass
    return default


def _load_manifest(folder: Path) -> CharacterSpec:
    mf = folder / "manifest.json"
    if not mf.is_file():
        raise FileNotFoundError(f"manifest.json 없음: {mf}")
    with open(mf, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("manifest.json must be a JSON object")
    cid = str(data.get("id") or folder.name).strip()
    if not cid:
        raise ValueError("manifest 'id' missing")
    name = _loc_pair(data.get("name"), "name", cid)
    vocative = _loc_pair(data.get("vocative") or data.get("name"), "vocative", cid)
    species = _loc_pair(data.get("species", ""), "species", cid) if data.get("species") else {"ko": "", "en": ""}
    if not species["ko"]:
        species = {"ko": "", "en": ""}
    feed_raw = data.get("feed")
    if isinstance(feed_raw, dict):
        feed = {
            "ko": str(feed_raw.get("ko") or feed_raw.get("en") or "").strip(),
            "en": str(feed_raw.get("en") or feed_raw.get("ko") or "").strip(),
            "emoji": str(feed_raw.get("emoji") or "🍽"),
        }
    else:
        feed = {"ko": "간식", "en": "snack", "emoji": "🍽"}
    if not feed["ko"]:
        feed["ko"] = "간식"
    if not feed["en"]:
        feed["en"] = "snack"

    poses_raw = data.get("poses")
    if not isinstance(poses_raw, dict) or "idle" not in poses_raw:
        raise ValueError(f"manifest '{cid}': 'poses' must contain 'idle'")
    poses: dict[str, str] = {}
    for key, fname in poses_raw.items():
        if not isinstance(fname, str) or not fname.strip():
            continue
        p = folder / fname
        if p.is_file():
            poses[str(key)] = fname
        else:
            sys.stderr.write(f"[친구들] 경고: {cid} 포즈 파일이 없어 건너뜁니다: {p}\n")
    if "idle" not in poses or len(poses) < 2:
        raise ValueError(f"manifest '{cid}': 유효한 포즈가 부족합니다 (idle 필요)")

    special = str(data.get("special") or "").strip()
    if special not in poses:
        if "chest_thump" in poses:
            special = "chest_thump"
        elif "dance" in poses:
            special = "dance"
        else:
            special = "play" if "play" in poses else "idle"
    special_label = (
        _loc_pair(data.get("special_label"), "special_label", cid)
        if data.get("special_label") else {"ko": "✨ 특기 놀이", "en": "✨ Special move"}
    )
    work_action = str(data.get("work_action") or "").strip()
    if work_action not in poses:
        work_action = "work" if "work" in poses else ("dance" if "dance" in poses else "")
    work_label = (
        _loc_pair(data.get("work_label"), "work_label", cid)
        if data.get("work_label") else {}
    )
    greeting = (
        _loc_pair(data.get("greeting"), "greeting", cid)
        if data.get("greeting") else {
            "ko": f"안녕! {name['ko']} 왔어요 {data.get('emoji', '')}".strip(),
            "en": f"Hi! {name['en']} is here {data.get('emoji', '')}".strip(),
        }
    )
    try:
        order = int(data.get("order", 100))
    except Exception:
        order = 100
    bg = data.get("avatar_background")
    if not isinstance(bg, str) or not bg.startswith("#"):
        bg = "#f9e6cd"
    return CharacterSpec(
        id=cid,
        order=order,
        name=name,
        vocative=vocative,
        species=species,
        emoji=str(data.get("emoji") or "🐾"),
        feed=feed,
        special=special,
        special_label=special_label,
        work_action=work_action,
        work_label=work_label,
        greeting=greeting,
        avatar_background=bg,
        bubble_border=_rgb_tuple(data.get("bubble_border"), (170, 128, 86, 225)),
        bubble_text=_rgb_tuple(data.get("bubble_text"), (74, 53, 37)),
        poses=poses,
        folder=folder,
    )


def discover_characters(characters_dir: Path) -> list[CharacterSpec]:
    """characters/*/manifest.json 을 모두 읽어 정렬된 CharacterSpec 목록을 돌려준다.

    잘못된 폴더(manifest 없음·깨진 JSON·PNG 누락)는 경고만 남기고 건너뛴다."""
    characters_dir = Path(characters_dir)
    if not characters_dir.is_dir():
        return []
    specs: list[CharacterSpec] = []
    seen: set[str] = set()
    for child in sorted(characters_dir.iterdir()):
        if not child.is_dir() or child.name.startswith(".") or child.name == "__pycache__":
            continue
        try:
            spec = _load_manifest(child)
        except Exception as e:
            sys.stderr.write(f"[친구들] 경고: 캐릭터 폴더를 건너뜁니다 ({child.name}): {e}\n")
            continue
        if spec.id in seen:
            sys.stderr.write(f"[친구들] 경고: 중복 id '{spec.id}' — {child.name} 건너뜀\n")
            continue
        seen.add(spec.id)
        specs.append(spec)
    specs.sort(key=lambda s: (s.order, s.id))
    return specs


# =========================================================================== #
# 다국어 텍스트 (한국어 / English)
# =========================================================================== #
_RAW_TEXTS: dict[str, tuple] = {
    # --- 창/기본 ---
    "app_title": ("무달 & 친구들 PC 펫", "Mudal & Friends Desktop Pet"),
    "tooltip": (
        "드래그: 이동 · 클릭: 쓰다듬기 · 우클릭: 메뉴",
        "Drag: move · Click: pet · Right-click: menu",
    ),

    # --- 런처 ---
    "launcher_window_title": ("무달 & 친구들 — 친구 선택", "Mudal & Friends — Choose Friends"),
    "launcher_heading": ("무달 & 친구들", "Mudal & Friends"),
    "launcher_tagline": (
        "함께할 친구를 골라 주세요 — 체크한 친구만 바탕화면에 나와요!",
        "Choose your friends — only the checked friends will appear on your desktop!",
    ),
    "launcher_select_all": ("모두 선택", "Select All"),
    "launcher_launch": ("시작하기", "Launch Friends"),
    "launcher_sound_on": ("소리 켜짐", "Sound ON"),
    "launcher_sound_off": ("소리 꺼짐", "Sound OFF"),
    "launcher_lang_btn": ("KO / EN", "KO / EN"),
    "launcher_warning_none": ("친구를 한 명 이상 선택해 주세요!", "Please select at least one friend!"),
    "launcher_footer": (
        "100% 무료 · 원하는 친구만 골라서 함께 띄울 수 있어요. 새 친구는 characters 폴더에 추가하면 자동으로 나타나요.",
        "100% free · Pick any friends to join your desktop. Drop a new character folder into 'characters' and it appears automatically.",
    ),
    "launcher_count": ("{n}명 선택됨", "{n} selected"),
    "toast_launched": ("친구들이 바탕화면에 나왔어요!", "Your friends are on the desktop!"),

    # --- 트레이 ---
    "tray_tooltip": ("무달 & 친구들 PC 펫", "Mudal & Friends Desktop Pet"),
    "tray_open_launcher": ("🏠 런처 열기 (친구 선택)", "🏠 Open launcher (choose friends)"),
    "tray_friends": ("🐾 친구 켜기 / 끄기", "🐾 Friends ON / OFF"),
    "tray_quit": ("❌ 종료", "❌ Quit"),

    # --- 우클릭 메뉴: 친구별 ---
    "menu_status": ("🍚 상태 보기", "🍚 Status"),
    "menu_feed": ("{feed_emoji} {feed} 주기 (먹기)", "{feed_emoji} Feed {feed} (eat)"),
    "menu_play": ("🎾 놀아주기 (폴짝)", "🎾 Play (hop!)"),
    "menu_yawn": ("🥱 하품하기 (기지개)", "🥱 Yawn & stretch"),
    "menu_tea": ("🍵 차 마시기", "🍵 Sip some tea"),
    "menu_pout": ("😤 삐지기 (흥!)", "😤 Pout (hmph!)"),
    "menu_work": ("💻 열일하기 (집중)", "💻 Work (focus)"),
    "menu_sleep": ("🌙 재우기", "🌙 Sleep"),
    "menu_wake": ("☀️ 깨우기", "☀️ Wake up"),

    # --- 우클릭 메뉴: 다 같이 ---
    "menu_group": ("🎉 다 같이", "🎉 All Together"),
    "menu_group_snack": ("🍎 함께 간식 나누기", "🍎 Share a snack together"),
    "menu_group_play": ("🎾 다 같이 놀기", "🎾 Play together"),
    "menu_group_special": ("🎵 다 같이 신나게! (춤 · 가슴 퉁퉁 · 특기)", "🎵 All together: dance & special moves!"),
    "menu_group_work": ("💻 다 같이 열일하기", "💻 Work together"),
    "menu_group_sleep": ("🌙 나란히 재우기", "🌙 Nap side by side"),
    "menu_group_wake": ("☀️ 함께 깨우기", "☀️ Wake up together"),

    # --- 설정 ---
    "menu_friends_mode": ("💞 친구들 상호작용 ON/OFF", "💞 Friend interactions ON/OFF"),
    "menu_time_auto": ("⏰ 시간대 자동 행동 ON/OFF", "⏰ Time-based auto behavior ON/OFF"),
    "menu_follow": ("🖱️ 커서 따라다니기 ON/OFF", "🖱️ Follow cursor ON/OFF"),
    "menu_sound_on": ("🔊 소리 켜짐 (끄려면 클릭)", "🔊 Sound ON (click to mute)"),
    "menu_sound_off": ("🔇 소리 꺼짐 (켜려면 클릭)", "🔇 Sound OFF (click to unmute)"),
    "menu_size": ("🔍 크기", "🔍 Size"),
    "menu_language": ("🌐 Language (한국어 / English)", "🌐 Language (한국어 / English)"),
    "menu_open_launcher": ("🏠 런처 열기 (친구 선택)", "🏠 Open launcher (choose friends)"),
    "menu_about": ("ℹ️ 소개", "ℹ️ About"),
    "menu_quit": ("❌ 종료", "❌ Quit"),
    "lang_ko_option": ("한국어", "한국어"),
    "lang_en_option": ("English", "English"),
    "size_small": ("작게", "Small"),
    "size_normal": ("보통", "Normal"),
    "size_large": ("크게", "Large"),
    "size_changed": ("크기: {label} ({px}px)", "Size: {label} ({px}px)"),

    # --- 토글 안내 ---
    "friends_mode_on": ("친구들 상호작용을 켰어요! 💞", "Friend interactions: ON 💞"),
    "friends_mode_off": ("친구들 상호작용을 껐어요.", "Friend interactions: OFF"),
    "time_auto_on": ("시간대 자동 행동을 켰어요! ⏰", "Time-based auto behavior: ON ⏰"),
    "time_auto_off": ("시간대 자동 행동을 껐어요!", "Time-based auto behavior: OFF"),
    "follow_on": ("커서를 따라갈게요! 총총 🐾", "I'll follow your cursor! Toddle toddle 🐾"),
    "follow_off": ("여기 앉아 있을게요! 🐾", "I'll sit right here! 🐾"),
    "lang_switched": ("언어: 한국어 🌐", "Language: English 🌐"),
    "sound_on_toast": ("소리를 켰어요! 🔊", "Sound: ON 🔊"),
    "sound_off_toast": ("소리를 껐어요. 🔇", "Sound: OFF 🔇"),

    # --- 공용 대사 ---
    "play_too_sleepy": ("너무 졸려요... 좀 자고 놀게요 💤", "Too sleepy... let me nap first 💤"),
    "sleep_on": ("쿨쿨... 좋은 꿈 꿔요 💤", "Zzz... sweet dreams 💤"),
    "sleep_on_auto": ("너무 졸려서 먼저 잘게요... 💤", "So sleepy... I'll nap first 💤"),
    "sleep_already": ("이미 자고 있어요... 쿨쿨 💤", "I'm already asleep... zzz 💤"),
    "sleep_off": ("음냐... 푹 잘 잤어요! ☀️", "Mmh... I slept so well! ☀️"),
    "sleep_off_auto": ("에너지가 가득! 일어났어요 ☀️", "Fully recharged! I'm awake ☀️"),
    "drag_drop": (
        ["여기 좋다! 살짝 놓아줘서 고마워요~", "어푸, 살짝 놀랐어요! 🐾", "여기서 잠깐 쉬다 갈게요~ 🐾"],
        ["Nice spot! Thanks for the lift~", "Whoa, that startled me! 🐾", "I'll rest here for a bit~ 🐾"],
    ),
    "greet_sleeping": ("쿨쿨... 💤 (우클릭 → 깨우기)", "Zzz... 💤 (Right-click → Wake up)"),

    # --- 동작 대사 (공용 템플릿: {name} {species} {feed} {emoji} {feed_emoji}) ---
    "feed_start": (
        ["냠냠! {feed} 최고예요! {feed_emoji}", "아삭아삭~ 냠냠냠 {feed_emoji}", "고마워요! 냠냠 {feed_emoji}"],
        ["Nom nom! {feed} is the best! {feed_emoji}", "Crunch crunch~ yum yum {feed_emoji}", "Thank you! Nom nom {feed_emoji}"],
    ),
    "feed_done": (["배불러~ 고마워요! 😋", "냠냠, 잘 먹었어요! {feed_emoji}"], ["So full~ thank you! 😋", "Yum, that was delicious! {feed_emoji}"]),
    "play_start": (
        ["같이 놀아요~ 신난다! {emoji}", "폴짝폴짝! 최고예요 {emoji}", "한 번 더 폴짝! {emoji}"],
        ["Let's play~ this is fun! {emoji}", "Boing boing! Awesome! {emoji}", "One more hop! {emoji}"],
    ),
    "play_done": (["후아~ 신나게 놀았어요! {emoji}", "다음에 또 놀아 주세요! {emoji}"], ["Phew~ that was so fun! {emoji}", "Let's play again soon! {emoji}"]),
    "yawn_start": (["하아암~ 기지개 쫙! 🐾", "하아암... 아직 잠이 덜 깼어요 🌅"], ["Yaaawn~ big stretch! 🐾", "Yaaawn... still a little sleepy 🌅"]),
    "yawn_done": ("후우~ 개운해요! ✨", "Ahh~ that felt good! ✨"),
    "tea_start": (["따뜻한 차 한 잔~ 호호 🍵", "따끈따끈한 차가 최고예요 🍵"], ["A warm cup of tea~ blow blow 🍵", "A nice hot cup of tea 🍵"]),
    "tea_done": ("후아, 마음이 따뜻해져요 🍵", "Ahh, warm and cozy 🍵"),
    "pout_start": (["흥... 안 놀아 줘서 삐졌어요 😤", "흥이에요... 삐졌어요 🥺"], ["Hmph... you haven't played with me, so I'm sulking 😤", "Hmph... I'm pouting 🥺"]),
    "pout_done": ("흥... 그래도 조금 풀렸어요", "Hmph... okay, I feel a little better"),
    "chest_thump_start": (
        ["퉁-퉁! 내 가슴 소리 어때? 🦍", "가슴 두드리기 신난다! 퉁-퉁!", "두근두근! 기분 좋아서 퉁퉁!"],
        ["Thump-thump! How's my chest drum? 🦍", "Chest thump time! Thump-thump!", "Ba-dum thump! I feel great!"],
    ),
    "chest_thump_done": ("퉁-퉁! 신났다! 🦍", "Thump-thump! That was fun! 🦍"),
    "dance_start": (["신난다! 춤 타임~ 🎵", "빙글빙글~ 기분 좋아요! 🎶"], ["Yay! Dance time~ 🎵", "Twirl twirl~ I feel great! 🎶"]),
    "dance_done": ("흥~ 신났다! 🎉", "Woo~ that was fun! 🎉"),
    "curl_ball_start": (
        ["돌돌돌~ 공처럼 말려 볼까? 🌰", "사르르 돌아 말리기! 신난다~", "빙글빙글 돌돌 말리기! 🌰"],
        ["Roll roll roll~ let me curl into a ball! 🌰", "Round and round! Curl-up time~", "Wheee, curling up tight! 🌰"],
    ),
    "curl_ball_done": ("돌돌 말리기 성공! 🌰", "Curl-up ball complete! 🌰"),
    "fluff_shake_start": (
        ["구름 털 활짝~ 몽글몽글 흔들어 볼까? ☁️", "보송보송 털을 흔들흔들! 신난다~", "몽글몽글 구름 털 흔들기! ☁️"],
        ["Fluff up~ shake shake my cloud wool! ☁️", "Soft and fluffy, shake shake! So fun~", "Wiggle wiggle, cloud fluff shake! ☁️"],
    ),
    "fluff_shake_done": ("몽글몽글 최고예요! ☁️", "Cloud-fluff shake was the best! ☁️"),
    "work_start": (["같이 열일해요! 타닥타닥 💻", "집중 집중... 화이팅! 💻"], ["Let's work hard! Click clack 💻", "Focus mode... you can do it! 💻"]),
    "work_done": (["오늘도 화이팅! 💻", "후아~ 집중 잘 했어요! 💻"], ["Good job today! 💻", "Phew~ great focus! 💻"]),
    "pet": (
        ["헤헤, 쓰담쓰담 기분 좋아요~ 💕", "살랑살랑~ 더 쓰다듬어 주세요!", "기분이 몽글몽글해져요 🐾"],
        ["Hehe, that pat feels so nice~ 💕", "Brush brush~ a little more please!", "I feel all warm and fuzzy 🐾"],
    ),
    "pet_wake": ("음냐... 쓰다듬어 주셔서 깼어요 🐾", "Mmh... your pat woke me up 🐾"),
    "sleep_chatter": (["쿨쿨... 💤", "음냐... 꿈에서 맛있는 거 먹는 중 {feed_emoji}"], ["Zzz... 💤", "Mmh... dreaming of {feed} {feed_emoji}"]),
    "chatter_hungry": (["꼬르륵... 배고파요 {feed_emoji}", "{feed} 한 조각 주시면 안 돼요? 🥺"], ["*Growl*... I'm hungry {feed_emoji}", "Could I have a little {feed}? 🥺"]),
    "chatter_sleepy": (["하아암... 졸려요 🌙", "눈이 스르르... 재워 주세요 💤"], ["Yaaawn... I'm sleepy 🌙", "My eyes are closing... time to sleep 💤"]),
    "chatter_bored": (["심심해요... 놀아 주세요 {emoji}", "{name}이 외로워요 🥺"], ["I'm bored... play with me {emoji}", "{name} feels lonely 🥺"]),
    "chatter_happy": (["오늘 기분 최고예요! {emoji}", "함께 있어서 행복해요 💕", "햇살이 따뜻해요~ ☀️"], ["I feel amazing today! {emoji}", "So happy to be with you 💕", "The sunshine is so warm~ ☀️"]),
    "chatter_default": (["{name}은 여기 있을게요 {emoji}", "커서를 총총 따라가는 중! 🐾", "쓰다듬어 주시면 기뻐요 💕"], ["{name} will stay right here {emoji}", "Toddling after your cursor! 🐾", "Double-click to pet me 💕"]),

    # --- 시간대 자동 행동 대사 ---
    "auto_morning_yawn": (["좋은 아침이에요! 하아암~ 기지개 🌅", "아침이다~ 기지개 쫙! ☀️"], ["Good morning! Yaaawn~ big stretch 🌅", "Morning! Time to stretch ☀️"]),
    "auto_day_work": (["우리 같이 열일해요! 💻", "집중 모드! 같이 화이팅 💻"], ["Let's focus and work together! 💻", "Focus mode! You got this 💻"]),
    "auto_day_tea": (["잠깐, 차 한 잔 쉬어 가요 🍵", "따뜻한 차 한 잔 어때요? 🍵"], ["Time for a little tea break 🍵", "How about a warm cup of tea? 🍵"]),
    "auto_evening_play": (["저녁이니까 신나게 놀아 볼까? 🎾", "저녁엔 폴짝폴짝 놀이 타임! 🎾"], ["Evening time! Let's play! 🎾", "Evening jump-jump play time! 🎾"]),
    "auto_evening_dance": (["저녁엔 신나는 춤 한 곡~ 🎵", "퇴근 신난다! 흥흥흥~ 🎶"], ["A happy dance tune for the evening~ 🎵", "Evening vibes! Dance time~ 🎶"]),
    "auto_evening_chest_thump": (["저녁엔 신나게 가슴 퉁-퉁! 🦍", "기분 좋은 저녁! 퉁-퉁-퉁! 🦍"], ["Evening chest thump time! Thump-thump! 🦍", "Happy evening! Thump-thump-thump! 🦍"]),
    "auto_evening_curl_ball": (["저녁엔 신나게 돌돌 말리기! 🌰", "기분 좋은 저녁! 돌돌돌~ 🌰"], ["Evening roll-up ball time! 🌰", "Happy evening! Roll roll roll~ 🌰"]),
    "auto_evening_fluff_shake": (["저녁엔 구름 털 몽글몽글! ☁️", "기분 좋은 저녁! 흔들흔들~ ☁️"], ["Evening fluff-shake time! ☁️", "Happy evening! Shake shake~ ☁️"]),
    "auto_night_sleep": (["밤이 깊었어요... 슬슬 잘게요 💤", "쿨쿨... 밤이 깊었어요 💤"], ["It's getting late... time to sleep 💤", "Coo... it's late at night 💤"]),
    "auto_night_sleepy": (["밤이 깊었어요... 하아암 🌙", "슬슬 졸린 밤이에요... 🌙"], ["It's late... yaawn 🌙", "Getting sleepy at night... 🌙"]),

    # --- 전염 합류 대사 ---
    "join_play": ("나도 같이 놀래! 신난다! {emoji}", "I'll play too! Yay! {emoji}"),
    "join_dance": ("나도 신나게 춤출래! 🎵", "I'll dance too! 🎵"),
    "join_chest_thump": ("나도 가슴 퉁-퉁! 🦍", "Me too! Thump-thump! 🦍"),
    "join_curl_ball": ("나도 돌돌 말려 볼래! 🌰", "I'll roll up into a ball too! 🌰"),
    "join_fluff_shake": ("나도 구름 털 흔들흔들! ☁️", "I'll shake my fluffy wool too! ☁️"),
    "join_tea": ("나도 한 잔 할래! 🍵", "I'll have a cup too! 🍵"),
    "join_work": ("나도 같이 열일할래! 💻", "I'll work too! 💻"),

    # --- 상태 ---
    "mood_hungry": ("배가 좀 고파요 {feed_emoji}", "A little hungry {feed_emoji}"),
    "mood_sleepy": ("졸려요... 🌙", "Sleepy... 🌙"),
    "mood_bored": ("심심해요... 놀아 주세요 {emoji}", "I'm bored... play with me {emoji}"),
    "mood_best": ("정말 친해요! 💕", "Best friends! 💕"),
    "mood_good": ("제법 친해졌어요 🐾", "Getting close 🐾"),
    "mood_new": ("조금씩 가까워지는 중 🐾", "Warming up to you 🐾"),
    "status_line": (
        "🍚 {fullness:.0f}%  🎾 {joy:.0f}%  ⚡ {energy:.0f}%  💗 {intimacy:.0f}%\n{mood}",
        "🍚 {fullness:.0f}%  🎾 {joy:.0f}%  ⚡ {energy:.0f}%  💗 {intimacy:.0f}%\n{mood}",
    ),

    # --- 소개 ---
    "about_html": (
        "<b>무달 & 친구들 PC 펫 v{version}</b><br>"
        "무달 · 보리 · 고도리 · 모래 · 가비 · 몽글 6총사가 함께 사는 <b>100% 무료</b> 데스크톱 펫이에요.<br><br>"
        "· <b>런처</b> : 체크박스로 원하는 친구만 골라 띄우기 (1~6명 아무 조합)<br>"
        "· <b>드래그</b> : 원하는 위치로 옮기기<br>"
        "· <b>클릭</b> : 쓰다듬기 (폴짝!)<br>"
        "· <b>우클릭</b> : 친구별 메뉴 + 다 같이 + 소리·언어·크기 설정<br>"
        "· <b>소리</b> : 동작마다 귀여운 효과음 · 고도리 가슴 퉁-퉁! · 가비 돌돌 말리기 · 몽글 구름 털 흔들기 · 켜기/끄기 토글<br>"
        "· <b>친구들 상호작용</b> : 만나면 대화 · 놀이/춤/특기 전염 · 함께 차와 열일 · 나란히 잠들기 · 삐짐<br>"
        "· <b>새 친구 추가</b> : characters 폴더에 캐릭터 폴더만 넣으면 런처에 자동으로 나타나요<br><br>"
        "지금 함께하는 친구: {chars}<br>"
        "상태 파일: {path}",
        "<b>Mudal & Friends Desktop Pet v{version}</b><br>"
        "A <b>100% free</b> desktop pet where Mudal, Bori, Godori, Morae, Gabi and Monggeul live together.<br><br>"
        "· <b>Launcher</b> : tick checkboxes to pick any 1–6 friends<br>"
        "· <b>Drag</b> : move anywhere<br>"
        "· <b>Click</b> : pet (hop!)<br>"
        "· <b>Right-click</b> : per-friend menu + All Together + sound/language/size<br>"
        "· <b>Sound</b> : cute synthesized SFX per action · Godori's thump-thump! · Gabi's roll-up ball · Monggeul's fluff shake · ON/OFF toggle<br>"
        "· <b>Friend interactions</b> : greet when close · play/dance/special contagion · tea & work together · nap side by side · pout<br>"
        "· <b>Add a new friend</b> : drop a character folder into 'characters' and it appears in the launcher automatically<br><br>"
        "Friends with you now: {chars}<br>"
        "State file: {path}",
    ),
}


def _norm_text(v) -> list[str]:
    return [v] if isinstance(v, str) else list(v)


TEXTS: dict[str, dict[str, list[str]]] = {
    key: {"ko": _norm_text(ko), "en": _norm_text(en)} for key, (ko, en) in _RAW_TEXTS.items()
}


def tr(lang: str, key: str, **kw) -> str:
    """해당 언어의 첫 번째 문장(서식 적용)."""
    entry = TEXTS.get(key)
    if entry is None:
        return key
    s = entry[lang][0]
    return s.format(**kw) if kw else s


def rnd(lang: str, key: str) -> str:
    """해당 언어 문장 목록에서 하나를 무작위로."""
    return random.choice(TEXTS[key][lang])


def _spec_ctx(lang: str, spec: CharacterSpec, **extra) -> dict:
    ctx = {
        "name": spec.name_for(lang),
        "species": spec.species_for(lang),
        "voc": spec.voc_for(lang),
        "feed": spec.feed_for(lang),
        "emoji": spec.emoji,
        "feed_emoji": spec.feed_emoji,
    }
    ctx.update(extra)
    return ctx


def spec_text(lang: str, spec: CharacterSpec, key: str, **extra) -> str:
    ctx = _spec_ctx(lang, spec, **extra)
    s = TEXTS[key][lang][0]
    return s.format(**ctx)


def spec_rnd(lang: str, spec: CharacterSpec, key: str, **extra) -> str:
    ctx = _spec_ctx(lang, spec, **extra)
    s = random.choice(TEXTS[key][lang])
    return s.format(**ctx)


# =========================================================================== #
# 친구들 대화 (누구와 누구든 나눌 수 있는 공용 템플릿 + 특별한 단짝 대화)
# =========================================================================== #
# 템플릿 자리표시자:
#   {a} / {b}  = 첫 번째 / 두 번째 친구의 다정한 호칭 (보리야, 무달아, 고도리야, 모래야)
#   {name_a} {name_b} {species_a} {species_b} {feed_a} {feed_b} {ea} {eb} {emoji_a} {emoji_b}
DIALOG_TEMPLATES: dict[str, dict[str, list[tuple[str, str]]]] = {
    "meet": {
        "ko": [
            ("{b}, 오늘도 같이 놀자!", "좋아! {a}, 신난다!"),
            ("{b}, 차 한 잔 어때?", "따뜻한 게 최고지, {a}!"),
            ("{b}, 오늘 기분 좋아!", "나도! {a}, 같이 있으니까 좋아!"),
            ("{b}, 뭐 하고 있었어?", "너 생각하고 있었지, {a}!"),
            ("{b}, 기지개 켤까?", "응! {a}, 나도 같이 하아암~"),
        ],
        "en": [
            ("{b}, let's play together today!", "Okay! {a}, this is fun!"),
            ("{b}, how about a cup of tea?", "Warm tea sounds lovely, {a}!"),
            ("{b}, I feel great today!", "Me too! {a}, I'm happy when we're together!"),
            ("{b}, what were you doing?", "Thinking about you, {a}!"),
            ("{b}, shall we stretch a little?", "Yes! {a}, a big yawn together~"),
        ],
    },
    "snack": {
        "ko": [
            ("냠냠! 내 {feed_a} 반쪽 줄게 {ea}", "고마워! 내 {feed_b} 반쪽도 먹어 {eb}"),
            ("{b}, 내 {feed_a} 정말 맛있다! {ea}", "내 {feed_b}도 맛있어, {a}! {eb}"),
        ],
        "en": [
            ("Nom nom! {b}, want half my {feed_a}? {ea}", "Thanks {a}! Have half of my {feed_b} too {eb}"),
            ("{b}, my {feed_a} is so tasty! {ea}", "My {feed_b} is tasty too, {a}! {eb}"),
        ],
    },
    "play": {
        "ko": [
            ("{b}, 같이 놀자! 폴짝폴짝!", "좋아 {a}! 신난다!"),
            ("{b}, 한 번 더 뛰어 볼까?", "거뜬하지! {a}, 가자!"),
        ],
        "en": [
            ("{b}, let's play! Hop hop!", "Yes {a}! So fun!"),
            ("{b}, one more jump?", "Easy! Let's go, {a}!"),
        ],
    },
    "dance": {
        "ko": [
            ("{b}, 신난다! 같이 춤추자!", "빙글빙글~ {a}랑 같이 추니까 두 배로 신나!"),
            ("{b}, 음악에 맞춰 흔들흔들!", "{a}랑 같이 추니까 최고야!"),
        ],
        "en": [
            ("{b}, yay! Let's dance together!", "Twirl twirl~ twice as fun with you, {a}!"),
            ("{b}, sway to the music!", "Dancing with you is the best, {a}!"),
        ],
    },
    "chest_thump": {
        "ko": [
            ("{b}, 들어 봐! 퉁-퉁! 내 가슴 소리!", "우와 {a}, 멋져! 나도 신났어!"),
            ("{b}, 가슴 두드리기 최고야! 퉁-퉁!", "정말 대단해 {a}! 같이 신나자!"),
        ],
        "en": [
            ("{b}, listen! Thump-thump! My chest drum!", "Wow {a}, awesome! I feel happy too!"),
            ("{b}, chest thump is the best! Thump-thump!", "Amazing {a}! Let's celebrate together!"),
        ],
    },
    "work": {
        "ko": [
            ("{b}, 같이 열일하자! 타닥타닥", "좋아 {a}! 집중 모드!"),
            ("집중 집중... {b}, 오늘도 화이팅!", "타닥타닥... 나도 열심히, {a}!"),
        ],
        "en": [
            ("{b}, let's work hard together! Click clack", "Okay {a}! Focus mode!"),
            ("Focus focus... we got this, {b}!", "Tappy tappy... I'm working too, {a}!"),
        ],
    },
    "sleep": {
        "ko": [
            ("잘 자, {b} 🌙", "{a}, 좋은 꿈 꿔 💤"),
            ("쿨쿨... 잘 자, {b} 💤", "{a}, 좋은 꿈 꿔 🌙"),
        ],
        "en": [
            ("Good night, {b} 🌙", "Sweet dreams, {a} 💤"),
            ("Zzz... sleep well, {b} 💤", "Sweet dreams, {a} 🌙"),
        ],
    },
    "wake": {
        "ko": [
            ("좋은 아침, {b}! ☀️", "음냐... 잘 잤어, {a}! ☀️"),
            ("일어날 시간이야, {b}! ☀️", "음냐... 푹 잘 잤어! ☀️"),
        ],
        "en": [
            ("Good morning, {b}! ☀️", "Mmh... I slept well, {a}! ☀️"),
            ("Time to wake up, {b}! ☀️", "Mmh... what a good sleep! ☀️"),
        ],
    },
    "pout": {
        "ko": [
            ("흥... {b}, 배고파 {ea}", "흥, 나도... 내 {feed_b} 먹고 싶어 {eb}"),
            ("흥... {b}, 심심해", "나도 심심해... {a}, 같이 놀자"),
        ],
        "en": [
            ("Hmph... {b}, I'm hungry {ea}", "Hmph, me too... I want my {feed_b} {eb}"),
            ("Hmph... {b}, I'm bored", "Me too... let's play, {a}"),
        ],
    },
}

# 특별한 단짝 대화 — (먼저 말하는 친구 id, 대답하는 친구 id)
PAIR_DIALOGS: dict[tuple[str, str], dict[str, dict[str, list[tuple[str, str]]]]] = {
    ("bori", "mudal"): {
        "meet": {
            "ko": [
                ("무달아, 사과 나눠 먹을래?", "응! 내 조개도 줄게!"),
                ("무달아, 오늘도 같이 놀자!", "좋아! 보리가 최고야!"),
                ("무달아, 차 한 잔 어때?", "따뜻한 게 최고지, 호호!"),
                ("무달아, 기지개 켤까?", "응! 나도 같이 하아암~"),
                ("무달아, 오늘 기분 좋아!", "나도! 같이 있으니까 좋아!"),
                ("무달아, 뭐 하고 있었어?", "보리 생각하고 있었지!"),
            ],
            "en": [
                ("Mudal, want to share an apple?", "Yes! You can have some of my clam too!"),
                ("Mudal, let's play together today!", "Okay! You're the best, Bori!"),
                ("Mudal, how about a cup of tea?", "Warm tea sounds lovely, blow blow!"),
                ("Mudal, shall we stretch a little?", "Yes! A big yawn together~"),
                ("Mudal, I feel great today!", "Me too! I'm happy when we're together!"),
                ("Mudal, what were you doing?", "Thinking about you, Bori!"),
            ],
        },
        "snack": {
            "ko": [
                ("냠냠! 사과 반쪽 줄게 🍎", "고마워! 내 조개 반쪽도 먹어 🐚"),
                ("무달아, 이 사과 정말 달아! 🍎", "내 조개도 바삭바삭 맛있어! 🐚"),
            ],
            "en": [
                ("Nom nom! I'll share half my apple 🍎", "Thanks! Have half of my clam too 🐚"),
                ("Mudal, this apple is so sweet! 🍎", "My clam is crunchy and tasty too! 🐚"),
            ],
        },
        "dance": {
            "ko": [
                ("신난다! 같이 춤추자! 🎵", "빙글빙글~ 같이 추니까 두 배로 신나!"),
                ("무달아, 음악에 맞춰 흔들흔들! 🎶", "보리랑 같이 추니까 최고야! 🎵"),
            ],
            "en": [
                ("Yay! Let's dance together! 🎵", "Twirl twirl~ it's twice as fun with you!"),
                ("Mudal, sway to the music! 🎶", "Dancing with you is the best! 🎵"),
            ],
        },
        "work": {
            "ko": [
                ("무달아, 같이 열일하자! 💻", "좋아! 안경 쓰고 집중 모드! 💻"),
                ("집중 집중... 오늘도 화이팅! 💻", "타닥타닥... 나도 열심히! 💻"),
            ],
            "en": [
                ("Mudal, let's work hard together! 💻", "Okay! Glasses on, focus mode! 💻"),
                ("Focus focus... we got this today! 💻", "Tappy tappy... I'm working hard too! 💻"),
            ],
        },
        "sleep": {
            "ko": [
                ("잘 자, 무달아 🌙", "보리야 좋은 꿈 꿔 💤"),
                ("쿨쿨... 잘 자, 무달아 💤", "보리야 좋은 꿈 꿔 🌙"),
            ],
            "en": [
                ("Good night, Mudal 🌙", "Sweet dreams, Bori 💤"),
                ("Zzz... sleep well, Mudal 💤", "Sweet dreams, Bori 🌙"),
            ],
        },
        "wake": {
            "ko": [
                ("좋은 아침, 무달아! ☀️", "음냐... 잘 잤어, 보리! ☀️"),
                ("일어날 시간이야, 무달아! ☀️", "음냐... 푹 잘 잤어! ☀️"),
            ],
            "en": [
                ("Good morning, Mudal! ☀️", "Mmh... I slept well, Bori! ☀️"),
                ("Time to wake up, Mudal! ☀️", "Mmh... what a good sleep! ☀️"),
            ],
        },
        "pout": {
            "ko": [
                ("흥... 무달아, 배고파 🍎", "흥, 나도... 조개 먹고 싶어 🐚"),
                ("흥... 무달아, 심심해 🎾", "나도 심심해... 같이 놀자 🦦"),
            ],
            "en": [
                ("Hmph... Mudal, I'm hungry 🍎", "Hmph, me too... I want a clam 🐚"),
                ("Hmph... Mudal, I'm bored 🎾", "Me too... let's play together 🦦"),
            ],
        },
    },
    ("godori", "morae"): {
        "meet": {
            "ko": [
                ("모래야, 내 가슴 소리 들어 볼래? 퉁-퉁!", "우와, 고도리야! 진짜 멋져!"),
                ("모래야, 오늘 기분 좋아! 퉁-퉁!", "나도 신나! 같이 놀자 고도리야!"),
            ],
            "en": [
                ("Morae, want to hear my chest drum? Thump-thump!", "Wow, Godori! That's so cool!"),
                ("Morae, I feel great today! Thump-thump!", "Me too! Let's play, Godori!"),
            ],
        },
        "chest_thump": {
            "ko": [
                ("모래야, 퉁-퉁! 내 가슴 소리 어때?", "대단해 고도리야! 나도 춤출래!"),
            ],
            "en": [
                ("Morae, thump-thump! How's my chest drum?", "Amazing, Godori! I want to dance too!"),
            ],
        },
        "dance": {
            "ko": [
                ("모래야, 내 춤 좀 봐! 한 바퀴!", "우와 모래야! 꼬리도 살랑살랑!"),
            ],
            "en": [
                ("Morae, watch my dance! Spin around!", "Wow Morae! Your fluffy tail is swaying!"),
            ],
        },
        "snack": {
            "ko": [
                ("모래야, 바나나 반쪽 줄게! 🍌", "고마워 고도리야! 내 딸기도 먹어 🍓"),
            ],
            "en": [
                ("Morae, want half my banana? 🍌", "Thanks Godori! Have some of my strawberry too 🍓"),
            ],
        },
    },
}


def detect_system_lang() -> str:
    """OS(Windows) 표시 언어가 한국어면 'ko', 그 외에는 'en'."""
    name = ""
    try:
        name = QLocale.system().name() or ""  # 예: 'ko_KR', 'en_US'
    except Exception:
        name = ""
    if not name or name.lower() in ("c", "posix"):
        try:
            import locale as _locale
            loc = _locale.getlocale()[0] or ""
            name = loc
        except Exception:
            name = ""
    return LANG_KO if name.lower().startswith("ko") else LANG_EN


# =========================================================================== #
# 시간대 판단 / 자동 행동 선택 (테스트하기 쉬운 순수 함수)
# =========================================================================== #
def period_for_hour(hour: int) -> str:
    """시(0~23) → 시간대. 아침 06~10 · 낮 10~17 · 저녁 17~22 · 밤 22~06."""
    h = hour % 24
    if 6 <= h < 10:
        return "morning"
    if 10 <= h < 17:
        return "day"
    if 17 <= h < 22:
        return "evening"
    return "night"


def is_night_hour(hour: int) -> bool:
    """밤 시간대(22시~06시 전)인지 — 친구들 '나란히 자기' 자동 조건."""
    return period_for_hour(hour) == "night"


def auto_action_for(period: str, joy: float, neglected: bool, rng=None, special_pose: str = "dance") -> str:
    """시간대·상태 → 자동으로 할 동작 이름.

    아침: yawn(기지개) · 낮: work/tea · 저녁: play 또는 special(dance/chest_thump) · 밤: sleep.
    배고프거나 방치되면 pout."""
    if neglected or joy < 30.0:
        return "pout"
    if period == "morning":
        return "yawn"
    if period == "evening":
        r = rng.random() if rng is not None else random.random()
        if r < 0.34:
            return "play"
        return special_pose if special_pose in SIGNATURE_POSES else "dance"
    if period == "night":
        return "sleep"
    r = rng.random() if rng is not None else random.random()
    return "work" if r < 0.5 else "tea"


# =========================================================================== #
# 경로 / 저장소 / 글꼴
# =========================================================================== #
def resource_path(rel: str) -> Path:
    """PyInstaller --onefile로 묶었을 때와 소스 실행 모두에서 리소스 경로를 찾는다."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / rel
    return Path(__file__).resolve().parent / rel


def app_data_dir() -> Path:
    """상태 파일(friends_state.json)을 저장할 사용자 폴더."""
    override = os.environ.get("FRIENDS_PET_HOME")
    if override:
        d = Path(override)
    elif os.name == "nt":
        d = Path(os.environ.get("APPDATA") or str(Path.home())) / APP_ID
    else:
        d = Path.home() / ".mudal_friends_pet"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_ui_fonts() -> Optional[str]:
    """assets/fonts/Jua-Regular.ttf (주아체, OFL)를 앱 글꼴로 등록한다."""
    global JUA_FAMILY
    if JUA_FAMILY:
        return JUA_FAMILY
    p = resource_path("assets/fonts/Jua-Regular.ttf")
    if p.is_file():
        try:
            fid = QFontDatabase.addApplicationFont(str(p))
            if fid >= 0:
                fams = QFontDatabase.applicationFontFamilies(fid)
                if fams:
                    JUA_FAMILY = fams[0]
                    return JUA_FAMILY
        except Exception:
            pass
    return None


def ui_font(pt: float = 11, bold: bool = False, jua: bool = False) -> QFont:
    f = QFont()
    if jua and JUA_FAMILY:
        f.setFamilies([JUA_FAMILY] + FONT_FAMILIES)
    else:
        f.setFamilies(FONT_FAMILIES)
    f.setPointSizeF(float(pt))
    f.setBold(bold)
    return f


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def load_app_icon() -> QIcon:
    for rel in ("assets/friends_icon.ico", "assets/friends_icon_preview.png"):
        p = resource_path(rel)
        if p.is_file():
            ic = QIcon(str(p))
            if not ic.isNull():
                return ic
    return QIcon()


def initial_slot_positions(n: int, slot: int, w: int, h: int, geo: QRect) -> tuple[int, int]:
    """처음 켤 때 친구들이 바탕화면 오른쪽 아래에 줄지어 서도록 자리 계산."""
    n = max(1, n)
    slot = max(0, min(slot, n - 1))
    margin = 8
    spacing = max(40.0, w * 0.95)
    avail_w = max(spacing, geo.width() - 2 * margin)
    per_row = max(1, int(avail_w // spacing))
    per_row = min(per_row, n)
    row = slot // per_row
    col = slot % per_row
    count_in_row = min(per_row, n - row * per_row)
    row_step = max(60, int(h * 0.55))
    x0 = geo.right() - margin - w - (count_in_row - 1) * spacing + col * spacing
    y0 = geo.bottom() - margin - h - row * row_step
    x = int(clamp(x0, geo.left(), geo.right() - w + 1))
    y = int(clamp(y0, geo.top(), geo.bottom() - h + 1))
    return x, y


# =========================================================================== #
# 합성 효과음 재생기 (Windows winsound 비동기 · 다른 OS는 조용한 대체)
# =========================================================================== #
class SoundPlayer:
    """sfx/*.wav 를 비동기로 재생. 소리가 꺼져 있거나 Windows가 아니면 조용히 기록만 한다."""

    def __init__(self, sfx_dir: Path, enabled: bool = True):
        self.sfx_dir = Path(sfx_dir)
        self.enabled = bool(enabled)
        self._winsound = None
        if os.name == "nt":
            try:
                import winsound  # type: ignore
                self._winsound = winsound
            except Exception:
                self._winsound = None
        self.play_count = 0
        self.last_played: Optional[str] = None
        self.history: list[str] = []

    def has(self, name: str) -> bool:
        return (self.sfx_dir / f"{name}.wav").is_file()

    def play(self, name: str) -> bool:
        if not self.enabled:
            return False
        path = self.sfx_dir / f"{name}.wav"
        if not path.is_file():
            return False
        self.play_count += 1
        self.last_played = name
        self.history.append(name)
        if len(self.history) > 300:
            self.history = self.history[-200:]
        if self._winsound is not None:
            try:
                flags = (self._winsound.SND_FILENAME | self._winsound.SND_ASYNC
                         | self._winsound.SND_NODEFAULT)
                self._winsound.PlaySound(str(path), flags)
            except Exception:
                pass
        return True

    def stop(self) -> None:
        if self._winsound is not None:
            try:
                self._winsound.PlaySound(None, 0)
            except Exception:
                pass

    def clear_history(self) -> None:
        self.history.clear()
        self.play_count = 0
        self.last_played = None


# =========================================================================== #
# 상태
# =========================================================================== #
@dataclass
class Stats:
    fullness: float = 80.0   # 포만감
    joy: float = 75.0        # 즐거움
    energy: float = 85.0     # 에너지
    intimacy: float = 12.0   # 친밀도

    def clamp(self) -> None:
        self.fullness = clamp(self.fullness, 0.0, 100.0)
        self.joy = clamp(self.joy, 0.0, 100.0)
        self.energy = clamp(self.energy, 0.0, 100.0)
        self.intimacy = clamp(self.intimacy, 0.0, 100.0)


class Store:
    """friends_state.json 읽기/쓰기. 쓰기는 임시 파일 → 교체 방식으로 안전하게."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def load(self) -> Optional[dict]:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except Exception:
            return None

    def save(self, data: dict) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".json.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except Exception as e:  # 저장 실패가 앱을 멈추지 않게
            sys.stderr.write(f"[친구들] 상태 저장 실패: {e}\n")


# =========================================================================== #
# 말풍선
# =========================================================================== #
class BubbleWindow(QWidget):
    """캐릭터 머리 위에 잠깐 나타났다 사라지는 투명 말풍선."""

    TAIL = 12
    H_PAD = 18
    V_PAD = 11
    MAX_W = 340
    MARGIN = 3

    def __init__(self, border_rgba=(190, 104, 58, 225), text_rgb=(74, 44, 27)) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.WindowTransparentForInput,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setWindowFlag(Qt.WindowType.NoDropShadowWindowHint, True)

        self._border = QColor(*border_rgba)
        self._text_color = QColor(*text_rgb)
        self._text = ""
        self._font = ui_font(11, True)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    # -- 표시 --------------------------------------------------------------
    def show_text(self, text: str, msec: int = 2800, anchor: Optional[QPoint] = None) -> None:
        self._text = text
        self._layout_bubble()
        if anchor is not None:
            self.place(anchor)
        self.show()
        self.raise_()
        self.update()
        self._timer.start(max(msec, 1500 + 55 * len(text)))

    def _layout_bubble(self) -> None:
        fm = QFontMetrics(self._font)
        max_text_w = self.MAX_W - 2 * self.H_PAD
        flags = int(Qt.TextFlag.TextWordWrap) | int(Qt.AlignmentFlag.AlignHCenter)
        br = fm.boundingRect(QRect(0, 0, max_text_w, 2000), flags, self._text)
        text_w = max(40, min(max_text_w, br.width()))
        text_h = max(fm.height(), br.height())
        w = text_w + 2 * self.H_PAD + 2 * self.MARGIN
        h = text_h + 2 * self.V_PAD + self.TAIL + 2 * self.MARGIN
        self._text_w, self._text_h = text_w, text_h
        self.setFixedSize(int(w), int(h))

    def place(self, anchor: QPoint) -> None:
        """anchor: 말풍선 꼬리 끝이 가리킬 화면 좌표(캐릭터 머리 위)."""
        scr = QGuiApplication.screenAt(anchor) or QGuiApplication.primaryScreen()
        g = scr.availableGeometry() if scr is not None else QRect(0, 0, 1280, 720)
        x = anchor.x() - self.width() // 2
        x = max(g.left() + 4, min(x, g.right() - self.width() - 4))
        y = anchor.y() - self.height() + self.TAIL
        y = max(g.top() + 4, y)
        self.move(int(x), int(y))

    # -- 그리기 ------------------------------------------------------------
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        m = self.MARGIN
        body = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m - self.TAIL)

        cx = self.width() / 2.0
        path = QPainterPath()
        path.addRoundedRect(body, 15, 15)
        tail = QPainterPath()
        tail.moveTo(cx - 9, body.bottom() - 1.5)
        tail.lineTo(cx, body.bottom() + self.TAIL - 1)
        tail.lineTo(cx + 9, body.bottom() - 1.5)
        tail.closeSubpath()
        path = path.united(tail)

        p.fillPath(path, QColor(255, 252, 245, 246))
        p.setPen(QPen(self._border, 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

        p.setFont(self._font)
        p.setPen(self._text_color)
        tr_ = QRectF(
            m + self.H_PAD, m + self.V_PAD,
            self.width() - 2 * m - 2 * self.H_PAD, body.height() - 2 * self.V_PAD,
        )
        flags = (
            int(Qt.TextFlag.TextWordWrap)
            | int(Qt.AlignmentFlag.AlignHCenter)
            | int(Qt.AlignmentFlag.AlignVCenter)
        )
        p.drawText(tr_, flags, self._text)


# =========================================================================== #
# 친구 한 명의 창 (PetWindow) — 4총사 모두 이 클래스를 공유
# =========================================================================== #
class PetWindow(QWidget):
    def __init__(self, spec: CharacterSpec, app: "FriendsApp", slot: int = 0, total: int = 1) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setWindowFlag(Qt.WindowType.NoDropShadowWindowHint, True)
        self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))

        self.spec = spec
        self.character = spec.id
        self.app = app
        self.slot = slot
        self.bubble = BubbleWindow(spec.bubble_border, spec.bubble_text)

        # --- 이미지: characters/{id}/{pose}.png 9장 ---------------------------
        self._sources: dict[str, QPixmap] = {}
        for pose, fname in spec.poses.items():
            path = spec.folder / fname
            pm = QPixmap(str(path))
            if pm.isNull():
                raise FileNotFoundError(f"{spec.name_for('ko')} 이미지를 찾을 수 없습니다: {path}")
            self._sources[pose] = pm
        self.pixmaps: dict[str, QPixmap] = {}
        self._region_cache: dict[tuple[str, bool], QRegion] = {}
        self._mask_pose: Optional[str] = None
        self._mask_flip = False

        # --- 상태 -------------------------------------------------------------
        self.stats = Stats()
        self.sleeping = False
        self.action_name: Optional[str] = None                 # 포즈 key | 'pet'
        self._action_t0 = 0.0
        self._action_until = 0.0
        self.moving = False
        self.flip = False
        self.draw_px = 215
        self._ox = 0
        self._oy = 0
        self.dragging = False
        self.drag_moved = False
        self.drag_offset = QPoint()
        self.drag_press_global = QPoint()
        self.follow_pause_until = 0.0
        self._speed_px = 0.0
        self.walk_phase = 0.0
        self._t = time.monotonic()
        self._last_chatter = 0.0
        self._last_interaction = time.monotonic()
        self._next_auto_at = time.monotonic() + random.uniform(25.0, 50.0)
        self._target: Optional[tuple[float, float]] = None
        self._target_until = 0.0
        self._saved_xy: Optional[tuple[int, int]] = None

        self._load_state(app.pet_state(spec.id), app.raw_saved_at)
        self._apply_language()
        self._apply_size()
        self._place_initially(slot, total)

    # ------------------------------------------------------------------ 공유 속성
    @property
    def lang(self) -> str:
        return self.app.lang

    @property
    def follow(self) -> bool:
        return self.app.follow

    @property
    def time_auto(self) -> bool:
        return self.app.time_auto

    # ------------------------------------------------------------------ 다국어
    def _apply_language(self) -> None:
        lang = self.lang
        self.setWindowTitle(f"{tr(lang, 'app_title')} — {self.spec.name_for(lang)}")
        self.setToolTip(f"{self.spec.emoji} {self.spec.name_for(lang)} — {tr(lang, 'tooltip')}")

    # ------------------------------------------------------------------ 상태
    def _load_state(self, data: Optional[dict], saved_at: float = 0.0) -> None:
        if not isinstance(data, dict) or not data:
            return
        try:
            st = data.get("stats", {}) or {}
            defaults = Stats()
            self.stats = Stats(**{
                k: float(st.get(k, getattr(defaults, k)))
                for k in ("fullness", "joy", "energy", "intimacy")
            })
            self.sleeping = bool(data.get("sleeping", False))
            self.flip = bool(data.get("flip", False))

            # 꺼져 있던 동안의 자연 변화 (최대 4시간분)
            now = time.time()
            base = float(saved_at or now)
            hours = clamp((now - base) / 3600.0, 0.0, OFFLINE_HOURS_CAP)
            if hours > 0:
                rates = OFFLINE_SLEEP_PER_HOUR if self.sleeping else OFFLINE_AWAKE_PER_HOUR
                self.stats.fullness += rates["fullness"] * hours
                self.stats.joy += rates["joy"] * hours
                self.stats.energy += rates["energy"] * hours
            self.stats.clamp()
            if self.sleeping and self.stats.energy >= 100.0:
                self.sleeping = False
            if "x" in data and "y" in data:
                self._saved_xy = (int(data["x"]), int(data["y"]))
        except Exception:
            self.stats = Stats()
            self._saved_xy = None

    def state_dict(self) -> dict:
        return {
            "stats": {
                "fullness": round(self.stats.fullness, 1),
                "joy": round(self.stats.joy, 1),
                "energy": round(self.stats.energy, 1),
                "intimacy": round(self.stats.intimacy, 1),
            },
            "sleeping": self.sleeping,
            "flip": self.flip,
            "x": self.x(),
            "y": self.y(),
        }

    # ----------------------------------------------------------- 크기 / 위치
    def _apply_size(self) -> None:
        self.draw_px = int(round(BASE_PX * SIZE_SCALES[self.app.size_key]))
        win_px = int(round(self.draw_px * ANIM_CANVAS))
        self.setFixedSize(win_px, win_px)
        self._ox = (win_px - self.draw_px) // 2
        self._oy = win_px - self.draw_px
        self.pixmaps = {
            p: self._sources[p].scaled(
                self.draw_px, self.draw_px,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            for p in self._sources
        }
        self._region_cache.clear()
        self._refresh_mask(force=True)

    def _place_initially(self, slot: int = 0, total: int = 1) -> None:
        w, h = self.width(), self.height()
        scr = QGuiApplication.primaryScreen()
        geo = scr.availableGeometry() if scr is not None else QRect(0, 0, 1280, 720)
        if self._saved_xy is not None:
            x, y = self._saved_xy
        else:
            x, y = initial_slot_positions(max(total, slot + 1), slot, w, h, geo)
        x, y = self._clamp_to_screen(x, y)
        self.move(int(x), int(y))

    def _screen_geo_for(self, x: float, y: float) -> QRect:
        scr = QGuiApplication.screenAt(QPoint(int(x), int(y))) or QGuiApplication.primaryScreen()
        if scr is None:
            return QRect(0, 0, 1920, 1080)
        return scr.availableGeometry()

    def _clamp_to_screen(self, x: float, y: float) -> tuple[float, float]:
        geo = self._screen_geo_for(x + self.width() / 2, y + self.height() / 2)
        nx = clamp(x, geo.left(), geo.right() - self.width() + 1)
        ny = clamp(y, geo.top(), geo.bottom() - self.height() + 1)
        return nx, ny

    # ------------------------------------------------------------------ 마스크
    def _pose_region(self, pose: str, flip: bool) -> QRegion:
        """투명한 픽셀 영역은 클릭이 그대로 바탕화면으로 통과하도록 마스크 영역을 만든다."""
        key = (pose, flip)
        cached = self._region_cache.get(key)
        if cached is not None:
            return cached
        pm = self.pixmaps.get(pose) or self.pixmaps["idle"]
        img = pm.toImage().convertToFormat(QImage.Format.Format_RGBA8888)
        w, h, bpl = img.width(), img.height(), img.bytesPerLine()
        ptr = img.constBits()
        ptr.setsize(img.sizeInBytes())
        buf = bytes(ptr)
        ox, oy = self._ox, self._oy
        base = QRegion()
        for y in range(h):
            row = buf[y * bpl: y * bpl + w * 4]
            x = 0
            while x < w:
                if row[x * 4 + 3] > 24:
                    x0 = x
                    x += 1
                    while x < w and row[x * 4 + 3] > 24:
                        x += 1
                    rx = (ox + (w - x)) if flip else (ox + x0)
                    base = base.united(QRegion(rx, oy + y, x - x0, 1))
                else:
                    x += 1
        s = self.draw_px / 215.0
        lifts_map = {
            "idle": (0, 10, 30, JUMP_PEAK),
            "play": (0, 10, 24),
            "eat": (0, 8),
            "dance": (0, 10, 20),
            "chest_thump": (0, 8, 16),
            "curl_ball": (0, 10, 20),
            "fluff_shake": (0, 8, 16),
            "yawn": (0, 8, 16),
            "tea": (0, 6),
            "work": (0, 4),
        }
        lifts = lifts_map.get(pose, (0,))
        region = QRegion(base)
        for lift in lifts[1:]:
            region = region.united(base.translated(0, -int(round(lift * s))))
        self._region_cache[key] = region
        return region

    def _refresh_mask(self, force: bool = False) -> None:
        pose = self.current_pose()
        if not force and pose == self._mask_pose and self.flip == self._mask_flip:
            return
        self.setMask(self._pose_region(pose, self.flip))
        self._mask_pose = pose
        self._mask_flip = self.flip

    # ------------------------------------------------------------------ 상태 판단
    def current_pose(self) -> str:
        if self.dragging or self.action_name == "pet":
            return "idle"
        if self.action_name and self.action_name in self.pixmaps and self.action_name != "idle":
            return self.action_name
        if self.sleeping and "sleep" in self.pixmaps:
            return "sleep"
        return "idle"

    def _anim_mode(self) -> str:
        if self.dragging:
            return "drag"
        if self.action_name == "pet":
            return "pet"
        if self.action_name and self.action_name in self.pixmaps and self.action_name != "idle":
            return self.action_name
        if self.sleeping:
            return "sleep"
        if self.moving:
            return "walk"
        return "idle"

    def needs_comfort(self) -> bool:
        """배고프거나 심심하거나 오래 방치됐는지 — 친구들 '마주 보고 삐짐' 조건."""
        now = time.monotonic()
        return (
            self.stats.fullness < 25.0
            or self.stats.joy < 25.0
            or (now - self._last_interaction) > NEGLECT_SECONDS
        )

    # ---- 위치/방향 도우미 (친구들 상호작용) ----
    def body_center(self) -> QPointF:
        return QPointF(self.x() + self.width() * 0.5, self.y() + self._oy + self.draw_px * 0.5)

    def center_x(self) -> float:
        return self.x() + self.width() * 0.5

    def bottom_y(self) -> float:
        return float(self.y() + self.height())

    def distance_to(self, other: "PetWindow") -> float:
        a, b = self.body_center(), other.body_center()
        return math.hypot(a.x() - b.x(), a.y() - b.y())

    def face_toward(self, other: "PetWindow") -> None:
        """상대가 왼쪽에 있으면 왼쪽을 보도록(flip=True) 좌우 반전."""
        self.flip = other.center_x() < self.center_x()
        if self.flip != self._mask_flip or self.current_pose() != self._mask_pose:
            self._refresh_mask()

    # ------------------------------------------------------------------ 프레임
    def _on_frame(self, now: float) -> None:
        self._t = now

        if self.action_name and now >= self._action_until:
            self._finish_action()

        moving = False
        if self._target is not None:
            if now >= self._target_until:
                self._target = None
            elif self.sleeping:
                self._glide_step(now)
            elif not self.dragging:
                moving = self._walk_step(now)
        elif (
            self.action_name is None
            and not self.sleeping
            and self.follow
            and not self.dragging
            and now >= self.follow_pause_until
        ):
            moving = self._follow_step(now)
        self.moving = moving
        if moving:
            self.walk_phase += 0.033 * (9.0 + min(8.0, self._speed_px / 55.0))

        self._maybe_auto_behavior(now)

        if self.current_pose() != self._mask_pose or self.flip != self._mask_flip:
            self._refresh_mask()

        self.update()
        if self.bubble.isVisible():
            self.bubble.place(self._bubble_anchor())

    def _walk_step(self, now: float) -> bool:
        """목표 지점(서로 만나기·나란히 자기)으로 걸어간다."""
        if self._target is None:
            return False
        tx, ty = self._target
        dx = tx - self.x()
        dy = ty - self.y()
        dist = math.hypot(dx, dy)
        if dist <= 4.0:
            self._target = None
            return False
        speed = clamp(dist * 3.0, FRIEND_WALK_MIN_SPEED, FRIEND_WALK_MAX_SPEED) * math.sqrt(self.draw_px / 215.0)
        self._speed_px = speed
        step = min(dist, speed * 0.033)
        k = step / dist
        nx = self.x() + dx * k
        ny = self.y() + dy * k
        nx, ny = self._clamp_to_screen(nx, ny)
        moved = abs(nx - self.x()) + abs(ny - self.y()) > 0.05
        if moved:
            self.move(int(round(nx)), int(round(ny)))
        if abs(dx) > 2.0:
            self.flip = dx < 0
        if dist - step <= 4.0:
            self._target = None
            return False
        return moved

    def _glide_step(self, now: float) -> None:
        """자는 친구가 나란히 자리로 미끄러지듯 모여든다 (걷기 애니메이션 없이)."""
        if self._target is None:
            return
        tx, ty = self._target
        dx = tx - self.x()
        dy = ty - self.y()
        dist = math.hypot(dx, dy)
        if dist <= 4.0:
            self._target = None
            return
        step = min(dist, max(40.0, dist * 0.06))
        k = step / dist
        nx = self.x() + dx * k
        ny = self.y() + dy * k
        nx, ny = self._clamp_to_screen(nx, ny)
        self.move(int(round(nx)), int(round(ny)))
        if dist - step <= 4.0:
            self._target = None

    def _follow_slot_offset(self) -> tuple[float, float]:
        """커서를 가운데 두고 활성 친구들이 나란히 서도록 하는 자리 오프셋."""
        n = len(self.app.pets)
        if n <= 1:
            return 0.0, self.draw_px * 0.04
        spread = self.draw_px * 0.58
        idx = min(self.slot, n - 1)
        return (idx - (n - 1) / 2.0) * spread, self.draw_px * 0.04

    def _follow_step(self, now: float) -> bool:
        cur = QCursor.pos()
        w, h = self.width(), self.height()
        ax = self.x() + w * 0.5
        ay = self.y() + self._oy + self.draw_px * 0.5
        off_x, off_y = self._follow_slot_offset()
        dx = (cur.x() + off_x) - ax
        dy = (cur.y() + off_y) - ay
        dist = math.hypot(dx, dy)
        stop_r = self.draw_px * 0.12
        if dist <= stop_r:
            if abs(cur.x() - ax) > self.draw_px * 0.05:
                self.flip = (cur.x() - ax) < 0
            return False
        speed = clamp(dist * 3.0, 70.0, 560.0) * math.sqrt(self.draw_px / 215.0)
        self._speed_px = speed
        step = min(dist - stop_r, speed * 0.033)
        k = step / dist
        nx = self.x() + dx * k
        ny = self.y() + dy * k
        nx, ny = self._clamp_to_screen(nx, ny)
        moved = abs(nx - self.x()) + abs(ny - self.y()) > 0.05
        if moved:
            self.move(int(round(nx)), int(round(ny)))
        if abs(dx) > self.draw_px * 0.03:
            self.flip = dx < 0
        return moved

    # ------------------------------------------------------------------ 시간대 자동 행동
    def _current_period(self) -> str:
        return period_for_hour(datetime.now().hour)

    def _maybe_auto_behavior(self, now: float) -> None:
        if (
            not self.time_auto or self.sleeping or self.dragging
            or self.action_name is not None or self._target is not None
            or self.app._gather is not None
        ):
            return
        if now < self.app._dialog_until:
            return
        if now < self._next_auto_at:
            return
        if self.bubble.isVisible():
            self._next_auto_at = now + 4.0
            return
        period = self._current_period()
        neglected = (now - self._last_interaction) > NEGLECT_SECONDS
        action = auto_action_for(
            period, self.stats.joy, neglected,
            rng=self.app._rng, special_pose=self.spec.special_pose(),
        )
        self._start_auto_action(action, period, now)

    def _start_auto_action(self, action: str, period: str, now: Optional[float] = None) -> None:
        now = time.monotonic() if now is None else now
        rng = self.app._rng
        lang = self.lang
        if action == "pout":
            self._next_auto_at = now + rng.uniform(*AUTO_POUT_INTERVAL)
            pose = self.spec.resolve_pose("pout")
            line_key = "pout_start"
            self._start_action(pose, POSE_DURATIONS.get(pose, 4.6))
            if rng.random() < AUTO_LINE_CHANCE:
                self.say(spec_rnd(lang, self.spec, line_key), 2600)
            return
        if action == "sleep":
            self._next_auto_at = now + rng.uniform(*AUTO_INTERVAL)
            self.say(spec_rnd(lang, self.spec, "auto_night_sleep"), 2800)
            self._set_sleep(True, auto=True, silent=True)
            return
        if action == "yawn":
            pose = self.spec.resolve_pose("yawn")
            line_key = "auto_night_sleepy" if period == "night" else "auto_morning_yawn"
            self._next_auto_at = now + rng.uniform(*AUTO_INTERVAL)
        elif action in HAPPY_POSES:
            pose = self.spec.resolve_pose(action)
            self._next_auto_at = now + rng.uniform(*AUTO_INTERVAL)
            self.stats.joy = clamp(self.stats.joy + 4.0, 0.0, 100.0)
            line_key = f"auto_evening_{pose}"
        elif action == "play":
            pose = self.spec.resolve_pose("play")
            self._next_auto_at = now + rng.uniform(*AUTO_INTERVAL)
            self.stats.joy = clamp(self.stats.joy + 4.0, 0.0, 100.0)
            line_key = "auto_evening_play"
        elif action == "work":
            pose = self.spec.resolve_pose("work")
            self._next_auto_at = now + rng.uniform(*AUTO_INTERVAL)
            line_key = "auto_day_work"
        else:  # tea
            pose = self.spec.resolve_pose("tea")
            self._next_auto_at = now + rng.uniform(*AUTO_INTERVAL)
            line_key = "auto_day_tea"
        self._start_action(pose, POSE_DURATIONS.get(pose, 5.0))
        if rng.random() < AUTO_LINE_CHANCE:
            self.say(spec_rnd(lang, self.spec, line_key), 2600)
        if pose in ("play",) + HAPPY_POSES + ("tea", "work"):
            self.app.on_pet_action(self, pose, source="auto")

    # ------------------------------------------------------------------ 그리기
    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform, True
        )
        pose = self.current_pose()
        pm = self.pixmaps.get(pose) or self.pixmaps["idle"]
        w, h = self.width(), self.height()
        dw = self.draw_px
        s = dw / 215.0
        t = self._t
        dy = 0.0
        rot = 0.0
        sx = 1.0
        sy = 1.0

        mode = self._anim_mode()
        if mode == "walk":
            ph = self.walk_phase
            dy = -abs(math.sin(ph)) * 9.0 * s
            rot = math.sin(ph) * 2.6
            sy = 1.0 + 0.02 * math.sin(ph * 2.0)
            sx = 1.0 - 0.01 * math.sin(ph * 2.0)
        elif mode == "idle":
            b = math.sin(t * 2.2)
            sy = 1.0 + 0.011 * b
            sx = 1.0 - 0.005 * b
        elif mode == "sleep":
            b = math.sin(t * 1.3)
            sy = 1.0 + 0.026 * b
            sx = 1.0 - 0.009 * b
        elif mode == "eat":
            ta = t - self._action_t0
            dy = -abs(math.sin(ta * 7.0)) * 6.0 * s
            rot = math.sin(ta * 3.5) * 2.2
        elif mode == "play":
            ta = t - self._action_t0
            dy = -abs(math.sin(ta * 8.0)) * 22.0 * s
            rot = math.sin(ta * 4.0) * 4.5
            sy = 1.0 + 0.03 * math.sin(ta * 16.0)
        elif mode == "yawn":
            span = max(0.05, self._action_until - self._action_t0)
            pr = clamp((t - self._action_t0) / span, 0.0, 1.0)
            st = max(0.0, math.sin(pr * math.pi))
            sy = 1.0 + 0.06 * st
            sx = 1.0 - 0.02 * st
            dy = -3.0 * s * st
        elif mode == "tea":
            ta = t - self._action_t0
            sy = 1.0 + 0.014 * math.sin(ta * 2.6)
            sx = 1.0 - 0.006 * math.sin(ta * 2.6)
            rot = 1.4 * math.sin(ta * 1.4)
            dy = -2.0 * s * (0.5 + 0.5 * math.sin(ta * 2.6))
        elif mode == "pout":
            ta = t - self._action_t0
            rot = 1.8 * math.sin(ta * 2.2)
            dy = -1.5 * s * abs(math.sin(ta * 4.4))
            sx = 1.0 + 0.012 * math.sin(ta * 2.2)
        elif mode == "dance":
            ta = t - self._action_t0
            ph = ta * 7.0
            dy = -abs(math.sin(ph)) * 16.0 * s
            rot = math.sin(ph) * 6.0
            sx = 1.0 + 0.03 * math.sin(ph * 2.0)
            sy = 1.0 - 0.01 * math.sin(ph * 2.0)
        elif mode == "chest_thump":
            # 고도리 시그니처! 가슴을 두드릴 때마다 통통 튀며 살짝 부풀었다 줄어든다
            ta = t - self._action_t0
            ph = ta * 9.0
            beat = abs(math.sin(ph))
            dy = -beat * 7.0 * s
            sy = 1.0 + 0.035 * beat
            sx = 1.0 - 0.018 * beat
            rot = math.sin(ph * 0.5) * 2.4
        elif mode == "curl_ball":
            # 가비 시그니처! 빙글빙글 굴러 돌돌 말리듯 기울며 통통 튄다
            ta = t - self._action_t0
            ph = ta * 7.0
            rot = math.sin(ph) * 9.0
            dy = -abs(math.sin(ph)) * 12.0 * s
            sx = 1.0 + 0.035 * math.sin(ph * 2.0)
            sy = 1.0 - 0.015 * math.sin(ph * 2.0)
        elif mode == "fluff_shake":
            # 몽글 시그니처! 구름 털이 몽글몽글 부풀며 좌우로 살랑살랑 흔들린다
            ta = t - self._action_t0
            ph = ta * 11.0
            puff = abs(math.sin(ta * 3.0))
            sx = 1.0 + 0.065 * puff + 0.025 * math.sin(ph)
            sy = 1.0 + 0.045 * puff
            rot = math.sin(ph) * 3.2
            dy = -4.0 * s * puff
        elif mode == "work":
            ta = t - self._action_t0
            dy = -abs(math.sin(ta * 14.0)) * 1.8 * s
            rot = math.sin(ta * 14.0) * 0.8
            sy = 1.0 + 0.006 * math.sin(ta * 3.0)
        elif mode == "pet":
            span = max(0.05, self._action_until - self._action_t0)
            pr = clamp((t - self._action_t0) / span, 0.0, 1.0)
            dy = -JUMP_PEAK * s * 4.0 * pr * (1.0 - pr)
            rot = math.sin(pr * math.pi * 2.0) * 5.0
            sy = 1.0 + 0.05 * math.sin(pr * math.pi)
        elif mode == "drag":
            rot = math.sin(t * 9.0) * 4.0
            dy = -6.0 * s

        p.translate(w / 2.0, h - 1.0)
        if self.flip:
            p.scale(-1.0, 1.0)
        p.translate(0.0, dy)
        if rot:
            p.rotate(rot)
        if sx != 1.0 or sy != 1.0:
            p.scale(sx, sy)
        p.drawPixmap(QPointF(-dw / 2.0, -dw), pm)

    # ------------------------------------------------------------------ 말풍선
    def _bubble_anchor(self) -> QPoint:
        top = self.y() + self._oy + self.draw_px * 0.04
        return QPoint(int(self.x() + self.width() * 0.5), int(top))

    def say(self, text: str, msec: int = 2800) -> None:
        self.bubble.show_text(text, msec, self._bubble_anchor())

    # ------------------------------------------------------------------ 30초 틱
    def _on_tick(self) -> None:
        s = self.stats
        if self.sleeping:
            s.fullness += SLEEP_RECOVERY["fullness"]
            s.joy += SLEEP_RECOVERY["joy"]
            s.energy += SLEEP_RECOVERY["energy"]
            s.clamp()
            if s.energy >= 100.0:
                self._set_sleep(False, auto=True)
                return
        else:
            s.fullness += AWAKE_DECAY["fullness"]
            s.joy += AWAKE_DECAY["joy"]
            s.energy += AWAKE_DECAY["energy"]
            if s.fullness <= 0.0:
                s.joy -= 0.4
            s.clamp()
            if s.energy <= 5.0:
                self._set_sleep(True, auto=True)
                return
        self._maybe_chatter()

    def _maybe_chatter(self) -> None:
        if self.bubble.isVisible() or self.dragging or self.action_name:
            return
        now = time.monotonic()
        if now < self.app._dialog_until:
            return
        if now - self._last_chatter < 90.0:
            return
        s = self.stats
        if self.sleeping:
            if self.app._rng.random() < 0.35:
                self.say(spec_rnd(self.lang, self.spec, "sleep_chatter"), 2600)
                self._last_chatter = now
            return
        if s.fullness < 25:
            key = "chatter_hungry"
        elif s.energy < 25:
            key = "chatter_sleepy"
        elif s.joy < 25:
            key = "chatter_bored"
        elif s.fullness > 65 and s.joy > 65 and s.energy > 65:
            key = "chatter_happy"
        else:
            key = "chatter_default"
        if self.app._rng.random() < 0.65:
            self.say(spec_rnd(self.lang, self.spec, key), 2800)
            self._last_chatter = now

    # ------------------------------------------------------------------ 동작
    def _start_action(self, name: str, seconds: float) -> None:
        now = time.monotonic()
        if name != "pet":
            name = self.spec.resolve_pose(name)
        self.action_name = name
        self._action_t0 = now
        self._action_until = now + seconds
        if name in POSE_SFX:
            self.app.play_sfx(POSE_SFX[name])
        if name == "chest_thump":
            # 5초 동안 '퉁-퉁!' 리듬을 몇 번 더 들려준다
            for delay in (1.35, 2.7, 4.05):
                self.app.schedule(delay, lambda: self._replay_thump())

    def _replay_thump(self) -> None:
        if self.action_name == "chest_thump" and self.app._is_active(self):
            self.app.play_sfx("chest_thump")

    def _finish_action(self) -> None:
        name = self.action_name
        self.action_name = None
        key = {
            "eat": "feed_done", "play": "play_done", "yawn": "yawn_done", "tea": "tea_done",
            "pout": "pout_done", "dance": "dance_done", "chest_thump": "chest_thump_done",
            "curl_ball": "curl_ball_done", "fluff_shake": "fluff_shake_done",
            "work": "work_done",
        }.get(name or "")
        if key and (name in ("eat", "play") or self.app._rng.random() < 0.6):
            self.say(spec_rnd(self.lang, self.spec, key), 2400)

    def feed(self, silent: bool = False) -> None:
        if self.action_name in ("eat", "play"):
            return
        self._target = None
        self.app.cancel_gather()
        if self.sleeping:
            self._set_sleep(False, silent=True)
        self.stats.fullness += 26.0
        self.stats.joy += 5.0
        self.stats.intimacy += 1.0
        self.stats.clamp()
        self._last_interaction = time.monotonic()
        self._start_action("eat", POSE_DURATIONS["eat"])
        if not silent:
            self.say(spec_rnd(self.lang, self.spec, "feed_start"), 2600)
        self.app.save()

    def play(self, silent: bool = False, propagate: bool = True) -> None:
        if self.action_name in ("eat", "play"):
            return
        self._target = None
        self.app.cancel_gather()
        if self.sleeping:
            self._set_sleep(False, silent=True)
        if self.stats.energy < 14.0:
            self.say(tr(self.lang, "play_too_sleepy"), 2600)
            return
        self.stats.joy += 24.0
        self.stats.energy -= 7.0
        self.stats.fullness -= 3.0
        self.stats.intimacy += 2.0
        self.stats.clamp()
        self._last_interaction = time.monotonic()
        self._start_action("play", POSE_DURATIONS["play"])
        if not silent:
            self.say(spec_rnd(self.lang, self.spec, "play_start"), 2600)
        if propagate:
            self.app.on_pet_action(self, "play", source="menu")
        self.app.save()

    def do_pet(self) -> None:
        self._target = None
        self.app.cancel_gather()
        if self.sleeping:
            self._set_sleep(False, silent=True)
            self._last_interaction = time.monotonic()
            self.say(spec_text(self.lang, self.spec, "pet_wake"), 2600)
            return
        self.stats.joy += 4.0
        self.stats.intimacy += 3.0
        self.stats.clamp()
        self._last_interaction = time.monotonic()
        if self.action_name not in ("eat", "play"):
            self._start_action("pet", POSE_DURATIONS["pet"])
        self.say(spec_rnd(self.lang, self.spec, "pet"), 2500)
        self.app.save()

    # ---- 메뉴에서 고른 감정/행동 동작 ----
    def _menu_action(self, name: str, silent: bool = False, propagate: bool = True) -> None:
        if self.action_name in ("eat", "play"):
            return
        pose = self.spec.resolve_pose(name)
        self._target = None
        self.app.cancel_gather()
        if self.sleeping:
            self._set_sleep(False, silent=True)
        self._last_interaction = time.monotonic()
        self._start_action(pose, POSE_DURATIONS.get(pose, 5.0))
        if not silent:
            self.say(spec_rnd(self.lang, self.spec, f"{pose}_start"), 2600)
        if pose in HAPPY_POSES:
            self.stats.joy = clamp(self.stats.joy + 6.0, 0.0, 100.0)
        if propagate and pose in ("play",) + HAPPY_POSES + ("tea", "work"):
            self.app.on_pet_action(self, pose, source="menu")
        self.app.save()

    def do_yawn(self) -> None:
        self._menu_action("yawn")

    def do_tea(self) -> None:
        self._menu_action("tea")

    def do_pout(self) -> None:
        self._menu_action("pout")

    def do_dance(self) -> None:
        self._menu_action("dance")

    def do_chest_thump(self) -> None:
        self._menu_action("chest_thump")

    def do_special(self) -> None:
        self._menu_action(self.spec.special_pose())

    def do_work(self) -> None:
        self._menu_action("work")

    def join_action(self, action: str) -> bool:
        """옆 친구가 하는 동작(놀이·춤·가슴 퉁퉁·차·열일)을 보고 따라 한다 (전염)."""
        if self.sleeping or self.dragging:
            return False
        if action not in ("play",) + HAPPY_POSES + ("tea", "work"):
            return False
        pose = self.spec.resolve_pose(action)
        if pose not in self.pixmaps:
            return False
        if self.action_name == pose:
            return False
        self._target = None
        self.action_name = None
        self._last_interaction = time.monotonic()
        self._start_action(pose, POSE_DURATIONS.get(pose, 5.0))
        self.say(spec_rnd(self.lang, self.spec, f"join_{pose}"), 2600)
        if pose in HAPPY_POSES:
            self.stats.joy = clamp(self.stats.joy + 6.0, 0.0, 100.0)
        elif pose == "play":
            self.stats.joy = clamp(self.stats.joy + 10.0, 0.0, 100.0)
            self.stats.energy = clamp(self.stats.energy - 4.0, 0.0, 100.0)
        self.app.save()
        return True

    def _set_sleep(self, on: bool, auto: bool = False, silent: bool = False) -> None:
        if on == self.sleeping:
            if on and not silent:
                self.say(tr(self.lang, "sleep_already"), 2200)
            return
        self.sleeping = on
        if on:
            self.action_name = None
            self.moving = False
            self._target = None
            self.app.play_sfx("sleep")
            if not silent:
                self.say(tr(self.lang, "sleep_on_auto" if auto else "sleep_on"), 2800)
        else:
            if not silent:
                self.say(tr(self.lang, "sleep_off_auto" if auto else "sleep_off"), 2600)
            self._last_interaction = time.monotonic()
        self._refresh_mask(force=True)

    def toggle_sleep(self) -> None:
        self._target = None
        self.app.cancel_gather()
        self._set_sleep(not self.sleeping)
        self.app.save()

    def show_status(self) -> None:
        s = self.stats
        if s.fullness < 30:
            mood = spec_text(self.lang, self.spec, "mood_hungry")
        elif s.energy < 30:
            mood = spec_text(self.lang, self.spec, "mood_sleepy")
        elif s.joy < 30:
            mood = spec_text(self.lang, self.spec, "mood_bored")
        elif s.intimacy >= 70:
            mood = spec_text(self.lang, self.spec, "mood_best")
        elif s.intimacy >= 35:
            mood = spec_text(self.lang, self.spec, "mood_good")
        else:
            mood = spec_text(self.lang, self.spec, "mood_new")
        text = tr(
            self.lang, "status_line",
            fullness=s.fullness, joy=s.joy, energy=s.energy, intimacy=s.intimacy, mood=mood,
        )
        self.say(text, 3600)

    # ------------------------------------------------------------------ 마우스
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.drag_moved = False
            self._target = None
            if self.app._gather:
                self.app.cancel_gather()
            self.drag_press_global = event.globalPosition().toPoint()
            self.drag_offset = self.drag_press_global - self.frameGeometry().topLeft()
            self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))
            self.raise_()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self.dragging:
            g = event.globalPosition().toPoint()
            if (g - self.drag_press_global).manhattanLength() > 4:
                self.drag_moved = True
            self.move(g - self.drag_offset)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.dragging:
            self.dragging = False
            self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
            if self.drag_moved:
                self.follow_pause_until = time.monotonic() + 4.0
                self._last_interaction = time.monotonic()
                nx, ny = self._clamp_to_screen(self.x(), self.y())
                self.move(int(nx), int(ny))
                self.say(spec_rnd(self.lang, self.spec, "drag_drop"), 2400)
                self.app.save()
            else:
                # 움직이지 않은 짧은 클릭 = 쓰다듬기
                self.do_pet()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
            self.do_pet()
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event) -> None:
        menu = self.app.build_pet_menu()
        menu.exec(event.globalPos())
        event.accept()

    def closeEvent(self, event) -> None:
        try:
            self.bubble.close()
        except Exception:
            pass
        super().closeEvent(event)


# =========================================================================== #
# 런처 창 (체크박스로 친구 선택)
# =========================================================================== #
def make_avatar_pixmap(spec: CharacterSpec, px: int = 64) -> QPixmap:
    """동그란 크림 배경 아바타 (idle 그림을 비율 유지해 동그랗게 자름)."""
    pm = QPixmap(str(spec.pose_path("idle")))
    out = QPixmap(px, px)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    circle = QRectF(1.5, 1.5, px - 3.0, px - 3.0)
    path = QPainterPath()
    path.addEllipse(circle)
    p.setClipPath(path)
    p.fillPath(path, QColor(spec.avatar_background))
    if not pm.isNull():
        inner = int(px * 0.84)
        src = pm.scaled(inner, inner, Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
        p.drawPixmap(int((px - src.width()) / 2), int((px - src.height()) / 2) + 1, src)
    p.setClipping(False)
    p.setPen(QPen(QColor("#e0c6a8"), 1.5))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(circle)
    p.end()
    return out


class CharacterCard(QFrame):
    """런처의 친구 한 명 카드 — 아바타·체크박스·이름·종족·특기."""

    def __init__(self, spec: CharacterSpec, app: "FriendsApp", launcher: "LauncherWindow", check_qss: str):
        super().__init__()
        self.spec = spec
        self.app = app
        self.launcher = launcher
        self.setObjectName("card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("selected", spec.id in app.selected)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 16, 10)
        lay.setSpacing(14)

        self.avatar = QLabel()
        self.avatar.setFixedSize(64, 64)
        self.avatar.setPixmap(make_avatar_pixmap(spec, 64))
        self.avatar.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self.avatar)

        self.checkbox = QCheckBox()
        self.checkbox.setStyleSheet(check_qss)
        self.checkbox.setFixedSize(32, 32)
        self.checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self.checkbox.setChecked(spec.id in app.selected)
        self.checkbox.setAccessibleName(spec.name_for("ko"))
        self.checkbox.toggled.connect(self._on_toggled)
        lay.addWidget(self.checkbox)

        text_col = QVBoxLayout()
        text_col.setSpacing(0)
        self.name_label = QLabel()
        self.name_label.setFont(ui_font(15, True, jua=True))
        self.name_label.setStyleSheet("color: #3a281b;")
        self.name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.species_label = QLabel()
        self.species_label.setObjectName("muted")
        self.species_label.setFont(ui_font(10))
        self.species_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.hint_label = QLabel()
        self.hint_label.setFont(ui_font(9, True))
        self.hint_label.setStyleSheet("color: #9c4f13;")
        self.hint_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        text_col.addWidget(self.name_label)
        text_col.addWidget(self.species_label)
        text_col.addWidget(self.hint_label)
        lay.addLayout(text_col, 1)

        self.retranslate()

    def retranslate(self) -> None:
        lang = self.app.lang
        self.name_label.setText(f"{self.spec.emoji} {self.spec.name_for(lang)}")
        species = self.spec.species_for(lang)
        self.species_label.setText(species)
        self.species_label.setVisible(bool(species))
        self.hint_label.setText(self.spec.special_label_for(lang))
        self.checkbox.setAccessibleName(self.spec.name_for(lang))

    def _apply_style(self) -> None:
        self.setProperty("selected", bool(self.checkbox.isChecked()))
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def _on_toggled(self, _checked: bool) -> None:
        self._apply_style()
        self.launcher.on_card_toggled()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.checkbox.toggle()
            event.accept()
        else:
            super().mousePressEvent(event)


class LauncherWindow(QWidget):
    """친구를 체크박스로 고르는 포근한 크림 테마 런처 창."""

    def __init__(self, app: "FriendsApp"):
        super().__init__(None)
        self.app = app
        self.setObjectName("launcher")
        self.setFixedWidth(660)
        self.setStyleSheet(LAUNCHER_QSS)
        icon = load_app_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)

        check_uri = resource_path("assets/check_mark.png").as_posix()
        check_qss = (
            "QCheckBox { background: transparent; }"
            "QCheckBox::indicator { width: 26px; height: 26px; border-radius: 8px;"
            " border: 2px solid #c9a682; background: #fffdf9; }"
            "QCheckBox::indicator:hover { border-color: #9c4f13; }"
            f'QCheckBox::indicator:checked {{ background: #9c4f13; border: 2px solid #9c4f13; image: url("{check_uri}"); }}'
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 18)
        root.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(8)
        self.title_label = QLabel()
        self.title_label.setObjectName("launcherTitle")
        self.title_label.setFont(ui_font(25, True, jua=True))
        head.addWidget(self.title_label)
        head.addStretch(1)
        self.btn_lang = QPushButton()
        self.btn_lang.setObjectName("secondary")
        self.btn_lang.setFont(ui_font(10, True))
        self.btn_lang.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_lang.clicked.connect(self._on_lang_clicked)
        self.btn_sound = QPushButton()
        self.btn_sound.setObjectName("secondary")
        self.btn_sound.setFont(ui_font(10, True))
        self.btn_sound.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sound.clicked.connect(self._on_sound_clicked)
        head.addWidget(self.btn_lang)
        head.addWidget(self.btn_sound)
        root.addLayout(head)

        self.tagline_label = QLabel()
        self.tagline_label.setObjectName("muted")
        self.tagline_label.setFont(ui_font(10.5))
        self.tagline_label.setWordWrap(True)
        root.addWidget(self.tagline_label)

        self.warning_label = QLabel()
        self.warning_label.setObjectName("warning")
        self.warning_label.setFont(ui_font(10, True))
        self.warning_label.hide()
        root.addWidget(self.warning_label)

        self.cards_box = QVBoxLayout()
        self.cards_box.setSpacing(8)
        root.addLayout(self.cards_box)
        self.cards: dict[str, CharacterCard] = {}
        for spec in app.characters:
            card = CharacterCard(spec, app, self, check_qss)
            self.cards[spec.id] = card
            self.cards_box.addWidget(card)

        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        self.btn_select_all = QPushButton()
        self.btn_select_all.setObjectName("secondary")
        self.btn_select_all.setFont(ui_font(10, True))
        self.btn_select_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_all.clicked.connect(self.select_all)
        self.count_label = QLabel()
        self.count_label.setObjectName("muted")
        self.count_label.setFont(ui_font(10))
        self.btn_launch = QPushButton()
        self.btn_launch.setObjectName("primary")
        self.btn_launch.setFont(ui_font(13, True, jua=True))
        self.btn_launch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_launch.setMinimumHeight(46)
        self.btn_launch.clicked.connect(self.on_launch)
        bottom.addWidget(self.btn_select_all)
        bottom.addWidget(self.count_label)
        bottom.addStretch(1)
        bottom.addWidget(self.btn_launch)
        root.addLayout(bottom)

        self.footer_label = QLabel()
        self.footer_label.setObjectName("muted")
        self.footer_label.setFont(ui_font(9))
        self.footer_label.setWordWrap(True)
        root.addWidget(self.footer_label)

        self.retranslate()
        self.adjustSize()

    # ------------------------------------------------------------- 다국어/상태
    def retranslate(self) -> None:
        lang = self.app.lang
        self.setWindowTitle(tr(lang, "launcher_window_title"))
        self.title_label.setText(tr(lang, "launcher_heading"))
        self.tagline_label.setText(tr(lang, "launcher_tagline"))
        self.btn_select_all.setText(tr(lang, "launcher_select_all"))
        self.btn_launch.setText(tr(lang, "launcher_launch"))
        self.btn_lang.setText(tr(lang, "launcher_lang_btn"))
        self.warning_label.setText(tr(lang, "launcher_warning_none"))
        self.footer_label.setText(tr(lang, "launcher_footer"))
        self.refresh_sound()
        for card in self.cards.values():
            card.retranslate()
        self.update_count()

    def refresh_sound(self) -> None:
        lang = self.app.lang
        if self.app.sound_on:
            self.btn_sound.setText("🔊 " + tr(lang, "launcher_sound_on"))
        else:
            self.btn_sound.setText("🔇 " + tr(lang, "launcher_sound_off"))

    def checked_ids(self) -> list[str]:
        return [cid for cid in self.app.char_order
                if cid in self.cards and self.cards[cid].checkbox.isChecked()]

    def update_count(self) -> None:
        n = len(self.checked_ids())
        self.count_label.setText(tr(self.app.lang, "launcher_count", n=n))

    def refresh(self) -> None:
        """app.selected / sound_on 상태를 체크박스·버튼에 다시 반영."""
        sel = set(self.app.selected)
        for cid, card in self.cards.items():
            card.checkbox.blockSignals(True)
            card.checkbox.setChecked(cid in sel)
            card.checkbox.blockSignals(False)
            card._apply_style()
        if self.checked_ids():
            self.warning_label.hide()
        self.refresh_sound()
        self.update_count()

    # ------------------------------------------------------------- 이벤트
    def on_card_toggled(self) -> None:
        ids = self.checked_ids()
        self.app.selected = ids if ids else list(self.cards.keys())
        if ids:
            self.warning_label.hide()
            self.app.selected = ids
        self.app.save()
        self.update_count()

    def select_all(self) -> None:
        for card in self.cards.values():
            card.checkbox.blockSignals(True)
            card.checkbox.setChecked(True)
            card.checkbox.blockSignals(False)
            card._apply_style()
        self.on_card_toggled()

    def _on_lang_clicked(self) -> None:
        self.app.set_lang(LANG_EN if self.app.lang == LANG_KO else LANG_KO)

    def _on_sound_clicked(self) -> None:
        self.app.set_sound(not self.app.sound_on)

    def on_launch(self) -> bool:
        ids = self.checked_ids()
        if not ids:
            self.warning_label.setText(tr(self.app.lang, "launcher_warning_none"))
            self.warning_label.show()
            return False
        self.warning_label.hide()
        ok = self.app.launch_selection(ids)
        if ok:
            self.hide()
        return bool(ok)

    def closeEvent(self, event) -> None:
        if self.app.quitting:
            event.accept()
            return
        event.ignore()
        self.hide()
        if not self.app.pets:
            # 친구도 없고 런처도 닫으면 앱 종료
            self.app.quit()


# =========================================================================== #
# 4총사 통합 컨트롤러 (런처 + 친구 창들 + 상호작용 + 트레이 + 저장)
# =========================================================================== #
class FriendsApp:
    def __init__(
        self,
        store: Store,
        characters: list[CharacterSpec],
        force_lang: Optional[str] = None,
        rng: Optional[random.Random] = None,
        sfx_dir: Optional[Path] = None,
    ) -> None:
        self.store = store
        self.characters: list[CharacterSpec] = list(characters)
        self.char_map: dict[str, CharacterSpec] = {c.id: c for c in self.characters}
        self.char_order: list[str] = [c.id for c in self.characters]
        raw = store.load()
        self._raw: dict = raw if isinstance(raw, dict) else {}

        lang = self._raw.get("lang")
        if lang not in LANGS:
            lang = force_lang if force_lang in LANGS else detect_system_lang()
        self.lang: str = lang
        self.sound_on: bool = bool(self._raw.get("sound_on", True))
        self.friends_mode: bool = bool(self._raw.get("friends_mode", True))
        self.time_auto: bool = bool(self._raw.get("time_auto", True))
        self.follow: bool = bool(self._raw.get("follow", True))
        size = self._raw.get("size", "normal")
        self.size_key: str = size if size in SIZE_SCALES else "normal"
        try:
            self.raw_saved_at: float = float(self._raw.get("saved_at", time.time()))
        except Exception:
            self.raw_saved_at = time.time()
        self._night_slept_date: Optional[str] = self._raw.get("night_slept_date")

        # --- 선택된 친구: 저장된 선택 복원 + 새로 추가된 친구는 자동으로 켜 둔다 ---
        valid = set(self.char_map)
        saved_sel = self._raw.get("selected")
        known = self._raw.get("known")
        if isinstance(saved_sel, list) and saved_sel:
            sel = [cid for cid in saved_sel if cid in valid]
            if isinstance(known, list):
                for cid in self.char_order:
                    if cid not in known and cid not in sel:
                        sel.append(cid)
            ordered = [cid for cid in self.char_order if cid in sel]
            self.selected: list[str] = ordered if ordered else list(self.char_order)
        else:
            self.selected = list(self.char_order)
        raw_pets = self._raw.get("pets")
        self._raw_pets: dict = raw_pets if isinstance(raw_pets, dict) else {}
        self._inactive_states: dict[str, dict] = {}

        self.pets: dict[str, PetWindow] = {}
        self.launcher: Optional[LauncherWindow] = None
        self.tray: Optional[QSystemTrayIcon] = None
        self.tray_menu: Optional[QMenu] = None
        self.quitting = False
        self._greeted_once = False

        self.sfx = SoundPlayer(Path(sfx_dir) if sfx_dir is not None else resource_path("sfx"), enabled=self.sound_on)

        self._rng = rng or random.Random()
        now = time.monotonic()
        self._pending: list[tuple[float, Callable[[], None]]] = []
        self._dialog_until = 0.0
        self._dialog_token = 0
        self._next_check = 0.0
        self._next_meet_at = now + 8.0
        self._next_pout_at = 0.0
        self._next_approach_at = now + 10.0
        self._night_grace_until = now + 10.0
        self._gather: Optional[dict] = None
        self._last_dialog_idx: dict = {}
        self._last_dialog_pair: Optional[tuple[str, str]] = None
        self._last_dialog_kind: Optional[str] = None
        self._last_event: Optional[str] = None
        self._last_contagion: Optional[tuple[str, str, str]] = None

        self._frame_timer = QTimer()
        self._frame_timer.setInterval(33)  # 약 30fps
        self._frame_timer.timeout.connect(self._on_frame)
        self._tick_timer = QTimer()
        self._tick_timer.setInterval(TICK_MS)
        self._tick_timer.timeout.connect(self._on_tick)
        self._save_timer = QTimer()
        self._save_timer.setInterval(60_000)
        self._save_timer.timeout.connect(self.save)

    # ------------------------------------------------------------------ 시작/타이머
    def start_timers(self) -> None:
        self._frame_timer.start()
        self._tick_timer.start()
        self._save_timer.start()

    def stop_timers(self) -> None:
        self._frame_timer.stop()
        self._tick_timer.stop()
        self._save_timer.stop()

    def create_launcher(self) -> LauncherWindow:
        if self.launcher is None:
            self.launcher = LauncherWindow(self)
        return self.launcher

    def open_launcher(self) -> LauncherWindow:
        launcher = self.create_launcher()
        launcher.refresh()
        launcher.show()
        launcher.raise_()
        launcher.activateWindow()
        return launcher

    # ------------------------------------------------------------------ 활성 친구
    def active_ids(self) -> list[str]:
        return [cid for cid in self.char_order if cid in self.pets]

    def active_pets(self) -> list[PetWindow]:
        return [self.pets[cid] for cid in self.char_order if cid in self.pets]

    def first_pet(self) -> Optional[PetWindow]:
        active = self.active_pets()
        return active[0] if active else None

    def _is_active(self, pet: PetWindow) -> bool:
        return self.pets.get(pet.character) is pet

    def pet_state(self, cid: str) -> dict:
        if cid in self._inactive_states:
            return self._inactive_states[cid]
        d = self._raw_pets.get(cid)
        return d if isinstance(d, dict) else {}

    def play_sfx(self, name: str) -> bool:
        return self.sfx.play(name)

    # ------------------------------------------------------------------ 켜기/끄기
    def launch_selection(self, ids: list[str]) -> bool:
        """체크된 친구들만 남기고 - 새로 체크된 친구는 띄우고 - 해제된 친구는 닫는다."""
        wanted = set(ids)
        ordered = [cid for cid in self.char_order if cid in wanted and cid in self.char_map]
        if not ordered:
            return False

        # 해제된 친구 닫기 (상태는 기억해 둔다)
        for cid in list(self.pets.keys()):
            if cid not in ordered:
                pet = self.pets.pop(cid)
                try:
                    self._inactive_states[cid] = pet.state_dict()
                except Exception:
                    pass
                try:
                    pet.bubble.hide()
                    pet.bubble.close()
                    pet.hide()
                    pet.deleteLater()
                except Exception:
                    pass
        if not any(cid in ordered for cid in self.pets):
            self.cancel_gather()

        self.selected = list(ordered)
        total = len(ordered)
        newly: list[str] = []
        for i, cid in enumerate(ordered):
            if cid in self.pets:
                self.pets[cid].slot = i
                self.pets[cid].show()
                self.pets[cid].raise_()
            else:
                pet = PetWindow(self.char_map[cid], self, slot=i, total=total)
                self.pets[cid] = pet
                pet.show()
                pet.raise_()
                newly.append(cid)
        self.save()
        if self.launcher is not None:
            self.launcher.refresh()
        self._rebuild_tray_menu()

        # 새로 온 친구들에게 차례로 인사 (greet 효과음은 한 번만)
        if newly:
            self._greeted_once = False
            for k, cid in enumerate(newly):
                self.schedule(0.6 + 1.1 * k, lambda c=cid: self._greet_pet(c))
        return True

    def _greet_pet(self, cid: str) -> None:
        pet = self.pets.get(cid)
        if pet is None:
            return
        if not self._greeted_once:
            self.play_sfx("greet")
            self._greeted_once = True
        if pet.sleeping:
            pet.say(tr(self.lang, "greet_sleeping"), 2600)
        else:
            pet.say(pet.spec.greeting_for(self.lang), 3000)

    def toggle_friend(self, cid: str, on: Optional[bool] = None) -> bool:
        """트레이 메뉴에서 친구 한 명을 실시간으로 켜거나 끈다."""
        if cid not in self.char_map:
            return False
        if on is None:
            on = cid not in self.pets
        if on:
            new_ids = [c for c in self.char_order if c in self.pets or c == cid]
        else:
            new_ids = [c for c in self.char_order if c in self.pets and c != cid]
            if not new_ids:
                # 마지막 친구는 끄지 않고 런처를 띄워 다시 고르게 한다
                self.open_launcher()
                return False
        return self.launch_selection(new_ids)

    # ------------------------------------------------------------------ 저장/종료
    def save(self) -> None:
        pets_blob: dict = {}
        for cid, st in self._raw_pets.items():
            if cid in self.char_map and isinstance(st, dict):
                pets_blob[cid] = st
        for cid, st in self._inactive_states.items():
            if cid in self.char_map:
                pets_blob[cid] = st
        for cid, pet in self.pets.items():
            try:
                pets_blob[cid] = pet.state_dict()
            except Exception:
                pass
        data = {
            "version": VERSION,
            "lang": self.lang,
            "sound_on": self.sound_on,
            "friends_mode": self.friends_mode,
            "time_auto": self.time_auto,
            "follow": self.follow,
            "size": self.size_key,
            "night_slept_date": self._night_slept_date,
            "selected": list(self.selected) if self.selected else self.active_ids(),
            "known": list(self.char_order),
            "pets": pets_blob,
            "saved_at": time.time(),
        }
        self.store.save(data)

    def quit(self) -> None:
        self.quitting = True
        self.save()
        self.stop_timers()
        self.sfx.stop()
        if self.tray is not None:
            try:
                self.tray.hide()
            except Exception:
                pass
        for pet in list(self.pets.values()):
            try:
                pet.bubble.close()
                pet.close()
            except Exception:
                pass
        self.pets.clear()
        if self.launcher is not None:
            try:
                self.launcher.close()
            except Exception:
                pass
        app = QApplication.instance()
        if app is not None:
            app.quit()

    # ------------------------------------------------------------------ 설정
    def set_lang(self, lang: str) -> None:
        if lang not in LANGS or lang == self.lang:
            return
        self.lang = lang
        for p in self.pets.values():
            p._apply_language()
        if self.launcher is not None:
            self.launcher.retranslate()
        self._rebuild_tray_menu()
        first = self.first_pet()
        if first is not None:
            first.say(tr(lang, "lang_switched"), 2200)
        self.save()

    def set_sound(self, on: bool) -> None:
        on = bool(on)
        if on == self.sound_on:
            return
        self.sound_on = on
        self.sfx.enabled = on
        if not on:
            self.sfx.stop()
        if self.launcher is not None:
            self.launcher.refresh_sound()
        self._rebuild_tray_menu()
        if on:
            self.play_sfx("greet")
        first = self.first_pet()
        if first is not None:
            first.say(tr(self.lang, "sound_on_toast" if on else "sound_off_toast"), 2200)
        self.save()

    def set_friends_mode(self, on: bool) -> None:
        on = bool(on)
        if on == self.friends_mode:
            return
        self.friends_mode = on
        if not on:
            self.cancel_gather()
        first = self.first_pet()
        if first is not None:
            first.say(tr(self.lang, "friends_mode_on" if on else "friends_mode_off"), 2400)
        self.save()

    def set_time_auto(self, on: bool) -> None:
        on = bool(on)
        self.time_auto = on
        now = time.monotonic()
        for p in self.pets.values():
            p._next_auto_at = now + self._rng.uniform(20.0, 45.0) if on else float("inf")
        first = self.first_pet()
        if first is not None:
            first.say(tr(self.lang, "time_auto_on" if on else "time_auto_off"), 2200)
        self.save()

    def set_follow(self, on: bool) -> None:
        on = bool(on)
        if on == self.follow:
            return
        self.follow = on
        first = self.first_pet()
        if first is not None:
            first.say(tr(self.lang, "follow_on" if on else "follow_off"), 2400)
        self.save()

    def set_size(self, key: str) -> None:
        if key not in SIZE_SCALES or key == self.size_key:
            return
        self.cancel_gather()
        self.size_key = key
        for p in self.pets.values():
            w, h = p.width(), p.height()
            cx = p.x() + w / 2.0
            bottom = p.y() + h
            p._apply_size()
            nx = cx - p.width() / 2.0
            ny = bottom - p.height()
            nx, ny = p._clamp_to_screen(nx, ny)
            p.move(int(round(nx)), int(round(ny)))
        first = self.first_pet()
        if first is not None:
            label = tr(self.lang, f"size_{key}")
            first.say(tr(self.lang, "size_changed", label=label, px=first.draw_px), 1800)
        self.save()

    # ------------------------------------------------------------------ 예약 작업
    def schedule(self, delay: float, fn: Callable[[], None]) -> None:
        self._pending.append((time.monotonic() + max(0.0, delay), fn))

    def _process_pending(self, now: float) -> None:
        if not self._pending:
            return
        due = [fn for t, fn in self._pending if t <= now]
        if not due:
            return
        self._pending = [(t, fn) for t, fn in self._pending if t > now]
        for fn in due:
            try:
                fn()
            except Exception as e:  # 예약 콜백 하나가 앱을 멈추지 않게
                sys.stderr.write(f"[친구들] 예약 작업 오류: {e}\n")

    def flush_pending(self, seconds: float = 120.0) -> int:
        """테스트용: 예약된 콜백을 시간순으로 당겨 실행한다."""
        if not self._pending:
            return 0
        target = time.monotonic() + max(0.0, seconds)
        items = sorted(self._pending, key=lambda it: it[0])
        self._pending = []
        ran = 0
        for t, fn in items:
            if t <= target:
                try:
                    fn()
                    ran += 1
                except Exception as e:
                    sys.stderr.write(f"[친구들] 예약 작업 오류: {e}\n")
            else:
                self._pending.append((t, fn))
        return ran

    # ------------------------------------------------------------------ 프레임 루프
    def _on_frame(self) -> None:
        now = time.monotonic()
        self._process_pending(now)
        for pet in list(self.pets.values()):
            pet._on_frame(now)
        self._friend_clock(now)

    def _friend_clock(self, now: Optional[float] = None, force: bool = False) -> None:
        now = time.monotonic() if now is None else now
        if not force and now < self._next_check:
            return
        self._next_check = now + 0.12
        self._advance_gather(now)
        actives = self.active_pets()
        if len(actives) < 2 or not self.friends_mode:
            return
        self._maybe_together_sleep_at_night(now)
        self._maybe_group_pout(now)
        self._maybe_meet_talk(now)
        self._maybe_approach(now)

    def _on_tick(self) -> None:
        for pet in self.active_pets():
            pet._on_tick()
        self.save()

    # ------------------------------------------------------------------ 친구들 대화
    def _dialog_context(self, a: PetWindow, b: PetWindow, lang: str) -> dict:
        sa, sb = a.spec, b.spec
        return {
            "a": sa.voc_for(lang), "b": sb.voc_for(lang),
            "name_a": sa.name_for(lang), "name_b": sb.name_for(lang),
            "species_a": sa.species_for(lang), "species_b": sb.species_for(lang),
            "feed_a": sa.feed_for(lang), "feed_b": sb.feed_for(lang),
            "ea": sa.feed_emoji, "eb": sb.feed_emoji,
            "emoji_a": sa.emoji, "emoji_b": sb.emoji,
        }

    def _pick_index(self, key, n: int) -> int:
        if n <= 1:
            return 0
        last = self._last_dialog_idx.get(key, -1)
        idx = self._rng.randrange(n)
        if idx == last:
            idx = (idx + 1) % n
        self._last_dialog_idx[key] = idx
        return idx

    def _choose_dialog(self, a: PetWindow, b: PetWindow, kind: str) -> tuple[PetWindow, PetWindow, str, str]:
        lang = self.lang
        # 1) 단짝 전용 대화가 있으면 그것을 (양쪽 순서 모두 확인)
        for (first, second) in ((a, b), (b, a)):
            table = PAIR_DIALOGS.get((first.character, second.character))
            if table and kind in table and lang in table[kind]:
                pairs = table[kind][lang]
                idx = self._pick_index(("pair", first.character, second.character, kind), len(pairs))
                line1, line2 = pairs[idx]
                return first, second, line1, line2
        # 2) 공용 템플릿
        tpls = DIALOG_TEMPLATES.get(kind, DIALOG_TEMPLATES["meet"])[lang]
        idx = self._pick_index(("tpl", a.character, b.character, kind), len(tpls))
        t1, t2 = tpls[idx]
        ctx = self._dialog_context(a, b, lang)
        return a, b, t1.format(**ctx), t2.format(**ctx)

    def _dialog_between(self, a: PetWindow, b: PetWindow, kind: str, now: float) -> tuple[str, str]:
        """두 친구가 마주 보고 번갈아 한마디씩 한다 (첫 친구 → 1.6초 뒤 대답)."""
        first, second, line1, line2 = self._choose_dialog(a, b, kind)
        a.face_toward(b)
        b.face_toward(a)
        a.follow_pause_until = max(a.follow_pause_until, now + 4.0)
        b.follow_pause_until = max(b.follow_pause_until, now + 4.0)
        first.say(line1, 2600)
        self._dialog_token += 1
        token = self._dialog_token

        def _reply() -> None:
            if token != self._dialog_token:
                return
            if not self._is_active(first) or not self._is_active(second):
                return
            first.bubble.hide()
            second.say(line2, 2600)

        self.schedule(FRIEND_DIALOG_GAP, _reply)
        self._dialog_until = max(self._dialog_until, now + 3.6)
        self._last_dialog_pair = (line1, line2)
        self._last_dialog_kind = kind
        return line1, line2

    def _dialog_busy(self, now: float) -> bool:
        return now < self._dialog_until

    def _eligible_pair(self, actives: list[PetWindow], *, need_no_target: bool = False) -> Optional[tuple[PetWindow, PetWindow, float]]:
        """대화/접근 가능한(자는 중·드래그 중·동작 중이 아닌) 가장 가까운 두 친구."""
        best: Optional[tuple[PetWindow, PetWindow, float]] = None
        for i in range(len(actives)):
            p = actives[i]
            if p.sleeping or p.dragging or p.action_name is not None:
                continue
            if need_no_target and p._target is not None:
                continue
            for j in range(i + 1, len(actives)):
                q = actives[j]
                if q.sleeping or q.dragging or q.action_name is not None:
                    continue
                if need_no_target and q._target is not None:
                    continue
                d = p.distance_to(q)
                if best is None or d < best[2]:
                    best = (p, q, d)
        return best

    # ------------------------------------------------------------------ 1. 만나면 말 걸기
    def _maybe_meet_talk(self, now: float) -> bool:
        if self._gather or now < self._next_meet_at or now < self._dialog_until:
            return False
        found = self._eligible_pair(self.active_pets())
        if found is None:
            return False
        a, b, d = found
        if d >= FRIEND_MEET_DISTANCE:
            return False
        return self._start_meet_talk(a, b, now)

    def _start_meet_talk(self, a: PetWindow, b: PetWindow, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        a._target = None
        b._target = None
        self._dialog_between(a, b, "meet", now)
        for p in (a, b):
            p.stats.joy = clamp(p.stats.joy + 3.0, 0.0, 100.0)
            p.stats.intimacy = clamp(p.stats.intimacy + 1.0, 0.0, 100.0)
        self._next_meet_at = now + self._rng.uniform(*FRIEND_MEET_COOLDOWN)
        self.play_sfx("greet")
        self._last_event = "meet_talk"
        self.save()
        return True

    # ------------------------------------------------------------------ 2. 놀이·춤·가슴 퉁퉁·차·열일 전염
    def on_pet_action(self, pet: PetWindow, action: str, source: str = "menu") -> None:
        if not self.friends_mode or action not in ("play",) + HAPPY_POSES + ("tea", "work"):
            return
        others = [p for p in self.active_pets() if p is not pet]
        for idx, other in enumerate(others):
            if other.sleeping or other.dragging:
                continue
            resolved = other.spec.resolve_pose(action)
            if other.action_name == resolved or other.action_name == "eat":
                continue
            if source == "auto":
                chance = FRIEND_AUTO_CHANCE
            elif action in ("play",) + HAPPY_POSES:
                chance = 1.0
            else:  # tea / work — 가끔 따라서
                chance = FRIEND_TEA_WORK_CHANCE
            if chance < 1.0 and self._rng.random() >= chance:
                continue
            if chance >= 1.0:
                delay = 1.2 + FRIEND_CONTAGION_STEP * idx
            else:
                delay = self._rng.uniform(*FRIEND_CONTAGION_DELAY) + 0.25 * idx

            def _join(target=other, act=action, src=source) -> None:
                if not self.friends_mode:
                    return
                if not self._is_active(target):
                    return
                if target.sleeping or target.dragging:
                    return
                if target.join_action(act):
                    self._last_event = f"join_{act}"
                    self._last_contagion = (target.character, act, src)

            self.schedule(delay, _join)

    # ------------------------------------------------------------------ 3. 다 같이 (간식·놀기·신나게·열일)
    def _active_for_group(self) -> list[PetWindow]:
        return [p for p in self.active_pets() if not p.dragging]

    def _group_prepare(self, pets: list[PetWindow], now: float) -> None:
        for p in pets:
            if p.sleeping:
                p._set_sleep(False, silent=True)
            p.action_name = None
            p._target = None
            p._last_interaction = now

    def _group_start_staggered(self, pets: list[PetWindow], pose_fn, delay_step: float) -> None:
        for i, p in enumerate(pets):
            pose = pose_fn(p)
            dur = POSE_DURATIONS.get(pose, 5.0)
            if i == 0:
                p._start_action(pose, dur)
            else:
                def _go(target=p, pose=pose, dur=dur) -> None:
                    if self._is_active(target) and not target.dragging:
                        target._start_action(pose, dur)
                self.schedule(delay_step * i, _go)

    def group_snack(self) -> bool:
        pets = self._active_for_group()
        if not pets:
            return False
        now = time.monotonic()
        self.cancel_gather()
        if len(pets) >= 2:
            self._dialog_between(pets[0], pets[1], "snack", now)
        self._group_prepare(pets, now)
        for p in pets:
            p.stats.fullness = clamp(p.stats.fullness + 22.0, 0.0, 100.0)
            p.stats.joy = clamp(p.stats.joy + 6.0, 0.0, 100.0)
            p.stats.intimacy = clamp(p.stats.intimacy + 1.0, 0.0, 100.0)
        self._group_start_staggered(pets, lambda p: "eat", 0.45)
        self._last_event = "group_snack"
        self.save()
        return True

    def group_play(self) -> bool:
        pets = self._active_for_group()
        if not pets:
            return False
        now = time.monotonic()
        self.cancel_gather()
        if len(pets) >= 2:
            self._dialog_between(pets[0], pets[1], "play", now)
        self._group_prepare(pets, now)
        for p in pets:
            p.stats.joy = clamp(p.stats.joy + 10.0, 0.0, 100.0)
            p.stats.energy = clamp(p.stats.energy - 4.0, 0.0, 100.0)
        self._group_start_staggered(pets, lambda p: "play", 0.35)
        self._last_event = "group_play"
        self.save()
        return True

    def group_special(self) -> bool:
        """다 같이 신나게! — 고도리는 가슴 퉁-퉁, 나머지는 춤춤."""
        pets = self._active_for_group()
        if not pets:
            return False
        now = time.monotonic()
        self.cancel_gather()
        any_thump = any(p.spec.special_pose() == "chest_thump" for p in pets)
        if len(pets) >= 2:
            self._dialog_between(pets[0], pets[1], "chest_thump" if any_thump else "dance", now)
        self._group_prepare(pets, now)
        for p in pets:
            if p.spec.special_pose() in HAPPY_POSES:
                p.stats.joy = clamp(p.stats.joy + 6.0, 0.0, 100.0)
        self._group_start_staggered(pets, lambda p: p.spec.special_pose(), 0.4)
        self._last_event = "group_special"
        self.save()
        return True

    def group_work(self) -> bool:
        pets = self._active_for_group()
        if not pets:
            return False
        now = time.monotonic()
        self.cancel_gather()
        if len(pets) >= 2:
            self._dialog_between(pets[0], pets[1], "work", now)
        self._group_prepare(pets, now)
        self._group_start_staggered(pets, lambda p: "work", 0.3)
        self._last_event = "group_work"
        self.save()
        return True

    # ------------------------------------------------------------------ 4. 나란히 자기
    def start_sleep_together(self, manual: bool = True, now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        pets = self.active_pets()
        if not pets:
            return False
        if any(p.dragging for p in pets):
            return False
        if len(pets) == 1:
            p = pets[0]
            p.action_name = None
            p._target = None
            p._set_sleep(True, silent=not manual)
            self._last_event = "sleep_together"
            self.save()
            return True
        ordered = sorted(pets, key=lambda p: p.center_x())
        w, h = ordered[0].width(), ordered[0].height()
        cx = sum(p.body_center().x() for p in ordered) / len(ordered)
        bottom = sum(p.bottom_y() for p in ordered) / len(ordered)
        geo = ordered[0]._screen_geo_for(cx, bottom)
        gap = ordered[0].draw_px * FRIEND_GATHER_GAP_RATIO
        if gap * (len(ordered) - 1) + w > geo.width() - 8:
            gap = max(ordered[0].draw_px * 0.75, (geo.width() - 8 - w) / max(1, len(ordered) - 1))
        span = gap * (len(ordered) - 1)
        half = span / 2.0 + w / 2.0
        cx = clamp(cx, geo.left() + half, geo.right() + 1 - half)
        bottom = clamp(bottom, geo.top() + h, geo.bottom() + 1)
        ty = bottom - h
        left_body = cx - span / 2.0
        for i, p in enumerate(ordered):
            tx = left_body + i * gap - w / 2.0
            p.action_name = None
            p._target = (tx, ty)
            p._target_until = now + FRIEND_GATHER_TIMEOUT
            p.follow_pause_until = now + FRIEND_GATHER_TIMEOUT + 1.0
        self._gather = {"until": now + FRIEND_GATHER_TIMEOUT, "manual": manual,
                        "ids": [p.character for p in ordered]}
        self._next_meet_at = now + 8.0
        self._last_event = "gather_sleep"
        return True

    def cancel_gather(self) -> None:
        if not self._gather:
            return
        self._gather = None
        for p in self.pets.values():
            p._target = None

    def _advance_gather(self, now: float) -> None:
        g = self._gather
        if not g:
            return
        pets = [self.pets[cid] for cid in g.get("ids", []) if cid in self.pets]
        if not pets:
            self._gather = None
            return
        arrived = all(p._target is None for p in pets)
        if not arrived and now < g["until"]:
            return
        self._gather = None
        for p in pets:
            p._target = None
            p._set_sleep(True, silent=True)
        ordered = sorted(pets, key=lambda p: p.center_x())
        for i, p in enumerate(ordered):
            other = ordered[-1] if i == 0 else ordered[0]
            if other is not p:
                p.face_toward(other)
        if len(ordered) >= 2:
            self._dialog_between(ordered[0], ordered[1], "sleep", now)
        self._last_event = "sleep_together"
        self.save()

    def group_wake(self) -> bool:
        pets = self.active_pets()
        if not pets:
            return False
        now = time.monotonic()
        self._gather = None
        for p in pets:
            p._target = None
            p._set_sleep(False, silent=True)
            p._last_interaction = now
        if len(pets) >= 2:
            self._dialog_between(pets[0], pets[1], "wake", now)
        self.play_sfx("greet")
        self._last_event = "group_wake"
        self.save()
        return True

    def _maybe_together_sleep_at_night(self, now: float, hour: Optional[int] = None) -> bool:
        """밤이 되면(time_auto ON) 친구들이 다 같이 모여 나란히 잠자리에 든다 — 하룻밤에 한 번."""
        if not self.time_auto:
            return False
        if hour is None and now < self._night_grace_until:
            return False  # 앱을 막 켰을 때는 먼저 인사부터
        h = datetime.now().hour if hour is None else hour
        if not is_night_hour(h):
            return False
        today = datetime.now().strftime("%Y-%m-%d")
        if self._night_slept_date == today:
            return False
        actives = self.active_pets()
        if len(actives) < 2:
            return False
        if self._gather or now < self._dialog_until:
            return False
        if any(p.dragging or p.action_name is not None for p in actives):
            return False
        if all(p.sleeping for p in actives):
            self._night_slept_date = today
            return False
        self._night_slept_date = today
        return self.start_sleep_together(manual=False, now=now)

    # ------------------------------------------------------------------ 5. 마주 보고 삐짐
    def _maybe_group_pout(self, now: float) -> bool:
        if self._gather or now < self._next_pout_at or now < self._dialog_until:
            return False
        needy = [p for p in self.active_pets()
                 if not p.sleeping and not p.dragging and p.action_name is None and p.needs_comfort()]
        if len(needy) < 2:
            return False
        return self._start_group_pout(needy, now)

    def _start_group_pout(self, needy: list[PetWindow], now: Optional[float] = None) -> bool:
        now = time.monotonic() if now is None else now
        self._dialog_between(needy[0], needy[1], "pout", now)
        for p in needy:
            p._start_action("pout", POSE_DURATIONS["pout"])
        self._next_pout_at = now + FRIEND_POUT_COOLDOWN
        self._last_event = "group_pout"
        return True

    # ------------------------------------------------------------------ 살금살금 만나기
    def _maybe_approach(self, now: float) -> bool:
        if self._gather or now < self._next_approach_at or now < self._dialog_until:
            return False
        actives = self.active_pets()
        found = self._eligible_pair(actives, need_no_target=True)
        if found is None:
            return False
        a, b, d = found
        if d < FRIEND_MEET_DISTANCE or d > FRIEND_APPROACH_RANGE:
            return False
        self._start_approach(a, b, now)
        return True

    def _start_approach(self, a: PetWindow, b: PetWindow, now: Optional[float] = None) -> None:
        now = time.monotonic() if now is None else now
        if a.center_x() > b.center_x():
            a, b = b, a
        w, h = a.width(), a.height()
        target_gap = min(FRIEND_MEET_DISTANCE - 40.0, max(120.0, a.distance_to(b) * 0.45))
        cx = (a.body_center().x() + b.body_center().x()) / 2.0
        bottom = (a.bottom_y() + b.bottom_y()) / 2.0
        geo = a._screen_geo_for(cx, bottom)
        half = target_gap / 2.0 + w / 2.0
        cx = clamp(cx, geo.left() + half, geo.right() + 1 - half)
        bottom = clamp(bottom, geo.top() + h, geo.bottom() + 1)
        ty = bottom - h
        ax = cx - target_gap / 2.0 - w / 2.0
        bx = cx + target_gap / 2.0 - w / 2.0
        for p, tx in ((a, ax), (b, bx)):
            p._target = (tx, ty)
            p._target_until = now + FRIEND_APPROACH_TIMEOUT
            p.follow_pause_until = now + FRIEND_APPROACH_TIMEOUT + 0.5
        self._next_approach_at = now + self._rng.uniform(*FRIEND_APPROACH_COOLDOWN)
        self._last_event = "approach"

    # ------------------------------------------------------------------ 우클릭 메뉴
    def build_pet_menu(self, parent=None) -> QMenu:
        lang = self.lang
        menu = QMenu(parent)
        menu.setFont(ui_font(10))
        menu.setStyleSheet(MENU_QSS)
        actives = self.active_pets()

        # 친구별 개별 메뉴 (9동작: idle + 아래 8개)
        for pet in actives:
            spec = pet.spec
            sub = menu.addMenu(f"{spec.emoji} {spec.name_for(lang)}")
            sub.setFont(ui_font(10))
            a = sub.addAction(tr(lang, "menu_status"))
            a.setData(f"status:{spec.id}")
            a.triggered.connect(lambda _=False, p=pet: p.show_status())
            a = sub.addAction(spec_text(lang, spec, "menu_feed"))
            a.setData(f"action:{spec.id}:feed")
            a.triggered.connect(lambda _=False, p=pet: p.feed())
            a = sub.addAction(tr(lang, "menu_play"))
            a.setData(f"action:{spec.id}:play")
            a.triggered.connect(lambda _=False, p=pet: p.play())
            a = sub.addAction(tr(lang, "menu_yawn"))
            a.setData(f"action:{spec.id}:yawn")
            a.triggered.connect(lambda _=False, p=pet: p.do_yawn())
            a = sub.addAction(tr(lang, "menu_tea"))
            a.setData(f"action:{spec.id}:tea")
            a.triggered.connect(lambda _=False, p=pet: p.do_tea())
            a = sub.addAction(tr(lang, "menu_pout"))
            a.setData(f"action:{spec.id}:pout")
            a.triggered.connect(lambda _=False, p=pet: p.do_pout())
            a = sub.addAction(spec.special_label_for(lang))
            a.setData(f"action:{spec.id}:special")
            a.triggered.connect(lambda _=False, p=pet: p.do_special())
            a = sub.addAction(spec.work_label_for(lang) or tr(lang, "menu_work"))
            a.setData(f"action:{spec.id}:work")
            a.triggered.connect(lambda _=False, p=pet: p.do_work())
            a = sub.addAction(tr(lang, "menu_wake" if pet.sleeping else "menu_sleep"))
            a.setData(f"action:{spec.id}:sleep")
            a.triggered.connect(lambda _=False, p=pet: p.toggle_sleep())

        menu.addSeparator()

        # 다 같이 (2명 이상일 때)
        if len(actives) >= 2:
            gsub = menu.addMenu(tr(lang, "menu_group"))
            gsub.setFont(ui_font(10))
            for key, label_key, fn in (
                ("snack", "menu_group_snack", self.group_snack),
                ("play", "menu_group_play", self.group_play),
                ("special", "menu_group_special", self.group_special),
                ("work", "menu_group_work", self.group_work),
                ("sleep", "menu_group_sleep", lambda: self.start_sleep_together(manual=True)),
                ("wake", "menu_group_wake", self.group_wake),
            ):
                a = gsub.addAction(tr(lang, label_key))
                a.setData(f"group:{key}")
                a.triggered.connect(lambda _=False, f=fn: f())

        # 설정
        a = menu.addAction(tr(lang, "menu_friends_mode"))
        a.setData("friends_mode")
        a.setCheckable(True)
        a.setChecked(self.friends_mode)
        a.toggled.connect(self.set_friends_mode)

        a = menu.addAction(tr(lang, "menu_time_auto"))
        a.setData("time_auto")
        a.setCheckable(True)
        a.setChecked(self.time_auto)
        a.toggled.connect(self.set_time_auto)

        a = menu.addAction(tr(lang, "menu_follow"))
        a.setData("follow")
        a.setCheckable(True)
        a.setChecked(self.follow)
        a.toggled.connect(self.set_follow)

        a = menu.addAction(tr(lang, "menu_sound_on" if self.sound_on else "menu_sound_off"))
        a.setData("sound")
        a.setCheckable(True)
        a.setChecked(self.sound_on)
        a.toggled.connect(self.set_sound)

        sub = menu.addMenu(tr(lang, "menu_size"))
        sub.setFont(ui_font(10))
        group = QActionGroup(menu)
        group.setExclusive(True)
        for key in SIZE_KEYS:
            a = sub.addAction(f"{tr(lang, f'size_{key}')} ({int(round(BASE_PX * SIZE_SCALES[key]))}px)")
            a.setData(f"size:{key}")
            a.setCheckable(True)
            a.setChecked(self.size_key == key)
            group.addAction(a)
            a.triggered.connect(lambda _checked=False, k=key: self.set_size(k))

        sub_lang = menu.addMenu(tr(lang, "menu_language"))
        sub_lang.setFont(ui_font(10))
        group_lang = QActionGroup(menu)
        group_lang.setExclusive(True)
        for code in LANGS:
            a = sub_lang.addAction(tr(lang, f"lang_{code}_option"))
            a.setData(f"lang:{code}")
            a.setCheckable(True)
            a.setChecked(lang == code)
            group_lang.addAction(a)
            a.triggered.connect(lambda _checked=False, c=code: self.set_lang(c))

        menu.addSeparator()
        a = menu.addAction(tr(lang, "menu_open_launcher"))
        a.setData("open_launcher")
        a.triggered.connect(lambda _=False: self.open_launcher())
        a = menu.addAction(tr(lang, "menu_about"))
        a.setData("about")
        a.triggered.connect(lambda _=False: self.show_about())
        a = menu.addAction(tr(lang, "menu_quit"))
        a.setData("quit")
        a.triggered.connect(lambda _=False: self.quit())
        return menu

    # ------------------------------------------------------------------ 트레이
    def build_tray_menu(self, parent=None) -> QMenu:
        lang = self.lang
        menu = QMenu(parent)
        menu.setFont(ui_font(10))
        menu.setStyleSheet(MENU_QSS)
        a = menu.addAction(tr(lang, "tray_open_launcher"))
        a.setData("open_launcher")
        a.triggered.connect(lambda _=False: self.open_launcher())
        menu.addSeparator()

        sub = menu.addMenu(tr(lang, "tray_friends"))
        sub.setFont(ui_font(10))
        for cid in self.char_order:
            spec = self.char_map[cid]
            a = sub.addAction(f"{spec.emoji} {spec.name_for(lang)} · {spec.species_for(lang)}")
            a.setData(f"friend:{cid}")
            a.setCheckable(True)
            a.setChecked(cid in self.pets)
            a.triggered.connect(lambda checked=False, c=cid: self.toggle_friend(c, checked))

        a = menu.addAction(tr(lang, "menu_sound_on" if self.sound_on else "menu_sound_off"))
        a.setData("sound")
        a.setCheckable(True)
        a.setChecked(self.sound_on)
        a.toggled.connect(self.set_sound)

        sub_l = menu.addMenu(tr(lang, "menu_language"))
        sub_l.setFont(ui_font(10))
        grp = QActionGroup(menu)
        grp.setExclusive(True)
        for code in LANGS:
            a = sub_l.addAction(tr(lang, f"lang_{code}_option"))
            a.setData(f"lang:{code}")
            a.setCheckable(True)
            a.setChecked(lang == code)
            grp.addAction(a)
            a.triggered.connect(lambda _checked=False, c=code: self.set_lang(c))

        menu.addSeparator()
        a = menu.addAction(tr(lang, "tray_quit"))
        a.setData("quit")
        a.triggered.connect(lambda _=False: self.quit())
        return menu

    def setup_tray(self) -> bool:
        """시스템 트레이 아이콘 준비. 트레이가 없는 환경(오프스크린 등)에서는 False."""
        try:
            if not QSystemTrayIcon.isSystemTrayAvailable():
                return False
        except Exception:
            return False
        if self.tray is not None:
            return True
        # FriendsApp은 QObject가 아니므로 Qt 부모로 self를 넘기면 TypeError가 난다.
        # QSystemTrayIcon의 부모는 QObject(QApplication), QMenu의 부모는 QWidget 또는 None이어야 한다.
        self.tray = QSystemTrayIcon(load_app_icon(), QApplication.instance())
        self.tray.setToolTip(tr(self.lang, "tray_tooltip"))
        self.tray_menu = self.build_tray_menu(None)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()
        return True

    def _rebuild_tray_menu(self) -> None:
        if self.tray is None or self.tray_menu is None:
            return
        old = self.tray_menu
        self.tray_menu = self.build_tray_menu(None)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.setToolTip(tr(self.lang, "tray_tooltip"))
        try:
            old.deleteLater()
        except Exception:
            pass

    def _on_tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.open_launcher()

    # ------------------------------------------------------------------ 소개
    def show_about(self) -> None:
        lang = self.lang
        names = " · ".join(
            f"{p.spec.name_for(lang)} ({p.spec.species_for(lang)})" for p in self.active_pets()
        ) or " — "
        box = QMessageBox()
        box.setWindowTitle(f"{tr(lang, 'app_title')} v{VERSION}")
        box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        icon = load_app_icon()
        if not icon.isNull():
            box.setIconPixmap(icon.pixmap(96, 96))
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(tr(lang, "about_html", version=VERSION, path=self.store.path, chars=names))
        box.exec()


# =========================================================================== #
# 진입점
# =========================================================================== #
def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if "--version" in argv:
        print(f"{APP_TITLE_EN} v{VERSION}")
        return 0
    autostart = "--autostart" in argv

    if os.name == "nt":  # Windows 작업 표시줄에서 앱 아이콘으로 묶이도록
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass

    app = QApplication(argv)
    app.setApplicationName(APP_ID)
    load_ui_fonts()
    store = Store(app_data_dir() / "friends_state.json")
    chars = discover_characters(resource_path("characters"))
    app.setApplicationDisplayName(tr(detect_system_lang(), "app_title"))
    if not chars:
        QMessageBox.critical(
            None, APP_TITLE_EN,
            "characters 폴더에서 캐릭터를 찾지 못했어요.\nNo characters found in the 'characters' folder.",
        )
        return 1

    app.setQuitOnLastWindowClosed(False)
    icon = load_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    friends = FriendsApp(store, chars)
    friends.setup_tray()
    friends.start_timers()
    launcher = friends.create_launcher()
    launcher.show()
    if autostart and friends.selected:
        friends.launch_selection(list(friends.selected))
        launcher.hide()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
