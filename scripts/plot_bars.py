"""Plot grouped means +/- SEM and original independent replicates."""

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
    if data.empty or not {"category", "group", "value"}.issubset(data.columns):
        raise ValueError("CSV needs category, group, value columns with raw independent replicates.")
    if data[["category", "group", "value"]].isna().any().any():
        raise ValueError("Missing bar observations must be reviewed, not silently dropped or set to zero.")
    data["value"] = pd.to_numeric(data["value"], errors="raise")
    if not np.isfinite(data["value"]).all():
        raise ValueError("Bar values must be finite.")
    categories, groups = data["category"].unique(), data["group"].unique()
    values = {(category, group): data.loc[(data["category"] == category) & (data["group"] == group), "value"].to_numpy()
              for category in categories for group in groups}
    if any(len(array) < 2 for array in values.values()):
        raise ValueError("Each category/group requires at least two independent replicates for SEM.")
    with paper_context():
        fig, ax = paper_figure(size)
        width = 0.72 / len(groups)
        for index, group in enumerate(groups):
            style = group_style(group)
            x = np.arange(len(categories)) + (index - (len(groups) - 1) / 2) * width
            arrays = [values[(category, group)] for category in categories]
            means = [array.mean() for array in arrays]
            sems = [array.std(ddof=1) / np.sqrt(len(array)) for array in arrays]
            ax.bar(x, means, width=width, yerr=sems, label=display_label(group, language),
                   color=style["color"], edgecolor="#262626", linewidth=0.5,
                   hatch=style["hatch"],
                   error_kw={"elinewidth": 0.8, "capthick": 0.8, "ecolor": "#262626"})
            for position, array in zip(x, arrays):
                offsets = np.linspace(-0.22, 0.22, len(array)) * width
                ax.scatter(position + offsets, array, s=7, c="white", edgecolors="#262626",
                           linewidths=0.4, zorder=3)
        ax.set(xlabel=xlabel, ylabel=ylabel, xticks=np.arange(len(categories)), xticklabels=categories)
        lower = min(0, float(data["value"].min()) * 1.15)
        upper = max(0, float(data["value"].max()) * 1.2)
        ax.set_ylim(lower, upper if upper != lower else 1.0)
        grid_on(ax)
        ax.grid(False, axis="x")  # Categorical axis does not receive a grid.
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
    export_figure(
        figure,
        args.output,
        args.csv,
        "Mean +/- SEM; sample unit: independent raw CSV row; n per category/group in source",
        formats=args.formats,
    )
    plt.close(figure)
