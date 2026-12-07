#!/usr/bin/env python3
"""Render the three-plane architecture figure used in the top-level README.

This is the conceptual view of the evaluation environment, drawn to match what
is actually implemented: planes B and C run on the GNS3-emulated network and
carry the completed experiments E2 and E6; plane A is documented but not yet
stood up, and the controls E3, E4, E5 and E7 evaluate are shown as pending
their missing infrastructure.

    python scripts/figures/make_architecture_figure.py

Writes ``figures/architecture.png`` and ``figures/architecture.svg``.

The per-experiment network drawings are generated separately, from the GNS3
project file itself, by ``make_topology_figures.py``.
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIGDIR = os.path.join(ROOT, "figures")

BLUE, RED, GREEN, GREY = "#3b6ea5", "#a5503b", "#4a7a3b", "#8a8a8a"
INK, MUTED = "#1a1a1a", "#5c5c5c"


def panel(ax, x, y, w, h, colour, alpha=0.06, ls="solid", lw=1.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5",
                                linewidth=0, facecolor=colour, alpha=alpha, zorder=0))
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5",
                                linewidth=lw, edgecolor=colour, facecolor="none",
                                linestyle=ls, zorder=1))


def node(ax, x, y, w, h, label, sub=None, face="#ffffff", edge="#555555",
         fs=8.2, ls="solid"):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.28", linewidth=1.3,
                                edgecolor=edge, facecolor=face,
                                linestyle=ls, zorder=4))
    ax.text(x, y + (0.5 if sub else 0), label, ha="center", va="center",
            fontsize=fs, fontweight="bold", color=INK, zorder=5)
    if sub:
        ax.text(x, y - 1.0, sub, ha="center", va="center",
                fontsize=6.6, color=MUTED, zorder=5)


def arrow(ax, p0, p1, colour="#6b7680", style="-|>", lw=1.5, ls="solid", rad=0.0):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=12,
                                 linewidth=lw, color=colour, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}", zorder=3))


def main():
    fig, ax = plt.subplots(figsize=(14, 8.8))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 60)
    ax.axis("off")

    ax.text(50, 57.4, "IoMT attack and mitigation evaluation environment",
            ha="center", fontsize=15, fontweight="bold", color=INK)
    ax.text(50, 55.0,
            "Three planes. Each experiment measures one security control twice: "
            "its cost when calm, and its efficacy under attack.",
            ha="center", fontsize=9, color=MUTED)

    # ---------------- plane A: documented, not yet stood up -----------------
    panel(ax, 2, 22, 20, 28, GREY, alpha=0.05, ls=(0, (5, 3)))
    ax.text(12, 47.6, "plane A — sensor", ha="center", fontsize=10.5,
            fontweight="bold", color=GREY)
    ax.text(12, 45.6, "Contiki-NG / Cooja", ha="center", fontsize=7.6,
            color=MUTED, style="italic")
    for i, yy in enumerate((42.4, 38.4, 34.4)):
        node(ax, 7.4, yy, 7.2, 2.6, f"mote {i + 1}", face="#f4f4f4",
             edge=GREY, fs=7.2, ls=(0, (4, 2)))
    node(ax, 17.6, 38.4, 8.0, 4.2, "border", "6LoWPAN router",
         face="#f4f4f4", edge=GREY, fs=7.2, ls=(0, (4, 2)))
    for yy in (42.4, 38.4, 34.4):
        arrow(ax, (11.2, yy), (13.4, 38.9 if yy > 40 else (38.4 if yy == 38.4 else 37.9)),
              colour="#b0b0b0", lw=1.0, ls=(0, (3, 2)))
    ax.text(12, 29.6, "not yet implemented", ha="center", fontsize=8,
            fontweight="bold", color=GREY)
    ax.text(12, 25.6, "E1  RPL rank / blackhole\nE7  OSCORE, identity binding",
            ha="center", fontsize=7.2, color=MUTED, linespacing=1.6)

    # ---------------- plane B: ward, E2 -------------------------------------
    panel(ax, 25, 22, 30, 28, BLUE)
    ax.text(40, 47.6, "plane B — ward", ha="center", fontsize=10.5,
            fontweight="bold", color=BLUE)
    ax.text(40, 45.6, "MQTT over Mosquitto   ·   10.0.0.0/24, 10.0.6.0/24",
            ha="center", fontsize=7.6, color=MUTED, style="italic")
    for i, yy in enumerate((42.4, 38.6, 34.8)):
        lbl = "patient-10" if i == 2 else f"patient-{i + 1}"
        node(ax, 31.5, yy, 11.5, 2.4, lbl, face="#ffffff", edge="#555555", fs=7.2)
    ax.text(31.5, 32.0, "10 bedside publishers", ha="center", fontsize=6.8,
            color=MUTED, style="italic")
    node(ax, 46.0, 41.6, 13, 4.4, "broker", "Mosquitto · E2 target",
         face="#d9e6f6", edge="#2d5a8e")
    node(ax, 46.0, 34.2, 13, 4.4, "collector", "subscriber",
         face="#e6f0e4", edge=GREEN)
    node(ax, 46.0, 26.6, 13, 4.2, "attacker", "conn flood · malformed",
         face="#f6d9d4", edge=RED)
    arrow(ax, (37.6, 39.4), (39.2, 41.0))
    arrow(ax, (46.0, 39.2), (46.0, 36.6))
    arrow(ax, (46.0, 28.9), (46.0, 31.8), colour=RED, ls=(0, (4, 2)))

    # ---------------- plane C: clinical, E6 ---------------------------------
    panel(ax, 62, 22, 36, 28, RED)
    ax.text(80, 47.6, "plane C — clinical", ha="center", fontsize=10.5,
            fontweight="bold", color=RED)
    ax.text(80, 45.6, "HL7 v2 over MLLP (IHE PCD-01)   ·   10.0.7.0/24",
            ha="center", fontsize=7.6, color=MUTED, style="italic")
    node(ax, 69.5, 41.6, 13, 4.4, "gateway", "MQTT to HL7 v2",
         face="#e6f0e4", edge=GREEN)
    node(ax, 89.5, 41.6, 13, 4.4, "listener", "MLLP · E6 target",
         face="#d9e6f6", edge="#2d5a8e")
    node(ax, 89.5, 31.6, 13, 4.2, "attacker", "forge result · exhaust",
         face="#f6d9d4", edge=RED)
    arrow(ax, (76.3, 41.6), (82.7, 41.6))
    ax.text(79.5, 42.9, "ORU^R01", ha="center", fontsize=6.6,
            color=MUTED, family="monospace")
    arrow(ax, (89.5, 33.9), (89.5, 39.2), colour=RED, ls=(0, (4, 2)))
    node(ax, 69.5, 27.4, 13, 4.6, "OpenICE / DDS", "E4 — not deployed",
         face="#f4f4f4", edge=GREY, fs=7.6, ls=(0, (4, 2)))

    # ---------------- plane boundary ----------------------------------------
    node(ax, 58.5, 41.6, 5.6, 5.0, "router", "boundary",
         face="#e4ebf4", edge=BLUE, fs=7.0)
    arrow(ax, (52.7, 41.6), (55.5, 41.6))
    arrow(ax, (61.5, 41.6), (63.3, 41.6))
    ax.text(61.5, 20.2,
            "The router is the plane boundary: only the gateway's MQTT subscription crosses it, "
            "standing in for the proposal's MQTT-to-DDS link.",
            ha="center", fontsize=7.4, color=MUTED, style="italic")

    # ---------------- controls band -----------------------------------------
    ax.text(2, 17.6, "Security controls evaluated", fontsize=9.5,
            fontweight="bold", color=INK)
    panel(ax, 25, 7.6, 30, 8, BLUE, alpha=0.04)
    ax.text(26.5, 14.0, "E2 — complete on GNS3", fontsize=8.6,
            fontweight="bold", color=BLUE)
    ax.text(26.5, 8.8,
            "connection cap   ·   per-source rate limit (nftables)\n"
            "mutual TLS   ·   per-topic ACL\n"
            "E2d early flood isolates the rate limit",
            fontsize=7.3, color=MUTED, linespacing=1.6, va="bottom")
    panel(ax, 62, 7.6, 36, 8, RED, alpha=0.04)
    ax.text(63.5, 14.0, "E6 — complete on GNS3", fontsize=8.6,
            fontweight="bold", color=RED)
    ax.text(63.5, 8.8,
            "nftables allow-list   ·   mutual TLS on MLLP\n"
            "per-peer connection cap over a bounded global pool\n"
            "E6a result tampering   ·   E6b connection exhaustion",
            fontsize=7.3, color=MUTED, linespacing=1.6, va="bottom")
    panel(ax, 2, 7.6, 20, 8, GREY, alpha=0.03, ls=(0, (5, 3)))
    ax.text(3.5, 14.0, "E3, E5 — pending", fontsize=8.6,
            fontweight="bold", color=GREY)
    ax.text(3.5, 8.8,
            "SDN IP–MAC binding, ward\nsegmentation and lateral movement.\n"
            "Need Open vSwitch + a controller.",
            fontsize=7.3, color=MUTED, linespacing=1.6, va="bottom")

    # ---------------- measurement design ------------------------------------
    ax.text(2, 5.0, "Measurement design", fontsize=9.5,
            fontweight="bold", color=INK)
    ax.text(2, 0.6,
            "Four conditions per experiment:  baseline · mitig · attack · attack_mitig        "
            "cost = mitig − baseline        efficacy = attack_mitig − attack        "
            "residual risk = attack_mitig − baseline\n"
            "Medians over 10 repetitions with bootstrap 95 % confidence intervals and "
            "Mann–Whitney U tests. One implementation of the statistics "
            "(scripts/plane-b/analyze.py) serves both planes, so figures are comparable.",
            fontsize=7.6, color=MUTED, linespacing=1.7, va="bottom")

    os.makedirs(FIGDIR, exist_ok=True)
    for ext in ("png", "svg"):
        out = os.path.join(FIGDIR, f"architecture.{ext}")
        fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
        print(f"[*] wrote {os.path.relpath(out, ROOT)}")
    plt.close(fig)


if __name__ == "__main__":
    main()
