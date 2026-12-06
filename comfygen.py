#!/usr/bin/env python3
"""
comfygen.py - make pictures with a ComfyUI server, from a workflow saved in
its UI, from the command line: the toolchain's art when nobody draws it.

    export COMFYUI_URL=http://host:8188
    ./comfygen.py --workflow PixelArtXL --seeds 1-8 --out /tmp/drone \\
        --prompt "pixel art, a round robot drone, front view, black background"

It reads the workflow (UI format) from the server's user data and turns it
into the API format with the server's own node definitions (/object_info):
widget values go to the inputs in the order the node declares them, a
seed's "control after generate" value is skipped, notes are dropped and a
bypassed node (Ctrl+B) passes its inputs through. The prompt goes into the
text encoder that feeds a sampler's "positive" input (--negative into the
"negative" one), the seed into every sampler; one job a seed is queued,
waited for, and the images the SaveImage nodes wrote are downloaded as
OUT/<prefix>_<seed>.png.

Nothing on the server changes - no node, model or setting - only its queue
gets the jobs.

Then img2mosaic.py (or img2sprite.py) makes them into characters or
sprites.
"""

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

WIDGET_TYPES = {"INT", "FLOAT", "STRING", "BOOLEAN", "COMBO"}


def call(server, path, data=None, raw=False, timeout=30):
    req = urllib.request.Request(server.rstrip("/") + path,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    return body if raw else json.loads(body)


def load_workflow(server, name):
    if not name.endswith(".json"):
        name += ".json"
    return call(server, "/api/userdata/" + urllib.parse.quote("workflows/" + name, safe=""))


def to_api(wf, info):
    """A UI-format workflow -> the API format ({id: {class_type, inputs}})."""
    nodes = {n["id"]: n for n in wf["nodes"]}
    links = {l[0]: l for l in wf["links"]}         # id, from, slot, to, slot, type

    def source(link_id):
        """The node and slot a link really comes from, through bypassed nodes."""
        _, frm, slot, _, _, kind = links[link_id]
        n = nodes[frm]
        while n.get("mode", 0) == 4:                # bypassed: the input of the same type
            inp = next((i for i in n.get("inputs", []) if i.get("type") == kind and
                        i.get("link") is not None), None)
            if inp is None:
                raise ValueError(f"bypassed node {n['id']} has no {kind} input to pass on")
            _, frm, slot, _, _, _ = links[inp["link"]]
            n = nodes[frm]
        return [str(frm), slot]

    api = {}
    for n in wf["nodes"]:
        if n.get("mode", 0) in (2, 4) or n["type"] not in info:   # muted, bypassed, notes
            continue
        spec = info[n["type"]]["input"]
        declared = list(spec.get("required", {}).items()) + list(spec.get("optional", {}).items())
        linked = {i["name"]: i["link"] for i in n.get("inputs", []) if i.get("link") is not None}
        values = list(n.get("widgets_values") or [])
        inputs = {}
        for name, d in declared:
            kind = "COMBO" if isinstance(d[0], list) or d[0] == "COMBO" else d[0]
            opts = d[1] if len(d) > 1 and isinstance(d[1], dict) else {}
            if kind in WIDGET_TYPES and values:
                inputs[name] = values.pop(0)
                if opts.get("control_after_generate") and values:
                    values.pop(0)                    # "randomize", "fixed": the UI's
            if name in linked:
                inputs[name] = source(linked[name])
        api[str(n["id"])] = {"class_type": n["type"], "inputs": inputs}
    return api


def encoders(api):
    """The text encoders feeding the samplers' positive and negative inputs."""
    pos, neg = set(), set()
    for node in api.values():
        for name, dest in (("positive", pos), ("negative", neg)):
            src = node["inputs"].get(name)
            if isinstance(src, list) and "text" in api[src[0]]["inputs"]:
                dest.add(src[0])
    return pos, neg


def generate(server, api, seed, out, wait=600):
    for node in api.values():
        for name in ("seed", "noise_seed"):
            if name in node["inputs"] and not isinstance(node["inputs"][name], list):
                node["inputs"][name] = seed
    pid = call(server, "/prompt", {"prompt": api, "client_id": str(uuid.uuid4())})["prompt_id"]
    t0 = time.time()
    while True:
        hist = call(server, f"/history/{pid}")
        if pid in hist:
            break
        if time.time() - t0 > wait:
            raise TimeoutError(f"job {pid} not done in {wait} s")
        time.sleep(1)
    status = hist[pid].get("status", {})
    if status.get("status_str") == "error":
        raise RuntimeError(f"job {pid} failed: {json.dumps(status)[:400]}")
    saved = []
    for out_node in hist[pid]["outputs"].values():
        for img in out_node.get("images", []):
            if img.get("type") != "output":
                continue
            q = urllib.parse.urlencode({k: img[k] for k in ("filename", "subfolder", "type")})
            data = call(server, "/view?" + q, raw=True)
            stem = img["filename"].rsplit("_", 2)[0] if "_" in img["filename"] else "img"
            path = os.path.join(out, f"{os.path.basename(stem)}_{seed}.png")
            with open(path, "wb") as f:
                f.write(data)
            saved.append(path)
    return saved


def seeds_arg(s):
    out = []
    for part in s.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b) + 1)) if b else [int(a)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", default=os.environ.get("COMFYUI_URL"),
                    help="http://host:port (default: $COMFYUI_URL)")
    ap.add_argument("--workflow", required=True, help="a workflow saved in the ComfyUI UI")
    ap.add_argument("--prompt", help="the positive prompt (default: the workflow's)")
    ap.add_argument("--negative", help="the negative prompt (default: the workflow's)")
    ap.add_argument("--seeds", type=seeds_arg, default=[1], help="e.g. 1-8 or 3,7,11")
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", action="append", default=[],
                    help="NODE.INPUT=VALUE, e.g. 8.steps=25 (VALUE as JSON, else text)")
    ap.add_argument("--dump", action="store_true", help="print the API workflow and stop")
    a = ap.parse_args()
    if not a.server:
        sys.exit("no server: --server http://host:8188 or COMFYUI_URL")

    api = to_api(load_workflow(a.server, a.workflow), call(a.server, "/object_info"))
    pos, neg = encoders(api)
    for ids, text in ((pos, a.prompt), (neg, a.negative)):
        for i in ids:
            if text is not None:
                api[i]["inputs"]["text"] = text
    for s in a.set:
        key, _, value = s.partition("=")
        node, _, name = key.partition(".")
        try:
            value = json.loads(value)
        except ValueError:
            pass
        api[node]["inputs"][name] = value
    if a.dump:
        print(json.dumps(api, indent=1))
        return
    os.makedirs(a.out, exist_ok=True)
    for seed in a.seeds:
        t0 = time.time()
        for path in generate(a.server, json.loads(json.dumps(api)), seed, a.out):
            print(f"{path}  ({time.time() - t0:.1f} s)")


if __name__ == "__main__":
    main()
