# 🦦🐼🦍🦊🌰☁️ 무달 & 친구들 PC 펫 (Mudal & Friends Desktop Pet) v1.1.0

아기수달 **무달이**, 레서판다 **보리**, 덩치 큰 아기고릴라 **고도리**, 아기 사막여우 **모래**,
아기 천산갑 **가비**, 아기 알파카 **몽글** — 여섯 친구가 **한 프로그램**에서 함께 사는 Windows 데스크톱 펫입니다. **100% 무료**예요.

![무달 & 친구들 PC 펫 커버](preview_4friends_cover.png)

> **Python 없이 바로 실행 — 미리 빌드된 `.exe` 내려받기**
> 👉 https://github.com/jeongwonchoe279-boop/mudal-friends-desktop-pet/releases/download/v1.1.0/MudalFriendsPet.exe
> 파일 하나만 더블클릭하면 끝! (Windows 10/11 64비트 · 설치 불필요 · Python 불필요 · 100% 무료)
> 처음에 "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누르세요.

**6총사 통합 선택형 v1.1.0 핵심**
- **v1.1.0 새 친구** — 5호 **가비**(아기 천산갑 · 특기 🌀 돌돌 말리기 `curl_ball`)와 6호 **몽글**(아기 알파카 · 특기 ☁️ 구름 털 흔들기 `fluff_shake`)이 합류! 6총사 × 9동작 = **54포즈**, 합성 효과음 **12종**. (v1.0.1 트레이 수정은 그대로 유지)
- **v1.0.1 수정** — 시스템 트레이 초기화 때 잘못된 부모 인자가 넘어가 실행 직후 멈추던 오류를 고쳤어요. (트레이 메뉴·언어 전환·소리 토글도 다시 점검)
- **체크박스 런처** — 6총사 중 원하는 친구만 체크해서 **1~6명 아무 조합**으로 띄웁니다.
  조합별 파일을 따로 만들지 않아 파일이 늘어나지 않아요.
- **확장 가능한 폴더 구조** — `characters/{id}/manifest.json` + 9장의 투명 PNG만 넣으면
  새 친구가 런처와 펫에 **자동으로** 나타납니다. (다음 날의 새 캐릭터도 그대로 추가!)
- **귀여운 합성 효과음 12종 + 소리 켜기/끄기** — 외부 음원 없이 `sfx/*.wav`를 파이썬으로 직접 합성.
  동작마다 다른 소리가 나고, 고도리의 **가슴 퉁-퉁!** 북소리(`chest_thump.wav`), 가비의 **돌돌 말리기**(`curl_ball.wav`), 몽글의 **구름 털 흔들기**(`fluff_shake.wav`)가 들어 있어요.
- **한국어 / English 자동 감지 · 즉시 전환** — OS 표시 언어로 시작하고, 런처·트레이·메뉴·말풍선이 한 번에 바뀝니다.
- **친구들 상호작용** — 2명 이상이면 누구와 누구든: 만나면 대화, 놀이·춤·특기(가슴 퉁퉁·돌돌 말리기·구름 털 흔들기) 전염,
  함께 차·열일, 다 같이 간식, 나란히 낮잠, 마주 보고 삐짐.
- **시간대 자동 행동** — 아침 하품·기지개, 낮 차·열일, 저녁 놀기·춤·특기, 늦은 밤 잠.
- **시스템 트레이** — 런처 열기, 친구별 실시간 켜기/끄기, 소리·언어 토글, 종료.

---

## 0. 한눈에 보기

| | 내용 |
|---|---|
| 캐릭터 | 무달이(아기수달) · 보리(레서판다) · 고도리(덩치 큰 아기고릴라) · 모래(아기 사막여우) · 가비(아기 천산갑) · 몽글(아기 알파카) — 6총사 |
| 포즈 | 캐릭터마다 9동작 (`idle` + 먹기·놀기·하품·차·삐짐·특기·열일·잠) = **54포즈** |
| 고도리 특기 | **가슴 퉁-퉁!** (`chest_thump`) — 북소리 효과음 + 통통 튀는 전용 애니메이션 |
| 모래 특기 | **신나는 춤** (`dance`) |
| 가비 특기 | **돌돌 말리기** (`curl_ball`) — 빙글빙글 굴러 공처럼 말리는 전용 애니메이션 + 효과음 |
| 몽글 특기 | **구름 털 흔들기** (`fluff_shake`) — 구름 털이 몽글몽글 부풀며 흔들리는 전용 애니메이션 + 효과음 |
| 열일하기 자리 | 무달·보리·고도리·모래는 `work` 포즈 · 가비·몽글은 `work_action: dance` (🎶 덩실덩실 / 흔들흔들 춤추기) |
| 조합 | 체크박스로 1~6명 아무 조합 (조합별 파일 없음) |
| 효과음 | `chest_thump·curl_ball·fluff_shake·eat·play·sleep·yawn·tea·pout·dance·work·greet` 12종 (직접 합성 WAV) |
| 언어 | 한국어 / English (자동 감지 + 즉시 전환) |
| 비용 | **100% 무료** |
| 실행 환경 | Windows 10 / 11 (Python 3.10~3.12 64비트 또는 `MudalFriendsPet.exe`) |
| 상태 파일 | `%APPDATA%\MudalFriendsPet\friends_state.json` |
| 입장/이용 | 개인·비상업적 자유 이용 (자세한 내용은 `LICENSE.txt`) |

---

## 1-A. 가장 쉬운 방법 — 미리 빌드된 `MudalFriendsPet.exe`

1. 이 저장소의 [Releases v1.1.0](https://github.com/jeongwonchoe279-boop/mudal-friends-desktop-pet/releases/tag/v1.1.0)에서 `MudalFriendsPet.exe`를 내려받습니다.
2. 파일을 더블클릭합니다. (첫 실행은 5~15초 걸릴 수 있어요)
3. 런처에서 친구를 체크하고 `시작하기`를 누르면 끝! Python은 전혀 필요 없어요.

> 파란 창 "Windows의 PC 보호"(SmartScreen)가 보이면 → **추가 정보** → **실행**을 누르세요.
> 새 개인 개발자 프로그램이라 서명 비용을 들이지 않아 나오는 안내이며, 바이러스가 아닙니다.

---

## 1. 바로 실행하기 (Python이 설치된 Windows)

1. 이 폴더를 원하는 위치에 압축을 풉니다.
2. **`run_friends.bat`** 을 더블클릭합니다.
   - 처음 실행하면 PyQt6를 자동으로 설치한 뒤(인터넷 필요, 1~2분) **런처 창**이 열려요.
3. 런처에서 함께할 친구를 **체크박스로 고르고** (기본값: 6명 모두 체크) **`시작하기`** 를 누릅니다.
   - 체크한 친구만 바탕화면 오른쪽 아래에 나란히 나타나고, 차례로 인사해요.
   - 6명을 다 켜면 화면 너비에 맞춰 한 줄 또는 여러 줄로 자리를 잡습니다. (자동 배치)

> 준비물: **Python 3.10 ~ 3.12 (64비트)** — https://www.python.org/downloads/ 에서 설치하며
> **"Add python.exe to PATH"** 를 꼭 체크하세요.
> 명령줄을 좋아하신다면: `pip install -r requirements.txt` 후 `python friends_pet.py`
>
> `python friends_pet.py --autostart` 로 실행하면 런처를 건너뛰고
> 저장된 선택 그대로 바로 친구들을 띄웁니다.

---

## 2. 런처 사용법 — 원하는 친구만 골라 띄우기

`python friends_pet.py` 를 실행하면 포근한 크림 테마의 **런처 창**이 열립니다.

- **친구 카드 6장** — 각 카드에 동그란 아바타 · 체크박스 · 이름 · 종족 · 특기 힌트가 보여요.
  카드 아무 곳이나 클릭해도 체크/해제됩니다.
- **`모두 선택 / Select All`** — 6명을 한 번에 체크합니다.
- **`시작하기 / Launch Friends`** — 체크한 친구만 바탕화면에 띄우고 런처를 숨깁니다.
  - 이미 떠 있는 친구는 유지하고, **새로 체크한 친구는 추가**, **해제한 친구는 닫습니다.** (상태는 기억)
  - 아무도 체크하지 않고 누르면 "친구를 한 명 이상 선택해 주세요!" 안내가 나와요.
- **`KO / EN`** — 런처·메뉴·말풍선 언어를 바로 바꿉니다.
- **`🔊 소리 켜짐 / 🔇 소리 꺼짐`** — 효과음을 켜거나 끕니다.
- **마지막 선택은 자동 저장** — 런처에서 체크한 조합은 `friends_state.json` 에 저장되어
  다음에 켜도 그대로 이어집니다.
- **친구 추가/변경** — 펫을 우클릭해 **`🏠 런처 열기 (친구 선택)`** 또는 시스템 트레이 →
  **`🏠 런처 열기`** 로 언제든 다시 열 수 있어요.
- 런처의 X 를 눌러도 친구들이 떠 있는 동안은 **트레이로 숨기기만** 합니다.
  친구가 하나도 없을 때 X 를 누르면 앱이 종료됩니다.

---

## 3. 친구들 조작법

바탕화면에 뜬 친구 위에서:

| 조작 | 하는 일 |
|---|---|
| **드래그** | 원하는 위치로 옮기기 (놓으면 "여기 좋다!" 같은 반응) |
| **클릭** (더블클릭도 OK) | 쓰다듬기 — 폴짝 뛰고 즐거움·친밀도가 올라요 (자는 친구는 깨워요) |
| **우클릭** | 친구별 메뉴 + 다 같이 + 설정 메뉴 |

### 우클릭 메뉴
- **친구별 서브메뉴** (활성 친구마다 하나씩): 상태 보기 · 먹이 주기(무달=조개 🐚, 보리=사과 🍎,
  고도리=바나나 🍌, 모래=딸기 🍓, 가비=사과 🍎, 몽글=당근 🥕) · 놀아주기 · 하품하기 · 차 마시기 · 삐지기 ·
  **특기**(고도리 = 🦍 가슴 퉁뚁 치기, 가비 = 🌀 돌돌 말리기, 몽글 = ☁️ 구름 털 흔들기, 나머지 = 🎵 춤추기) · 열일하기(가비·몽글은 🎶 춤추기) · 재우기/깨우기
- **🎉 다 같이** (2명 이상일 때): 함께 간식 나누기 · 다 같이 놀기 · 다 같이 신나게!(춤·가슴 퉁퉁·특기) ·
  다 같이 열일하기 · 나란히 재우기 · 함께 깨우기
- **설정**: 💞 친구들 상호작용 ON/OFF · ⏰ 시간대 자동 행동 ON/OFF · 🖱️ 커서 따라다니기 ON/OFF ·
  🔊 소리 켜기/끄기 · 🔍 크기(작게 / 보통 / 크게) · 🌐 Language (한국어 / English) ·
  🏠 런처 열기 · ℹ️ 소개 · ❌ 종료

### 시스템 트레이
작업 표시줄 오른쪽 아래 트레이 아이콘(6총사 아이콘)을 누르면:
- 🏠 런처 열기 (친구 선택)
- 🐾 친구 켜기 / 끄기 — **6명 각각 체크박스로 실시간 추가·제거**
- 🔊 소리 켜기/끄기 · 🌐 Language (한국어/English) · ❌ 종료
- 아이콘을 **더블클릭**해도 런처가 열려요.

---

## 4. 귀여운 효과음 & 소리 켜기/끄기

`sfx/` 폴더의 `.wav` 12종은 `tools/generate_sfx.py` 가 파이썬 표준 라이브러리(`wave`·`math`·`struct`)만으로
**직접 합성**한 소리입니다. (외부 음원·저작권 음악 없음 · 22050Hz 16-bit mono)

| 파일 | 언제 나나요 | 느낌 |
|---|---|---|
| `chest_thump.wav` | **고도리 특기 — 가슴 퉁-퉁!** | 포근한 이중 저음 북소리 "퉁-퉁!" (동작 중 3번 더 반복) |
| `curl_ball.wav` | **가비 특기 — 돌돌 말리기!** | 사르르 감기는 소리 + 통통 튀는 마무리 음 |
| `fluff_shake.wav` | **몽글 특기 — 구름 털 흔들기!** | 보송보송 부풀며 흔들리는 소리 + 반짝 마무리 음 |
| `eat.wav` | 먹기 | 아삭아삭 3번 씹는 냠냠 |
| `play.wav` | 놀기 | 톡 튀는 팝 + 올라가는 보잉 |
| `sleep.wav` | 잠들기 · 나란히 자기 | 오르골 자장가 (도-미-솔-미) |
| `yawn.wav` | 하품 | 부드럽게 내려가는 하아암~ |
| `tea.wav` | 차 마시기 | 찻잔 차임 + 호호 부는 소리 |
| `pout.wav` | 삐지기 | 앙칼진 저음 "흥!" |
| `dance.wav` | 춤추기 (무달·보리·모래·가비·몽글) · 가비·몽글의 열일 자리 | 신나는 4음 통통 멜로디 |
| `work.wav` | 열일하기 | 타닥타닥 작은 키보드 소리 |
| `greet.wav` | 인사 · 만남 대화 · 깨우기 | 반가운 두 번 짹짹 |

**소리 켜기/끄기**는 세 곳 어디서든 가능합니다.
1. 런처 오른쪽 위 **`🔊 소리 켜짐 / 🔇 소리 꺼짐`** 버튼
2. 펫 우클릭 메뉴의 **`🔊 소리 켜기 / 끄기`** (또는 트레이 메뉴)
3. 설정은 `friends_state.json` 의 `sound_on` 에 저장됩니다.

> **소리를 직접 바꾸고 싶다면** `sfx/` 폴더의 같은 이름 `.wav` 파일을 바꿔 끼우면 됩니다.
> 또는 `python tools/generate_sfx.py` 로 기본 소리를 다시 만들 수 있어요.
> (Windows에서는 `winsound` 로 비동기 재생합니다. 소리는 한 번에 하나씩 겹쳐 나요.)
>
> ⚠️ 이 패키지는 Linux에서 제작되어 **Linux에서는 소리가 조용히 무시**(미리보기 불가)됩니다.
> Windows에서 `winsound` 실제 재생은 한 번 확인해 주세요.

---

## 5. 친구들 상호작용 (2·3·6명 아무 조합)

`💞 친구들 상호작용` 이 켜져 있고 **2명 이상**이 바탕화면에 있으면, 지금 활성인 친구들끼리
누가 누구와 있어도 아래 일들이 자연스럽게 일어납니다.

- **만나면 말 걸기** — 서로 190px 안으로 가까우면 마주 보고 번갈아 대화 (1.6초 간격).
  보리·무달 단짝 대화, 고도리·모래 단짝 대화, 그 밖의 조합은 친구 호칭(…야/…아)을 넣은 공용 대화.
- **살금살금 다가가기** — 조금 떨어져 있으면(최대 560px) 두 친구가 서로를 향해 걸어와 만남 대화.
- **놀이·춤·가슴 퉁퉁 전염** — 한 친구가 놀기·춤·가슴 퉁퉁을 하면 잠시 뒤 나머지 친구들도 차례로 합류!
  - 고도리가 가슴 퉁퉁을 하면 → 무달·보리·모래는 춤, 가비는 **돌돌 말리기**, 몽글은 **구름 털 흔들기**로 화답
  - 가비가 돌돌 말리기를 하면 → 고도리는 가슴 퉁퉁, 몽글은 구름 털 흔들기, 무달·보리·모래는 춤으로 화답
  - 모래·무달·보리가 춤을 추면 → 고도리는 **가슴 퉁퉁**으로 화답
  - 고도리가 없는 조합에서는 고도리 자리에 `dance` 가 쓰이고, `chest_thump` 를 요청받은 친구는 `dance` 로 바뀝니다.
- **함께 차·열일** — 한 친구가 차/열일을 하면 가끔(55%) 옆 친구도 따라 합니다. (자동 행동은 30%)
- **다 같이 간식** — 모두 모여 각자 먹이를 냠냠 (포만감 ↑, 차례로 아삭아삭)
- **나란히 자기** — 다 같이 한 줄로 모여 `sleep` + "잘 자…" / "좋은 꿈 꿔…" 대화.
  밤(22시~06시)이 되면 `시간대 자동 행동` 이 켜져 있을 때 하룻밤에 한 번 자동으로 나란히 잠들어요.
- **마주 보고 삐짐** — 2명 이상이 배고프거나 심심하거나 방치되면 서로 보고 `pout` 투덜.
- 모든 상호작용은 **지금 켜져 있는 친구들끼리만** 일어납니다. (꺼진 친구는 대화·메뉴·전염에 끼지 않아요)
- `💞 친구들 상호작용 OFF` 로 두면 친구들이 서로를 건드리지 않고 각자 지내요.

### 시간대 자동 행동 (`⏰`, 기본 ON)
| 시간대 | 하는 일 |
|---|---|
| 아침 (06~10시) | 하품·기지개 (`yawn`) |
| 낮 (10~17시) | 차 마시기(`tea`) 또는 열일(`work`) |
| 저녁 (17~22시) | 놀기(`play`) 또는 특기 — 고도리 **가슴 퉁-퉁!**, 가비 **돌돌 말리기**, 몽글 **구름 털 흔들기**, 나머지는 춤(`dance`) |
| 밤 (22~06시) | 잠 (`sleep`) — 2명 이상이면 다 같이 나란히 |

배고프거나 심심하거나 5분 이상 방치되면 자동 행동이 `pout`(삐짐)으로 바뀝니다.
시간대 자동 행동은 우클릭 메뉴(또는 트레이)에서 끄고 켤 수 있어요.

---

## 6. 새 친구 추가하기 — `characters` 폴더 규칙

이 앱은 캐릭터 목록을 코드에 박아 두지 않고, **매 실행마다 `characters/*/manifest.json` 을 찾아** 만듭니다.
그래서 다음 날 새 친구를 만든 날에도 코드를 고칠 필요가 없어요.

```
characters/
  mudal/   manifest.json + idle.png eat.png play.png sleep.png yawn.png tea.png pout.png dance.png work.png
  bori/    manifest.json + ... 9장
  godori/  manifest.json + ... 9장 (chest_thump.png 포함)
  morae/   manifest.json + ... 9장 (dance.png 포함)
  gabi/    manifest.json + ... 9장 (curl_ball.png 포함 · 열일 자리 work_action=dance)
  monggeul/ manifest.json + ... 9장 (fluff_shake.png 포함 · 열일 자리 work_action=dance)
```

### 새 친구 추가 3단계
1. `characters/` 안에 새 폴더를 만듭니다. 폴더 이름 = 캐릭터 id (영문 소문자 추천, 예: `characters/nuri/`).
2. 그 안에 `manifest.json` 과 투명 배경 PNG 9장(512×512 권장)을 넣습니다.
3. 앱을 다시 켜면 — 런처에 새 카드가 **자동으로** 나타나고, 기본으로 체크된 채 추가됩니다.
   (기존 선택은 그대로 유지돼요! 상태 파일의 `known` 목록과 비교해 새 친구만 자동 선택합니다.)

### manifest.json 예시 (최소 구성)
```json
{
  "schema": 1,
  "id": "nuri",
  "order": 7,
  "name": {"ko": "누리", "en": "Nuri"},
  "vocative": {"ko": "누리야", "en": "Nuri"},
  "species": {"ko": "아기 사슴", "en": "Baby deer"},
  "emoji": "🦌",
  "feed": {"ko": "도토리", "en": "acorn", "emoji": "🌰"},
  "special": "dance",
  "special_label": {"ko": "🎵 춤추기 (신남)", "en": "🎵 Dance (happy)"},
  "greeting": {"ko": "안녕! 아기 사슴 누리예요 🦌", "en": "Hi! I'm Nuri, a baby deer 🦌"},
  "avatar_background": "#f5e3c8",
  "bubble_border": [170, 128, 86, 225],
  "bubble_text": [74, 53, 37],
  "poses": {
    "idle": "idle.png",
    "eat": "eat.png",
    "play": "play.png",
    "sleep": "sleep.png",
    "yawn": "yawn.png",
    "tea": "tea.png",
    "pout": "pout.png",
    "dance": "dance.png",
    "work": "work.png"
  }
}
```

**필수 필드**: `id`, `name`, `poses`(최소 `idle` + 다른 1개 이상, 실제 PNG 파일이 있어야 함).
나머지는 없으면 기본값으로 채워집니다. `special` 에는 이 친구의 대표 특기 포즈
(`"dance"`, `"chest_thump"`, `"curl_ball"`, `"fluff_shake"`)를 넣어 주세요. 그 포즈가 없으면 자기 특기 → `dance` → `play` 순으로
자동 대체되고, 다른 동물의 특기를 요청받으면 자기 특기(없으면 `dance`)로 바뀌어 자연스럽게 어울립니다.
`work` 포즈가 없는 친구는 manifest에 `"work_action": "dance"` 와 `"work_label": {"ko": "🎶 춤추기 (신남)", "en": "🎶 Dance (happy)"}` 를 넣으면
'열일하기' 자리에서 그 동작·이름을 씁니다 (가비·몽글이 이 방식).

> 팁: 새 친구 특기 소리도 추가하고 싶다면 `sfx/` 에 같은 이름의 `.wav` 를 넣으면 됩니다.
> (동작 소리는 `eat` `play` `yawn` `tea` `pout` `dance` `chest_thump` `curl_ball` `fluff_shake` `work` `sleep` `greet` 이름을 씁니다.)
> 잘못된 폴더(manifest 없음 · 깨진 JSON · idle PNG 없음)는 경고만 남기고 조용히 건너뜁니다.

---

## 7. EXE 만들기 (Python 설치 없이 실행되는 파일 하나)

1. Windows PC에서 **`build_exe.bat`** 을 더블클릭합니다.
2. 1~3분 뒤 **`dist\MudalFriendsPet.exe`** 가 만들어집니다.
3. 이 파일 하나만 바탕화면이나 다른 PC에 복사해 더블클릭하면 6총사가 함께 실행됩니다.
   (Python 설치 불필요)

`build_exe.bat` 이 실행하는 명령은 다음과 같습니다:

```bat
py -m PyInstaller --noconfirm --clean --onefile --windowed --name MudalFriendsPet ^
  --icon "assets\friends_icon.ico" ^
  --add-data "characters;characters" ^
  --add-data "sfx;sfx" ^
  --add-data "assets;assets" ^
  friends_pet.py
```

- `--onefile` : 파일 하나로 묶기 / `--windowed` : 검은 콘솔 창 없이 실행
- `--add-data "characters;characters"` : 6총사 54포즈 + manifest.json 을 exe 안에 넣기
- `--add-data "sfx;sfx"` : 합성 효과음 12종 넣기
- `--add-data "assets;assets"` : 아이콘·체크표시·주아체 글꼴 넣기
- exe 를 처음 실행할 때 Windows Defender SmartScreen이 "PC를 보호했습니다" 경고를 띄울 수 있습니다 →
  **추가 정보 → 실행** 을 누르면 됩니다. (서명되지 않은 개인 제작 프로그램에서 흔히 나타나는 경고입니다)

> 💡 exe 로 묶으면 `characters` 가 exe 안에 들어가므로, **나중에 새 친구를 추가**하려면
> 폴더 형태로 실행(`run_friends.bat`)하거나 `characters` 폴더를 갱신한 뒤 다시 빌드해 주세요.
> 상태 파일은 exe 안이 아니라 `%APPDATA%\MudalFriendsPet\friends_state.json` 에 저장되니 안전합니다.

> ⚠️ 이 패키지는 Linux 환경에서 제작·테스트되었습니다.
> Python 문법 검사와 PyQt6 오프스크린 자가 테스트(런처·54포즈·효과음 파일·상호작용·언어 전환·저장/복원)는
> 모두 통과했지만, **실제 Windows 화면에서의 실행·`.exe` 빌드·`winsound` 실시간 재생은 아직 확인되지 않았습니다.**
> Windows에서 처음 실행하실 때 이상이 있으면 알려 주세요.

---

## 8. 상태 파일 · 저장되는 것

- 위치: `%APPDATA%\MudalFriendsPet\friends_state.json`
  (macOS/Linux: `~/.mudal_friends_pet/friends_state.json`, 환경 변수 `FRIENDS_PET_HOME` 으로 변경 가능)
- 저장 내용: `lang`(언어) · `sound_on`(소리) · `friends_mode`(친구들 상호작용) · `time_auto`(시간대 자동) ·
  `follow`(커서 따라오기) · `size`(크기) · `selected`(체크한 친구) · `known`(알고 있는 친구 id) ·
  친구별 `stats`(포만감·즐거움·에너지·친밀도) · `sleeping` · `flip` · `x`,`y`(위치) · `saved_at`
- 60초마다 자동 저장하고, 설정을 바꾸거나 친구를 켜고 끌 때도 저장합니다.
- **꺼져 있던 동안의 변화**: 최대 4시간분까지 계산해요. 깨어 있던 친구는 배고파지고,
  자고 있던 친구는 에너지를 회복합니다.
- 상태 파일이 깨졌거나 이상한 값이 들어 있어도 기본값으로 조용히 복구합니다.
- 초기화하고 싶으면 프로그램을 끈 뒤 `friends_state.json` 파일을 지우면 됩니다.

---

## 9. 폴더 구조

```
MudalFriendsDesktopPet_v1.1.0/
├─ friends_pet.py                 메인 프로그램 (PyQt6 · 런처 + 6총사 펫 + 상호작용 + 트레이 + 효과음)
├─ run_friends.bat                더블클릭 실행 (Python이 있으면 바로)
├─ build_exe.bat                  MudalFriendsPet.exe 빌드
├─ requirements.txt               PyQt6 · pyinstaller · Pillow · numpy
├─ README_KR.md / README_EN.md   한국어 / English 안내
├─ LICENSE.txt                    100% 무료 사용권 안내
├─ preview_4friends_cover.png     커버 이미지 1280×720
├─ assets/
│   ├─ friends_icon.ico           앱 아이콘 (16~256px 멀티 사이즈)
│   ├─ friends_icon_preview.png
│   ├─ check_mark.png             런처 체크박스 체크표시
│   └─ fonts/Jua-Regular.ttf      주아체 (SIL OFL 1.1)
├─ characters/                    ★ 캐릭터 폴더 (여기에 새 친구를 추가!)
│   ├─ mudal/   manifest.json + 9 PNG
│   ├─ bori/    manifest.json + 9 PNG
│   ├─ godori/  manifest.json + 9 PNG
│   ├─ morae/   manifest.json + 9 PNG
│   ├─ gabi/    manifest.json + 9 PNG
│   └─ monggeul/ manifest.json + 9 PNG
├─ sfx/                           합성 효과음 12종 (.wav)
└─ tools/
    ├─ generate_sfx.py            효과음 합성기 (표준 라이브러리만)
    ├─ make_previews.py           아이콘·체크표시·커버 생성
    └─ test_friends_offscreen.py  오프스크린 자가 테스트
```

---

## 10. 자가 테스트 돌려 보기 (개발자용)

```bash
pip install Pillow numpy
python tools/generate_sfx.py        # sfx/*.wav 다시 생성
python tools/make_previews.py       # 아이콘·커버 다시 생성
python tools/test_friends_offscreen.py   # 오프스크린 자가 테스트 (수백 개 체크)
```

Linux(X 없는 환경)에서는:

```bash
QT_QPA_PLATFORM=offscreen LD_LIBRARY_PATH=/workspace/work/pw-deps/root/usr/lib/x86_64-linux-gnu \
  python3 tools/test_friends_offscreen.py
```

총 **3,200여 개 체크**가 모두 통과합니다. 확인하는 것: 캐릭터 발견(확장성·깨진 폴더), WAV 12종 유효성과 결정적 재생성,
런처 카드·체크박스·1~6명 조합·경고·선택 저장, 친구 창 속성과 54포즈 로드/렌더,
6명 × 9동작 메뉴·효과음, KO/EN 대칭·즉시 전환, 소리 토글, 시간대 자동 행동,
2·3·6명 20가지 조합의 만남·전염·다 같이 동작·나란히 잠들기·삐짐, 트레이 메뉴,
30초 틱·오프라인 변화·손상 복구, 초기 배치, 무료 문구, ZIP 패키지 무결성.

---

## 11. 자주 묻는 질문 · 문제 해결

**Q. 친구가 안 보여요.**
→ 런처에서 한 명 이상 체크하고 `시작하기` 를 눌렀는지 확인하세요. 화면 오른쪽 아래에 나타납니다.
   다중 모니터라면 보조 모니터 쪽에 있을 수 있어요. 펫을 우클릭 → `🏠 런처 열기` 가능.
   트레이 아이콘 더블클릭으로도 런처가 열립니다.

**Q. 소리가 안 나요.**
→ 런처 오른쪽 위 `🔊 소리 켜짐` 인지 확인하고, Windows 볼륨 믹서에서 Python(또는 MudalFriendsPet)의
   음량이 0이 아닌지 확인해 주세요. Linux에서는 소리가 나지 않는 것이 정상(조용한 대체)입니다.

**Q. 다른 동작으로 바꾸는 중에 사라지네요.**
→ 우클릭 → `❌ 종료` 로 끄거나, 트레이 → `🐾 친구 켜기 / 끄기` 로 한 명씩 실시간으로 켜고 끌 수 있어요.

**Q. 고도리가 가슴을 안 두드려요.**
→ 고도리 우클릭 → `🦍 가슴 퉁퉁 치기 (퉁-퉁!)`, 또는 2명 이상일 때 `🎉 다 같이 → 🎵 다 같이 신나게!`,
   또는 저녁 시간대 자동 행동에서 가슴 퉁퉁이 나옵니다. (소리가 켜져 있으면 "퉁-퉁!" 북소리도 함께!)

**Q. 친구가 가만히 멈춰 있어요.**
→ 자거나 드래그 중이거나 대화 중일 수 있어요. 더블클릭으로 쓰다듬으면 깨어나요.
   `⏰ 시간대 자동 행동` 이 OFF 라도 수동 동작은 그대로 됩니다.

**Q. 상태를 처음으로 돌리고 싶어요.**
→ 앱을 종료한 뒤 `%APPDATA%\MudalFriendsPet\friends_state.json` 을 지우고 다시 실행하세요.

**Q. 예전에 만든 듀오 합본팩(보리 & 무달)과 같이 켜도 되나요?**
→ 네. 상태 파일(`duo_state.json` vs `friends_state.json`)과 앱 id 가 달라 서로 충돌하지 않아요.
   다만 같은 캐릭터가 두 프로그램에 동시에 뜨니 한쪽만 켜는 걸 권해요.

**Q. 이 프로그램은 정말 무료인가요?**
→ **네, 100% 무료입니다.** 광고나 추가 비용 같은 항목이 전혀 없어요. 자세한 이용 범위는 `LICENSE.txt` 를 봐 주세요.

---

## 12. 크레딧

- 캐릭터: 무달이 · 보리 · 고도리 · 모래 · 가비 · 몽글 © 도시락커뮤니케이션
- 글꼴: 주아체(Jua) — SIL Open Font License 1.1
- 효과음: `tools/generate_sfx.py` 로 직접 합성 (외부 음원 없음)
- 만든 곳: 도시락커뮤니케이션 · v1.1.0
