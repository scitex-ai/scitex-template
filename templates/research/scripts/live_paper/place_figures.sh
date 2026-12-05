#!/bin/bash
# File: scripts/live_paper/place_figures.sh
#
# Put every figure claim's figure into the live-paper bundle
# (`make live-paper-build`):
#
#   <bundle>/claims.json  figure claim {figure_id, figure_path}
#   ->  <bundle>/figz/<figure_id><ext>   (a regular-file copy)
#
# scitex-clew (>= 0.39) exports figure_id as the stem of the figure's file,
# and the template saves each figure under its LaTeX label's name, so the
# reader matches \ref{fig:<id>}, figz/<id>.<ext> and the claim by one name.
# The list comes from the claims, never from a directory listing: a figure
# that is not a registered claim is not shipped as evidence. It fails when
# two figure claims share a figure_id or figz/ holds a file no claim names.
#
# Usage: place_figures.sh <bundle dir>   (run from anywhere)

set -euo pipefail

cd "$(dirname "$(realpath "$0")")/../.."

PYTHON="${PYTHON:-python3}"
BUNDLE="${1:?usage: place_figures.sh <bundle dir>}"

"$PYTHON" - "$BUNDLE" <<'PY'
import json
import shutil
import sys
from pathlib import Path

bundle = Path(sys.argv[1])
claims = json.loads((bundle / "claims.json").read_text(encoding="utf-8"))["claims"]
figz = bundle / "figz"
figz.mkdir(parents=True, exist_ok=True)
placed = []
for claim in claims:
    if claim.get("claim_type") != "figure":
        continue
    figure_id, figure_path = claim.get("figure_id"), claim.get("figure_path")
    if not figure_id or not figure_path:
        sys.exit(
            f"figure claim {claim['claim_id']!r} has no figure_id/figure_path: "
            "export the claims with scitex-clew >= 0.39"
        )
    source = Path(figure_path)
    if not source.is_file():
        sys.exit(f"figure claim {claim['claim_id']!r}: {source} does not exist")
    if figure_id in {Path(name).stem for name in placed}:
        sys.exit(f"two figure claims share figure_id {figure_id!r}")
    target = figz / f"{figure_id}{source.suffix.lower()}"
    shutil.copyfile(source, target)  # follows links: the reader refuses them
    placed.append(target.name)
# figz/ ships exactly the figure claims' figures: a file no claim names is
# a figure the reader would show without evidence.
stray = sorted(p.name for p in figz.iterdir() if p.name not in placed)
if stray:
    sys.exit(f"{figz} holds files no figure claim names: {', '.join(stray)}")
print(f"placed {len(placed)} figure(s) in {figz}: {', '.join(placed) or '-'}")
PY

# EOF
