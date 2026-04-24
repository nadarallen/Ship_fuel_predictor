"""
evaluate_model.py
-----------------
Comprehensive evaluation of the Ship Fuel Predictor model.

Metrics chosen for the maritime fuel-planning domain:
  - Standard regression  : MAE, MedAE, RMSE, CV-RMSE, R2, MAPE
  - Bias / Directional   : Mean Error (negative = under-predict = dangerous)
  - Tolerance Accuracy   : % predictions within +-5 / 10 / 15 / 20 %
  - Worst-case           : P95, P99 absolute error, Max Error
  - Segmented            : per Ship Type  +  per Distance Range
"""

import sys
import warnings
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")


import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error, median_absolute_error,
    mean_squared_error, r2_score, max_error,
)

# ── Domain bounds (same as app.py and train_model.py) ──────────────────────
FEATURE_BOUNDS = {
    "engine_power_kw":   (1_000,  80_000),
    "sfoc":              (140,    220),
    "cargo_load_pct":    (0,      100),
    "avg_speed_knots":   (1,      30),
    "distance_nm":       (1,      20_000),
    "wave_height_m":     (0,      15),
    "wind_speed_mps":    (0,      35),
    "current_speed_mps": (0,      5),
}

# ── Helpers ─────────────────────────────────────────────────────────────────
SEP  = "=" * 62
SEP2 = "-" * 62

def mape_score(y_true, y_pred):
    """Mean Absolute Percentage Error (avoids divide-by-zero)."""
    mask = y_true != 0
    return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100

def within_pct(y_true, y_pred, pct):
    """Fraction of predictions within ±pct% of the true value."""
    rel_err = np.abs((y_true - y_pred) / y_true) * 100
    return (rel_err <= pct).mean() * 100

def section(title):
    print(f"\n{SEP2}")
    print(f"  {title}")
    print(SEP2)


# ── Load & clean data (mirrors train_model.py pipeline) ────────────────────
try:
    df = pd.read_csv("augmented_fuel_data.csv")
except FileNotFoundError:
    raise FileNotFoundError("augmented_fuel_data.csv not found. Run train_model.py first.")

rows_raw = len(df)
df.drop_duplicates(inplace=True)
df.dropna(inplace=True)
df = df[df["fuel_consumption_tons"] > 0]
df = df[df["distance_nm"]           > 0]
df = df[df["avg_speed_knots"]       > 0]
df = df[df["engine_power_kw"]       > 0]
for col, (lo, hi) in FEATURE_BOUNDS.items():
    if col in df.columns:
        df[col] = df[col].clip(lo, hi)
df.reset_index(drop=True, inplace=True)

# Keep a copy of raw columns needed for segmented analysis BEFORE OHE
df_meta = df[["ship_type", "distance_nm", "fuel_consumption_tons"]].copy()

# ── Feature preparation (must match training exactly) ──────────────────────
X_raw = df.drop("fuel_consumption_tons", axis=1)
y_raw = df["fuel_consumption_tons"]          # raw tons for evaluation

X = pd.get_dummies(X_raw, columns=["ship_type"])

model = joblib.load("fuel_model.pkl")

# Align column order to what model was trained on
if hasattr(model, "feature_names_in_"):
    feature_columns = model.feature_names_in_
else:
    feature_columns = joblib.load("model_features.pkl")

X = X.reindex(columns=feature_columns, fill_value=0)

# ── Reproduce exact test split (random_state=42 must match train_model.py) ─
X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
    X, y_raw, df_meta.index, test_size=0.2, random_state=42
)

y_pred_log  = model.predict(X_test)
y_pred      = np.expm1(y_pred_log)          # inverse log-transform  → tons
y_true      = y_test.values
meta_test   = df_meta.loc[idx_test].reset_index(drop=True)

abs_err     = np.abs(y_true - y_pred)
rel_err_pct = np.abs((y_true - y_pred) / y_true) * 100  # per-sample %

# ── Compute all metrics ─────────────────────────────────────────────────────
mae     = mean_absolute_error(y_true, y_pred)
medae   = median_absolute_error(y_true, y_pred)
rmse    = np.sqrt(mean_squared_error(y_true, y_pred))
cv_rmse = (rmse / y_true.mean()) * 100        # normalised RMSE as %
r2      = r2_score(y_true, y_pred)
mape    = mape_score(y_true, y_pred)
me      = np.mean(y_pred - y_true)            # signed bias  (+ over, - under)
max_err = max_error(y_true, y_pred)
p95_err = np.percentile(abs_err, 95)
p99_err = np.percentile(abs_err, 99)

w5   = within_pct(y_true, y_pred, 5)
w10  = within_pct(y_true, y_pred, 10)
w15  = within_pct(y_true, y_pred, 15)
w20  = within_pct(y_true, y_pred, 20)


# ═══════════════════════════════════════════════════════════════════
#  REPORT
# ═══════════════════════════════════════════════════════════════════
print(f"\n{SEP}")
print("  SHIP FUEL PREDICTOR — MODEL EVALUATION REPORT")
print(SEP)

print(f"\n  Dataset   : augmented_fuel_data.csv")
print(f"  Raw rows  : {rows_raw:,}   →   Cleaned rows : {len(df):,}")
print(f"  Test set  : {len(y_test):,} samples (20% hold-out, random_state=42)")
print(f"  Features  : {X.shape[1]}")

# ── Overall performance ─────────────────────────────────────────────────────
section("OVERALL PERFORMANCE")
print(f"  {'MAE  (Mean Absolute Error)':<42} {mae:>10.3f} tons")
print(f"  {'MedAE (Median Absolute Error)':<42} {medae:>10.3f} tons")
print(f"  {'RMSE (Root Mean Squared Error)':<42} {rmse:>10.3f} tons")
print(f"  {'CV-RMSE (RMSE / Mean Actual)':<42} {cv_rmse:>10.2f} %")
print(f"  {'R²   (Coefficient of Determination)':<42} {r2:>10.5f}")
print(f"  {'MAPE (Mean Abs. Percentage Error)':<42} {mape:>10.2f} %")
bias_dir = "over-predicts ▲" if me > 0 else "under-predicts ▼"
print(f"  {'ME   (Mean Error / Bias)':<42} {me:>+10.3f} tons  → {bias_dir}")

# ── Tolerance accuracy ──────────────────────────────────────────────────────
section("TOLERANCE ACCURACY  (% of predictions within ±N% of actual)")
for label, val in [("±5%", w5), ("±10%", w10), ("±15%", w15), ("±20%", w20)]:
    bar = "█" * int(val / 2)
    print(f"  Within {label:>4}  :  {val:>5.1f}%  {bar}")

# ── Worst-case analysis ─────────────────────────────────────────────────────
section("WORST-CASE ANALYSIS  (fuel planning safety margin)")
print(f"  {'95th Percentile Abs Error':<42} {p95_err:>10.3f} tons")
print(f"  {'99th Percentile Abs Error':<42} {p99_err:>10.3f} tons")
print(f"  {'Max Absolute Error':<42} {max_err:>10.3f} tons")
print(f"\n  ⚠  A safety buffer of ≥ {p95_err:.1f} tons covers 95% of trips.")

# ── Per ship type breakdown ─────────────────────────────────────────────────
section("PER SHIP TYPE BREAKDOWN")
header = f"  {'Ship Type':<16} {'Samples':>8} {'MAE (tons)':>12} {'MAPE (%)':>10} {'R²':>9} {'Bias (tons)':>13}"
print(header)
print(f"  {'-'*16} {'-'*8} {'-'*12} {'-'*10} {'-'*9} {'-'*13}")
for stype in sorted(meta_test["ship_type"].unique()):
    mask = meta_test["ship_type"] == stype
    yt  = y_true[mask.values]
    yp  = y_pred[mask.values]
    if len(yt) == 0:
        continue
    s_mae  = mean_absolute_error(yt, yp)
    s_mape = mape_score(yt, yp)
    s_r2   = r2_score(yt, yp)
    s_bias = np.mean(yp - yt)
    print(f"  {stype:<16} {len(yt):>8,} {s_mae:>12.3f} {s_mape:>10.2f} {s_r2:>9.5f} {s_bias:>+13.3f}")

# ── Per distance range breakdown ────────────────────────────────────────────
section("PER DISTANCE RANGE BREAKDOWN")
bins   = [0, 500, 2_000, float("inf")]
labels = ["Short  (<500 NM)", "Medium (500–2000 NM)", "Long   (>2000 NM)"]
dist_vals = meta_test["distance_nm"].values

header2 = f"  {'Range':<24} {'Samples':>8} {'MAE (tons)':>12} {'MAPE (%)':>10} {'Bias (tons)':>13}"
print(header2)
print(f"  {'-'*24} {'-'*8} {'-'*12} {'-'*10} {'-'*13}")
for i, label in enumerate(labels):
    lo, hi = bins[i], bins[i + 1]
    mask = (dist_vals > lo) & (dist_vals <= hi)
    yt = y_true[mask]
    yp = y_pred[mask]
    if len(yt) == 0:
        print(f"  {label:<24} {'—':>8}")
        continue
    d_mae  = mean_absolute_error(yt, yp)
    d_mape = mape_score(yt, yp)
    d_bias = np.mean(yp - yt)
    print(f"  {label:<24} {len(yt):>8,} {d_mae:>12.3f} {d_mape:>10.2f} {d_bias:>+13.3f}")

# ── Footer ──────────────────────────────────────────────────────────────────
print(f"\n{SEP}")
print("  Evaluation complete.")
print(SEP)
