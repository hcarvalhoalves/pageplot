"""Checks for pageplot. Run: python test_pageplot.py [font files...]
With font files (e.g. MySans-*.otf), their weights are checked too."""
import sys
import tempfile
from pathlib import Path

from PIL import Image

import pageplot as pp

# 9pt captions, a sans scaled 0.9075, 150mm figures → 12.45pt
assert abs(pp.font_size(9, 0.9075, 150) - 12.447) < 0.01

# The saved content is CONTENT_WIDTH wide whatever the figure size
for figsize in [(4, 3), (12, 6)]:
    fig, ax = pp.new_figure(figsize=figsize)
    ax.plot([0, 1], [0, 1])
    ax.set_title('A title')
    out = Path(tempfile.mkdtemp()) / 'plot.png'
    pp.save(fig, out)
    width_in = Image.open(out).width / pp.DPI
    assert abs(width_in - pp.CONTENT_WIDTH) < 0.1, width_in

# Weights from file names
if len(sys.argv) > 1:
    from matplotlib import font_manager
    pp.register_fonts(sys.argv[1:])
    for path in sys.argv[1:]:
        entry = next(f for f in font_manager.fontManager.ttflist if f.fname == path)
        style = Path(path).stem.partition('-')[2]
        print(f'{style:16} weight {entry.weight} {entry.style}')

print('ok')
