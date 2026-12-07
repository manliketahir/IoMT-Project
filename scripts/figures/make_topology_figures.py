#!/usr/bin/env python3
"""Render the E2 and E6 GNS3 topology figures from the saved GNS3 project file.

The project file ``experiments/gns3-project/CoEIA-IoMT.gns3`` is the
authoritative description of the emulated network: it is what GNS3 itself
loads, and it is what ``scripts/plane-b/gns3_build_e2.py`` and
``scripts/plane-c/gns3_build_e6.py`` create through the controller API. These
figures are therefore generated from the topology that actually ran, not drawn
by hand, and they regenerate identically from a clean clone:

    python scripts/figures/make_topology_figures.py

Writes, into ``figures/``:

    topology-e2-gns3.png / .svg   one switched ward segment, 10.0.0.0/24
    topology-e6-gns3.png / .svg   ward + clinical segments joined by a router

Node positions are taken from the project file's own canvas coordinates, so
the figures keep the layout the topology was built and inspected with. The
addresses are the static ones written into each container's
``/etc/network/interfaces`` by the two build scripts; they are restated here
because the project file stores them on the GNS3 VM's disk rather than in the
controller's project copy.
"""
import json
import os
import re
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PROJECT = os.path.join(ROOT, "experiments", "gns3-project", "CoEIA-IoMT.gns3")
FIGDIR = os.path.join(ROOT, "figures")

# Static addressing, from gns3_build_e2.py and gns3_build_e6.py.
ADDR = {
    "broker": "10.0.0.10", "collector": "10.0.0.20", "attacker": "10.0.0.100",
    "e6-broker": "10.0.6.10", "e6-router": "10.0.6.1 / 10.0.7.1",
    "e6-listener": "10.0.7.10", "e6-gateway": "10.0.7.20",
    "e6-attacker": "10.0.7.100",
}
for i in range(1, 11):
    ADDR[f"patient-{i}"] = f"10.0.0.{100 + i}"
    ADDR[f"e6-patient-{i}"] = f"10.0.6.{100 + i}"

# Role -> colour. The attacker is the only red node; switches and the router
# are infrastructure; everything else is a measured component.
ROLE_COLOUR = {
    "attacker": ("#f6d9d4", "#a5503b"),
    "switch":   ("#e8e8e8", "#777777"),
    "router":   ("#e4ebf4", "#3b6ea5"),
    "target":   ("#d9e6f6", "#2d5a8e"),
    "endpoint": ("#ffffff", "#555555"),
    "consumer": ("#e6f0e4", "#4a7a3b"),
}


def role_of(name):
    if "attacker" in name:
        return "attacker"
    if name.endswith("-sw"):
        return "switch"
    if "router" in name:
        return "router"
    if "broker" in name or "listener" in name:
        return "target"
    if "collector" in name or "gateway" in name:
        return "consumer"
    return "endpoint"


# Short role captions, shown under the node name.
CAPTION = {
    "broker": "Mosquitto (E2 target)",
    "collector": "subscriber",
    "attacker": "attack host",
    "ward-sw": "learning switch",
    "e6-broker": "Mosquitto (ward)",
    "e6-ward-sw": "learning switch",
    "e6-router": "plane boundary",
    "e6-clin-sw": "learning switch",
    "e6-gateway": "MQTT to HL7 (PCD-01)",
    "e6-listener": "HL7/MLLP (E6 target)",
    "e6-attacker": "tamper + exhaust",
}


RECT_RE = re.compile(
    r'<rect height="(?P<h>[\d.]+)" width="(?P<w>[\d.]+)"[^>]*?stroke="(?P<c>#[0-9a-fA-F]{6})"')
TEXT_RE = re.compile(r'>(?P<t>[^<]+)</text>')


def load_topology():
    """Return the project's nodes, links and segment rectangles.

    The segment rectangles and their captions are the project's own drawing
    objects, so the figures show the same plane boundaries that GNS3 draws on
    the canvas rather than boxes inferred here.
    """
    if not os.path.exists(PROJECT):
        sys.exit(f"missing {PROJECT}")
    with open(PROJECT, encoding="utf-8") as fh:
        doc = json.load(fh)
    topo = doc["topology"]
    nodes = {n["name"]: n for n in topo["nodes"]}
    names = {n["node_id"]: n["name"] for n in topo["nodes"]}
    links = [tuple(names[e["node_id"]] for e in ln["nodes"]) for ln in topo["links"]]

    rects, captions = [], []
    for d in topo.get("drawings", []):
        m = RECT_RE.search(d["svg"])
        if m:
            rects.append({"x": d["x"], "y": d["y"], "w": float(m["w"]),
                          "h": float(m["h"]), "colour": m["c"]})
            continue
        t = TEXT_RE.search(d["svg"])
        if t:
            captions.append({"x": d["x"], "y": d["y"], "text": t["t"]})

    # Pair each rectangle with the caption that sits just inside its top-left.
    segments = []
    for r in rects:
        best = min(captions,
                   key=lambda c: abs(c["x"] - r["x"]) + abs(c["y"] - r["y"]),
                   default=None)
        segments.append({**r, "label": best["text"] if best else ""})
    return nodes, links, segments


def draw(ax, nodes, links, members, title, segments):
    """Draw the subset `members` of the topology onto `ax`."""
    # GNS3's canvas has y increasing downwards; flip it so the figure reads
    # the same way the GNS3 canvas does on screen.
    pos = {n: (nodes[n]["x"], -nodes[n]["y"]) for n in members}

    # Segment backdrops, drawn first so links and nodes sit on top.
    for seg in segments:
        x0, x1 = seg["x"], seg["x"] + seg["w"]
        y0, y1 = -(seg["y"] + seg["h"]), -seg["y"]
        colour = seg["colour"]
        ax.add_patch(FancyBboxPatch(
            (x0, y0), x1 - x0, y1 - y0,
            boxstyle="round,pad=10", linewidth=1.4,
            edgecolor=colour, facecolor=colour, alpha=0.07, zorder=0))
        ax.add_patch(FancyBboxPatch(
            (x0, y0), x1 - x0, y1 - y0,
            boxstyle="round,pad=10", linewidth=1.4,
            edgecolor=colour, facecolor="none", zorder=1))
        ax.text(x0, y1 + 26, seg["label"], fontsize=9.5, fontweight="bold",
                color=colour, family="monospace", zorder=3)

    for a, b in links:
        if a in pos and b in pos:
            ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]],
                    "-", color="#9aa4ad", linewidth=1.1, zorder=2)

    for name in members:
        x, y = pos[name]
        role = role_of(name)
        face, edge = ROLE_COLOUR[role]
        # Width follows the longest line of text so nothing overflows its box.
        longest = max(len(name), len(ADDR.get(name, "")))
        w = max(112, 7.2 * longest + 16)
        h = 34 if role != "switch" else 30
        ax.add_patch(FancyBboxPatch(
            (x - w / 2, y - h / 2), w, h,
            boxstyle="round,pad=5", linewidth=1.3,
            edgecolor=edge, facecolor=face, zorder=4))
        ax.text(x, y + 4, name, ha="center", va="center",
                fontsize=7.4, fontweight="bold", color="#1a1a1a", zorder=5)
        sub = ADDR.get(name, "")
        if sub:
            ax.text(x, y - 9, sub, ha="center", va="center",
                    fontsize=6.3, color="#444444", family="monospace", zorder=5)
        cap = CAPTION.get(name)
        if cap:
            ax.text(x, y - h / 2 - 13, cap, ha="center", va="center",
                    fontsize=6.2, color="#666666", style="italic", zorder=5)

    ax.set_title(title, fontsize=12, fontweight="bold", pad=16)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.margins(0.06)


def save(fig, stem):
    os.makedirs(FIGDIR, exist_ok=True)
    for ext in ("png", "svg"):
        out = os.path.join(FIGDIR, f"{stem}.{ext}")
        fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
        print(f"[*] wrote {os.path.relpath(out, ROOT)}")
    plt.close(fig)


def footnote(fig, text, width=112):
    fig.text(0.5, 0.012, textwrap.fill(text, width),
             ha="center", va="bottom", fontsize=8, color="#555555")


def main():
    nodes, links, segments = load_topology()
    # The project file's three rectangles, in canvas order: E2 ward, E6 ward,
    # E6 clinical.
    seg_e2 = [s for s in segments if s["x"] < 0]
    seg_e6 = [s for s in segments if s["x"] > 0]

    # ---- E2: one switched ward segment -------------------------------------
    e2 = ["broker", "collector", "attacker", "ward-sw"] + \
         [f"patient-{i}" for i in range(1, 11)]
    fig, ax = plt.subplots(figsize=(11, 8.6))
    draw(ax, nodes, links, e2,
         "E2 — ward MQTT broker on GNS3 (10 patients, 10 repetitions)", seg_e2)
    footnote(fig,
             "One Docker container per role on an emulated Ethernet segment. "
             "Controls under test: connection cap, per-source rate limit (nftables), "
             "mutual TLS, per-topic ACL.")
    save(fig, "topology-e2-gns3")

    # ---- E6: ward + clinical, joined by a router ---------------------------
    ward = ["e6-broker", "e6-ward-sw"] + [f"e6-patient-{i}" for i in range(1, 11)]
    clin = ["e6-gateway", "e6-listener", "e6-attacker", "e6-clin-sw"]
    e6 = ward + ["e6-router"] + clin
    fig, ax = plt.subplots(figsize=(13, 8.6))
    draw(ax, nodes, links, e6,
         "E6 — clinical HL7 v2 over MLLP on GNS3 (10 patients, 10 repetitions)",
         seg_e6)
    footnote(fig,
             "e6-router holds one interface in each segment (10.0.6.1 / 10.0.7.1) and is the "
             "plane boundary. Only the gateway's MQTT subscription crosses it, standing in for "
             "the proposal's MQTT-to-DDS link; the MLLP hop under test (gateway to listener) and "
             "the attacker are both inside plane C. Controls under test: nftables allow-list, "
             "mutual TLS on MLLP, per-peer connection cap.", width=130)
    save(fig, "topology-e6-gns3")


if __name__ == "__main__":
    main()
