"""Shared typography, physical dimensions, semantic series styles, and exports."""

import hashlib
import importlib.metadata
import json
import re
from contextlib import contextmanager
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import scienceplots  # Registers the science/no-latex styles.

ROOT = Path(__file__).resolve().parents[1]
STYLE_FILE = ROOT / "assets" / "paper.mplstyle"

# 80 x 60 mm follows the current 论文作图规范 for a single-column curve figure.
# The double-width preset remains available as a general starting point.
SIZES_MM = {"single": (80.0, 60.0), "double": (180.0, 90.0)}

PALETTE = {
    "proposed": "#559A96",
    "comparison_1": "#4A6EB6",
    "comparison_2": "#E46C20",
    "comparison_3": "#63499A",
    "measured": "#262626",
    "neutral_dark": "#666666",
    "neutral_mid": "#9A9A9A",
    "neutral_light": "#C8C8C8",
    "background": "#EFEFEF",
    "proposed_tones": ("#2E6B67", "#559A96", "#7DB8B3"),
}

DEFAULT_LINE_WIDTHS = {"curve": 0.8, "measured": 1.0, "axes": 0.5}

# Register the actual study-group names once here. Colors, line styles, markers,
# line widths, and bilingual labels stay stable when column order changes.
GROUP_STYLES = {
    "本文模型": {
        "color": PALETTE["proposed"], "linestyle": "-", "linewidth": 0.8,
        "marker": None, "markersize": 3.0, "hatch": "",
        "label_zh": "本文模型", "label_en": "Proposed model",
    },
    "对比方法 1": {
        "color": PALETTE["comparison_1"], "linestyle": "-.", "linewidth": 0.8,
        "marker": "x", "markersize": 3.0, "hatch": "",
        "label_zh": "对比方法 1", "label_en": "Method 1",
    },
    "对比方法 2": {
        "color": PALETTE["comparison_2"], "linestyle": "--", "linewidth": 0.8,
        "marker": "+", "markersize": 3.0, "hatch": "",
        "label_zh": "对比方法 2", "label_en": "Method 2",
    },
    "对比方法 3": {
        "color": PALETTE["comparison_3"], "linestyle": "-.", "linewidth": 0.8,
        "marker": "+", "markersize": 3.0, "hatch": "",
        "label_zh": "对比方法 3", "label_en": "Method 3",
    },
    "实测": {
        "color": PALETTE["measured"], "linestyle": "-", "linewidth": 1.0,
        "marker": None, "markersize": 3.0, "hatch": "",
        "label_zh": "实测", "label_en": "Measured",
    },
    # Generic aliases retained for existing demonstrations and simple studies.
    "对照 Control": {
        "color": PALETTE["comparison_1"], "linestyle": "-.", "linewidth": 0.8,
        "marker": "x", "markersize": 3.0, "hatch": "",
        "label_zh": "对照 Control", "label_en": "Control",
    },
    "处理 Treatment": {
        "color": PALETTE["proposed"], "linestyle": "-", "linewidth": 0.8,
        "marker": None, "markersize": 3.0, "hatch": "//",
        "label_zh": "处理 Treatment", "label_en": "Treatment",
    },
}

# Shared per-paper legend preference. Keep this consistent for figures that
# appear together; pass an explicit location when a dense panel needs another
# inside-axis blank area or an above-axis legend.
LEGEND = {
    "loc": "upper right",
    "frameon": True,
    "fancybox": False,
    "framealpha": 1.0,
    "facecolor": "white",
    "edgecolor": "black",
    "handlelength": 2.2,
    "handletextpad": 0.5,
    "borderpad": 0.4,
    "labelspacing": 0.25,
    "borderaxespad": 0.4,
}

LANGS = ("zh", "en")
EXPORT_FORMATS = ("png", "pdf", "svg")


@contextmanager
def paper_context():
    with plt.style.context(["science", "no-latex", str(STYLE_FILE)]):
        for name in mpl.rcParams["font.family"]:
            try:
                font_manager.findfont(name, fallback_to_default=False)
            except ValueError as exc:
                raise RuntimeError(f"Required font missing: {name}; install it before plotting.") from exc
        yield


def paper_figure(size="single"):
    width, height = SIZES_MM[size]
    fig, ax = plt.subplots(figsize=(width / 25.4, height / 25.4), layout="constrained")
    # Keep exact physical dimensions across interactive/headless backends instead
    # of accepting canvas pixel-grid snapping.
    fig.set_size_inches(width / 25.4, height / 25.4, forward=False)
    return fig, ax


def group_style(name):
    if name not in GROUP_STYLES:
        raise ValueError(f"Register group {name!r} in GROUP_STYLES to keep its style stable.")
    return GROUP_STYLES[name]


def T(zh, en, lang):
    """Select text for a formal Chinese or English figure version."""
    if lang not in LANGS:
        raise ValueError(f"Unsupported language {lang!r}; choose from {LANGS}.")
    return zh if lang == "zh" else en


def display_label(name, lang="zh"):
    style = group_style(name)
    key = "label_zh" if lang == "zh" else "label_en"
    return style.get(key, name)


def grid_on(ax):
    """Black dotted major grid behind the data; minor grid stays off."""
    ax.grid(True, which="major", color="black", lw=0.4, ls=(0, (1, 2)), zorder=0)
    ax.grid(False, which="minor")
    ax.set_axisbelow(True)


def boxed_legend(ax, *args, **kwargs):
    """Inside-axis legend: opaque white fill with a thin square black frame."""
    options = dict(LEGEND)
    options.update({key: value for key, value in kwargs.items() if value is not None})
    legend = ax.legend(*args, **options)
    legend.get_frame().set_linewidth(0.5)
    return legend


def log_ticks(ax, ticks, axis="y", lim=None):
    """Use ordinary numbers such as 0.5, 1, 2, 5 on a logarithmic axis."""
    from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter

    target = ax.yaxis if axis == "y" else ax.xaxis
    target.set_major_locator(FixedLocator(ticks))
    target.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
    target.set_minor_locator(LogLocator(subs=np.arange(2, 10)))
    target.set_minor_formatter(NullFormatter())
    if lim:
        (ax.set_ylim if axis == "y" else ax.set_xlim)(*lim)


def panel_label(ax, text, x=-0.01, y=1.015, ha="right"):
    ax.text(x, y, text, transform=ax.transAxes, ha=ha, va="bottom",
            fontsize=7.5, fontweight="bold", fontfamily="Times New Roman")


_CJK = re.compile(r"[　-〿一-鿿＀-￯①-⓿]")
_ASCII_RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,:;()/%+=<>–]*[A-Za-z0-9)%]|[A-Za-z0-9]")


def _wrap_ascii(segment):
    def replace(match):
        value = match.group(0).replace("%", r"\%").replace(" ", r"\@SP@")
        return r"$\mathrm{" + value + r"}$"

    output = _ASCII_RUN.sub(replace, segment).replace(" ", r"$\@SP@$")
    return output.replace(r"\@SP@", r"\ ")


def fix_mixed_text(fig):
    """Apply Times New Roman to ASCII runs inside strings that mix $...$ and Chinese."""
    for text in fig.findobj(mpl.text.Text):
        value = text.get_text()
        if getattr(text, "_paper_style_mixed_fixed", False) or "$" not in value or not _CJK.search(value):
            continue
        parts = value.split("$")
        parts = [_wrap_ascii(part) if index % 2 == 0 else f"${part}$"
                 for index, part in enumerate(parts)]
        text.set_text("".join(parts))
        text.set_fontfamily(["SimSun"])
        text._paper_style_mixed_fixed = True


def export_figure(fig, stem, source, statistics="None; original observations",
                  formats=("png",), include_report=True):
    """Write PNG by default; PDF/SVG are opt-in. Never touch the input data."""
    if isinstance(formats, str):
        formats = (formats,)
    formats = tuple(dict.fromkeys(formats))
    invalid = set(formats) - set(EXPORT_FORMATS)
    if invalid:
        raise ValueError(f"Unsupported formats {sorted(invalid)}; choose from {EXPORT_FORMATS}.")

    stem, source = Path(stem), Path(source)
    stem.parent.mkdir(parents=True, exist_ok=True)
    targets = [Path(f"{stem}.{ext}") for ext in formats]
    if any(path.resolve() == source.resolve() for path in targets):
        raise ValueError("Output would replace the source data.")
    if include_report and Path(f"{stem}.json").resolve() == source.resolve():
        raise ValueError("Output report would replace the source data.")

    with paper_context():
        fix_mixed_text(fig)
        for target in targets:
            options = {"bbox_inches": None, "facecolor": "white"}
            if target.suffix == ".png":
                options["dpi"] = 600
            fig.savefig(target, **options)
        report = {
            "source_file": source.name,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "style_sha256": hashlib.sha256(STYLE_FILE.read_bytes()).hexdigest(),
            "dimensions_mm": [round(float(value) * 25.4, 4) for value in fig.get_size_inches()],
            "fonts": list(mpl.rcParams["font.family"]),
            "font_sizes_pt": {
                "base": mpl.rcParams["font.size"],
                "axis_label": mpl.rcParams["axes.labelsize"],
                "tick": mpl.rcParams["xtick.labelsize"],
                "legend": mpl.rcParams["legend.fontsize"],
            },
            "axes_linewidth_pt": mpl.rcParams["axes.linewidth"],
            "default_linewidth_pt": mpl.rcParams["lines.linewidth"],
            "palette": PALETTE,
            "group_styles": GROUP_STYLES,
            "legend": LEGEND,
            "formats": list(formats),
            "statistics": statistics,
            "versions": {
                name: importlib.metadata.version(name)
                for name in ("matplotlib", "SciencePlots", "numpy", "pandas")
            },
        }
    if include_report:
        Path(f"{stem}.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return targets
