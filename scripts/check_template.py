"""Check final dimensions, fonts, merged style rules, and scientific invariants."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import warnings
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.container import BarContainer, ErrorbarContainer
import numpy as np
import pandas as pd
from PIL import Image
from pypdf import PdfReader

from paper_style import (
    SIZES_MM,
    export_figure,
    fix_mixed_text,
    log_ticks,
    paper_context,
    paper_figure,
)
import plot_bars
import plot_curves


class TemplateChecks(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.addCleanup(plt.close, "all")
        self.root = Path(self.folder.name)
        self.source = self.root / "curve.csv"
        pd.DataFrame({
            "x": [0, 1, 2],
            "本文模型": [1, np.nan, 3],
            "对比方法 1": [2, 3, 4],
            "对比方法 2": [2.2, 3.3, 4.2],
            "对比方法 3": [1.8, 2.9, 3.8],
            "实测": [1.2, 2.1, 2.9],
        }).to_csv(self.source, index=False)

    def test_physical_size_fonts_grid_spines_legend_and_source_preservation(self):
        source_bytes = self.source.read_bytes()
        for size, (width, height) in SIZES_MM.items():
            with self.subTest(size=size), warnings.catch_warnings():
                warnings.filterwarnings("error", message="Glyph.*missing.*")
                fig = plot_curves.make_plot(
                    self.source, "时间 Time (s)", "幅值 Amplitude (a.u.)", size
                )
                fig.canvas.draw()
                ax = fig.axes[0]
                with paper_context():
                    ax.set_title("混排标题 Mixed title")
                fig.canvas.draw()

                self.assertEqual(ax.title.get_fontsize(), 7.5)
                self.assertEqual(ax.xaxis.label.get_fontfamily()[:2],
                                 ["Times New Roman", "SimSun"])
                self.assertEqual(ax.xaxis.label.get_fontsize(), 7.5)
                self.assertEqual(ax.get_xticklabels()[0].get_fontsize(), 7.5)
                self.assertEqual(ax.legend_.get_texts()[0].get_fontsize(), 7.5)

                for side in ("left", "right", "top", "bottom"):
                    self.assertTrue(ax.spines[side].get_visible())
                    self.assertAlmostEqual(ax.spines[side].get_linewidth(), 0.5)
                self.assertEqual(ax.xaxis.get_major_ticks()[0]._tickdir, "in")
                self.assertEqual(ax.yaxis.get_major_ticks()[0]._tickdir, "in")
                self.assertTrue(ax.xaxis._major_tick_kw["tick2On"])
                self.assertTrue(ax.yaxis._major_tick_kw["tick2On"])
                self.assertEqual(len(ax.get_xticks(minor=True)), 0)
                self.assertEqual(len(ax.get_yticks(minor=True)), 0)

                self.assertTrue(all(line.get_visible() for line in ax.get_xgridlines()))
                self.assertTrue(all(line.get_visible() for line in ax.get_ygridlines()))
                self.assertAlmostEqual(ax.get_xgridlines()[0].get_linewidth(), 0.4)

                frame = ax.legend_.get_frame()
                self.assertTrue(frame.get_visible())
                self.assertEqual(frame.get_alpha(), 1.0)
                self.assertAlmostEqual(frame.get_linewidth(), 0.5)
                legend_box = ax.legend_.get_window_extent(fig.canvas.get_renderer())
                axes_box = ax.get_window_extent(fig.canvas.get_renderer())
                self.assertGreaterEqual(legend_box.x0, axes_box.x0 - 1)
                self.assertLessEqual(legend_box.x1, axes_box.x1 + 1)
                self.assertGreaterEqual(legend_box.y0, axes_box.y0 - 1)
                self.assertLessEqual(legend_box.y1, axes_box.y1 + 1)

                bounds = ax.get_tightbbox(fig.canvas.get_renderer())
                self.assertGreaterEqual(bounds.x0, -1)
                self.assertGreaterEqual(bounds.y0, -1)
                self.assertLessEqual(bounds.x1, fig.bbox.width + 1)
                self.assertLessEqual(bounds.y1, fig.bbox.height + 1)

                stem = self.root / size
                export_figure(
                    fig, stem, self.source, formats=("png", "pdf", "svg")
                )
                page = PdfReader(f"{stem}.pdf").pages[0]
                self.assertAlmostEqual(float(page.mediabox.width) * 25.4 / 72, width, places=3)
                self.assertAlmostEqual(float(page.mediabox.height) * 25.4 / 72, height, places=3)
                fonts = page["/Resources"]["/Font"].get_object()
                names = []
                for ref in fonts.values():
                    font = ref.get_object()
                    names.append(str(font["/BaseFont"]))
                    descendant = font["/DescendantFonts"][0].get_object()
                    self.assertIn("/FontFile2", descendant["/FontDescriptor"].get_object())
                self.assertTrue(any("TimesNewRoman" in name for name in names), names)
                self.assertTrue(any("SimSun" in name for name in names), names)
                self.assertIn("时间", page.extract_text())
                svg = ET.parse(f"{stem}.svg").getroot()
                self.assertTrue(list(svg.iter("{http://www.w3.org/2000/svg}text")))
                with Image.open(f"{stem}.png") as image:
                    self.assertLessEqual(abs(image.width - width / 25.4 * 600), 1)
                    self.assertLessEqual(abs(image.height - height / 25.4 * 600), 1)
                    self.assertAlmostEqual(image.info["dpi"][0], 600, places=1)
                report = json.loads(Path(f"{stem}.json").read_text())
                self.assertEqual(report["source_sha256"], hashlib.sha256(source_bytes).hexdigest())
                self.assertEqual(report["formats"], ["png", "pdf", "svg"])
                self.assertEqual(report["font_sizes_pt"],
                                 {"base": 7.5, "axis_label": 7.5, "tick": 7.5, "legend": 7.5})
        self.assertEqual(source_bytes, self.source.read_bytes())

    def test_log_axes_keep_minor_ticks_without_minor_grid(self):
        for axis in ("x", "y"):
            with self.subTest(axis=axis), paper_context():
                fig, ax = paper_figure()
                ax.set(**{f"{axis}scale": "log", f"{axis}lim": (1, 100)})
                target = ax.xaxis if axis == "x" else ax.yaxis
                linear = ax.yaxis if axis == "x" else ax.xaxis
                self.assertEqual(len(linear.get_minorticklocs()), 0)
                self.assertIn(3, target.get_minorticklocs())
                log_ticks(ax, [1, 2, 5, 10, 20, 50, 100], axis=axis)
                fig.canvas.draw()
                self.assertEqual([label.get_text() for label in target.get_ticklabels()],
                                 ["1", "2", "5", "10", "20", "50", "100"])
                ticks = target.get_minor_ticks()
                self.assertTrue(any(tick.get_loc() == 3 and tick.tick1line.get_visible()
                                    and tick.tick2line.get_visible() for tick in ticks))
                self.assertFalse(any(tick.gridline.get_visible() for tick in ticks))

    def test_default_export_is_png_with_provenance_report(self):
        fig = plot_curves.make_plot(self.source, "x", "y")
        stem = self.root / "default-export"
        returned = export_figure(fig, stem, self.source)
        self.assertEqual(returned, [Path(f"{stem}.png")])
        self.assertTrue(Path(f"{stem}.png").is_file())
        self.assertTrue(Path(f"{stem}.json").is_file())
        self.assertFalse(Path(f"{stem}.pdf").exists())
        self.assertFalse(Path(f"{stem}.svg").exists())

    def test_mixed_formula_label_uses_simsun_base_and_times_for_latin_run(self):
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message="Glyph.*missing.*")
            with paper_context():
                fig, ax = paper_figure("single")
                ax.plot([0, 1], [0, 1])
                ax.set_xlabel("频率 $f$/MHz")
                fix_mixed_text(fig)
                fig.canvas.draw()
            label = ax.xaxis.label.get_text()
            self.assertIn(r"\mathrm{MHz}", label)
            self.assertEqual(ax.xaxis.label.get_fontfamily(), ["SimSun"])

    def test_curve_semantic_styles_and_language_labels(self):
        fig = plot_curves.make_plot(self.source, "频率 / MHz", "响应值 / a.u.")
        lines = {line.get_label(): line for line in fig.axes[0].lines}
        self.assertEqual(lines["本文模型"].get_color(), "#559A96")
        self.assertEqual(lines["本文模型"].get_linestyle(), "-")
        self.assertAlmostEqual(lines["本文模型"].get_linewidth(), 0.8)
        self.assertEqual(lines["对比方法 1"].get_color(), "#4A6EB6")
        self.assertEqual(lines["对比方法 1"].get_linestyle(), "-.")
        self.assertEqual(lines["对比方法 1"].get_marker(), "x")
        self.assertAlmostEqual(lines["对比方法 1"].get_markeredgewidth(), 0.6)
        self.assertEqual(lines["对比方法 2"].get_color(), "#E46C20")
        self.assertEqual(lines["对比方法 2"].get_linestyle(), "--")
        self.assertEqual(lines["对比方法 2"].get_marker(), "+")
        self.assertEqual(lines["对比方法 3"].get_color(), "#63499A")
        self.assertEqual(lines["对比方法 3"].get_linestyle(), "-.")
        self.assertEqual(lines["对比方法 3"].get_marker(), "+")
        self.assertEqual(lines["实测"].get_color(), "#262626")
        self.assertAlmostEqual(lines["实测"].get_linewidth(), 1.0)
        self.assertIn(lines["实测"].get_marker(), ("", "None", None))

        english = plot_curves.make_plot(
            self.source, "Frequency / MHz", "Response / a.u.", language="en"
        )
        self.assertEqual(
            [line.get_label() for line in english.axes[0].lines],
            ["Proposed model", "Method 1", "Method 2", "Method 3", "Measured"],
        )

    def test_curve_gaps_and_stable_group_colors(self):
        first = plot_curves.make_plot(self.source, "x", "y", language="en")
        self.assertTrue(np.isnan(first.axes[0].lines[0].get_ydata()[1]))
        colors = {line.get_label(): line.get_color() for line in first.axes[0].lines}
        data = pd.read_csv(self.source)
        data[["x", "实测", "对比方法 3", "本文模型", "对比方法 2", "对比方法 1"]].to_csv(self.source, index=False)
        second = plot_curves.make_plot(self.source, "x", "y", language="en")
        self.assertEqual(colors, {line.get_label(): line.get_color() for line in second.axes[0].lines})

    def test_curve_rejects_invalid_x_and_unregistered_groups(self):
        data = pd.read_csv(self.source)
        data["x"] = [0, 2, 1]
        data.to_csv(self.source, index=False)
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            plot_curves.make_plot(self.source, "x", "y")
        data["x"] = [0, 1, 2]
        data.rename(columns={"本文模型": "Unregistered"}).to_csv(self.source, index=False)
        with self.assertRaisesRegex(ValueError, "Register group"):
            plot_curves.make_plot(self.source, "x", "y")

    def test_bar_means_sem_zero_baseline_and_categorical_grid_off(self):
        source = self.root / "bars.csv"
        pd.DataFrame({
            "category": ["A"] * 4,
            "group": ["对照 Control"] * 2 + ["处理 Treatment"] * 2,
            "value": [1, 3, 5, 7],
        }).to_csv(source, index=False)
        fig = plot_bars.make_plot(source, "组别 Group", "响应 Response")
        ax = fig.axes[0]
        bars = [item for item in ax.containers if isinstance(item, BarContainer)]
        self.assertEqual([item.patches[0].get_height() for item in bars], [2, 6])
        errors = [item for item in ax.containers if isinstance(item, ErrorbarContainer)]
        np.testing.assert_allclose(errors[0].lines[2][0].get_segments()[0][:, 1], [1, 3])
        self.assertEqual(ax.get_ylim()[0], 0)
        self.assertEqual(len(ax.get_yticks(minor=True)), 0)
        self.assertEqual(len(ax.collections[-1].get_offsets()), 2)
        self.assertFalse(any(line.get_visible() for line in ax.get_xgridlines()))
        self.assertTrue(any(line.get_visible() for line in ax.get_ygridlines()))
        self.assertTrue(ax.legend_.get_frame().get_visible())

        english = plot_bars.make_plot(
            source, "Group", "Response", language="en"
        )
        self.assertEqual(
            [text.get_text() for text in english.axes[0].legend_.get_texts()],
            ["Control", "Treatment"],
        )

    def test_bar_rejects_missing_or_insufficient_replicates(self):
        source = self.root / "bad-bars.csv"
        for values in ([1], [1, np.nan]):
            pd.DataFrame({
                "category": ["A"] * len(values),
                "group": ["对照 Control"] * len(values),
                "value": values,
            }).to_csv(source, index=False)
            with self.assertRaises(ValueError):
                plot_bars.make_plot(source, "x", "y")

    def test_all_zero_bars_keep_zero_baseline_without_singular_limits(self):
        source = self.root / "zero-bars.csv"
        pd.DataFrame({
            "category": ["A", "A"],
            "group": ["对照 Control"] * 2,
            "value": [0, 0],
        }).to_csv(source, index=False)
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message="Attempting to set identical.*")
            fig = plot_bars.make_plot(source, "x", "y")
        self.assertEqual(fig.axes[0].get_ylim()[0], 0)
        self.assertGreater(fig.axes[0].get_ylim()[1], 0)

    def test_export_cannot_replace_source_or_report(self):
        fig = plot_curves.make_plot(self.source, "x", "y")
        protected = self.root / "raw.json"
        protected.write_text("original")
        with self.assertRaisesRegex(ValueError, "replace the source"):
            export_figure(fig, self.root / "raw", protected)
        self.assertEqual(protected.read_text(), "original")

        protected_png = self.root / "raw.png"
        protected_png.write_bytes(b"original-png")
        with self.assertRaisesRegex(ValueError, "replace the source"):
            export_figure(fig, self.root / "raw", protected_png)
        self.assertEqual(protected_png.read_bytes(), b"original-png")

    def test_context_restores_external_settings(self):
        original = matplotlib.rcParams["font.family"].copy()
        with paper_context():
            self.assertEqual(
                matplotlib.rcParams["font.family"],
                ["Times New Roman", "SimSun", "STIXGeneral"],
            )
            self.assertEqual(matplotlib.rcParams["font.size"], 7.5)
            self.assertTrue(matplotlib.rcParams["axes.grid"])
            self.assertTrue(matplotlib.rcParams["xtick.top"])
            self.assertTrue(matplotlib.rcParams["ytick.right"])
            self.assertTrue(matplotlib.rcParams["legend.frameon"])
        self.assertEqual(matplotlib.rcParams["font.family"], original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
