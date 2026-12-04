"""Validated policy updates and atomic JSON publication."""
import json
import math
import os
from pathlib import Path
import tempfile

BOOLEANS = {'fire_when_aligned', 'prefer_vertical_centering'}
RANGES = {
    'target_y': (0, 255), 'danger_radius_x': (1, 511),
    'danger_radius_y': (1, 255), 'evade_step': (1, 255),
    'fire_alignment_y': (0, 255), 'frustration_decay': (0, 1),
    **{key: (0, 100) for key in (
        'collision_weight', 'background_collision_weight',
        'pointer_stagnation_weight', 'screen_anomaly_weight', 'threat_weight')},
}
INTEGER_KEYS = {'target_y', 'danger_radius_x', 'danger_radius_y',
                'evade_step', 'fire_alignment_y'}
POLICY_KEYS = BOOLEANS | RANGES.keys()


def validate_patch(patch):
    if not isinstance(patch, dict):
        raise ValueError('policy must be a JSON object')
    clean = {}
    for key, value in patch.items():
        if key not in POLICY_KEYS:
            continue
        if key in BOOLEANS:
            valid = type(value) is bool
        else:
            low, high = RANGES[key]
            valid = (type(value) in (int, float) and low <= value <= high
                     and math.isfinite(value))
            if key in INTEGER_KEYS:
                valid = valid and type(value) is int
        if not valid:
            raise ValueError(f'invalid policy value for {key}: {value!r}')
        clean[key] = value
    return clean


def atomic_json(path, payload):
    path = Path(path)
    text = json.dumps(payload, indent=2, allow_nan=False) + '\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    name = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent,
                                         prefix=path.name + '.', delete=False) as out:
            name = out.name
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)
