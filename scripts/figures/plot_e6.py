#!/usr/bin/env python3
"""Plot the E6 (clinical HL7 v2 / MLLP) summaries.

``plane-c/analyze_e6.py`` writes its summary as CSV only — plane B's analyser
is the one that draws plots. This script closes that gap so E6 has the same
visual record as E2, and it reads the committed summaries rather than the raw
sweep output, so it runs from a clean clone:

    python scripts/figures/plot_e6.py

Reads   results/loopback/e6_summary.csv
        results/gns3/e6_summary_clock_corrected.csv   (falls back to e6_summary.csv)
Writes  figures/loopback/e6a_summary.png, figures/loopback/e6b_summary.png
        figures/gns3/e6a_summary.png,     figures/gns3/e6b_summary.png

For the GNS3 environment the clock-corrected latency columns (``*_real``) are
plotted: the VMware GNS3 VM's clock runs at a measured 0.900 of real time on
the development host, so the as-measured latencies read about 10 % low. See
docs/gns3-guide.md. Counts, ratios and p-values are unaffected by the factor.

Each experiment gets two panels, chosen to match what the experiment actually
measures:

  E6a (result tampering)      ACK latency, and the share of forged results
                              accepted — an integrity attack adds false data
                              rather than removing true data, so efficacy is
                              read on forged acceptance, not on delivery.
  E6b (connection exhaustion) gateway delivery ratio, and ACK latency — here
                              the attack does remove true data, so delivery is
                              the efficacy metric.
"""
import csv
import math
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

CONDITIONS = ["baseline", "mitig", "attack", "attack_mitig"]
BLUE, RED = "#2d5a8e", "#a5503b"

ENVIRONMENTS = [
    ("loopback", [os.path.join("results", "loopback", "e6_summary.csv")],
     "loopback, 30 patients, 10 repetitions", False),
    ("gns3", [os.path.join("results", "gns3", "e6_summary_clock_corrected.csv"),
              os.path.join("results", "gns3", "e6_summary.csv")],
     "GNS3, 10 patients, 10 repetitions", True),
]


def num(row, key):
    """Float from a summary cell; blanks and 'nan' become NaN."""
    v = (row.get(key) or "").strip()
    if not v:
        return math.nan
    try:
        return float(v)
    except ValueError:
        return math.nan


def load(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def series(rows, exp, keys):
    """One value per condition, in CONDITIONS order, for the first key present."""
    by_cond = {r["condition"]: r for r in rows if r["exp"] == exp}
    key = next((k for k in keys if any(k in r for r in by_cond.values())), keys[-1])
    return [num(by_cond.get(c, {}), key) for c in CONDITIONS]


def bars(ax, values, lo, hi, colour, ylabel, title, pct=False,
         nan_label="no delivery\n(nothing to time)"):
    x = range(len(CONDITIONS))
    # Error bars are the bootstrap 95 % interval, as half-widths about the median.
    err = None
    if lo and hi and not all(math.isnan(v) for v in lo):
        err = [[max(0.0, (v - l) if not math.isnan(l) and not math.isnan(v) else 0.0)
                for v, l in zip(values, lo)],
               [max(0.0, (h - v) if not math.isnan(h) and not math.isnan(v) else 0.0)
                for v, h in zip(values, hi)]]
    drawn = [0.0 if math.isnan(v) else v for v in values]
    ax.bar(x, drawn, width=0.58, color=colour, alpha=0.85,
           yerr=err, capsize=4, ecolor="#333333", linewidth=0)
    for i, v in enumerate(values):
        if math.isnan(v):
            # A NaN here is not missing data. Which absence it is depends on
            # the panel, so the caller names it: either no message was
            # delivered and there was no latency to time, or no attack ran in
            # this condition and the attack metric does not apply.
            ax.text(i, 0.02 * (max(drawn) or 1.0), nan_label, ha="center",
                    va="bottom", fontsize=7.5, color=RED, fontweight="bold")
        else:
            # Clear the top of the confidence interval, not just the bar.
            ax.text(i, v + (err[1][i] if err else 0.0),
                    f"{v:.3f}" if not pct else f"{v:.2f}",
                    ha="center", va="bottom", fontsize=8, color="#222222")
    ax.set_xticks(list(x))
    ax.set_xticklabels(CONDITIONS, rotation=18)
    ax.set_title(title, fontsize=10.5)
    ax.set_ylabel(ylabel)
    ax.grid(True, axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    top = max([v for v in drawn] + [0.0])
    ax.set_ylim(0, top * 1.28 if top else 1.0)


def main():
    for env, candidates, subtitle, corrected in ENVIRONMENTS:
        path = next((os.path.join(ROOT, c) for c in candidates
                     if os.path.exists(os.path.join(ROOT, c))), None)
        if path is None:
            print(f"(skipped {env}: no summary found)")
            continue
        rows = load(path)
        outdir = os.path.join(ROOT, "figures", env)
        os.makedirs(outdir, exist_ok=True)

        ack = (["ack_ms_med_real", "ack_ms_med"] if corrected else ["ack_ms_med"])
        ack_lo = (["ack_ms_lo_real", "ack_ms_lo"] if corrected else ["ack_ms_lo"])
        ack_hi = (["ack_ms_hi_real", "ack_ms_hi"] if corrected else ["ack_ms_hi"])
        lat_label = "ms (clock-corrected)" if corrected else "ms"

        # ---- E6a: result tampering -------------------------------------
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4))
        bars(a1, series(rows, "e6a", ack), series(rows, "e6a", ack_lo),
             series(rows, "e6a", ack_hi), BLUE, lat_label,
             "E6a: HL7 ACK latency")
        bars(a2, series(rows, "e6a", ["forged_accept_med"]), [], [], RED,
             "fraction accepted", "E6a: forged results accepted", pct=True,
             nan_label="no attack\n(not applicable)")
        a2.set_ylim(0, 1.25)
        fig.suptitle(f"E6a — result tampering  ({subtitle})",
                     fontsize=12, fontweight="bold")
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        out = os.path.join(outdir, "e6a_summary.png")
        fig.savefig(out, dpi=130)
        plt.close(fig)
        print(f"[*] wrote {os.path.relpath(out, ROOT)}")

        # ---- E6b: connection exhaustion --------------------------------
        fig, (b1, b2) = plt.subplots(1, 2, figsize=(11, 4.4))
        bars(b1, series(rows, "e6b", ["pdr_med"]), series(rows, "e6b", ["pdr_lo"]),
             series(rows, "e6b", ["pdr_hi"]), BLUE, "delivery ratio",
             "E6b: gateway delivery", pct=True)
        b1.set_ylim(0, 1.25)
        bars(b2, series(rows, "e6b", ack), series(rows, "e6b", ack_lo),
             series(rows, "e6b", ack_hi), BLUE, lat_label,
             "E6b: HL7 ACK latency")
        fig.suptitle(f"E6b — connection exhaustion  ({subtitle})",
                     fontsize=12, fontweight="bold")
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        out = os.path.join(outdir, "e6b_summary.png")
        fig.savefig(out, dpi=130)
        plt.close(fig)
        print(f"[*] wrote {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main()
