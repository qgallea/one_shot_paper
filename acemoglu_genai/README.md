# Acemoglu Critical Junctures & GenAI — DiD Analysis

## Quick Setup

### 1. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 2. Add your raw data
Place your datasets in `raw_data/`:
- GDP PPP per capita (World Bank WDI or Penn World Table)
- Rule of Law (World Governance Indicators)
- Control variables (trade, human capital, internet, population)

Accepted formats: `.csv`, `.xlsx`, `.xls`

### 3. Add literature PDFs
Place key papers in `literature/`:
- Acemoglu papers on institutions and critical junctures
- DiD methodology papers (Callaway & Sant'Anna, Goodman-Bacon, Roth et al.)

### 4. Start Claude Code
```bash
cd acemoglu-did-project
claude
```

## Using Claude Code

### Recommended Workflow

**Step 1: Plan first** (Shift+Tab to enter plan mode)
```
Review the project roadmap in .planning/roadmap.md and the raw data in raw_data/. 
Create a detailed plan for Phase 1: Data Cleaning.
```

**Step 2: Execute phase by phase**
```
/clean-data GDP PPP per capita from World Bank WDI
/clean-data Rule of Law from World Governance Indicators
/clean-data Control variables (trade openness, human capital, internet penetration)
```

**Step 3: Run analysis**
```
/create-figure Parallel trends plot showing mean log GDP PPP pc by treatment group over time
/run-regression Baseline DiD with country and year FE, no controls
/run-regression Full specification with progressive controls
```

**Step 4: Write the paper**
```
/write-section Introduction
/write-section Data
/write-section Methodology
/write-section Results
```

**Step 5: Track progress**
```
/update-state
```

### Available Slash Commands
| Command | Purpose |
|---------|---------|
| `/clean-data [description]` | Create a data cleaning notebook |
| `/run-regression [specification]` | Run a regression and save results |
| `/create-figure [description]` | Create a publication-quality figure |
| `/write-section [section name]` | Write a paper section in LaTeX |
| `/update-state` | Update project progress tracker |

### Available Skills (auto-loaded)
| Skill | When It's Used |
|-------|---------------|
| `econometrics` | Running regressions, validating DiD assumptions |
| `latex-academic` | Writing any LaTeX content |
| `data-cleaning` | Processing panel data |

### Available Agents (for parallel work)
| Agent | Role |
|-------|------|
| `data-engineer` | Data cleaning & merging specialist |
| `econometrician` | Regression & causal inference specialist |
| `paper-writer` | Academic LaTeX writing specialist |

### Running in Parallel
Open multiple terminals for independent tasks:
```bash
# Terminal 1: Data cleaning
claude  # → /clean-data GDP data

# Terminal 2: Literature review
claude  # → /write-section Literature review
```

### Autonomous Mode (RALF loop)
For batch execution of well-defined tasks:
```bash
claude --dangerously-skip-permissions
# Then: /ralf-loop --max-iterations 10
```

## Project Structure
```
acemoglu-did-project/
├── CLAUDE.md                    # ← Claude Code reads this every session
├── .claude/
│   ├── commands/                # Slash commands
│   │   ├── clean-data.md
│   │   ├── run-regression.md
│   │   ├── create-figure.md
│   │   ├── write-section.md
│   │   └── update-state.md
│   ├── skills/                  # Auto-loaded background knowledge
│   │   ├── econometrics/SKILL.md
│   │   ├── latex-academic/SKILL.md
│   │   └── data-cleaning/SKILL.md
│   ├── agents/                  # Sub-agent personas
│   │   ├── data-engineer.md
│   │   ├── econometrician.md
│   │   └── paper-writer.md
│   └── settings.json            # Hooks (auto quality checks)
├── .planning/
│   ├── roadmap.md               # Full project plan with phases
│   └── state.md                 # Current progress tracker
├── raw_data/                    # YOUR DATA GOES HERE (read-only)
├── data/                        # Cleaned datasets (output of code_build)
├── code_build/                  # Jupyter notebooks for data cleaning
├── code_run/                    # Jupyter notebooks for analysis
├── paper/
│   ├── main.tex                 # Master LaTeX file
│   ├── references.bib           # Bibliography
│   ├── sections/                # Individual .tex sections
│   ├── tables/                  # LaTeX tables (from code_run)
│   └── figures/                 # PDF/PNG figures (from code_run)
├── literature/                  # Reference papers (PDFs)
├── output/                      # Final compiled paper
└── requirements.txt             # Python dependencies
```
