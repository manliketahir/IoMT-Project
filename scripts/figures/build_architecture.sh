#!/usr/bin/env bash
# Render the three-plane architecture figure from architecture.tex, which is
# the same TikZ picture as Figure 1 of the progress report. The README and the
# report therefore show one diagram, not two drawings of the same thing.
#
# Needs a LaTeX distribution with TikZ (arrows.meta, fit, backgrounds) and
# pdftocairo, which ships with Poppler and with MiKTeX.
#
#   bash scripts/figures/build_architecture.sh
#
# Writes figures/architecture.png (200 dpi) and figures/architecture.svg.
set -euo pipefail
cd "$(dirname "$0")"

OUT=../../figures

command -v pdflatex   >/dev/null || { echo "pdflatex not found"   >&2; exit 1; }
command -v pdftocairo >/dev/null || { echo "pdftocairo not found" >&2; exit 1; }

echo "[*] compiling architecture.tex"
pdflatex -interaction=nonstopmode -halt-on-error architecture.tex >/dev/null

echo "[*] rendering PNG at 200 dpi"
pdftocairo -png -r 200 -singlefile architecture.pdf "$OUT/architecture"

echo "[*] rendering SVG"
pdftocairo -svg architecture.pdf "$OUT/architecture.svg"

# The PDF and the LaTeX by-products are build artefacts, not sources.
rm -f architecture.aux architecture.log architecture.pdf

echo "[*] wrote figures/architecture.png and figures/architecture.svg"
