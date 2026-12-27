"""Rebuild the block diagram SVG, the design page and the PNG export.

Usage:  python build.py     (writes into design_dir of boardtools.toml, see boardconfig.py)
Requires Node with playwright installed for the PNG/screenshots step.
"""
import pathlib, subprocess, sys

here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[2]))
sys.path.insert(0, str(here))
import boardconfig  # noqa: E402
import diagram  # noqa: E402  (builds the SVG string on import)

page = (here / "template.html").read_text(encoding="utf-8").replace("{{SVG}}", diagram.svg)
design = boardconfig.load().path("design_dir")
design.mkdir(parents=True, exist_ok=True)
out = design / "power-path-v2.html"
out.write_text(page, encoding="utf-8")
print("wrote", out)
try:
    png = design / "power-block-diagram-v2.png"
    subprocess.run(["node", str(here / "shot.js"), str(out), str(png)], check=True)
    print("wrote", png)
except (FileNotFoundError, subprocess.CalledProcessError) as e:
    print("PNG step skipped:", e)
