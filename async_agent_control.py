#!/usr/bin/env python3
"""
async_agent_control.py - dual-speed C64 gameplay observer/controller

This tool implements the C64AIToolChain fast/slow loop architecture:

- Fast loop: local reactive monitoring and optional heuristic input control.
- Surprise accumulator: raises R when hardware/game state becomes unstable.
- Slow loop interrupt: writes a JSON state bundle for an AI agent to inspect.

The script does not require an LLM to act every frame. It runs locally against
VICE's remote monitor and only emits an interrupt when the local heuristic is
out of its depth.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
from policy_io import atomic_json, validate_patch
from vice_monitor import ViceMonitor, parse_monitor_bytes

try:
    from neural_system1 import NeuralSystem1Policy
except ImportError:
    NeuralSystem1Policy = None


VICE_HOST = "127.0.0.1"
VICE_PORT = 6510
MIN_SAFE_INTERVAL = 0.20
CONTROL_BACKENDS = ("none", "xdotool", "vice-numpad", "vice-memory")
AGENT_INPUT_ADDRESS = 0x033C
DEFAULT_SYSTEM2_MODEL = "deepseek-v4-flash:cloud"

KEYMAPS = {
    "xdotool": {
        "up": "Up",
        "down": "Down",
        "left": "Left",
        "right": "Right",
        "fire": "space",
    },
    "vice-numpad": {
        "up": "KP_8",
        "down": "KP_2",
        "left": "KP_4",
        "right": "KP_6",
        "fire": "KP_0",
    },
}

ACTION_MASKS = {
    "up": 0x01,
    "down": 0x02,
    "left": 0x04,
    "right": 0x08,
    "fire": 0x10,
}

DREADLINE_DEFAULTS = {
    "screen_start": 0x4400,
    "screen_end": 0x47E7,
    "sprite_pointer_start": 0x47F8,
    "sprite_pointer_end": 0x47FF,
}

GENERIC_DEFAULTS = {
    "screen_start": 0x0400,
    "screen_end": 0x07E7,
    "sprite_pointer_start": 0x07F8,
    "sprite_pointer_end": 0x07FF,
}


@dataclass
class SpriteState:
    sprite_id: int
    x: int
    y: int
    enabled: bool
    pointer: int | None = None


@dataclass
class FrameState:
    frame_index: int
    timestamp: float
    sprite_enable: int
    sprite_multicolor: int
    collision_sprites: int
    collision_background: int
    sprite_pointers: list[int]
    sprites: list[SpriteState]
    screen_hash: str
    raw_vic: list[int]


@dataclass
class HeuristicPolicy:
    target_y: int = 128
    danger_radius_x: int = 42
    danger_radius_y: int = 28
    evade_step: int = 12
    fire_when_aligned: bool = True
    fire_alignment_y: int = 12
    prefer_vertical_centering: bool = True
    frustration_decay: float = 0.90
    collision_weight: float = 6.0
    background_collision_weight: float = 3.0
    pointer_stagnation_weight: float = 1.5
    screen_anomaly_weight: float = 1.0
    threat_weight: float = 2.0


def default_policy_for_game(game: str) -> HeuristicPolicy:
    policy = HeuristicPolicy()
    if game == "dreadline":
        policy.background_collision_weight = 0.25
        policy.danger_radius_x = 58
        policy.danger_radius_y = 34
        policy.fire_alignment_y = 16
        policy.threat_weight = 2.5
    return policy


def read_state(
    monitor: ViceMonitor,
    frame_index: int,
    layout: dict[str, int],
    resume: bool = True,
    write_command: str | None = None,
) -> FrameState:
    pointer_command = f"m {layout['sprite_pointer_start']:04x} {layout['sprite_pointer_end']:04x}"
    screen_command = f"m {layout['screen_start']:04x} {layout['screen_end']:04x}"
    commands = ["bank cpu", "m d000 d01f", pointer_command, screen_command]
    if write_command:
        responses = monitor.command_sequence_with_write(commands, write_command, resume=resume)
    else:
        responses = monitor.command_sequence(commands, resume=resume)

    vic_response = responses["m d000 d01f"]
    pointers_response = responses[pointer_command]
    screen_response = responses[screen_command]

    vic = parse_monitor_bytes(vic_response, 0xD000, 0x20)
    pointers = parse_monitor_bytes(pointers_response, layout["sprite_pointer_start"], 8)
    screen = parse_monitor_bytes(
        screen_response,
        layout["screen_start"],
        layout["screen_end"] - layout["screen_start"] + 1,
    )

    sprite_enable = vic[0x15]
    sprite_hi_x = vic[0x10]
    sprites: list[SpriteState] = []
    for sprite_id in range(8):
        low_x = vic[sprite_id * 2]
        high_x = 256 if (sprite_hi_x & (1 << sprite_id)) else 0
        sprites.append(
            SpriteState(
                sprite_id=sprite_id,
                x=low_x + high_x,
                y=vic[(sprite_id * 2) + 1],
                enabled=bool(sprite_enable & (1 << sprite_id)),
                pointer=pointers[sprite_id] if sprite_id < len(pointers) else None,
            )
        )

    return FrameState(
        frame_index=frame_index,
        timestamp=time.time(),
        sprite_enable=sprite_enable,
        sprite_multicolor=vic[0x1C],
        collision_sprites=vic[0x1E],
        collision_background=vic[0x1F],
        sprite_pointers=pointers,
        sprites=sprites,
        screen_hash=hashlib.sha1(bytes(screen)).hexdigest(),
        raw_vic=vic,
    )


def load_policy(path: Path, defaults: HeuristicPolicy | None = None) -> HeuristicPolicy:
    policy_defaults = defaults or HeuristicPolicy()
    if not path.exists():
        save_policy(path, policy_defaults)
    data = validate_patch(json.loads(path.read_text()))
    merged = asdict(policy_defaults)
    merged.update({key: value for key, value in data.items() if key in merged})
    return HeuristicPolicy(**merged)


def save_policy(path: Path, policy: HeuristicPolicy) -> None:
    atomic_json(path, validate_patch(asdict(policy)))


def refresh_policy(path, current, defaults):
    """Retain the last valid policy on partial/invalid external edits."""
    try:
        if not path.exists():
            return current
        return load_policy(path, defaults)
    except (ValueError, OSError) as error:
        print(f'Policy update rejected; retaining last valid policy: {error}', file=sys.stderr)
        return current


class SurpriseAccumulator:
    def __init__(self, policy: HeuristicPolicy) -> None:
        self.policy = policy
        self.value = 0.0
        self.last_state: FrameState | None = None
        self.pointer_stagnation_frames = 0
        self.screen_stagnation_frames = 0

    def update(self, state: FrameState) -> tuple[float, list[str]]:
        reasons: list[str] = []
        self.value *= self.policy.frustration_decay

        if state.collision_sprites:
            self.value += self.policy.collision_weight
            reasons.append(f"sprite collision register nonzero: ${state.collision_sprites:02x}")

        if state.collision_background:
            self.value += self.policy.background_collision_weight
            reasons.append(f"background collision register nonzero: ${state.collision_background:02x}")

        player = state.sprites[0]
        nearest_threat = nearest_enabled_threat(state)
        if nearest_threat:
            horizontal_gap = abs(nearest_threat.x - player.x)
            vertical_gap = abs(nearest_threat.y - player.y)
            if horizontal_gap < self.policy.danger_radius_x and vertical_gap < self.policy.danger_radius_y:
                horizontal_pressure = (self.policy.danger_radius_x - horizontal_gap) / self.policy.danger_radius_x
                vertical_pressure = (self.policy.danger_radius_y - vertical_gap) / self.policy.danger_radius_y
                threat_pressure = horizontal_pressure * vertical_pressure
                self.value += self.policy.threat_weight * threat_pressure
                reasons.append(
                    f"threat sprite {nearest_threat.sprite_id} close to player: "
                    f"dx={horizontal_gap}, dy={vertical_gap}, pressure={threat_pressure:.2f}"
                )

        if self.last_state:
            if state.sprite_pointers == self.last_state.sprite_pointers:
                self.pointer_stagnation_frames += 1
            else:
                self.pointer_stagnation_frames = 0

            if state.screen_hash == self.last_state.screen_hash:
                self.screen_stagnation_frames += 1
            else:
                self.screen_stagnation_frames = 0

            if self.pointer_stagnation_frames > 90 and any(sprite.enabled for sprite in state.sprites):
                self.value += self.policy.pointer_stagnation_weight
                reasons.append(f"sprite pointers stagnant for {self.pointer_stagnation_frames} frames")

            if self.screen_stagnation_frames > 90:
                self.value += self.policy.screen_anomaly_weight
                reasons.append(f"screen hash stagnant for {self.screen_stagnation_frames} frames")

        self.last_state = state
        return self.value, reasons


def nearest_enabled_threat(state: FrameState) -> SpriteState | None:
    player = state.sprites[0]
    threats = [sprite for sprite in state.sprites[1:] if sprite.enabled]
    if not threats:
        return None
    return min(threats, key=lambda sprite: abs(sprite.x - player.x) + abs(sprite.y - player.y))


def choose_action(state: FrameState, policy: HeuristicPolicy) -> set[str]:
    actions: set[str] = set()
    player = state.sprites[0]
    threat = nearest_enabled_threat(state)

    if threat and abs(threat.x - player.x) < policy.danger_radius_x:
        if threat.y >= player.y:
            actions.add("up")
        else:
            actions.add("down")
    elif policy.prefer_vertical_centering:
        if player.y < policy.target_y - policy.evade_step:
            actions.add("down")
        elif player.y > policy.target_y + policy.evade_step:
            actions.add("up")

    if threat and policy.fire_when_aligned:
        if threat.x > player.x and abs(threat.y - player.y) <= policy.fire_alignment_y:
            actions.add("fire")

    return actions


class System1Policy:
    def __init__(self, mode: str, neural_model: str | None) -> None:
        self.mode = mode
        self.neural = None
        if mode == "neural":
            if NeuralSystem1Policy is None:
                raise RuntimeError("neural System 1 requires neural_system1.py and torch")
            if not neural_model:
                raise RuntimeError("neural System 1 requires --neural-model")
            self.neural = NeuralSystem1Policy(neural_model)

    def choose_action(self, state: FrameState, policy: HeuristicPolicy) -> set[str]:
        if self.mode == "heuristic":
            return choose_action(state, policy)
        if self.neural is None:
            return choose_action(state, policy)
        return self.neural.choose_action(state, policy)


def apply_startup_actions(actions: set[str], frame_index: int, start_fire_frames: int) -> set[str]:
    if frame_index >= start_fire_frames:
        return actions
    startup_actions = set(actions)
    startup_actions.add("fire")
    return startup_actions


class ControlAdapter:
    def __init__(self, backend: str, monitor: ViceMonitor, window: str | None = None, pulse: bool = False) -> None:
        self.backend = backend
        self.monitor = monitor
        self.window = window
        self.pulse = pulse
        self.held_actions: set[str] = set()
        self.keymap = KEYMAPS.get(backend, {})
        self.memory_value: int | None = None
        if backend in ("xdotool", "vice-numpad") and not shutil.which("xdotool"):
            raise RuntimeError(f"control backend {backend} requires xdotool")

    def apply(self, actions: set[str]) -> None:
        if self.backend == "none":
            return
        if self.backend == "vice-memory":
            self.memory_value = actions_to_joymask(actions)
            return
        if self.pulse:
            self._tap(actions)
            return

        for action in sorted(self.held_actions - actions):
            self._send_key("keyup", action)
        for action in sorted(actions - self.held_actions):
            self._send_key("keydown", action)
        self.held_actions = set(actions)

    def release_all(self) -> None:
        if self.backend == "none":
            return
        if self.backend == "vice-memory":
            if self.memory_value is not None:
                try:
                    self.monitor.command(agent_input_write_value_command(0))
                    self.memory_value = None
                except OSError as error:
                    print(f'Could not release agent input: {error}', file=sys.stderr)
            return
        for action in sorted(self.held_actions):
            self._send_key("keyup", action)
        self.held_actions.clear()

    def _tap(self, actions: set[str]) -> None:
        for action in sorted(actions):
            self._send_key("key", action)

    def _send_key(self, command: str, action: str) -> None:
        key_name = self.keymap.get(action)
        if not key_name:
            return
        command_line = ["xdotool"]
        if self.window:
            command_line.extend(["windowactivate", "--sync", self.window])
        command_line.extend([command, key_name])
        subprocess.run(command_line, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def actions_to_joymask(actions: set[str]) -> int:
    value = 0
    for action in actions:
        value |= ACTION_MASKS.get(action, 0)
    return value


def agent_input_write_command(actions: set[str]) -> str:
    return f"> {AGENT_INPUT_ADDRESS:04x} {actions_to_joymask(actions):02x}"


def agent_input_write_value_command(value: int) -> str:
    return f"> {AGENT_INPUT_ADDRESS:04x} {value & 0xff:02x}"


class FastLoopLock:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.handle = None

    def __enter__(self) -> "FastLoopLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = self.path.open("w")
        try:
            fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("another async_agent_control.py fast loop is already running") from error
        self.handle.write(str(os.getpid()))
        self.handle.flush()
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        if self.handle:
            fcntl.flock(self.handle, fcntl.LOCK_UN)
            self.handle.close()


def write_interrupt(
    interrupt_path: Path,
    state: FrameState,
    surprise: float,
    reasons: list[str],
    policy: HeuristicPolicy,
    monitor_dump: dict[str, str],
) -> None:
    interrupt_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "type": "ASYNC_AGENT_CONTROL_INTERRUPT",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "surprise": surprise,
        "reasons": reasons,
        "semantic_prompt": summarize_failure(state, reasons),
        "policy": asdict(policy),
        "state": {
            **asdict(state),
            "sprites": [asdict(sprite) for sprite in state.sprites],
        },
        "monitor_dump": monitor_dump,
    }
    interrupt_path.write_text(json.dumps(payload, indent=2) + "\n")


def write_interrupt_event(
    interrupt_path: Path,
    events_dir: Path,
    state: FrameState,
    surprise: float,
    reasons: list[str],
    policy: HeuristicPolicy,
    monitor_dump: dict[str, str],
) -> tuple[str, Path]:
    event_id = f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}_f{state.frame_index:05d}"
    event_path = events_dir / f"{event_id}.json"
    write_interrupt(interrupt_path, state, surprise, reasons, policy, monitor_dump)
    event_path.parent.mkdir(parents=True, exist_ok=True)
    event_path.write_text(interrupt_path.read_text())
    return event_id, event_path


def capture_interrupt_dump(
    monitor: ViceMonitor,
    dump_commands: list[str],
    continue_running: bool,
    control_backend: str,
    actions: set[str],
) -> dict[str, str]:
    if continue_running:
        write_command = None
        if control_backend == "vice-memory":
            write_command = agent_input_write_command(actions)
        return monitor.command_sequence_with_write(dump_commands, write_command, resume=True)
    return monitor.pause_with_state(dump_commands)


def wait_for_monitor(monitor: ViceMonitor, timeout_seconds: float, interval: float) -> None:
    deadline = time.time() + timeout_seconds
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            monitor.command_sequence(["m 033c 033c"], resume=True)
            return
        except (OSError, TimeoutError, socket.timeout) as error:
            last_error = error
            time.sleep(interval)
    raise RuntimeError(f"VICE remote monitor did not become ready within {timeout_seconds:.1f}s: {last_error}")


def reap_finished_processes(processes: list[subprocess.Popen]) -> list[subprocess.Popen]:
    return [process for process in processes if process.poll() is None]


def launch_system2_async(args: argparse.Namespace, interrupt_event_path: Path) -> tuple[subprocess.Popen | None, Path, Path]:
    script_path = Path(args.system2_script)
    output_dir = Path(args.system2_output_dir)
    output_path = output_dir / f"{interrupt_event_path.stem}_system2.json"
    log_path = output_dir / f"{interrupt_event_path.stem}_system2.log"

    if not script_path.exists():
        print(f"System2 script not found: {script_path}", file=sys.stderr)
        return None, output_path, log_path

    output_dir.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        str(script_path),
        "--interrupt",
        str(interrupt_event_path),
        "--policy",
        args.policy,
        "--output",
        str(output_path),
        "--model",
        args.system2_model,
        "--timeout",
        str(args.system2_timeout),
    ]
    if args.system2_escalate_model:
        command.extend(["--escalate-model", args.system2_escalate_model])
    if args.system2_include_monitor:
        command.append("--include-monitor")
    if args.system2_apply_policy:
        command.append("--apply-policy")

    with log_path.open("w") as log_handle:
        process = subprocess.Popen(
            command,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    return process, output_path, log_path


def summarize_failure(state: FrameState, reasons: list[str]) -> str:
    player = state.sprites[0]
    threat = nearest_enabled_threat(state)
    if threat:
        threat_text = f"nearest threat sprite {threat.sprite_id} at ({threat.x},{threat.y})"
    else:
        threat_text = "no enabled non-player threat sprite found"
    reason_text = "; ".join(reasons) if reasons else "threshold crossed without a single dominant reason"
    return (
        f"Player sprite at ({player.x},{player.y}); {threat_text}. "
        f"Surprise trigger: {reason_text}. Diagnose whether the current fast-loop heuristic "
        "needs new evasion, firing, target selection, or stabilization parameters."
    )


def select_layout(game: str) -> dict[str, int]:
    if game == "dreadline":
        return dict(DREADLINE_DEFAULTS)
    return dict(GENERIC_DEFAULTS)


def main() -> int:
    parser = argparse.ArgumentParser(description="Asynchronous C64 fast/slow gameplay controller")
    parser.add_argument("--game", default="generic", choices=("generic", "dreadline"))
    parser.add_argument("--host", default=VICE_HOST)
    parser.add_argument("--port", type=int, default=VICE_PORT)
    parser.add_argument("--interval", type=float, default=0.25, help="Fast-loop sample interval in seconds")
    parser.add_argument("--monitor-start-timeout", type=float, default=8.0, help="Seconds to wait for VICE remote monitor before frame 0")
    parser.add_argument("--threshold", type=float, default=12.0, help="Surprise threshold for slow-loop interrupt")
    parser.add_argument("--policy", default=".agent_control/policy.json")
    parser.add_argument("--interrupt", default=".agent_control/interrupt.json")
    parser.add_argument(
        "--interrupt-mode",
        default="stop",
        choices=("stop", "continue"),
        help="Stop on the first interrupt, or keep running and archive interrupt events",
    )
    parser.add_argument(
        "--interrupt-cooldown-frames",
        type=int,
        default=30,
        help="Minimum frames between archived interrupt events in continue mode",
    )
    parser.add_argument(
        "--interrupt-events-dir",
        default=".agent_control/interrupt_events",
        help="Directory for archived interrupt events when interrupts are nonfatal",
    )
    parser.add_argument("--lock", default=".agent_control/fast_loop.lock")
    parser.add_argument("--control", default="none", choices=CONTROL_BACKENDS)
    parser.add_argument("--system1", default="heuristic", choices=("heuristic", "neural"), help="Action policy for the fast loop")
    parser.add_argument("--neural-model", default=".agent_control/system1_dreadline.pt", help="Path to a trained neural System 1 model")
    parser.add_argument("--system2-script", default="", help="Optional path to launch System 2 asynchronously per interrupt event")
    parser.add_argument("--system2-output-dir", default=".agent_control/system2_events", help="Directory for async System 2 JSON/log outputs")
    parser.add_argument("--system2-model", default=DEFAULT_SYSTEM2_MODEL)
    parser.add_argument("--system2-escalate-model", default="")
    parser.add_argument("--system2-timeout", type=float, default=180.0)
    parser.add_argument("--system2-include-monitor", action="store_true")
    parser.add_argument("--system2-apply-policy", action="store_true")
    parser.add_argument(
        "--system2-max-pending",
        type=int,
        default=1,
        help="Max concurrent async System 2 jobs; later interrupts are archived even if dispatch is skipped",
    )
    parser.add_argument("--xdotool-window", help="Optional VICE window id to activate before sending xdotool input")
    parser.add_argument("--pulse-input", action="store_true", help="Tap controls once per frame instead of holding keys")
    parser.add_argument("--start-fire-frames", type=int, default=0, help="Hold fire for the first N samples to start menu-driven games")
    parser.add_argument("--max-frames", type=int, default=0, help="Stop after N frames; 0 means forever")
    parser.add_argument("--once", action="store_true", help="Capture one state and exit")
    parser.add_argument("--resume-after-once", action="store_true", help="Resume immediately after capture (context exit also resumes safely)")
    parser.add_argument("--unsafe-fast", action="store_true", help="Allow intervals below the CPU-safe minimum")
    args = parser.parse_args()

    if args.interval < MIN_SAFE_INTERVAL and not args.unsafe_fast:
        print(
            f"interval {args.interval:.2f}s is below the safe minimum; clamping to {MIN_SAFE_INTERVAL:.2f}s "
            "(use --unsafe-fast to override)",
            file=sys.stderr,
        )
        args.interval = MIN_SAFE_INTERVAL

    policy_path = Path(args.policy)
    interrupt_path = Path(args.interrupt)
    interrupt_events_dir = Path(args.interrupt_events_dir)
    layout = select_layout(args.game)
    try:
        policy = load_policy(policy_path, default_policy_for_game(args.game))
    except (ValueError, OSError) as error:
        print(f"Invalid initial policy: {error}", file=sys.stderr)
        return 1
    monitor = ViceMonitor(args.host, args.port)
    accumulator = SurpriseAccumulator(policy)
    controller = ControlAdapter(args.control, monitor=monitor, window=args.xdotool_window, pulse=args.pulse_input)
    system1 = System1Policy(args.system1, args.neural_model)
    system2_processes: list[subprocess.Popen] = []
    last_interrupt_frame = -max(1, args.interrupt_cooldown_frames)

    print("ASYNC AGENT CONTROL: fast loop online")
    print(
        f"game={args.game} control={args.control} system1={args.system1} "
        f"threshold={args.threshold} interval={args.interval:.2f}s policy={policy_path} interrupt_mode={args.interrupt_mode}"
    )
    if args.system1 == "neural":
        print(f"neural System 1 model={args.neural_model}")
    if args.control == "vice-numpad":
        print("vice-numpad control expects VICE native joystick port 2 to use Numpad: launch with VICE_EXTRA_ARGS='-joydev2 1'")
    if args.control == "vice-memory":
        print(f"vice-memory control writes joystick bits to Dreadline agent input byte ${AGENT_INPUT_ADDRESS:04x}")
    if args.interrupt_mode == "continue":
        print(f"continuous interrupts archive events in {interrupt_events_dir}")
    if args.system2_script:
        print(f"async System2 dispatch enabled via {args.system2_script}")

    try:
        with FastLoopLock(Path(args.lock)), monitor:
            wait_for_monitor(monitor, args.monitor_start_timeout, args.interval)
            frame_index = 0
            pending_actions = apply_startup_actions(set(), 0, args.start_fire_frames)
            while True:
                system2_processes = reap_finished_processes(system2_processes)
                updated = refresh_policy(policy_path, policy, default_policy_for_game(args.game))
                if updated != policy:
                    policy = updated
                    accumulator.policy = policy
                    print('Policy update applied')
                try:
                    resume_after_read = not args.once or args.resume_after_once
                    write_command = None
                    if args.control == "vice-memory" and resume_after_read:
                        write_command = agent_input_write_command(pending_actions)
                    state = read_state(monitor, frame_index, layout, resume=resume_after_read, write_command=write_command)
                except OSError as error:
                    print(f"Could not read VICE monitor: {error}", file=sys.stderr)
                    controller.release_all()
                    return 1

                actions = pending_actions if args.control == "vice-memory" else apply_startup_actions(
                    system1.choose_action(state, policy), frame_index, args.start_fire_frames
                )
                next_actions = apply_startup_actions(
                    system1.choose_action(state, policy), frame_index + 1, args.start_fire_frames
                )
                controller.apply(actions)
                surprise, reasons = accumulator.update(state)
                player = state.sprites[0]
                threat = nearest_enabled_threat(state)
                threat_text = f"s{threat.sprite_id}=({threat.x},{threat.y})" if threat else "-"

                print(
                    f"frame={frame_index:05d} R={surprise:05.2f} "
                    f"actions={','.join(sorted(actions)) or '-'} p0=({player.x},{player.y}) "
                    f"threat={threat_text} collisions=${state.collision_sprites:02x}/${state.collision_background:02x}"
                )

                if args.once:
                    if not args.resume_after_once:
                        print("one-shot capture complete; VICE resumes when the monitor session closes")
                    break

                if surprise >= args.threshold:
                    if args.interrupt_mode == "continue" and frame_index - last_interrupt_frame < max(1, args.interrupt_cooldown_frames):
                        pass
                    else:
                        dump_commands = [
                            "r",
                            "m d000 d01f",
                            f"m {layout['sprite_pointer_start']:04x} {layout['sprite_pointer_end']:04x}",
                            f"m {layout['screen_start']:04x} {layout['screen_end']:04x}",
                        ]
                        monitor_dump = capture_interrupt_dump(
                            monitor,
                            dump_commands,
                            continue_running=args.interrupt_mode == "continue",
                            control_backend=args.control,
                            actions=actions,
                        )
                        event_id, event_path = write_interrupt_event(
                            interrupt_path,
                            interrupt_events_dir,
                            state,
                            surprise,
                            reasons,
                            policy,
                            monitor_dump,
                        )
                        last_interrupt_frame = frame_index
                        print(f"INTERRUPT event={event_id} wrote {interrupt_path} and {event_path}")

                        if args.system2_script:
                            if len(system2_processes) < max(1, args.system2_max_pending):
                                process, output_path, log_path = launch_system2_async(args, event_path)
                                if process is not None:
                                    system2_processes.append(process)
                                    print(
                                        f"System2 dispatched pid={process.pid} output={output_path} log={log_path}"
                                    )
                            else:
                                print(
                                    "System2 backlog full; event archived without dispatch "
                                    f"(pending={len(system2_processes)})"
                                )

                        if args.interrupt_mode == "stop":
                            print("Controller stopped; captured state saved. VICE resumes when the monitor session closes.")
                            controller.release_all()
                            return 2

                frame_index += 1
                pending_actions = next_actions
                if args.max_frames and frame_index >= args.max_frames:
                    break
                time.sleep(args.interval)
    except RuntimeError as error:
        controller.release_all()
        print(str(error), file=sys.stderr)
        return 1
    except BaseException:
        controller.release_all()
        raise

    controller.release_all()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())