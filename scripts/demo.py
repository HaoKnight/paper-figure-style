"""Render clearly marked synthetic examples using the shared templates."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from paper_style import ROOT, export_figure, paper_context
import plot_bars
import plot_curves


def main(output):
    examples = ROOT / "examples"
    plans = [
        ("curve_single", "demo_curve.csv", plot_curves, "时间 Time (s)", "响应 Response (a.u.)", "single"),
        ("waveform_single", "demo_waveform.csv", plot_curves, "时间 Time (s)", "幅值 Amplitude (a.u.)", "single"),
        ("bars_single", "demo_bars.csv", plot_bars, "条件 Condition", "响应 Response (a.u.)", "single"),
        ("waveform_double", "demo_waveform.csv", plot_curves, "时间 Time (s)", "幅值 Amplitude (a.u.)", "double"),
    ]
    for name, filename, module, xlabel, ylabel, size in plans:
        source = examples / filename
        with paper_context():
            fig = module.make_plot(source, xlabel, ylabel, size)
            # Leave room for the upper-right legend in these synthetic examples.
            if name == "curve_single":
                fig.axes[0].set_ylim(top=1.5)
            if module is plot_bars:
                fig.axes[0].set_ylim(top=10.5)
                fig.axes[0].set_title("示例 · Mean ± SEM; n = 6")
                statistics = "Synthetic independent replicates; mean +/- SEM; n=6 per category/group; seed=20261102"
            else:
                fig.axes[0].set_title("示例数据 · Synthetic demo")
                statistics = "Synthetic deterministic function; no smoothing or interpolation"
            # The reusable default is PNG; the bundled demo keeps vector samples
            # so the editable SVG and embedded-font PDF can be inspected too.
            export_figure(fig, output / name, source, statistics, formats=("png", "pdf", "svg"))
            plt.close(fig)
    with paper_context():
        fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.6), layout="constrained")
        for ax, name, title in zip(axes, ["curve_single", "waveform_single", "bars_single"],
                                   ["曲线 Curves", "波形 Waveforms", "柱状图 Bars"]):
            ax.imshow(plt.imread(output / f"{name}.png"))
            ax.set_title(title, fontsize=12, pad=8)
            ax.axis("off")
        fig.savefig(output.parent / "preview.png", dpi=160, bbox_inches=None, facecolor="white")
        plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "demo-output")
    main(parser.parse_args().output)
