# Low-Cost PM2.5 Sensor Calibration

An evaluation of low-cost PurpleAir PM2.5 measurements against U.S. Environmental Protection Agency (EPA) reference monitors, focusing on calibration accuracy, generalization to unseen sites, and performance under wildfire-smoke conditions.

## Research Question

**Can including relative humidity improve the calibration accuracy of low-cost PurpleAir PM2.5 measurements at previously unseen monitoring sites?**

This project evaluates whether adding relative humidity to a simple linear calibration model improves agreement with EPA reference-monitor measurements. A separate analysis evaluates six existing adjustment configurations using hourly wildfire-smoke data. This secondary analysis provides context on adjustment performance under smoke conditions but does not directly validate the humidity-aware model developed in this project.

## Project Overview

The analysis uses two datasets:

- **Dataset A — 24-hour collocation:** Used to develop and evaluate calibration models against EPA reference-monitor measurements. Model performance is tested on monitoring sites excluded from training.
- **Dataset B — hourly wildfire smoke:** Used to compare six existing adjustment configurations under two withholding approaches. The supplied adjustment outputs are evaluated against raw PurpleAir measurements; new models are not independently trained for this dataset.

The project emphasizes out-of-sample performance, site-level consistency, measurement error, and the limitations of generalizing calibration results across locations and environmental conditions.

## Key Findings

### Dataset A: 24-Hour Collocation Calibration

The final evaluation uses 2,901 matched observations from 11 monitoring sites held out entirely from model development.

| Approach | Holdout MAE |
|---|---:|
| Raw PurpleAir CF=ATM | 5.34 µg/m³ |
| Simple linear calibration | 1.83 µg/m³ |
| Humidity-aware calibration | **1.56 µg/m³** |

The humidity-aware model reduced MAE by **0.27 µg/m³** compared with simple linear calibration. The 95% site-bootstrap confidence interval for this improvement was **0.10–0.52 µg/m³**.

The humidity-aware model achieved lower MAE at 10 of the 11 held-out sites. OK1 was the exception, and the available investigation did not establish a definitive explanation.

The results indicate that including relative humidity improved overall holdout performance in this evaluation, but the improvement was not uniform across every site.

![Holdout MAE comparison between simple and humidity-aware calibration](reports/figures/dataset_a_executive_mae_comparison.png)

### Dataset B: Hourly Wildfire-Smoke Adjustment Evaluation

The hourly dataset contains existing adjustment outputs for six configurations (A–F), evaluated using LOBD and LOSO withholding approaches.

Key findings:

- All six adjustment configurations reduced pooled MAE compared with raw PurpleAir measurements.
- Configuration D achieved the lowest pooled MAE under both withholding approaches.
- Configuration E achieved the lowest pooled RMSE under both withholding approaches.
- No single configuration performed best across every sensor and evaluation metric.
- Performance varied across sensors and between pooled and sensor-level comparisons.

These results demonstrate that selecting an adjustment configuration based on one overall metric alone may overlook differences in sensor-level performance.

## Methodology

### Dataset A: Model Development and Evaluation

- Reference-monitor PM2.5 measurements are used as the prediction target.
- Raw PurpleAir CF=ATM measurements are selected as the primary baseline following exploratory analysis.
- Two calibration approaches are compared:
  - Simple linear calibration using CF=ATM.
  - Humidity-aware multiple linear regression using CF=ATM and relative humidity.
- Data are divided using a site-grouped train/holdout split to prevent observations from the same site appearing in both sets.
- Model fitting and preprocessing are performed using training data only.
- Generalization is evaluated on 11 previously unseen sites.
- Five-fold grouped cross-validation and site-level diagnostics provide additional evaluation.

### Dataset B: Adjustment Evaluation

- Six supplied adjustment configurations (A–F) are compared against raw PurpleAir measurements.
- Results are evaluated under LOBD and LOSO withholding approaches.
- Comparisons use matched underlying observations.
- Pooled performance and sensor-level consistency are examined separately.
- Evaluation includes MAE, RMSE, bias, and performance across reference PM2.5 concentration ranges.

**Important distinction:** Dataset A involves independently trained calibration models. Dataset B evaluates existing adjustment outputs and does not independently retrain those configurations.

## Data Sources

The project uses publicly available EPA datasets. Original archives are downloaded locally using the project's data preparation script. Raw archives, extracted datasets, and generated intermediate data are excluded from GitHub.

| Dataset | Purpose | Original source |
|---|---|---|
| EPA 24-hour PurpleAir collocation | Dataset A: calibration development and evaluation | [Original ZIP archive](https://pasteur.epa.gov/uploads/10.23719/1522388/Data_DevelopmentUSPAcorrection_210408.zip) |
| EPA hourly wildfire-smoke PurpleAir dataset | Dataset B: supplied adjustment evaluation | [Original ZIP archive](https://pasteur.epa.gov/uploads/10.23719/1528138/Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip) |
| EPA AQS monitor listing | Supporting reference-monitor identification | [AQS monitor archive](https://aqs.epa.gov/aqsweb/airdata/aqs_monitors.zip) |
| EPA daily PM2.5 measurements, 2018 | Supporting AQS comparisons | [2018 archive](https://aqs.epa.gov/aqsweb/airdata/daily_88101_2018.zip) |
| EPA daily PM2.5 measurements, 2019 | Supporting AQS comparisons | [2019 archive](https://aqs.epa.gov/aqsweb/airdata/daily_88101_2019.zip) |
| EPA daily PM2.5 measurements, 2020 | Supporting AQS comparisons | [2020 archive](https://aqs.epa.gov/aqsweb/airdata/daily_88101_2020.zip) |

## Repository Structure

```text
low-cost-pm25-calibration/
│
├── notebooks/
│   ├── 01_data_profile.ipynb
│   ├── 02_analytical_decisions.ipynb
│   ├── 03_exploratory_data_analysis.ipynb
│   └── 04_calibration_modeling.ipynb
│
├── reports/
│   └── figures/
│       └── dataset_a_executive_mae_comparison.png
│
├── src/
│   └── download_data.py
│
├── .gitignore
├── requirements.txt
└── README.md
```

The `data/` directory is generated locally during setup and is intentionally excluded from version control. It contains original source archives, extracted datasets, and processed intermediate files.

## Installation and Reproducibility

### 1. Clone the repository

```bash
git clone https://github.com/rawalnidhi/low-cost-pm25-calibration.git
cd low-cost-pm25-calibration
```

### 2. Create a virtual environment

Python 3.12.2 was used for the project.

**macOS / Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Install the pinned package versions listed in `requirements.txt`.

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Download and prepare the datasets

From the repository root, run:

```bash
python src/download_data.py
```

The script downloads and validates the required EPA archives and prepares the local data directories.

It:

- Downloads the complete 24-hour collocation and hourly wildfire-smoke archives.
- Extracts their contents into separate dataset directories.
- Downloads and extracts the EPA AQS monitor listing.
- Downloads the 2018, 2019, and 2020 daily PM2.5 archives.
- Validates downloaded ZIP files and reuses valid existing downloads when possible.

The resulting data structure is:

```text
data/
└── raw/
    ├── downloads/
    │   ├── Data_DevelopmentUSPAcorrection_210408.zip
    │   ├── Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip
    │   └── aqs_monitors.zip
    │
    ├── 24hr_collocation/
    │   └── Full24hrdataset.csv
    │
    ├── hourly_smoke/
    │   └── Finaldataset_correcteddatasetwholding_10_26_22.csv
    │
    ├── aqs_monitors.csv
    ├── daily_88101_2018.zip
    ├── daily_88101_2019.zip
    └── daily_88101_2020.zip
```

The two PurpleAir directories also contain the other files included in their original archives. The annual AQS daily files remain as ZIP archives because Notebook 2 reads the CSV files directly from within them.

### 5. Run the notebooks

Launch JupyterLab from the repository root:

```bash
jupyter lab
```

Run the notebooks sequentially:

| Notebook | Purpose |
|---|---|
| `01_data_profile.ipynb` | Profiles the source datasets, structure, and data quality. |
| `02_analytical_decisions.ipynb` | Documents analytical questions, data-handling decisions, and supporting EPA AQS checks. |
| `03_exploratory_data_analysis.ipynb` | Performs exploratory analysis of the collocation and wildfire-smoke datasets. |
| `04_calibration_modeling.ipynb` | Develops and evaluates Dataset A calibration models and evaluates Dataset B adjustment configurations. |

Run the notebooks in order to preserve the intended analytical workflow. The notebooks locate the project root by searching for the `data/raw/` directory, so retain the repository's directory structure.

## Evaluation Metrics

The primary evaluation metric is **Mean Absolute Error (MAE)**, expressed in µg/m³. Lower MAE indicates that predictions are, on average, closer to reference-monitor measurements.

Additional evaluation includes:

- **Root Mean Squared Error (RMSE):** Gives greater weight to larger prediction errors.
- **Bias:** Examines systematic overestimation or underestimation.
- **Site-level performance:** Assesses whether improvements are consistent across monitoring locations.
- **Concentration-range analysis:** Examines performance at different reference PM2.5 levels.
- **Bootstrap confidence intervals:** Quantify uncertainty in the observed holdout improvement.

## Limitations

- Dataset A's final holdout contains 11 sites. The results should not be assumed to represent every PurpleAir deployment or geographic setting.
- The humidity-aware model did not outperform simple calibration at every held-out site. The reason for the OK1 result remains unresolved.
- Dataset B evaluates previously supplied adjustment configurations; it is not an independent retraining or external validation of the Dataset A humidity-aware model.
- Performance on the available datasets does not establish performance across all future wildfire-smoke events, locations, sensor ages, or environmental conditions.
- Improved agreement with a reference monitor indicates improved measurement accuracy; it does not indicate a reduction in ambient air pollution.

## Acknowledgments

This project uses publicly available data from the U.S. Environmental Protection Agency (EPA) and PurpleAir-related research datasets hosted by EPA.

Please refer to the original data providers' documentation and applicable terms when using or redistributing the source data.
