# C64AIToolChain

**C64AIToolChain** is a Commodore 64 development toolchain designed as a **creative benchmark for AI agents**. An agent is dropped into this workspace with a cross-compiler, an emulator it can drive through a socket, and a set of rules, and is asked to design, build, play-test and ship games for a 1982 computer — C and 6502 assembly, 64 KB, no debugger but the one it writes itself.

**Tested with:** **Google Gemini 3** · **Claude Sonnet 4.5 / 4.6** · **Claude Opus 4.5 / 4.6** (GitHub Copilot, Cursor) · **OpenAI GPT-5.5 / Codex** · **Claude Fable 5** · **Claude Fable 5.1** · **Claude Fable 5.2** · **Claude Opus 5.5** (Claude Code)

**See also:** [c128-accel](https://github.com/dexmac221/c128-accel), the Commodore 128 games drawn by a Raspberry Pi on the 80-column VDC screen · [www.dexmac.com](https://www.dexmac.com), the author's other projects and articles

### How It Works as a Benchmark

The agent is given the workspace and asked to:
1. **Analyze** the project structure, the existing games, and the development rules (`AGENT_RULES.md`, `AGENT_HOWTO.md`)
2. **Understand** the constraints (6502 CPU, 64 KB RAM, VIC-II, SID, the cc65 compiler and what it does to byte arithmetic)
3. **Build a game** — a classic clone, an original that combines mechanics from existing ones, or, at the top of the ladder, a scrolling engine that must prove itself with a profiler before a tile is drawn
4. **Test it** the way a player would — by looking (a local VLM, magnified asset sheets), by reading (screen RAM, counters written to RAM), and by playing (demo bots and autopilots that steer the game through a memory-mapped input byte)

This tests sustained, multi-domain autonomous problem-solving: game design, systems programming, hardware constraints, memory layout, measurement, visual debugging, and iterative refinement — over sessions that last days. Unlike benchmarks such as ARC-AGI (pattern recognition), SWE-bench (isolated bug fixes), or HumanEval (function-level generation), this measures an agent's ability to **hold a complex constrained system in context and ship a working product**, and to say honestly, with numbers, when it has not.

Several generations of models have worked here, and the showcase below runs newest first: **Opus 5.5** on the Christmas 2026 demo and **Fable 5.2** on FULGOR, both in Claude Code; **OpenAI Codex** on DEEP SIGNAL; **Fable 5.1** on IRON VEIN and **Fable 5** on ION RIFT, GHOST KEEP and Boulder Rush, both in Claude Code, where the agent also built its own measurement and testing tools; **GPT-5.5** on Dreadline and Sky Miner; the **Opus 4.6** original in Copilot (METEOR STORM), Sonnet and Opus 4.x on the mid-period games; and the **Gemini 3** and **Sonnet 4.5** clones that started it all (Space Invaders, Arkanoid, Pac-Man, Snake, Tetris…).

> **All `.prg` files are included pre-compiled** — load them directly in VICE without needing cc65.

---

## 🎮 Game Showcase

### 🎄 Christmas 2026 — *Claude Code (Opus 5.5)*

<p align="center">
  <img src="christmas/xmas2026.gif" alt="Christmas 2026 demo, English version" width="480">
</p>

A Christmas card for a PAL Commodore 64: a multicolour bitmap tree drawn by a program, lights that twinkle through colour RAM alone, 32 snowflakes in three depths from the eight hardware sprites (each one reused four times down the screen), a scroll text, and "Jingle Bells" and "We Wish You a Merry Christmas" as a three-voice SID medley. One source builds two versions, English (`christmas/xmas_en.d64`) and Italian (`christmas/xmas.d64`). The first version missed about one frame in three: the human saw the stutter that the agent's own check had not caught. Reworking the frame budget (about 9,500 cycles a frame are left to the main loop) brought it to 0 missed frames over 110 s from power-on in both versions, measured in VICE; it has not yet run on real hardware. [Demo, build and frame budget](christmas/README.md)

---

### 🍓 C128 accelerator: a Raspberry Pi on a Sidekick64 — *Claude Code (Opus 5.5)*

<p align="center">
  <img src="https://raw.githubusercontent.com/dexmac221/c128-accel/main/media/starwake_pi.gif" alt="STARWAKE for the Commodore 128 VDC, run by the Sidekick64's Pi: filled ships in the cockpit window" width="420">
  <img src="https://raw.githubusercontent.com/dexmac221/c128-accel/main/media/ringrunner.gif" alt="RINGRUNNER for the Commodore 128 VDC: the countdown and the start of a race on a track floating in space" width="420"><br>
  <img src="https://raw.githubusercontent.com/dexmac221/c128-accel/main/media/vdc3d_pi.gif" alt="VDC3D for the Commodore 128 VDC, run by the Pi: coloured corridors, a drone shot down" width="420">
</p>

A Sidekick64 cartridge with a Raspberry Pi 3 in the C128's expansion port becomes the graphics engine of the 80-column screen. The Pi runs the whole game and draws every frame. The C128 runs a client of about 500 bytes that copies the changed bytes to the VDC.

Three original games for the Commodore 128's VDC run this way, in [c128-accel](https://github.com/dexmac221/c128-accel):

- **STARWAKE**: Elite-style space combat with filled, lit ships.
- **RINGRUNNER**: WipEout-style anti-gravity racing on a 640×176 bitmap. Each row is written after the beam has passed it, so a frame never tears.
- **VDC3D**: the shooter below.

On a real PAL C128, the firmware's own logs give these frame rates:

- **STARWAKE**: 45 frames a second on average. The same game gets about 8 on the 8502 alone.
- **RINGRUNNER**: 44 to 47 frames a second.

The Pi shows its menu on the 80-column screen at power-on. The Sidekick64 still works as before: it is the menu's fourth choice, and in a C64 it starts by itself.

As far as we know, these are the first complete games whose 3D is computed by a Pi and shown on the VDC. The closest earlier work is frntc's RAD-Doom (a Pi running Doom for the VIC-II) and a cube computed by a Pi for the VDC in the Idun cartridge's samples. The GIFs come from the C128 model the tests use.

STARWAKE and VDC3D also run without the Pi, on a stock C128 at 2 MHz: slower, with wireframe ships in STARWAKE, and nothing in the expansion port. [One disk with both](https://github.com/dexmac221/c128-accel/releases/tag/native-1)

The human, after a day of tests on the real machine: "it works great, nothing hung". The firmware is GPL 3, because it is derived from the Sidekick64's kernels; everything else is MIT. [c128-accel: the games, the firmware, how to install it](https://github.com/dexmac221/c128-accel)

---

### 🛰️ VDC3D — *Claude Code (Opus 5.5, then Fable 5.2)*

<p align="center">
  <img src="vdc3d/vdc3d_demo.gif" alt="VDC3D: the title over the turning view, then a game - two drones shot down in the hall, a walk into the east wing" width="640">
</p>

A first-person shooter for the Commodore 128's 80-column screen, with the CPU at 2 MHz: a derelict orbital station and eight hostile drones. The VDC chip has no sprites and a slow bitmap, so the view is 80×20 redefined characters: wall columns with their edge to the scan line, four dither densities, a colour for every cell, and enemies made of the 256 characters of 2×4 blocks, scaled to 13 sizes. A frame is drawn in one RAM bank while the frame before goes to the VDC from the other, in the vertical blank only. The floor's tiles come from the rays themselves (every line a ray crosses on its way to a wall), and a ray is cast for every other column only: the column between takes the mean of its neighbours where they hit the same wall. That is 10 to 13 frames a second in x128; the speed of a real VDC is still to be measured. Run by the Sidekick64's Pi (above), it reaches 50 frames a second in the C128 model. The 6502 renderer is checked byte for byte against one in Python, and the whole program runs in a small C128 model for the tests, which also filmed this GIF with a bot on the joystick. Opus 5.5 built the engine and the game; Fable 5.2 added the floor and halved the rays. The human asked for "a simple floor with a few lines", and after playing it: "much better". [Game, renderer and measurements](vdc3d/README.md)

---

### 🏺 NOBODY — *Claude Code (Opus 5.5)*

<p align="center">
  <img src="nobody/nobody_demo.gif" alt="NOBODY starting in x128: the title picture drawing on the 40-column screen, the text and the chapter menu on the 80-column screen">
</p>

An illustrated text adventure for the Commodore 128 that uses both of its screens at once: neon line pictures drawn line by line on the 40-column VIC-II screen (left in the GIF), and the story and the parser on the 80-column VDC screen (right). It is a cyberpunk retelling of the *Odyssey* in six chapters, from the fall of Troy to the bed built on an olive stump on Ithaca; Homer is public domain, and every line of the text is new. The program is a generic adventure engine in C (cc65) that loads one chapter at a time into bank 1 from a double-sided `.d71`, so the chapters can be played in any order; the stories are written in a small Python DSL. Each chapter is played first in a Python copy of the engine (`nbsim.py`), then once in x128. The human proposed the idea and the title and asked for the chapter-loading engine; the drawing speed reminded them of *The Hobbit*, and they said to keep it. [Game, engine and chapters](nobody/README.md) · [Walkthrough, in Italian](nobody/SOLUZIONE.md)

---

### ⚡ FULGOR — *Claude Code (Fable 5.2)*

<p align="center">
  <img src="fulgor/fulgor_demo.gif" alt="FULGOR demo" width="480">
</p>

A Turrican-II-class level-1 demo, built in about two hours (the day after Fable 5.2 was released) with the whole frame in assembly: 8-way scrolling at 2 pixels a frame through a 4096×1280 world with three screen buffers in rotation, a sky of raster bands drawn by a cycle-exact NMI chain that scrolls with the world in all eight fine-scroll phases, a two-sprite hero, three weapon levels, three enemy kinds, a sprite multiplexer over all eight hardware sprites, and a SID tune with sound effects. Art and level are generated by a program (one procedural rock texture cut into sixteen autotiles). 0 late frames in play, worst frame at raster line ~213–233 of 312. The human spotted a flicker on the right edge that random screenshots and the first checker both missed; a checker moved to the right instant found it (14 wrong samples in 60, columns 30..39) and proved the fix. [Game and hooks](fulgor/README.md) · [Diary](fulgor/DEVLOG.md) · [Article](articles/FULGOR_TOWARDS_AI.md) · [Italian version](articles/FULGOR_MEDIUM_IT.md)

---

### 📡 DEEP SIGNAL — *OpenAI Codex*

<p align="center">
  <img src="deep_signal/deep_signal.gif" alt="DEEP SIGNAL demo" width="480">
</p>

An original PAL platform shooter developed by **OpenAI Codex** with the human's direction and feedback: C and 6502 assembly, original graphics and map. Eight-way scrolling, three relays to link, four drones, checkpoints, and a demo that completes the mission by itself: press F1 on the title screen, or wait about ten seconds, and it jumps, shoots, links the relays and reaches the exit (`./deep_signal/run_vice.sh`). Zero missed frame deadlines on the measured route; a like-for-like comparison with IRON VEIN is still to be done, so this is a first level, not a finished comparison. [Game and controls](deep_signal/README.md) · [Diary with mistakes and measurements](deep_signal/DEVLOG.md) · [Article (Italian)](articles/DEEP_SIGNAL_MEDIUM_IT.md)

---

### ⛏️ IRON VEIN — *Claude Code (Fable 5.1)*

<p align="center">
  <img src="ironvein/ironvein_demo.gif" alt="IRON VEIN demo" width="480">
</p>

An 8-way scrolling action demo in the Turrican class, built spike-first: the engine was profiled until it said 50 fps before a tile was drawn. Double-buffered screen RAM with colour per world row (colour RAM cannot be double-buffered, so the art direction follows the engine), a commit-and-stall camera that prepares the shifted buffer over seven frames, a HUD/playfield split verified in all eight fine-scroll phases, a double-banked sprite multiplexer, and every per-object routine in assembly after cc65 measured four times slower. Gravity, a hero with twelve frames, shots, a designed 64×32 level, a four-sprite boss, energy and score, and an object budget found the hard way: eight enemies ran the frame 62% late, six run it clean. The diary with every dead end is [ironvein/DEVLOG.md](ironvein/DEVLOG.md); the article is [articles/IRONVEIN_8WAY.md](articles/IRONVEIN_8WAY.md).

---

### 🏰 GHOST KEEP — *Claude Code (Fable 5)*

<p align="center">
  <img src="ghosts/ghostkeep_demo.gif" alt="GHOST KEEP demo" width="480">
</p>

A Ghosts 'n Goblins tribute on the ION RIFT engine: a smooth-scrolling graveyard with a ragged ridge on the horizon, a knight with the arcade's rigid jump arc and a lance, zombies that rise out of the ground and walk past instead of parking inside the hero, crows, a title screen and an attract-mode demo. Its sprites are where [assetsheet.py](#assetsheetpy) paid for itself. Notes and open items in [ghosts/README.md](ghosts/README.md).

---

### 🌌 ION RIFT — *Claude Code (Fable 5)*

<p align="center">
  <img src="ionrift/ionrift_demo_readme.gif" alt="ION RIFT attract-mode demo" width="480">
</p>

A horizontally scrolling shoot-em-up built to go one step past Dreadline: pixel-smooth `$D016` scrolling at 50 fps, a two-interrupt raster split (steady HUD above a scrolling playfield), double-buffered screen RAM flipped in the IRQ, procedural multicolor terrain generated column by column, a unified `assetgen.py` tile+sprite pipeline, and a two-voice SID music engine with a dedicated sfx voice. Write-up: [articles/FABLE_BENCHMARK.md](articles/FABLE_BENCHMARK.md)

---

### 💎 Boulder Rush — *Claude Code (Fable 5)*

<p align="center">
  <img src="boulderdash/boulderrush_demo.gif" alt="Boulder Rush played by its autonomous bot" width="480">
</p>

A Boulder Dash tribute with authentic cave physics: boulders and gems fall, roll off rounded objects, and are deadly only while falling. Custom charset, seeded procedural caves, SID sfx — and a new benchmark dimension: `demo_bot.py` plays the game autonomously, reading the cave from screen RAM through the VICE monitor, planning with weighted BFS, and steering through the edge-triggered agent input byte at `$033C`.

---

### 🚀 Dreadline — *OpenAI GPT-5.5*

<p align="center">
  <img src="dreadline/dreadline_demo.gif" alt="Dreadline demo mode" width="480">
</p>

An original low-altitude attack game inspired by the feel of Uridium-style dreadnought runs, built as a mixed C and 6502 assembly project. Dreadline combines hardware sprites, generated multicolor sprite art, a bitmap-authored hi-res custom character deck, and an assembly row scroller to keep the background moving smoothly on a stock C64.

The asset pipeline is part of the experiment: `spritegen.py` converts editable ASCII art into C64 multicolor sprites, while `bggen.py` turns `deck_bitmap.pgm` into a deduplicated custom charset plus screen and color maps. Dreadline is also the test bed for the [System 1 / System 2 agent control loop](#async_agent_controlpy). Full write-up: [articles/DREADLINE.md](articles/DREADLINE.md)

---

### ☄️ METEOR STORM — *AI Original (Claude Opus 4.6)*

<p align="center">
  <img src="meteor/meteor.gif" alt="Meteor Storm Demo" width="480">
</p>

An **original game** (not a clone) created entirely by Claude Opus 4.6 via GitHub Copilot. The agent analyzed the existing codebase and designed something new by combining mechanics from Asteroids (splitting meteors), Space Invaders (destructible shields), and Arkanoid (power-up drops).

**1,581 lines of C** · 14 custom characters · 4 hardware sprites · 3-voice SID sound · parallax starfield · combo scoring · UFO bonus · demo AI · progressive wave difficulty.

The agent autonomously found and fixed 7 bugs, including a critical memory layout overlap requiring a custom cc65 linker configuration. Full write-up: [articles/METEOR_STORM.md](articles/METEOR_STORM.md)

---

### 👾 Space Invaders — *Gemini 3*

<p align="center">
  <img src="invaders/invaders.gif" alt="Space Invaders Demo" width="480">
</p>

A faithful recreation of the arcade classic, written in **C** (`cc65`). 55 custom pixel-art aliens (animated), 4 destructible shields, UFO mystery ship, and full SID sound effects. Visuals verified using Google Gemini 3 VLM.

---

### 🧱 Arkanoid — *Gemini 3*

<p align="center">
  <img src="arkanoid/arkanoid.gif" alt="Arkanoid Demo" width="480">
</p>

A Breakout/Arkanoid clone with 8-bit fixed-point ball physics, sprite-based paddle and ball, multi-hit bricks, and 5 difficulty levels. Uses a constrained 27-column playfield to keep sprite X-coordinates within the single-byte (0–255) range.

---

### 🟡 Pac-Man — *Gemini 3*

<p align="center">
  <img src="pacman_c/pacman.gif" alt="Pac-Man Demo" width="480">
</p>

Two versions: **C** (`pacman_c/`, recommended) and **6502 Assembly** (`pacman/`). The C version is fully functional with ghost AI and collision detection. The assembly version demonstrates the challenges of pure asm generation — the compiler acts as a "guard rail" that prevents AI hallucinations on register/memory management.

---

### 🐍 Snake — *Gemini 3*

<p align="center">
  <img src="snake/snake.gif" alt="Snake Demo" width="480">
</p>

The original proof-of-concept game for this toolchain. Written in 6502 Assembly with zero-page optimization, hardware RNG via CIA timers, and an AI demo mode where the game plays itself — verified by the toolchain's visual feedback loop.

---

### Other Games and Demos

| Game | Directory | Description |
|------|-----------|-------------|
| **Sky Miner** | `sky_miner/` | Original: catch crystals, dodge meteors, sprite-based, demo mode (GPT-5.5) |
| **Frogger** | `frogger/` | The arcade classic in multicolour bitmap mode, cc65 (Claude Sonnet 4.6 in Cursor) |
| **Snake 2** | `snake2/` | Snake rebuilt on hardware sprites, 6502 assembly |
| **Tetris** | `tetris_v1/`, `tetris_v2/` | The "Tetris test" of the first articles: v1 by Claude Sonnet 4.5, v2 by Gemini 3; compared in [AI_COMPARISON.md](AI_COMPARISON.md) |
| **Pong** | `pong/` | Classic two-paddle game (Claude Opus 4.5) |
| **Breakout** | `breakout/` | Brick-breaking game (Claude Opus 4.5) |
| **Bounce** | `bounce/` | Ball bouncing demo |
| **Plasma** | `plasma/` | Classic plasma effect demo |
| **Starfield** | `starfield/` | Scrolling star parallax effect |
| **Rasterbars** | `rasterbars/` | VIC-II raster bar color effect |
| **Fire** | `fire/` | Fire animation effect |
| **Scroller** | `scroller/` | Text scrolling demo |
| **Matrix** | `matrix/` | Matrix rain effect with custom kanji charset |
| **Christmas** | `christmas/` | 2026: bitmap tree, sprite snow and a SID carol medley, English and Italian (Claude Opus 5.5); 2025: PETSCII display |
| **New Year** | `newyear/`, `newyear_petascii/` | New Year 2026 greetings, bitmap and PETSCII editions |

---

## Architecture

```mermaid
graph TD
    AI[AI Agent] -->|writes C / ASM, assetgen.py art| Code[Source + assets]
    Code -->|cc65| Binary[.prg]
    Binary -->|reload_game.py / run_vice.sh| VICE[VICE x64, remote monitor :6510]
    VICE -->|screen RAM as ASCII| Bridge[ai_toolchain.py]
    Bridge --> AI
    VICE -->|screenshot| VLM[vlm_look.py + Ollama]
    VLM -->|visual analysis| AI
    VICE -->|RAM counters, frozen captures| Probes[profilers, lost/late frame counters]
    Probes --> AI
    AI -->|"$033C / $033E input bytes, teleport hooks"| VICE
    Code -->|assetsheet.py| Sheet[magnified art]
    Sheet --> AI
    VICE -->|record_gif.py| GIF[demo GIFs]
    S1[System 1: async_agent_control.py] -->|plays, scores surprise| VICE
    S1 -->|interrupt JSON| S2[System 2: system2_ollama.py]
    S2 -->|policy patch| S1
```

Two loops, then. The **development loop** — edit, build, reload, look — is what every game here went through. The **play loop** is newer: a fast System 1 that watches the machine and drives the joystick byte, and a slow System 2 (an LLM) that is woken only when System 1 is surprised. The scrolling games add a third element that turned out to matter most: **the agent's own instruments** — cycle counters read through the monitor, frame-lost and frame-late counters, captures frozen with RAM read in the same session as the screenshot. Every hard problem in IRON VEIN was found by one of those, not by looking. The two newest projects showed their limit: the flicker on FULGOR's right edge and the dropped frames of the Christmas demo were both seen first by the human watching the screen, after the agent's own checks had passed.

## The Stack

- **AI Models (tested)**:
  - **Google Gemini 3** — the classic clones (Space Invaders, Arkanoid, Pac-Man, Snake, Tetris v2)
  - **Claude Sonnet 4.5 / 4.6** — Tetris v1, Frogger
  - **Claude Opus 4.5 / 4.6** (GitHub Copilot in VS Code) — Pong, Breakout, then the original METEOR STORM with its autonomous debugging including memory-layout fixes
  - **OpenAI GPT-5.5** — Dreadline (mixed C and assembly, the asset pipeline, the System 1 test bed) and Sky Miner
  - **OpenAI Codex** — DEEP SIGNAL and a consolidation pass on the toolchain (regression tests, the monitor client), recorded in [CODEX_DIARY.md](CODEX_DIARY.md)
  - **Claude Fable 5** (Claude Code) — ION RIFT, GHOST KEEP, Boulder Rush and its bot, the asset tools
  - **Claude Fable 5.1** (Claude Code) — IRON VEIN, the profiling and filming tools
  - **Claude Fable 5.2** (Claude Code) — FULGOR and its screen-against-map checker
  - **Claude Opus 5.5** (Claude Code) — the Christmas 2026 demo, the FULGOR articles and closing checks
- **Agent harness**: Claude Code (terminal or VS Code extension) since summer 2026, and OpenAI Codex; GitHub Copilot agent mode and Cursor earlier
- **Compiler**: `cc65` (6502/6510 cross-compiler, C and assembly; `-Or` puts `register` pointers in zero page, which matters)
- **Emulator**: `VICE` (`x64`, tested with 3.7.1) in remote monitor mode on port 6510
- **VLM**: Ollama with a local vision model — `gemma4:12b-it-qat` at the time of writing (`qwen3-vl` and its cloud variant are retired; pass `-m` or set `OLLAMA_MODEL`). Its reading of C64 text is unreliable, so the agent cross-checks against screen RAM.
- **Bridge**: Python 3 scripts handling socket communication, screenshots, visual feedback, asset generation and filming

## Getting Started

### Prerequisites
- **cc65**: Cross-compiler suite.
- **VICE**: Commodore emulator (must support `-remotemonitor`).
- **Python 3** with Pillow (asset tools), `ffmpeg` (GIFs), Ollama (visual checks).

### Installation

```bash
# Clone the repo
git clone https://github.com/dexmac221/C64AIToolChain.git
cd C64AIToolChain

# Install dependencies (Linux)
sudo apt install cc65 vice python3 ffmpeg
pip install -r requirements.txt
```

The Debian/Ubuntu `vice` package is built without the C64 ROMs (it is a `+dfsg` package in `contrib`), so VICE will not start a C64 until they are added: copy `kernal`, `basic` and `chargen` from the `data/C64` folder of the [VICE source release](https://vice-emu.sourceforge.io/) into `/usr/share/vice/C64`.

### Quick Start — Play a Game

Every game directory includes a pre-compiled `.prg` file and a launcher:

```bash
cd ironvein
./run_vice.sh          # joystick in port 2; idle for a while and the autopilot plays
```

The launchers clear the environment variables that a snap-packaged VS Code leaks into its terminal (they make VICE crash at start with a glibc error), keep the sound server, and start windowed. If VICE dies on launch from an IDE terminal, copy the `env -u …` line from `ironvein/run_vice.sh`; see also [PROJECTINFO.md](PROJECTINFO.md).

### The AI Development Workflow

1.  **Launch the environment** — VICE with the remote monitor:
    ```bash
    cd snake
    ./run_vice.sh
    ```

2.  **Look** — in a separate terminal, the Python bridge shows the C64 screen as ASCII, so an agent can verify the game state without eyes; `vlm_look.py` adds the eyes:
    ```bash
    python3 ai_toolchain.py
    python3 vlm_look.py -m gemma4:12b-it-qat
    ```

3.  **Iterate** — modify the source, rebuild, hot-reload:
    ```bash
    ./build.sh && python3 reload_game.py
    ```
    The loader detects the literal BASIC `SYS` entrypoint and verifies the PRG bytes in RAM before starting. For a program without a supported BASIC stub, pass `--start HEX` explicitly.

4.  **Play it from outside** — the newer games OR a byte at `$033C` into the joystick (up 1, down 2, left 4, right 8, fire 16; the game clears it after reading, so it is edge-triggered) and hold bits at `$033E`. GHOST KEEP, ION RIFT and IRON VEIN add teleport hooks (`$0340`/`$0341`) so a bot or a film script can jump to a section. Through the monitor: `> 033c 10` is one press of fire.

The rules the agents are held to are in [AGENT_RULES.md](AGENT_RULES.md); the practical guide is [AGENT_HOWTO.md](AGENT_HOWTO.md); the original development notes are [AI_DEVELOPMENT.md](AI_DEVELOPMENT.md) and [AI_COMPARISON.md](AI_COMPARISON.md).

## Toolchain Components

### `run_vice.sh`
Launcher wrapper: `./run_vice.sh path/to/game.prg` from the repo root, or `./run_vice.sh` inside a game directory. The root script defers to `run_vice_generic.sh` (which clears the worst of the IDE environment and pins the emulator speed); the per-game scripts in the newer directories carry the fuller environment recipe.

### `ai_toolchain.py`
The eyes of the system, text edition. It connects to `localhost:6510`, dumps the screen RAM range `$0400-$07E7`, and renders it as ASCII. This lets an agent verify what is written on screen, exactly, which a vision model cannot always do.

### `vlm_look.py` and `look_screen.py`
The visual feedback loop. `vlm_look.py` takes a screenshot from VICE, sends it to a local Ollama vision model and returns a structured analysis of the game state (sprites, text, glitches); `look_screen.py` converts the screenshot to ASCII art for text-only models. Between them and the screen RAM dump, the agent "sees" the game screen. The human's eye still outranks all three.

### `reload_game.py`
The hands of the system. It loads and verifies the PRG in one monitor connection, then starts at its BASIC SYS entrypoint, preserving the emulator window. A failed load/verification resets the machine instead of executing unverified bytes. It does not restore arbitrary previous machine state.

### `async_agent_control.py`
The fast/slow gameplay testing loop. A local System 1 controller samples VICE hardware state at high frequency, watches sprite registers, collisions, sprite pointers, and screen RAM, then accumulates a Surprise/Frustration score. When the score crosses a threshold, it can either stop and write an interrupt JSON for deliberate inspection, or keep the gameplay thread running while archiving interrupt events and dispatching them to System 2 asynchronously.

```bash
# Observe Dreadline once
python3 async_agent_control.py --game dreadline --once

# Run until a slow-loop interrupt is generated
python3 async_agent_control.py --game dreadline --threshold 12

# Let System 1 drive Dreadline through its monitor-written agent input byte
./run_vice.sh dreadline/dreadline.prg
python3 async_agent_control.py --game dreadline --control vice-memory --start-fire-frames 20 --max-frames 300

# Keep the game running and send archived interrupt events to System 2 in the background
python3 async_agent_control.py --game dreadline --system1 neural --neural-model .agent_control/system1_dreadline.pt --control vice-memory --start-fire-frames 20 --interrupt-mode continue --interrupt-cooldown-frames 30 --system2-script system2_ollama.py --system2-model deepseek-v4-flash:cloud --max-frames 300

# Train and use a neural System 1 distilled from synthetic heuristic data
python3 neural_system1.py train --output .agent_control/system1_dreadline.pt
python3 async_agent_control.py --game dreadline --system1 neural --neural-model .agent_control/system1_dreadline.pt --control vice-memory --start-fire-frames 20 --max-frames 300

# Ask an Ollama cloud model to analyze the latest slow-loop interrupt
python3 system2_ollama.py --model deepseek-v4-flash:cloud --escalate-model deepseek-v4-pro:cloud
```

Safety note: `--once` leaves VICE paused by default, and the fast loop clamps overly aggressive sampling intervals unless `--unsafe-fast` is explicitly used. VICE 3.7.1's monitor also wedges under hundreds of short connections, so long runs are better served by the games' own demo modes.

Full architecture: [ASYNC_AGENT_CONTROL.md](ASYNC_AGENT_CONTROL.md) · Article: [articles/SYSTEM1_GAME_UNDERSTANDING.md](articles/SYSTEM1_GAME_UNDERSTANDING.md)

### `img2sprite.py`
Turns any picture into the 12×21 multicolour grid the games' `assetgen.py`
already eats. A sprite is 63 bytes with four states per cell — transparent,
`$D025`, `$D026`, and the sprite's own colour — so the script's whole job is
spending that budget: mask the subject, average it down, and fit every cell to
the nearest of the three inks (brute-forcing the palette when you let it
choose).

```bash
./img2sprite.py knight.png --name ART_STAND --preview /tmp/k.png
./img2sprite.py zombie.png --stretch --ink 5 --outline   # shape only
```

It is exact — round-tripping a hand-drawn sprite through a rendered PNG gives
back all 21 rows unchanged — but exactness is not the same as usefulness. What
survives 12×21 is a bold shape with real tonal structure; realistic figures,
spread wings and heraldry arrive as mush, whatever generated or drew them. See
[img2sprite_examples.png](articles/img2sprite_examples.png).

### `img2mosaic.py`
The same job for character-mode pictures: any image into mosaic characters,
one colour per cell, each cell split into blocks that are on or off. Two
targets: `vdc`, the C128's 80-column VDC with VDC3D's 256 mosaic characters
(2×4 blocks a cell, the 16 RGBI colours), and `c64`, PETSCII's quarter blocks
(2×2 a cell, the 16 screen codes read from the character ROM, colour RAM on
`$D021`). It masks the subject (transparency, or the corners' colour flooded
in from the edges, so a highlight the colour of the backdrop survives), keeps
the aspect the screen shows, quantises every block with a "redmean" colour
distance, and gives each cell the colour that is wrong by the least over its
blocks — unless the cell holds a `--keep` colour, which always wins: eyes and
lights are what make a small sprite read. With `--pattern` the colour and the
blocks are chosen together, as bitmap converters do with their two colours a
cell: a block is on only where it is nearer the cell's colour than the
background, so dark outlines stay dark and shading becomes a pattern.
`--shadow` also drops the backdrop's shadow, `--smooth` lone odd cells.
There are well-tested converters for the C64's own modes - [retropixels](https://github.com/micheldebree/retropixels),
[png2prg](https://github.com/staD020/png2prg) (bitmaps, charsets, PETSCII,
sprites) - and none for the VDC; this one borrows their idea for its
one-colour cells.

```bash
./img2mosaic.py drone.png --sizes 8,16,24,32,48 --square --keep 9,15 --preview /tmp/d.png
./img2mosaic.py logo.png --target c64 --cells 40x10 --c logo.h --name LOGO
./img2mosaic.py boss.png --blocks 64x0 --asm boss.s --colmajor
```

Output: a preview at 4:3 (PETSCII drawn from the real ROM), ca65 source, a C
header for cc65, JSON. It is exact on exact pictures (`tests/test_img2mosaic.py`
round-trips random mosaics of both targets through a rendered image), and made
for pictures from an image generator: ask for a strong silhouette, flat
colours and a plain background, because 2×4 blocks keep the shape and a few
colour areas, not the detail. VDC3D picks up `vdc3d/art/drone.png` through it
(see [vdc3d/README.md](vdc3d/README.md)).

### `retro.py`
[retropixels](https://github.com/micheldebree/retropixels) (Michel de Bree,
MIT) inside the toolchain: pictures into C64 sprites and C64 bitmaps with a
perceptual colour space, Bayer dithering and the usual palettes, choosing the
colours itself. It is pinned in `tools/retropixels` (`cd tools/retropixels &&
npm install`; the project was archived in 2026, the npm package works). In
front, the subject is masked as `img2mosaic.py` does (`--shadow` for an image
generator's backdrop shadow); behind, sprites come back as the ASCII rows the
games' `assetgen.py` eat, with the colours it chose, and bitmaps as Koala /
Art Studio files or, with `--prg`, a C64 program that shows the picture.

```bash
./retro.py bitmap title.png --keep-bg --prg /tmp/title.prg   # x64sc /tmp/title.prg
./retro.py bitmap title.png --out title.kla --preview /tmp/t.png
./retro.py sprite wasp.png --name WASP1 --shadow 0.35 --ascii /tmp/w.txt --preview /tmp/w.png
```

Where it pays: whole pictures. A 160×200 Koala made from an image generator's
landscape looks like a C64 title screen. Where it does not: a 12×21 sprite
from the same generator comes out as mush, and retropixels can't be told a
game's fixed `$D025`/`$D026` (`img2sprite.py` can). It also fails on pictures
of fewer than three colours (a bug in 0.9.11; `retro.py` says so).

### `comfygen.py`
Pictures from a ComfyUI server, for when nobody draws: it takes a workflow
saved in ComfyUI's interface, turns it into the API format with the server's
own node definitions (widgets to inputs, seed controls skipped, notes dropped,
bypassed nodes passed through), puts in a prompt and a seed, queues one job a
seed and downloads what the SaveImage nodes wrote. The server is left as it
is: only its queue gets work.

```bash
export COMFYUI_URL=http://host:8188
./comfygen.py --workflow PixelArtXL --seeds 1-8 --out /tmp/drone \
    --prompt "pixel art, a floating robot drone, minimalist, large simple shapes" \
    --negative "3d render, realistic, detailed, shadow"
./comfygen.py --workflow PixelArtXL --dump        # the API form, to check
```

Then `img2mosaic.py` or `img2sprite.py`. What helps at 2×4 or 12×21: ask
for few large shapes and no shadow, and keep the subject filling the frame;
pixel-art models like panels and small lights, which become noise.

### `assetsheet.py`
The other direction, and the more useful one. Art authored as ASCII inside a
game's `assetgen.py` is only ever seen 21 pixels tall inside a screenshot —
which is to say, never seen. This draws every sprite and tile magnified, in the
colours the game actually sets, on the game's own background.

```bash
./assetsheet.py ghosts/assetgen.py --out /tmp/sheet.png
./assetsheet.py ghosts/assetgen.py --strip ART_RUN1,ART_RUN2 --scale 14
./assetsheet.py ironvein/assetgen.py --sprite-col HERO=14,DRONE=13 --only HERO
./assetsheet.py ghosts/assetgen.py --tiles --grid
```

It paid for itself the first time it was run: GHOST KEEP's knight and its
zombies turned out to be [the same silhouette in two
colours](articles/ghostkeep_sprite_redraw.png), which had been mistaken for a
scrolling problem. IRON VEIN's hero was drawn as a strip on it before it was
ever compiled.

### `record_gif.py`
Film a running VICE through its monitor and make a GIF. Every frame is the
emulator's own screenshot, so nothing on top of its window gets in; between
captures the game runs at full speed. Monitor commands can be scheduled, and
the games' agent hooks (teleports, held joystick bits) become the script:

```bash
./record_gif.py --out ironvein/ironvein_demo.gif --seconds 36 \
    --at "8:> 0341 02" --at "17:> 0341 03" --at "26:> 0341 04"
```

### `screenshot.sh`
Capture screenshots from VICE via the remote monitor. Supports multiple formats.

```bash
# Take a PNG screenshot (default)
./screenshot.sh myscreen

# Take a GIF screenshot
./screenshot.sh myscreen 3

# Formats: 0=BMP, 1=PCX, 2=PNG, 3=GIF, 4=IFF
```

## Articles

*   [Claude Fable 5.2 vs. the Commodore 64: We Have a Real Winner](articles/FULGOR_TOWARDS_AI.md) — FULGOR
*   [Claude Fable 5.2 contro il Commodore 64: abbiamo un vero vincitore](articles/FULGOR_MEDIUM_IT.md) — FULGOR, Italian
*   [Un gioco per C64 scritto da Codex: le difficoltà dietro DEEP SIGNAL](articles/DEEP_SIGNAL_MEDIUM_IT.md) — DEEP SIGNAL, Italian
*   [IRON VEIN: an 8-way scroller on the C64, built by an agent that had to measure everything](articles/IRONVEIN_8WAY.md)
*   [System 1 for C64 Games: a fast reflex layer that teaches the agent what the game means](articles/SYSTEM1_GAME_UNDERSTANDING.md)
*   [Fable benchmark: ION RIFT and the scrolling engine](articles/FABLE_BENCHMARK.md)
*   [Dreadline](articles/DREADLINE.md) · [METEOR STORM: full creative process log](articles/METEOR_STORM.md)
*   [The Commodore 64 Constraint: Why Gemini 3 is the First AI to Beat the Tetris Test](https://medium.com/@gianlucabailo/the-commodore-64-constraint-why-gemini-3-is-the-first-ai-to-beat-the-tetris-test-6db84609ae15)
*   [I Made Claude and Gemini Write Tetris for a 1982 Computer](https://medium.com/@gianlucabailo/i-made-claude-and-gemini-write-tetris-for-a-1982-computer-cc5c85936f8d)
*   [Claude 4.6 and the Commodore 64: When an LLM Writes, Builds, and Playtests Its Own Game](https://medium.com/ai-advances/claude-4-6-and-the-commodore-64-when-an-llm-writes-builds-and-playtests-its-own-game-bdeb9dca3c74)

## Toolchain regression checks and development diary

Python tooling requires Python 3.10+. Run the regression suite (the picture tests need Pillow and cc65):

```bash
pip install -r requirements.txt
python3 -B -m unittest discover -s tests -v
```

The optional neural controller additionally needs `pip install -r requirements-neural.txt`.
For an opt-in live check, `python3 -B tests/vice_smoke.py` launches its own VICE
on port 6521, verifies four PRGs, measures emulated cycles against wall time,
captures screenshots, and stops that instance. It requires VICE, its ROMs and
a graphical display. Results go to `articles/codex-evidence/`.

The shared monitor client requires a context for paused transactions. It never
closes a live paused monitor connection without first leaving the monitor; this
avoids an error loop reproduced with VICE 3.7.1. One-shot controller captures and
stop-mode interrupts resume VICE on process exit; inspect the saved capture.

Policy files are validated and published atomically. The running heuristic
controller adopts valid edits on its next sample and retains the last valid
policy on malformed edits. Memory-backed input is cleared when control ends.

[Codex development diary](CODEX_DIARY.md) records the changes, the monitor
regression introduced during this work, its fix, and the planned from-scratch
game experiment. [Recorded live results](articles/codex-evidence/vice-smoke.json)
are smoke checks, not gameplay or frame-rate certification.

## License
MIT
