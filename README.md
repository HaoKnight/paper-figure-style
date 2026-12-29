# paper-figure-style

用于 Codex 的论文绘图技能，支持曲线、波形和分组柱状图。默认生成中英文两版 600 dpi PNG。

![曲线、波形和分组柱状图示例](preview.png)

## 安装

先安装 Git、Python 3.12 或 3.13，以及宋体（SimSun）和 Times New Roman。以下命令将技能安装到 [Codex 个人技能目录](https://developers.openai.com/codex/skills)。

**macOS / Linux**

```bash
git clone https://github.com/HaoKnight/paper-figure-style.git ~/.agents/skills/paper-figure-style
cd ~/.agents/skills/paper-figure-style
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

**Windows PowerShell**

```powershell
git clone https://github.com/HaoKnight/paper-figure-style.git "$HOME\.agents\skills\paper-figure-style"
cd "$HOME\.agents\skills\paper-figure-style"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 使用

在 Codex 中附上自己的 CSV 或[示例波形数据](examples/demo_waveform.csv)，输入以下指令。若技能列表中找不到它，重启 Codex。

> 用 `$paper-figure-style` 绘制中英文波形图。横轴为时间（s），纵轴为幅值（V）。

曲线和波形的 CSV 首列为 `x`，其余列为系列名。分组柱状图用 `category,group,value`，每行一个独立样本。新系列名在 [GROUP_STYLES](scripts/paper_style.py) 中登记。

[示例数据](examples/) · [绘图规范](SKILL.md)
