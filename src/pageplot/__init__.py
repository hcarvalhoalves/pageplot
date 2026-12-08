"""pageplot: matplotlib figures sized for the printed page.

A book shows every figure at the same width on the page. Text in the plots
then looks the same size in all of them only if each saved figure's content
has the same physical width, and it matches the captions only if the plot
font size accounts for how much the figure is scaled on the page.

    from pageplot import setup, register_fonts, font_size, new_figure, save

    register_fonts(glob('fonts/MySans-*.otf'))      # optional: fonts not installed
    setup(font_size=font_size(caption_pt=9, sans_scale=0.9, page_width_mm=150),
          family=['My Sans', 'Helvetica', 'Arial', 'sans-serif'])
    fig, ax = new_figure(figsize=(8, 5))
    ...
    save(fig, 'plot.webp')            # content exactly CONTENT_WIDTH wide
"""
import dataclasses
import os
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

__all__ = ['DPI', 'CONTENT_WIDTH', 'PAD', 'setup', 'register_fonts', 'register_collection',
           'font_size', 'new_figure', 'fit_width', 'save']

# Figures are shown up to about 1350 CSS px wide on a large screen; at 250
# DPI a 9-inch figure is 2250 px, sharp at that width on high-density displays
DPI = 250

# The width, in inches, of every saved figure's content (save() below)
CONTENT_WIDTH = 9.0
PAD = 0.1   # savefig's pad_inches around the tight bounding box

# Weight names, compound ones first (semibold before bold)
_WEIGHTS = [('extralight', 200), ('semibold', 600), ('thin', 100), ('light', 300),
            ('book', 400), ('regular', 400), ('medium', 500), ('bold', 700),
            ('heavy', 800), ('black', 900)]


def font_size(caption_pt, sans_scale, page_width_mm, content_width_in=CONTENT_WIDTH):
    """The plot font size (pt) at which plot text prints at the caption size.

        font size = caption size × sans scale / (figure width on page / content width)

    - caption_pt: the caption size in the printed book (LaTeX's \\footnotesize: 9)
    - sans_scale: the scale applied to the sans face in print, if any. With
      fontspec's Scale=MatchLowercase it is in the LaTeX log
      (grep 'scale =' build/<name>.log); 1 if the sans is not scaled
    - page_width_mm: the width the figures fill on the page
    - content_width_in: the width save() gives every figure's content

    9pt captions, a sans scaled 0.9075 and 150mm figures give 12.45pt.
    """
    return caption_pt * sans_scale / (page_width_mm / 25.4 / content_width_in)


def register_fonts(paths):
    """Add font files to matplotlib, weight and style taken from the file
    names (MySans-BoldItalic.otf: 700, italic; MySans-700-Italic.otf too).
    Some fonts declare weights matplotlib cannot tell apart (every weight
    with a weight class around 700, say); the names are reliable. Faces of
    the same family already known to matplotlib are replaced."""
    entries = []
    for path in paths:
        path = os.fspath(path)
        entry = font_manager.ttfFontProperty(font_manager.get_font(path))
        # The style part of the name, after the family: BoldItalic, 700-Italic
        style = os.path.splitext(os.path.basename(path))[0].partition('-')[2].lower()
        number = re.search(r'\d00', style)
        weight = int(number.group()) if number else next(
            (w for word, w in _WEIGHTS if word in style.replace('italic', '')), 400)
        entries.append(dataclasses.replace(
            entry, weight=weight, style='italic' if 'italic' in style else 'normal'))
    families = {e.name for e in entries}
    fm = font_manager.fontManager
    fm.ttflist = [f for f in fm.ttflist if f.name not in families] + entries
    cached = getattr(font_manager.FontManager, '_findfont_cached', None)
    if cached is not None:
        cached.cache_clear()   # forget fonts already looked up


def register_collection(path, faces=None):
    """Add the faces of a font collection (.ttc) to matplotlib, which reads
    only a collection's first face: FACES (indexes, all by default) are saved
    as separate files in the temporary folder. A missing PATH is skipped, so
    a collection that only one system has (macOS's Helvetica Neue, say) can
    serve as a fallback. Needs fontTools."""
    import tempfile
    from fontTools.ttLib import TTCollection
    path = os.fspath(path)
    if not os.path.exists(path):
        return
    fonts = TTCollection(path).fonts
    out = os.path.join(tempfile.gettempdir(), 'pageplot-fonts')
    os.makedirs(out, exist_ok=True)
    for i in range(len(fonts)) if faces is None else faces:
        name = os.path.join(out, f'{os.path.basename(path)}-{i}.ttf')
        if not os.path.exists(name):
            fonts[i].save(name)
        font_manager.fontManager.addfont(name)


def setup(font_size, family, math=True, math_fallback='cm'):
    """Set matplotlib's base font size and family. Titles stay at the base
    size; 'small', 'large' etc. scale from it. With math, $...$ text uses the
    same family (its first face). Symbols that face lacks come from
    MATH_FALLBACK, matplotlib's bundled 'cm' or 'stix', or from nowhere with
    None: then they show as missing glyphs, and matplotlib warns."""
    params = {
        'font.size': font_size,
        'axes.titlesize': 'medium',
        'figure.titlesize': 'medium',
        'font.family': list(family),
    }
    if math:
        params.update({
            'mathtext.fontset': 'custom',
            'mathtext.rm': family[0],
            'mathtext.it': f'{family[0]}:italic',
            'mathtext.bf': f'{family[0]}:bold',
            'mathtext.fallback': math_fallback,
        })
    plt.rcParams.update(params)


def new_figure(figsize=(8, 8), dpi=DPI):
    """A figure and its axes, on white."""
    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')
    return fig, ax


def fit_width(fig, width=CONTENT_WIDTH):
    """Rescale the figure (not its fonts) until its cropped content, padding
    included, is WIDTH inches wide."""
    for _ in range(6):
        fig.canvas.draw()
        content = fig.get_tightbbox(fig.canvas.get_renderer()).width + 2 * PAD
        k = width / content
        if abs(k - 1) < 0.005:
            break
        w, h = fig.get_size_inches()
        fig.set_size_inches(w * k, h * k)


def save(fig, filename, width=CONTENT_WIDTH):
    """Save at a fixed content width and close the figure; return FILENAME
    (an Org code block can return it as its result). A narrower width gives a
    smaller plot with the same text size, if the page shows it at
    width / CONTENT_WIDTH of the full width (6.3 in → 70%)."""
    fit_width(fig, width)
    fig.savefig(filename, bbox_inches='tight', pad_inches=PAD, facecolor='white')
    plt.close(fig)
    return filename
