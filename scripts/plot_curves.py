"""Plot original curves or waveforms from x + named-series CSV columns."""

import argparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from paper_style import (
    EXPORT_FORMATS,
    LANGS,
    boxed_legend,
    display_label,
    export_figure,
    grid_on,
    group_style,
    paper_context,
    paper_figure,
)


def make_plot(source, xlabel, ylabel, size="single", language="zh", legend_loc=None):
    data = pd.read_csv(source)
    if data.empty or len(data.columns) < 2 or data.columns[0] != "x":
        raise ValueError("CSV needs x followed by at least one registered group column.")
    data = data.apply(pd.to_numeric, errors="raise")
    x = data["x"].to_numpy()
    if not np.isfinite(x).all() or not (np.diff(x) > 0).all():
        raise ValueError("x must be finite and strictly increasing; sort/check the source explicitly.")
    if np.isinf(data.to_numpy()).any() or data.iloc[:, 1:].isna().all().any():
        raise ValueError("Series must not contain infinity or be entirely missing.")
    with paper_context():
        fig, ax = paper_figure(size)
        markevery = max(1, len(data) // 10)
        for name in data.columns[1:]:
            style = group_style(name)
            ax.plot(
                x,
                data[name],
                label=display_label(name, language),
                markevery=markevery,
                color=style["color"],
                linestyle=style["linestyle"],
                linewidth=style["linewidth"],
                marker=style["marker"],
                markersize=style["markersize"],
                zorder=2 if style["linewidth"] >= 1.0 else 3,
            )
        ax.set(xlabel=xlabel, ylabel=ylabel)
        grid_on(ax)
        boxed_legend(ax, loc=legend_loc)
    return fig


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--xlabel", required=True)
    parser.add_argument("--ylabel", required=True)
    parser.add_argument("--output", required=True, help="Output stem without a file extension")
    parser.add_argument("--size", choices=("single", "double"), default="single")
    parser.add_argument("--language", choices=LANGS, default="zh",
                        help="Legend language for registered bilingual group names")
    parser.add_argument("--formats", nargs="+", choices=EXPORT_FORMATS, default=["png"],
                        help="Output formats; PNG is the default")
    args = parser.parse_args()
    figure = make_plot(args.csv, args.xlabel, args.ylabel, args.size, args.language)
    export_figure(figure, args.output, args.csv, formats=args.formats)
    plt.close(figure)
