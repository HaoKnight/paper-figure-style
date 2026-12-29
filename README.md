# 论文绘图操作指南

[绘图规范](SKILL.md) · [示例预览](preview.png) · [共享样式](assets/paper.mplstyle)

在技能目录运行以下命令。使用已有的 `.venv`。换机器时按 [requirements.txt](requirements.txt) 安装依赖，确认宋体、Times New Roman 和 STIXGeneral 可用。`examples/` 下的 CSV 均为模拟数据。

## 从 CSV 出图

曲线和波形共用一个入口。以下命令用同一份波形数据生成中英文图。

```bash
.venv/bin/python scripts/plot_curves.py examples/demo_waveform.csv \
  --xlabel '时间/s' --ylabel '幅值' --language zh --output 输出/波形_中文版

.venv/bin/python scripts/plot_curves.py examples/demo_waveform.csv \
  --xlabel 'Time (s)' --ylabel 'Amplitude' --language en --output 输出/波形_英文版
```

分组柱状图使用独立样本。英文版需同步翻译 CSV 中的分类标签。

```bash
.venv/bin/python scripts/plot_bars.py examples/demo_bars.csv \
  --xlabel '条件' --ylabel '响应值' --language zh --output 输出/分组对比_中文版
```

`--output` 填文件名主体，无需扩展名。默认单栏，双栏用 `--size double`。需要矢量图时指定 `--formats png pdf svg`。随图生成的 JSON 记录数据和样式的 SHA-256、绘图参数及依赖版本。

## 自定义图形

将 `scripts/` 加入 Python 模块搜索路径。下例用 [paper_style.py](scripts/paper_style.py) 创建对数横轴。

```python
from paper_style import log_ticks, paper_context, paper_figure

with paper_context():
    fig, ax = paper_figure()
    ax.plot([0.5, 1, 2, 5, 10], [1, 2, 3, 4, 5])
    ax.set_xscale("log")
    log_ticks(ax, [0.5, 1, 2, 5, 10], axis="x", lim=(0.5, 10))
```

- 字体、刻度、网格和线宽在 `assets/paper.mplstyle` 设置。线性轴默认关闭次刻度。单独开启时，从 `matplotlib.ticker` 导入 `AutoMinorLocator` 并调用 `ax.xaxis.set_minor_locator(AutoMinorLocator())`。
- `GROUP_STYLES` 管理系列名、配色、线型和双语图例。画布尺寸见 `SIZES_MM`，图例位置见 `LEGEND`。同一模型的深、中、浅青绿见 `PALETTE["proposed_tones"]`。
- 检查样式用 `.venv/bin/python scripts/check_template.py`。刷新内置示例和总览用 `.venv/bin/python scripts/demo.py`，该命令会覆盖 `demo-output/` 内的示例和 `preview.png`。
