# Asynchronous Agent Control

This document describes the next-level gameplay evaluation loop for the C64 AI toolchain: a dual-speed controller where a lightweight local process handles fast reactions and the AI agent only wakes up when the local loop becomes confused.

## Goal

The AI agent should not try to play a C64 game frame by frame. The frame-rate control problem is too fast, too noisy, and too low-level for an LLM. Instead, the toolchain separates control into two loops:

- **Fast loop / System 1**: `async_agent_control.py` samples VICE state, applies cheap survival heuristics, and computes a Surprise/Frustration score `R`.
- **Slow loop / System 2**: the AI agent reads an interrupt JSON when `R` crosses a threshold, diagnoses the semantic failure, and edits the policy that guides the fast loop. This can run either as a deliberate stop point or as a background event stream while gameplay continues.

This turns gameplay testing into an event-driven debugging problem instead of a frame-by-frame joystick problem.

## Fast Loop

The fast loop connects to the VICE remote monitor on port `6510` and repeatedly reads:

- VIC-II sprite registers: `$D000-$D01F`
- Sprite collisions: `$D01E`
- Sprite/background collisions: `$D01F`
- Sprite pointers: `$07F8-$07FF` for default VIC bank games, or `$47F8-$47FF` for Dreadline
- Screen RAM: `$0400-$07E7` for default games, or `$4400-$47E7` for Dreadline

From this state it derives:

- active sprite positions
- nearest threat to sprite 0
- sprite pointer stagnation
- screen hash stagnation
- hardware collision pressure
- a rising Surprise/Frustration metric `R`

## Slow Loop Interrupt

When `R` exceeds the configured threshold, the fast loop always updates `.agent_control/interrupt.json` with:

- exact trigger reasons
- current policy parameters
- sprite positions and pointers
- collision registers
- screen hash
- raw monitor dumps
- a semantic prompt for the AI agent

In the default `--interrupt-mode stop`, the controller saves the captured state and stops. VICE resumes when the monitor context closes; inspect the saved interrupt. Leaving VICE 3.7.1 paused while disconnecting its text monitor reproduced a network error loop, so detached pause is no longer used.

In `--interrupt-mode continue`, the fast loop also archives each nonfatal interrupt as its own event under `.agent_control/interrupt_events/`, enforces a frame cooldown between events, resumes VICE immediately, and can launch `system2_ollama.py` asynchronously for each archived event. This keeps a continuous gameplay thread alive while System 2 reasons in the background.

The agent then updates `.agent_control/policy.json`, for example by changing danger radii, target Y, firing alignment, or surprise weights. The running loop reloads valid policies before each sample; invalid edits retain the last valid policy and produce a diagnostic. System 2 publishes validated patches atomically.

## Basic Usage

Start a game in VICE with the remote monitor enabled:

```bash
./run_vice.sh dreadline/dreadline.prg
```

Run one Dreadline state capture:

```bash
python3 async_agent_control.py --game dreadline --once
```

`--once` reads a coherent state while paused and resumes VICE when its context closes. `--resume-after-once` resumes immediately after the read. Neither option leaves a disconnected monitor paused. Keep emulator speed at 100% and warp disabled through the launcher.

Run the fast loop for 300 samples without sending input:

```bash
python3 async_agent_control.py --game dreadline --max-frames 300
```

The loop defaults to a CPU-safe `0.25s` sampling interval and clamps intervals below `0.20s`. Use `--unsafe-fast` only for short experiments where you are watching system load.

The root VICE launcher also starts VICE with warp disabled (`+warp +autostart-warp`) so autostart or monitor activity cannot silently peg the host CPU.

The launcher accepts extra VICE arguments through `VICE_EXTRA_ARGS`. This keeps normal runs simple while allowing controlled test launches:

```bash
VICE_EXTRA_ARGS='-joydev2 1' ./run_vice.sh dreadline/dreadline.prg
```

Run until an interrupt is generated:

```bash
python3 async_agent_control.py --game dreadline --threshold 12
```

The generated files live under `.agent_control/`:

```text
.agent_control/policy.json
.agent_control/interrupt.json
.agent_control/interrupt_events/
.agent_control/system2_events/
```

Continuous nonfatal interrupts with asynchronous System 2 diagnosis:

```bash
./run_vice.sh dreadline/dreadline.prg
python3 async_agent_control.py --game dreadline --system1 neural --neural-model .agent_control/system1_dreadline.pt --control vice-memory --start-fire-frames 20 --interrupt-mode continue --interrupt-cooldown-frames 30 --system2-script system2_ollama.py --system2-model deepseek-v4-flash:cloud --max-frames 300
```

Use `--system2-max-pending` to cap concurrent background diagnoses. If the backlog is full, the interrupt event is still archived and gameplay continues.

## Optional Reactive Control

Observation works with only VICE remote monitor access. Actual joystick control depends on the local emulator input setup.

The script supports a generic `xdotool` keyboard backend. It holds and releases keys as the fast-loop action set changes:

```bash
python3 async_agent_control.py --game dreadline --control xdotool
```

Use this only when VICE is configured so keyboard keys control joystick port 2. The default key map is:

| Action | Key |
|--------|-----|
| Up | `Up` |
| Down | `Down` |
| Left | `Left` |
| Right | `Right` |
| Fire | `space` |

For Dreadline, prefer the native agent input byte. The game reads `$033C` as joystick bits when nonzero, and falls back to joystick port 2 when the byte is zero. This avoids host keyboard focus, numpad mapping, and accidental emulator hotkeys:

```bash
./run_vice.sh dreadline/dreadline.prg
python3 async_agent_control.py --game dreadline --control vice-memory --start-fire-frames 20 --max-frames 300
```

The byte uses the cc65 C64 joystick mask layout:

| Action | Bit |
|--------|-----|
| Up | `$01` |
| Down | `$02` |
| Left | `$04` |
| Right | `$08` |
| Fire | `$10` |

For games without native agent input, VICE's built-in numpad joystick is still available. Start VICE with native joystick port 2 mapped to the numpad, then run the controller with the `vice-numpad` backend:

```bash
VICE_EXTRA_ARGS='-joydev2 1' ./run_vice.sh dreadline/dreadline.prg
python3 async_agent_control.py --game dreadline --control vice-numpad --start-fire-frames 20 --max-frames 300
```

The `vice-numpad` backend uses VICE's default numpad joystick keys:

| Action | Key |
|--------|-----|
| Up | `KP_8` |
| Down | `KP_2` |
| Left | `KP_4` |
| Right | `KP_6` |
| Fire | `KP_0` |

Use `--start-fire-frames N` for games like Dreadline where fire starts manual play from the title screen. Dreadline needs a long enough fire window for the title loop to see the press, then a release so it can leave the title screen; `--start-fire-frames 20` is the verified value. With `--control vice-memory`, frame zero writes that fire byte through the normal monitor read/write cycle, so start the controller immediately after launching VICE to leave the title screen before demo autoplay engages. Use `--pulse-input` if a game reacts better to taps than held inputs. If VICE does not have focus, pass a window id with `--xdotool-window`; for example, use `xdotool search --name VICE` to find candidate windows. If keyboard-to-joystick mapping is not configured, run with `--control none`. The loop still evaluates gameplay and produces useful interrupts.

## Neural System 1

The heuristic System 1 can be distilled into a small neural controller. `neural_system1.py` generates synthetic Dreadline-like sprite situations, labels them with the current local heuristic, and trains a compact MLP to predict the action bits `up`, `down`, `left`, `right`, and `fire`.

Train the model:

```bash
python3 neural_system1.py train --output .agent_control/system1_dreadline.pt
```

Run the fast loop with the neural policy:

```bash
./run_vice.sh dreadline/dreadline.prg
python3 async_agent_control.py --game dreadline --system1 neural --neural-model .agent_control/system1_dreadline.pt --control vice-memory --start-fire-frames 20 --max-frames 300
```

The model is intentionally tiny and local. It is not meant to replace System 2; it replaces only the fast reflex layer. When the neural policy drifts into a confusing state, the same Surprise/Frustration interrupt still wakes the slow agent.

## Agent Workflow

When an interrupt appears, the AI agent should:

1. Read `.agent_control/interrupt.json`.
2. Inspect `reasons`, `state.sprites`, `state.collision_sprites`, `state.collision_background`, and `semantic_prompt`.
3. Diagnose the failure at the gameplay level.
4. Edit `.agent_control/policy.json`.
5. Restart the fast loop, or in continuous mode review the archived event stream and background System 2 outputs without stopping play.

`system2_ollama.py` automates the first diagnosis pass by sending a compact interrupt summary to an Ollama model and saving structured output:

```bash
python3 system2_ollama.py --model deepseek-v4-flash:cloud --escalate-model deepseek-v4-pro:cloud
```

The response is written to `.agent_control/system2_response.json` for direct one-shot runs, or to `.agent_control/system2_events/*.json` when `async_agent_control.py` launches System 2 per interrupt event. By default, policy patches are proposed but not applied. Use `--apply-policy` only after reviewing the suggested patch:

```bash
python3 system2_ollama.py --model deepseek-v4-flash:cloud --apply-policy
```

The tested DeepSeek Flash run analyzed a stale interrupt in about 19 seconds, produced semantic tags, proposed a conservative policy patch, and did not leave any Ollama model loaded locally. Use `--include-monitor` when a failure needs raw monitor text; the default prompt omits it to keep cloud calls fast.

Example diagnosis:

```text
The current vertical evasion rule reacts too late to side-entering drones. Increase danger_radius_x, reduce target_y bias, and widen fire_alignment_y so the ship starts avoidance sooner while still shooting aligned targets.
```

Example policy adjustment:

```json
{
  "target_y": 118,
  "danger_radius_x": 58,
  "danger_radius_y": 34,
  "evade_step": 10,
  "fire_when_aligned": true,
  "fire_alignment_y": 16,
  "prefer_vertical_centering": true,
  "frustration_decay": 0.88,
  "collision_weight": 6.0,
  "background_collision_weight": 3.0,
  "pointer_stagnation_weight": 1.5,
  "screen_anomaly_weight": 1.0,
  "threat_weight": 2.5
}
```

## Why This Matters

The toolchain can already build, launch, screenshot, and inspect a C64 program. This architecture adds a missing layer: autonomous gameplay pressure. The fast loop can discover when a game is unfair, stagnant, too fast, or tactically confusing, then hand a compact failure state to the slow loop for strategy changes.

That is much closer to real playtesting than asking an AI agent to look at isolated screenshots.

## Policy validation and optional dependencies

Use Python 3.10+. The heuristic controller and regression tests need only the
standard library. Install `requirements.txt` for image/Ollama tools and
`requirements-neural.txt` for the optional PyTorch controller.

Policy booleans must be JSON booleans. Geometry fields must be integers:
`target_y` 0..255, `danger_radius_x` 1..511, `danger_radius_y` and `evade_step`
1..255, `fire_alignment_y` 0..255. Decay is 0..1 and weights are 0..100.
Nonfinite numbers are rejected. Unknown keys are ignored for compatibility.
A malformed initial policy stops startup; a malformed live edit retains the
last valid policy. Publication is atomic; use one System 2 writer per policy
(the default pending-job limit is one) to avoid competing read/modify/write updates.
