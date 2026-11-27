# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Coursework for EE6423 (random signals / estimation) built around a 5-channel PIR (passive infrared) motion-sensor array. There is no build system, test suite or linter. The pieces are:

- `M0/EE6423_M0_MoTaBaiToan.tex`: the one-page problem statement (milestone M0). It follows Appendix A of `Documents/ee6423_project_brief 1.pdf` and must stay on **one page**. The PDF is committed alongside the source. `M0/EE6423_M0_MoTaBaiToan_Slide.pptx` is a 12-slide version of the same content, built from the M1 deck's template; keep it in sync with the `.tex`.
- `Documents/EE6423_M1_MiniProposal_D203S.pptx`: the M1 mini-proposal deck, kept consistent with M0 (D203S, fs = 100 Hz, 50 Hz mains at Nyquist). Edit it in place with python-pptx so the HUST template, Quicksand font and red/orange styling stay untouched.
- `.claude/skills/pptx-design-system/`: the slide design system (Quicksand fonts, airy layout, SVG Repo icons) plus `scripts/pptx_helpers.py`. Read it before creating or editing any slide.
- `Dataset/`: recordings from the sensor array plus throwaway per-folder plotting scripts. It is a **nested git repo** with its own history (remote `Mungnv212894/AI`, the thesis author's repo). Don't `git add` it from the parent. Treat it as read-only input.
- `Documents/`: reference PDFs/slides. `do an.pdf` (Nguyễn Văn Mùng's thesis) is the source for the circuit and the data-collection protocol (chapter 3).
- `visualize_pir.py`: the real analysis/plotting tool (see below). Output goes to `figures/` (git-ignored).
- `DataFilter/`: the final-project (M4) Python project. One `main.py` (`calibrate`, `evaluate`, `gui`); the two filters live in separate files: `wiener_filter.py` (Vũ Minh Đức, person A) and `kalman_filter.py` (Nguyễn Thái Sơn, person B). Shared code: dataset reading, noise calibration from `id0` segments, Monte Carlo on real idle noise with injected pulses, figures, a matplotlib GUI. Names follow the cpp-oop-convention (verb-first camelCase methods, `k` constants, trailing `_` private members). `python DataFilter/main.py evaluate --out M4/BaoCao/hinh` regenerates every figure and number in `M4/BaoCao/` (LaTeX report, form copied from `ClassProj_PIR/BaoCao`, body must stay 10–15 pages) and `M4/EE6423_M4_Slide.pptx`. `Weiner_Duc/` is Đức's original code, kept untouched for reference.

The `M0` text and all folder names are Vietnamese. Keep new prose in Vietnamese to match.

## Commands

```bash
pip install numpy matplotlib                  # only dependencies
python visualize_pir.py list                  # scenarios and file counts
python visualize_pir.py plot tb/cot3          # one scenario -> figures/tb/cot3.png
python visualize_pir.py plot tb               # every scenario in a group
python visualize_pir.py plot --all            # all 73 scenarios (about 2 minutes)
python visualize_pir.py heatmap [scope]       # mean |deviation| per sensor vs grid cell
cd M0 && latexmk -xelatex EE6423_M0_MoTaBaiToan.tex   # needs Times New Roman and TeX Gyre Termes Math
```

Add `--show` to open matplotlib windows instead of only saving PNGs. On Windows, Python's default console encoding breaks Vietnamese output; the script reconfigures stdout itself.

## Notation (follow the lectures and the project brief, don't invent symbols)

Course material is in `Documents/s01..s05_*_student.pdf` (lectures) and `Documents/ee6423_project_brief 1.pdf`. Every report, slide and explanation must use their symbols. Check them before introducing a new one.

- "The brief" is `Documents/ee6423_project_brief 1.pdf` (the project handout, not a lecture). Where the brief and the lectures differ, follow the brief and say so.
- Measurement model: `z[n] = y[n] + b[n] + c[n] + A cos(ω_hum·n + φ) + v[n]`, with `y[n] = (h∗x)[n]` the circuit output (LTI, lecture 4) and `x[n]` the quantity to estimate (ground truth). The mains term uses the brief's `ω_hum` and `φ` (Appendix B.1, p.14).
- `z[n]` measurement (ADC, LSB; brief p.8). `b[n]` offset/drift. `c[n]` coloured noise, AR(1): `c[n] = α c[n−1] + e[n]` (brief Appendix B.4, p.15), with parameters `α, σ_e², σ_v²`. `v[n]` white measurement noise (brief p.14–15). `w[n]` is the lectures' white noise. `φ ~ U[0, 2π)`, `ω_hum = 2π·50/fs = π`, so the mains term is `A cosφ·(−1)ⁿ`.
- Statistics: `R_z[l]`, `C_z[l]`, `ρ_z[l]`, `S(e^{jω})`; estimates carry a hat (`μ̂`, `σ̂²`, `R̂_z[l]`, `ρ̂_z[l]`); `N_eff = N/κ`, `κ ≈ (1+α)/(1−α)`. Estimate `R̂` by dividing by N, read only `|l| ≤ N/4`, and never sum `ρ̂` over all lags (it sums to 0).
- Lectures 3–5 use `v[n]` for the coloured tacho noise. The brief and this project use `c[n]` (coloured) and `v[n]` (white) because the PIR data has both. Say so when the two differ.

## Hardware (what the data measures)

From `Documents/do an.pdf`, section 3.2. The M0 text is derived from this, so keep the two consistent:

- Sensor D203S (two-element pyroelectric, responds only to changing IR) feeds a two-stage LM358 amplifier/filter. Stage 1 is non-inverting, gain 1+1 MΩ/47 kΩ ≈ 22, band 0.072–15.9 Hz. Stage 2 is inverting, gain −510 kΩ/15 kΩ = −34, band 1.06–31.2 Hz. Total ≈ 748× (57 dB). A 150 kΩ/100 kΩ divider sets the idle level at 0.4·VCC ≈ 1.3 V.
- The final schematic (fig 3.11) and the LTspice figures (3.7, 3.9) label resistors differently, and the thesis text has formula typos. The component values above were checked against the stated cut-off frequencies.
- ESP32 12-bit ADC (GPIO32/33/34/35/39), fs = 100 Hz. At fs = 100 Hz the 50 Hz mains line aliases exactly to Nyquist and its 100 Hz harmonic to DC.
- Array: 1 centre sensor + 4 around it tilted 30°, ceiling height 2.4 m, 3×3 m area.

## Data format

Every `Dataset/**/*.csv` is headerless, 7 columns: epoch ms (10 ms steps), five ADC channels, and an `id` label. File names are `<start_ms> - <end_ms>.csv` (with spaces, so quote paths). The idle level is about 1500 counts, and the thesis treats 1300–1600 as "no motion".

- **Channel order (recovered from the data, not from the thesis):** columns 2–6 are Left, Right, Bottom, Top, Center. The thesis lists labels in a different order. `visualize_pir.py` heatmaps confirm this: each channel peaks in its own half of the grid.
- **`id` is the ground-truth position:** `id0` means the person is outside the area, and `idXY` is a grid cell. The 6×6 grid of fig 3.21 is numbered `X` = 1 m cell 1–9 (row-major in a 3×3 layout) and `Y` = 0.5 m sub-cell 1–4 (TL, TR, BL, BR). The script's `cell_rc()` converts a label to (row, col).
- One file, `Dataset/cheo_2/tu_73_32/1733125367183 - 1733125377793.csv`, is empty and is skipped. About 60 others have one malformed or truncated row, which the loader skips. `cheo_2/tu_73_32/1733125666123 - 1733125677370.csv` has its timestamps rounded to `1.73313E+12` (saved through a spreadsheet), so the loader assumes uniform 100 Hz spacing for it.

## Scenario layout

Each folder is one scenario (about 10 recordings of a person walking a path):

| Group | Subfolders | Path |
|---|---|---|
| `tb` / `bt` | `cot1`..`cot6` (+ `tb/cot1_2`) | down / up one grid column |
| `lr` / `rl` | `hang1`..`hang6` | left→right / right→left along one grid row |
| `cheo` / `cheo_2` | `tu_XY_ZW` | diagonals between cells XY and ZW; `cheo_2` is the same diagonals in the opposite direction |
| `testcase` | `test1`..`test4` | the zig-zag test trajectories of fig 3.23 |

`Dataset/*/*/main.py` and `main10.py` are older per-folder copies of the plotting code with hard-coded file names (about 50 are identical apart from the names), and `tempCodeRunnerFile.py` files are VS Code Code Runner leftovers. Prefer `visualize_pir.py`; don't extend the per-folder scripts.
