# Create Figure Command

Create the following figure: $ARGUMENTS

## Instructions
1. Read the CLAUDE.md for figure conventions
2. Create or update the appropriate notebook in `code_run/`
3. Load data from `data/`
4. Create the figure using `matplotlib` + `seaborn`
5. Apply publication-quality styling:
   - Font size ≥ 10pt for all text
   - Clear axis labels with units
   - Colorblind-friendly palette (use seaborn "colorblind" or custom)
   - No unnecessary gridlines
   - Tight layout with no clipping
6. Save as PDF (primary) AND PNG (fallback) to `paper/figures/`
7. Use descriptive filenames (e.g., `event_study_plot.pdf`, not `fig1.pdf`)

## Style Defaults
```python
import matplotlib.pyplot as plt
import seaborn as sns
plt.rcParams.update({
    'font.size': 12,
    'axes.labelsize': 12,
    'axes.titlesize': 13,
    'legend.fontsize': 10,
    'figure.figsize': (8, 5),
    'figure.dpi': 300,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.1
})
sns.set_palette("colorblind")
sns.set_style("whitegrid", {'grid.linestyle': '--', 'grid.alpha': 0.3})
```
