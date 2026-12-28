# 🦦🐼🦍🦊🌰☁️ Mudal & Friends Desktop Pet v1.1.0

Six little friends — **Mudal** the baby otter, **Bori** the red panda, **Godori** the gentle giant baby gorilla,
**Morae** the baby fennec fox, **Gabi** the baby pangolin and **Monggeul** the baby alpaca — living together
in **one Windows desktop pet program**. **100% free.**

![Mudal & Friends Desktop Pet cover](preview_4friends_cover.png)

> **No Python needed — download the prebuilt `.exe`**
> 👉 https://github.com/jeongwonchoe279-boop/mudal-friends-desktop-pet/releases/download/v1.1.0/MudalFriendsPet.exe
> Double-click the single file and you're done! (Windows 10/11 64-bit · no install · no Python · 100% free)
> If Windows SmartScreen ("Windows protected your PC") appears at first launch, click **More info → Run**.

**Highlights of the unified, selectable 6-friends edition (v1.1.0)**
- **v1.1.0 new friends** — friend #5 **Gabi** (baby pangolin · special 🌀 Roll-Up Ball `curl_ball`) and friend #6 **Monggeul** (baby alpaca · special ☁️ Fluff Shake `fluff_shake`) join the pack! 6 friends × 9 actions = **54 poses**, **12** synthesized sounds. (The v1.0.1 tray fix stays in place.)
- **v1.0.1 fix** — fixed a startup crash caused by a wrong Qt parent argument in system-tray setup (tray menu, language switch and sound toggle re-checked).
- **Checkbox launcher** — tick any combination of the six friends (1 to all 6). No per-combination files.
- **Extensible folder architecture** — drop `characters/{id}/manifest.json` + 9 transparent PNGs and a new friend
  appears in the launcher and on your desktop automatically.
- **12 cute synthesized sound effects + Sound ON/OFF** — `sfx/*.wav` are generated purely with Python
  (no external audio). Includes Godori's **chest-thump "thump-thump!" drum** (`chest_thump.wav`), Gabi's **Roll-Up Ball** (`curl_ball.wav`) and Monggeul's **Fluff Shake** (`fluff_shake.wav`).
- **Korean / English auto-detect & instant switch** — launcher, tray, menus and speech bubbles switch together.
- **Friend interactions** for any subset of 2+ friends — greet when close, play/dance/special (chest-thump · roll-up ball · fluff shake) contagion,
  tea & work together, group snack, nap side by side, playful pouting, night group sleep.
- **Time-of-day automatic behaviors** — morning yawn, daytime tea/work, evening play/dance/special, late-night sleep.
- **System tray** — open the launcher, toggle each friend live, switch sound/language, quit.

---

## 0. At a glance

| | |
|---|---|
| Characters | Mudal (baby otter) · Bori (red panda) · Godori (gentle giant baby gorilla) · Morae (baby fennec fox) · Gabi (baby pangolin) · Monggeul (baby alpaca) — six friends |
| Poses | 9 per character (`idle` + eat, play, yawn, tea, pout, special, work, sleep) = **54 poses** |
| Godori's special | **Chest thump** (`chest_thump`) — drum sound + bouncy thump animation |
| Morae's special | **Happy dance** (`dance`) |
| Gabi's special | **Roll-Up Ball** (`curl_ball`) — a spinning roll into a round ball, with its own sound |
| Monggeul's special | **Fluff Shake** (`fluff_shake`) — cloud-soft wool puffs up and shakes, with its own sound |
| Work slot | Mudal/Bori/Godori/Morae use the `work` pose · Gabi/Monggeul use `work_action: dance` (🎶 happy dance) |
| Combinations | Any 1–6 friends via checkboxes (no per-combination builds) |
| Sounds | `chest_thump, curl_ball, fluff_shake, eat, play, sleep, yawn, tea, pout, dance, work, greet` (12 synthesized WAVs) |
| Languages | Korean / English (auto-detect, switch instantly) |
| Cost | **100% free** |
| Runs on | Windows 10 / 11 (Python 3.10–3.12 64-bit or `MudalFriendsPet.exe`) |
| State file | `%APPDATA%\MudalFriendsPet\friends_state.json` |
| License | Free for personal, non-commercial use — see `LICENSE.txt` |

---

## 1. Quick start (Windows with Python)

1. Unzip this folder anywhere you like.
2. Double-click **`run_friends.bat`**.
   - On first run it installs PyQt6 automatically (internet needed, 1–2 min) and opens the **launcher window**.
3. In the launcher, tick the friends you want (all six are ticked by default) and press **`Launch Friends`**.
   - Only the ticked friends appear at the bottom-right of your desktop and greet you one by one.

> Requirements: **Python 3.10–3.12 (64-bit)** from https://www.python.org/downloads/ —
> remember to tick **"Add python.exe to PATH"**.
> Prefer the command line? `pip install -r requirements.txt` then `python friends_pet.py`.
>
> `python friends_pet.py --autostart` skips the launcher and launches your last selection immediately.

---

## 2. Launcher — pick any friends with checkboxes

- **Six character cards** — round avatar, checkbox, name, species, special-move hint. Clicking anywhere on a card toggles it.
- **`Select All`** — ticks all six friends (English mode) / `모두 선택` (Korean mode).
- **`Launch Friends`** — shows the ticked friends and hides the launcher.
  - Already-active friends stay; newly ticked friends are added; unticked friends are closed (their state is remembered).
  - Pressing it with nothing ticked shows "Please select at least one friend!".
- **`KO / EN`** — switches the language of launcher, menus and bubbles instantly.
- **`Sound ON / OFF`** — toggles the sound effects.
- **Your last selection is saved** in `friends_state.json` and restored next time.
- Reopen the launcher from a pet's right-click menu (**`🏠 Open launcher (choose friends)`**) or the tray menu.
- Closing the launcher (X) while friends are on the desktop only hides it to the tray.
  Closing it with no friends active quits the app.

---

## 3. Pet controls

| Action | What it does |
|---|---|
| **Drag** | Move the friend anywhere (they react when you drop them) |
| **Click** (double-click works too) | Pet — a happy hop that raises joy & intimacy (also wakes a sleeping friend) |
| **Right-click** | Per-friend menu + All Together + settings |

### Right-click menu
- **Per-friend submenu** (one for each active friend): Status · Feed (Mudal=clam 🐚, Bori=apple 🍎,
  Godori=banana 🍌, Morae=strawberry 🍓, Gabi=apple 🍎, Monggeul=carrot 🥕) · Play · Yawn · Tea · Pout ·
  **Special** (Godori = 🦍 Chest thump, Gabi = 🌀 Roll-Up Ball, Monggeul = ☁️ Fluff Shake, others = 🎵 Dance) · Work (Gabi/Monggeul = 🎶 Dance) · Sleep/Wake
- **🎉 All Together** (when 2+ friends are active): Share a snack · Play together ·
  All together: dance & special moves · Work together · Nap side by side · Wake up together
- **Settings**: 💞 Friend interactions ON/OFF · ⏰ Time-based auto behavior ON/OFF ·
  🖱️ Follow cursor ON/OFF · 🔊 Sound ON/OFF · 🔍 Size (Small/Normal/Large) ·
  🌐 Language (한국어 / English) · 🏠 Open launcher · ℹ️ About · ❌ Quit

### System tray
Right-click the tray icon (friends icon):
- 🏠 Open launcher (choose friends)
- 🐾 Friends ON / OFF — **toggle each of the six friends live**
- 🔊 Sound ON/OFF · 🌐 Language · ❌ Quit
- Double-clicking the tray icon also opens the launcher.

---

## 4. Sound effects & Sound ON/OFF

The 12 `.wav` files in `sfx/` are **synthesized** by `tools/generate_sfx.py` using only the Python standard library
(`wave`, `math`, `struct`) — no external or copyrighted audio. (22050 Hz, 16-bit mono)

| File | When | Character |
|---|---|---|
| `chest_thump.wav` | **Godori's special — chest thump!** | Soft double low drum "thump-thump!" (repeats during the pose) |
| `curl_ball.wav` | **Gabi's special — Roll-Up Ball!** | Soft rolling swirl + bouncy upward finish |
| `fluff_shake.wav` | **Monggeul's special — Fluff Shake!** | Airy fluff-up + gentle flutter + sparkle finish |
| `eat.wav` | Feeding | Three crunchy chomps |
| `play.wav` | Play | Pop + rising boing |
| `sleep.wav` | Falling asleep | Music-box lullaby (4 notes) |
| `yawn.wav` | Yawn | Gentle descending yawn tone |
| `tea.wav` | Tea | Warm cup chime + soft blow |
| `pout.wav` | Pout | Playful low "hmph!" |
| `dance.wav` | Dance (Mudal·Bori·Morae·Gabi·Monggeul) · the work slot for Gabi/Monggeul | Happy 4-note bouncy melody |
| `work.wav` | Work | Tiny key tap-tap-tap |
| `greet.wav` | Greeting · meet talk · wake | Tiny friendly double chirp |

**Sound ON/OFF** works from all three places:
1. Launcher top-right **`Sound ON / Sound OFF`** button
2. Pet right-click menu **`🔊 Sound ON / OFF`** (or the tray menu)
3. The setting is saved as `sound_on` in `friends_state.json`.

> Want different sounds? Replace the `.wav` files in `sfx/` with the same names, or run
> `python tools/generate_sfx.py` to regenerate the defaults.
> On Windows playback uses `winsound` asynchronously (one sound at a time).
>
> ⚠️ This package was built on Linux, where sound playback is a **silent no-op**. Please verify actual
> `winsound` playback once on your Windows PC.

---

## 5. Friend interactions (any 2, 3 or 6 friends)

With **💞 Friend interactions** ON and at least two friends active, whoever is on the desktop interacts:

- **Greet when close** — within 190 px friends face each other and take turns talking (1.6 s apart).
  Bori↔Mudal and Godori↔Morae have special conversations; other pairs use shared templates with their names.
- **Sneak closer** — a pair 190–560 px apart walks toward each other to start a chat.
- **Play / dance / special contagion** — when one friend plays, dances or does a special move, the others join in turn:
  - Godori's chest thump → Mudal/Bori/Morae dance, Gabi rolls up, Monggeul shakes its fluff
  - Gabi's roll-up ball → Godori thumps, Monggeul shakes its fluff, Mudal/Bori/Morae dance
  - Morae/Mudal/Bori dance → Godori answers with a chest thump
  - A pose a friend doesn't have maps to its own special → `dance` → `play` naturally.
- **Tea / work together** — sometimes (55%) others follow; auto-triggered actions spread at 30%.
- **Group snack** — everyone eats together (fullness up, staggered munching sounds).
- **Nap side by side** — everyone lines up in a row and sleeps with "Good night…" / "Sweet dreams…".
  At night (22:00–06:00) with time-based auto behavior ON, they gather and sleep automatically once per night.
- **Pouting together** — if 2+ friends are hungry, bored or neglected, they sulk face to face.
- Interactions happen **only among active friends**; inactive friends are never involved.
- Turn **💞 Friend interactions OFF** to make friends ignore each other.

### Time-of-day auto behavior (`⏰`, ON by default)
| Period | Behavior |
|---|---|
| Morning (06–10) | Yawn & stretch (`yawn`) |
| Day (10–17) | Tea (`tea`) or work (`work`) |
| Evening (17–22) | Play (`play`) or special — **chest thump** for Godori, **roll-up ball** for Gabi, **fluff shake** for Monggeul, dance for the rest |
| Night (22–06) | Sleep — together side by side when 2+ friends are active |

If a friend is hungry, bored or left alone for 5+ minutes, the auto action becomes a pout.

---

## 6. Adding a new friend — the `characters` folder

The app does not hard-code characters. Every launch it scans **`characters/*/manifest.json`**.

```
characters/
  mudal/   manifest.json + idle.png eat.png play.png sleep.png yawn.png tea.png pout.png dance.png work.png
  bori/    manifest.json + 9 PNGs
  godori/  manifest.json + 9 PNGs (includes chest_thump.png)
  morae/   manifest.json + 9 PNGs (includes dance.png)
  gabi/    manifest.json + 9 PNGs (includes curl_ball.png · work_action=dance)
  monggeul/ manifest.json + 9 PNGs (includes fluff_shake.png · work_action=dance)
```

### Three steps
1. Create a new folder under `characters/` (its name is the character id, e.g. `characters/nuri/`).
2. Put a `manifest.json` and 9 transparent PNGs (512×512 recommended) inside.
3. Restart the app — the new card appears in the launcher **automatically** and is ticked by default
   (existing selections are kept: new ids not listed in the saved `known` list are auto-selected).

### Example `manifest.json` (minimal)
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
    "idle": "idle.png", "eat": "eat.png", "play": "play.png", "sleep": "sleep.png",
    "yawn": "yawn.png", "tea": "tea.png", "pout": "pout.png", "dance": "dance.png", "work": "work.png"
  }
}
```

**Required fields**: `id`, `name`, `poses` (at least `idle` plus one other pose, with the PNG files actually present).
Everything else falls back to sensible defaults. Set `special` to the character's signature pose
(`"dance"`, `"chest_thump"`, `"curl_ball"`, `"fluff_shake"`). If a requested pose is missing, it resolves to the friend's own special → `dance` → `play` → `idle`.
If a friend has no `work` pose, add `"work_action": "dance"` and `"work_label": {"ko": "🎶 춤추기 (신남)", "en": "🎶 Dance (happy)"}` to use that pose and name in the Work slot (Gabi and Monggeul work this way).

> Tip: to give a new friend a custom sound, drop a `.wav` with the same pose name into `sfx/`
> (`eat, play, yawn, tea, pout, dance, chest_thump, curl_ball, fluff_shake, work, sleep, greet`).
> Broken folders (no manifest, invalid JSON, missing idle PNG) are skipped with a warning.

---

## 7. Building the EXE (single file, no Python needed)

1. On Windows, double-click **`build_exe.bat`**.
2. After 1–3 minutes **`dist\MudalFriendsPet.exe`** is created.
3. Copy that single file anywhere and double-click it — all six friends start together (no Python required).

The command it runs:

```bat
py -m PyInstaller --noconfirm --clean --onefile --windowed --name MudalFriendsPet ^
  --icon "assets\friends_icon.ico" ^
  --add-data "characters;characters" ^
  --add-data "sfx;sfx" ^
  --add-data "assets;assets" ^
  friends_pet.py
```

- `--onefile` single executable / `--windowed` no console window
- `--add-data "characters;characters"` bundles all 54 pose PNGs + manifests
- `--add-data "sfx;sfx"` bundles the 12 synthesized sounds
- `--add-data "assets;assets"` bundles icon, check mark and the Jua font
- The first run may show a Windows Defender SmartScreen notice → **More info → Run** is normal for
  unsigned personal programs.

> 💡 Because `characters/` is bundled inside the exe, to add a new friend later either run from the folder
> (`run_friends.bat`) or rebuild after updating `characters/`. The state file lives outside the exe
> in `%APPDATA%\MudalFriendsPet\friends_state.json`, so it is safe.

> ⚠️ Built and tested on Linux. Syntax checks and the PyQt6 offscreen test suite pass
> (launcher, 54 poses, WAV validity, interactions, language switch, persistence), but **running on a real
> Windows desktop, building the `.exe`, and live `winsound` playback have not been verified yet.**
> Please report anything odd on your first Windows run.

---

## 8. State file · what is saved

- Location: `%APPDATA%\MudalFriendsPet\friends_state.json`
  (macOS/Linux: `~/.mudal_friends_pet/friends_state.json`; override with `FRIENDS_PET_HOME`)
- Contents: `lang`, `sound_on`, `friends_mode`, `time_auto`, `follow`, `size`, `selected`, `known`,
  per-friend `stats` (fullness, joy, energy, intimacy), `sleeping`, `flip`, `x`/`y`, `saved_at`.
- Auto-saved every 60 seconds and whenever settings or friend selection change.
- Offline changes are applied up to 4 hours (awake friends get hungry/tired; sleeping friends recharge).
- A corrupted or malformed state file is recovered silently with defaults.
- To reset, quit the app and delete `friends_state.json`.

---

## 9. Folder layout

```
MudalFriendsDesktopPet_v1.1.0/
├─ friends_pet.py                 main app (PyQt6 · launcher + 6 friends + interactions + tray + SFX)
├─ run_friends.bat                double-click to run (with Python installed)
├─ build_exe.bat                  builds MudalFriendsPet.exe
├─ requirements.txt               PyQt6 · pyinstaller · Pillow · numpy
├─ README_KR.md / README_EN.md   Korean / English guide
├─ LICENSE.txt                    100% free usage terms
├─ preview_4friends_cover.png     1280×720 cover
├─ assets/                        friends_icon.ico, friends_icon_preview.png, check_mark.png, fonts/Jua-Regular.ttf
├─ characters/                    ★ character folders (add new friends here!)
│   ├─ mudal/   manifest.json + 9 PNGs
│   ├─ bori/    manifest.json + 9 PNGs
│   ├─ godori/  manifest.json + 9 PNGs
│   ├─ morae/   manifest.json + 9 PNGs
│   ├─ gabi/    manifest.json + 9 PNGs
│   └─ monggeul/ manifest.json + 9 PNGs
├─ sfx/                           12 synthesized WAVs
└─ tools/                         generate_sfx.py, make_previews.py, test_friends_offscreen.py
```

---

## 10. Running the self-test (developers)

```bash
pip install Pillow numpy
python tools/generate_sfx.py               # regenerate sfx/*.wav
python tools/make_previews.py              # regenerate icon / check mark / cover
python tools/test_friends_offscreen.py     # offscreen test suite (3,200+ checks)
```

On Linux without X:

```bash
QT_QPA_PLATFORM=offscreen LD_LIBRARY_PATH=/workspace/work/pw-deps/root/usr/lib/x86_64-linux-gnu \
  python3 tools/test_friends_offscreen.py
```

The suite covers: character discovery (extensibility, broken folders), 12 WAV validity & deterministic regeneration,
launcher cards/checkboxes/1–6 friend combos/warning/selection persistence, pet window flags and 54 poses rendered,
6 characters × 9 actions via menu & sounds, KO/EN symmetry and live switching, sound toggle, time-of-day auto behavior,
20 subsets (2/3/6 friends) for greeting/approach/contagion/group actions/sleep together/pouting, tray menu,
30-second ticks, offline decay, corruption recovery, initial layout, free-wording scan and ZIP integrity.

---

## 11. FAQ & troubleshooting

**I don't see my friends.** → Tick at least one friend in the launcher and press `Launch Friends`. With multiple
monitors they may be on another screen. Right-click a pet or double-click the tray icon to reopen the launcher.

**No sound.** → Check the launcher's top-right says `Sound ON`, and that Windows Volume Mixer isn't muted for
Python / MudalFriendsPet. On Linux there is intentionally no sound (silent no-op).

**How do I make Godori thump his chest?** → Right-click Godori → `🦍 Chest thump (thump-thump!)`, or with 2+ friends
`🎉 All Together → 🎵 All together: dance & chest-thump!`, or wait for evening auto behavior.

**How do I stop a friend?** → Right-click → `❌ Quit`, or use tray → `🐾 Friends ON / OFF` to toggle individual friends live.

**Can I run it alongside the older Bori & Mudal duo pack?** → Yes. State files and app ids differ, so they don't
conflict, but the same character would appear twice — we suggest running only one at a time.

**Is it really free?** → **Yes, 100% free.** No ads, subscriptions or in-app items. See `LICENSE.txt` for usage scope.

---

## 12. Credits

- Characters: Mudal, Bori, Godori, Morae, Gabi, Monggeul © Dosirak Communication
- Font: Jua (주아체) — SIL Open Font License 1.1
- Sounds: synthesized by `tools/generate_sfx.py` (no external audio)
- Made by Dosirak Communication · v1.1.0
