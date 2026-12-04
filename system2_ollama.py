#!/usr/bin/env python3
"""System 2 Ollama bridge for C64AIToolChain interrupts.

Reads the slow-loop interrupt emitted by async_agent_control.py, asks an
Ollama model for a structured diagnosis, and writes a response JSON. Policy
patches are proposed by default and only applied with --apply-policy.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path
from typing import Any

from policy_io import atomic_json, validate_patch, POLICY_KEYS


DEFAULT_MODEL = "deepseek-v4-flash:cloud"
DEFAULT_ESCALATION_MODEL = "deepseek-v4-pro:cloud"



def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def save_json(path: Path, payload: dict[str, Any]) -> None:
    atomic_json(path, payload)


def compact_interrupt(interrupt: dict[str, Any], include_monitor: bool = False) -> dict[str, Any]:
    state = interrupt.get("state", {})
    sprites = state.get("sprites", [])
    enabled_sprites = [sprite for sprite in sprites if sprite.get("enabled")]
    player = sprites[0] if sprites else None
    nearest = None
    if player:
        threats = enabled_sprites[1:]
        if threats:
            nearest = min(
                threats,
                key=lambda sprite: abs(sprite.get("x", 0) - player.get("x", 0))
                + abs(sprite.get("y", 0) - player.get("y", 0)),
            )

    compact = {
        "type": interrupt.get("type"),
        "created_at": interrupt.get("created_at"),
        "surprise": interrupt.get("surprise"),
        "reasons": interrupt.get("reasons", []),
        "semantic_prompt": interrupt.get("semantic_prompt"),
        "policy": interrupt.get("policy", {}),
        "state": {
            "frame_index": state.get("frame_index"),
            "sprite_enable": state.get("sprite_enable"),
            "sprite_multicolor": state.get("sprite_multicolor"),
            "collision_sprites": state.get("collision_sprites"),
            "collision_background": state.get("collision_background"),
            "sprite_pointers": state.get("sprite_pointers", []),
            "player": player,
            "nearest_threat": nearest,
            "enabled_sprites": enabled_sprites,
            "raw_vic": state.get("raw_vic", []),
        },
    }
    if include_monitor:
        monitor = interrupt.get("monitor_dump", {})
        compact["monitor_summary"] = {
            "registers": trim_text(monitor.get("r", ""), 500),
            "vic_dump": trim_text(monitor.get("m d000 d01f", ""), 900),
        }
    return compact


def trim_text(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...<trimmed>"


def build_prompt(compact: dict[str, Any]) -> str:
    return f"""
You are System 2 for a Commodore 64 autonomous playtesting loop.

Context:
- System 1 is a fast local controller for a C64 game running in VICE.
- It reads VIC-II sprite registers, collision registers, sprite pointers, and screen state.
- It emits an interrupt when Surprise/Frustration R crosses a threshold.
- Your job is not to play frame-by-frame. Diagnose the failure and propose a safe policy patch.

Game:
- Dreadline, an original low-altitude C64 raid game.
- Sprite 0 is the player ship.
- Enabled sprites 1-7 are beam/enemies/targets depending on pointer and state.
- Background collision can be normal because the ship overlaps the drawn deck; do not treat it as fatal by itself.

Interrupt compact JSON:
{json.dumps(compact, indent=2)}

Return strict JSON only with this schema:
{{
  "diagnosis": "short gameplay-level diagnosis",
  "confidence": 0.0,
  "semantic_tags": ["tag1", "tag2"],
  "policy_patch": {{
    "target_y": 128,
    "danger_radius_x": 58,
    "danger_radius_y": 34,
    "evade_step": 12,
    "fire_alignment_y": 16,
    "frustration_decay": 0.9,
    "background_collision_weight": 0.25,
    "threat_weight": 2.5
  }},
  "synthetic_training_cases": [
    {{"name": "case name", "description": "what synthetic states to generate"}}
  ],
  "risk_notes": ["short risk note"],
  "should_escalate": false
}}

Rules:
- Only include policy keys that should change.
- Keep numeric values conservative.
- Do not propose changing source code unless policy cannot express the fix.
- If the interrupt appears caused by noisy collision semantics, prefer changing weights or thresholds over aggressive evasion.
""".strip()


def parse_json_response(text: str) -> dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def call_ollama(model: str, prompt: str, temperature: float, timeout: float) -> tuple[dict[str, Any], str]:
    import ollama
    client = ollama.Client(timeout=timeout)
    response = client.chat(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a precise C64 gameplay debugging agent. Return valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        format="json",
        options={"temperature": temperature},
    )
    content = response["message"]["content"]
    return parse_json_response(content), content


def clean_policy_patch(patch: Any) -> dict[str, Any]:
    return validate_patch(patch)


def apply_policy_patch(policy_path: Path, patch: dict[str, Any]) -> dict[str, Any]:
    policy = validate_patch(load_json(policy_path)) if policy_path.exists() else {}
    policy.update(validate_patch(patch))
    save_json(policy_path, policy)
    return policy


def should_escalate(response: dict[str, Any], threshold: float) -> bool:
    confidence = response.get("confidence")
    try:
        confidence_value = float(confidence)
    except (TypeError, ValueError):
        confidence_value = 0.0
    return bool(response.get("should_escalate")) or confidence_value < threshold


def analyze(args: argparse.Namespace) -> int:
    interrupt_path = Path(args.interrupt)
    output_path = Path(args.output)
    policy_path = Path(args.policy)

    interrupt = load_json(interrupt_path)
    compact = compact_interrupt(interrupt, include_monitor=args.include_monitor)
    prompt = build_prompt(compact)

    started = time.time()
    response, raw = call_ollama(args.model, prompt, args.temperature, args.timeout)
    used_model = args.model

    if args.escalate_model and should_escalate(response, args.escalate_below):
        escalation_prompt = prompt + "\n\nPrevious smaller-model response:\n" + json.dumps(response, indent=2)
        response, raw = call_ollama(args.escalate_model, escalation_prompt, args.temperature, args.timeout)
        used_model = args.escalate_model

    patch = clean_policy_patch(response.get("policy_patch", {}))
    response["policy_patch"] = patch

    payload = {
        "type": "SYSTEM2_OLLAMA_RESPONSE",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": used_model,
        "elapsed_seconds": round(time.time() - started, 3),
        "interrupt": str(interrupt_path),
        "compact_interrupt": compact,
        "response": response,
        "raw_response": raw,
        "applied_policy": None,
    }

    if args.apply_policy and patch:
        payload["applied_policy"] = apply_policy_patch(policy_path, patch)

    save_json(output_path, payload)
    print(f"model={used_model}")
    print(f"diagnosis={response.get('diagnosis', '')}")
    print(f"confidence={response.get('confidence', '')}")
    print(f"policy_patch={json.dumps(patch, sort_keys=True)}")
    print(f"wrote {output_path}")
    if patch and not args.apply_policy:
        print("policy patch was proposed but not applied; rerun with --apply-policy to update policy.json")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze async_agent_control interrupts with Ollama System 2")
    parser.add_argument("--interrupt", default=".agent_control/interrupt.json")
    parser.add_argument("--policy", default=".agent_control/policy.json")
    parser.add_argument("--output", default=".agent_control/system2_response.json")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--escalate-model", default="", help="Optional stronger model for low-confidence responses")
    parser.add_argument("--escalate-below", type=float, default=0.55)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument("--include-monitor", action="store_true", help="Include trimmed raw monitor text in the prompt")
    parser.add_argument("--apply-policy", action="store_true")
    args = parser.parse_args()
    return analyze(args)


if __name__ == "__main__":
    raise SystemExit(main())