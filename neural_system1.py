#!/usr/bin/env python3
"""Train and run a tiny neural System 1 controller for C64 sprite games.

The network is trained from synthetic states labelled by the same kind of local
heuristic that async_agent_control.py uses. This gives the fast loop a learned,
low-latency policy while keeping System 2 reserved for interrupt diagnosis.
"""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


ACTION_ORDER = ("up", "down", "left", "right", "fire")
FEATURE_SIZE = 34


@dataclass
class NeuralSystem1Config:
    input_size: int = FEATURE_SIZE
    hidden_size: int = 48
    output_size: int = len(ACTION_ORDER)
    action_threshold: float = 0.50


class NeuralSystem1Net(nn.Module):
    def __init__(self, config: NeuralSystem1Config) -> None:
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(config.input_size, config.hidden_size),
            nn.Tanh(),
            nn.Linear(config.hidden_size, config.hidden_size),
            nn.Tanh(),
            nn.Linear(config.hidden_size, config.output_size),
        )

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        return self.layers(features)


class NeuralSystem1Policy:
    def __init__(self, model_path: str | Path) -> None:
        payload = torch.load(model_path, map_location="cpu", weights_only=False)
        config = NeuralSystem1Config(**payload["config"])
        self.config = config
        self.model = NeuralSystem1Net(config)
        self.model.load_state_dict(payload["state_dict"])
        self.model.eval()

    def choose_action(self, state: Any, policy: Any) -> set[str]:
        features = torch.tensor([features_from_frame_state(state, policy)], dtype=torch.float32)
        with torch.no_grad():
            probs = torch.sigmoid(self.model(features))[0]
        return {action for action, prob in zip(ACTION_ORDER, probs.tolist()) if prob >= self.config.action_threshold}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def nearest_synthetic_threat(player_x: float, player_y: float, threats: list[dict[str, float]]) -> dict[str, float] | None:
    active = [threat for threat in threats if threat["enabled"]]
    if not active:
        return None
    return min(active, key=lambda threat: abs(threat["x"] - player_x) + abs(threat["y"] - player_y))


def heuristic_label(player_x: float, player_y: float, threats: list[dict[str, float]], policy: dict[str, float]) -> list[float]:
    actions: set[str] = set()
    threat = nearest_synthetic_threat(player_x, player_y, threats)

    if threat and abs(threat["x"] - player_x) < policy["danger_radius_x"]:
        if threat["y"] >= player_y:
            actions.add("up")
        else:
            actions.add("down")
    elif policy["prefer_vertical_centering"]:
        if player_y < policy["target_y"] - policy["evade_step"]:
            actions.add("down")
        elif player_y > policy["target_y"] + policy["evade_step"]:
            actions.add("up")

    if threat and policy["fire_when_aligned"]:
        if threat["x"] > player_x and abs(threat["y"] - player_y) <= policy["fire_alignment_y"]:
            actions.add("fire")

    return [1.0 if action in actions else 0.0 for action in ACTION_ORDER]


def feature_vector(
    player_x: float,
    player_y: float,
    threats: list[dict[str, float]],
    policy: dict[str, float],
    collision_sprites: float = 0.0,
    collision_background: float = 0.0,
) -> list[float]:
    threat = nearest_synthetic_threat(player_x, player_y, threats)
    if threat:
        dx = threat["x"] - player_x
        dy = threat["y"] - player_y
        nearest_features = [1.0, dx / 320.0, dy / 240.0, abs(dx) / 320.0, abs(dy) / 240.0]
    else:
        nearest_features = [0.0, 0.0, 0.0, 1.0, 1.0]

    features = [
        player_x / 320.0,
        player_y / 240.0,
        policy["target_y"] / 240.0,
        policy["danger_radius_x"] / 100.0,
        policy["danger_radius_y"] / 100.0,
        policy["evade_step"] / 50.0,
        *nearest_features,
        clamp(collision_sprites / 255.0, 0.0, 1.0),
        clamp(collision_background / 255.0, 0.0, 1.0),
    ]

    padded_threats = threats[:7] + [{"enabled": 0.0, "x": player_x, "y": player_y, "pointer": 0.0}] * max(0, 7 - len(threats))
    for threat_item in padded_threats[:7]:
        features.extend(
            [
                1.0 if threat_item["enabled"] else 0.0,
                (threat_item["x"] - player_x) / 320.0,
                (threat_item["y"] - player_y) / 240.0,
            ]
        )

    if len(features) != FEATURE_SIZE:
        raise ValueError(f"feature vector size {len(features)} != {FEATURE_SIZE}")
    return features


def features_from_frame_state(state: Any, policy: Any) -> list[float]:
    player = state.sprites[0]
    threats = []
    for sprite in state.sprites[1:]:
        threats.append(
            {
                "enabled": 1.0 if sprite.enabled else 0.0,
                "x": float(sprite.x),
                "y": float(sprite.y),
                "pointer": float(sprite.pointer or 0),
            }
        )
    return feature_vector(
        float(player.x),
        float(player.y),
        threats,
        policy_to_dict(policy),
        float(state.collision_sprites),
        float(state.collision_background),
    )


def policy_to_dict(policy: Any) -> dict[str, float]:
    if isinstance(policy, dict):
        return policy
    return {
        "target_y": float(policy.target_y),
        "danger_radius_x": float(policy.danger_radius_x),
        "danger_radius_y": float(policy.danger_radius_y),
        "evade_step": float(policy.evade_step),
        "fire_when_aligned": bool(policy.fire_when_aligned),
        "fire_alignment_y": float(policy.fire_alignment_y),
        "prefer_vertical_centering": bool(policy.prefer_vertical_centering),
    }


def default_dreadline_policy() -> dict[str, float]:
    return {
        "target_y": 128.0,
        "danger_radius_x": 58.0,
        "danger_radius_y": 34.0,
        "evade_step": 12.0,
        "fire_when_aligned": True,
        "fire_alignment_y": 16.0,
        "prefer_vertical_centering": True,
    }


def make_synthetic_dataset(samples: int, seed: int, policy: dict[str, float]) -> tuple[torch.Tensor, torch.Tensor]:
    rng = random.Random(seed)
    xs: list[list[float]] = []
    ys: list[list[float]] = []

    for _ in range(samples):
        player_x = rng.uniform(44, 128)
        player_y = rng.uniform(62, 218)
        threats = []
        threat_count = rng.randint(0, 7)
        for _threat_id in range(7):
            enabled = _threat_id < threat_count and rng.random() > 0.10
            if enabled and rng.random() < 0.70:
                x = player_x + rng.uniform(-90, 230)
                y = player_y + rng.uniform(-70, 70)
            else:
                x = rng.uniform(0, 320)
                y = rng.uniform(50, 230)
            threats.append(
                {
                    "enabled": 1.0 if enabled else 0.0,
                    "x": clamp(x, 0.0, 320.0),
                    "y": clamp(y, 0.0, 240.0),
                    "pointer": float(rng.choice([0, 227, 228, 229, 230, 231, 232])),
                }
            )

        collision_sprites = 255.0 if rng.random() < 0.05 else 0.0
        collision_background = float(rng.choice([0, 0, 0x1D, 0x3D, 0x7D, 0xFD]))
        xs.append(feature_vector(player_x, player_y, threats, policy, collision_sprites, collision_background))
        ys.append(heuristic_label(player_x, player_y, threats, policy))

    return torch.tensor(xs, dtype=torch.float32), torch.tensor(ys, dtype=torch.float32)


def train(args: argparse.Namespace) -> int:
    policy = default_dreadline_policy()
    if args.policy:
        policy.update(json.loads(Path(args.policy).read_text()))

    features, labels = make_synthetic_dataset(args.samples, args.seed, policy)
    split = int(args.samples * 0.85)
    train_dataset = TensorDataset(features[:split], labels[:split])
    val_x = features[split:]
    val_y = labels[split:]

    config = NeuralSystem1Config(hidden_size=args.hidden_size, action_threshold=args.action_threshold)
    model = NeuralSystem1Net(config)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    loss_fn = nn.BCEWithLogitsLoss()
    loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True)

    for epoch in range(1, args.epochs + 1):
        model.train()
        total_loss = 0.0
        for batch_x, batch_y in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = loss_fn(model(batch_x), batch_y)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * batch_x.size(0)

        model.eval()
        with torch.no_grad():
            logits = model(val_x)
            val_loss = loss_fn(logits, val_y).item()
            pred = (torch.sigmoid(logits) >= config.action_threshold).float()
            exact = (pred == val_y).all(dim=1).float().mean().item()
            bit_acc = (pred == val_y).float().mean().item()
        print(
            f"epoch={epoch:03d} train_loss={total_loss / split:.4f} "
            f"val_loss={val_loss:.4f} exact={exact:.3f} bit_acc={bit_acc:.3f}"
        )

    payload = {
        "format": "C64AIToolChain.NeuralSystem1.v1",
        "config": asdict(config),
        "action_order": list(ACTION_ORDER),
        "policy": policy,
        "state_dict": model.state_dict(),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, output)
    print(f"wrote {output}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Train a neural System 1 controller from synthetic heuristic data")
    subparsers = parser.add_subparsers(dest="command", required=True)

    train_parser = subparsers.add_parser("train")
    train_parser.add_argument("--output", default=".agent_control/system1_dreadline.pt")
    train_parser.add_argument("--policy", help="Optional policy JSON to imitate")
    train_parser.add_argument("--samples", type=int, default=50000)
    train_parser.add_argument("--epochs", type=int, default=18)
    train_parser.add_argument("--batch-size", type=int, default=512)
    train_parser.add_argument("--hidden-size", type=int, default=48)
    train_parser.add_argument("--action-threshold", type=float, default=0.50)
    train_parser.add_argument("--lr", type=float, default=0.002)
    train_parser.add_argument("--seed", type=int, default=64)
    train_parser.set_defaults(func=train)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
