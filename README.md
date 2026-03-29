# VO2 On-Kinetics Modeling

Modeling VO2 on-kinetics from breath-by-breath exercise test data.

> **Paper:** The Effect of Constant vs. Intermittent High Intensity Aerobic Efforts of Equal Work on Oxygen Uptake Kinetics, Fatigue and Performance in Subsequent Efforts\
> **DOI:** *[TBD]*

---

## Overview

This repository contains the code used to model VO2 on-kinetics from breath-by-breath cardiopulmonary exercise test (CPET) data. It model the oxygen uptake kinetics to three phases.

---

## Model

The VO2 response is modeled as:

**Phase 1 - Cardiopulmonary phase** (0 ≤ t < ignore_cp_phase_sec):

Ignore the cardiopulmonary phase (default 20 seconds).

**Phase 3 - Primary component** (0 ≤ t < TD_slow):

$$\dot{V}O_2(t) = \dot{V}O_{2,\text{baseline}} + A_p \left(1 - e^{-t/\tau_p}\right)$$

**Phase 3 - Slow component** (t ≥ TD_slow):

$$\dot{V}O_2(t) = \dot{V}O_{2,\text{baseline}} + A_p \left(1 - e^{-TD_s/\tau_p}\right) + S_s \cdot (t - TD_s)$$

### Parameters

| Parameter | Symbol | Unit | Description |
|-----------|--------|------|-------------|
| `vo2_baseline_model_ml_min` | VO2_baseline | mL/min | Baseline VO2 (model estimate) |
| `amp_primary_ml_min` | A_p | mL/min | Primary component amplitude |
| `tau_primary_sec` | tau_p | sec | Primary component time constant |
| `slope_slow_ml_minsec` | S_s | mL/min/sec | Slow component slope |
| `time_delay_slow_sec` | TD_s | sec | Onset time of the slow component |

---

## Repository Structure

```
VO2_kinetics_model/
├── main_modeling.py                  # Main script: loads data, fits model, saves results
├── plot_inc_cont_auc_comparison.py   # Paper figure script (requires results from main)
├── requirements.txt
├── environment.yml
├── example_data/
│   ├── subject1/
│   └── subject3/
└── source_code/
    ├── constants.py
    ├── data_handler/                 # Data loading and preprocessing
    ├── data_modeler/                 # Model fitting and reporting
    └── utils/
```

---

## Data Format

Each `.xlsx` file must follow this naming convention:

```
VO2kinetics Subject#<N> <YYYYMMDD> <ProtocolType>#<Rep> BxB_<HHMMSS>.xlsx
```

**Protocol types:** `Base`, `Cont`, `Int`

**Example:**
```
VO2kinetics Subject#1 20231130 Base#1 BxB_20231130090505.xlsx
```

Files for each subject must be placed in a subfolder with `subject` in the name:

```
example_data/
└── subject1/
    ├── VO2kinetics Subject#1 20231130 Base#1 BxB_20231130090505.xlsx
    └── ...
```

---

## Installation

**Option A - pip:**
```bash
pip install -r requirements.txt
```

**Option B - conda:**
```bash
conda env create -f environment.yml
conda activate vo2_kinetics
```

---

## Usage

### Step 1 - Fit the model

Run from the repository root:

```bash
python main_modeling.py
```

This will:
1. Load all subjects from `example_data/`
2. Fit the model to each repetition and to the averaged signal
3. Save results to `results/`:
   - `report_results.csv` - full parameter table
   - `report_results_shortest.csv` / `report_results_longest.csv` - filtered by averaging method
   - Per-subject figure folders with fitted model plots (`.png`)
   - `subjects_int_cont_data.pkl` - serialized model objects (used by Step 2)

### Step 2 - Generate paper figures (optional)

Requires Step 1 to have been run first.

```bash
python plot_inc_cont_auc_comparison.py
```

Saves figures to `results/paper_figures/`.

---

## Expected Output

Running on the two example subjects provided, seen in `results/report_results.csv`.

*(Exact values depend on the individual subject's physiology.)*

---

## Citation

If you use this code, please cite:

```bibtex
@article{[key],
  author  = {Gili Zukerman Richman, Einat Kodesh, Rawan Ibrahim, Ronen Reuveny*, Michael J. Segel*},
  title   = {The Effect of Constant vs. Intermittent High Intensity Aerobic Efforts of Equal Work on Oxygen Uptake Kinetics, Fatigue and Performance in Subsequent Efforts},
  journal = {TBD},
  year    = {TBD},
  doi     = {TBD}
}
```