from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import pandas as pd
import joblib
import os
import numpy as np

# ---------------------------------------------------------------------------
# Domain bounds for numeric features (based on realistic maritime ranges).
# Inputs outside these ranges are clipped before reaching the model.
# ---------------------------------------------------------------------------
FEATURE_BOUNDS = {
    'engine_power_kw':    (1_000,  80_000),
    'sfoc':               (140,    220),
    'cargo_load_pct':     (0,      100),
    'avg_speed_knots':    (1,      30),
    'distance_nm':        (1,      20_000),
    'wave_height_m':      (0,      15),
    'wind_speed_mps':     (0,      35),
    'current_speed_mps':  (0,      5),
}

REQUIRED_FIELDS = list(FEATURE_BOUNDS.keys()) + ['ship_type']
VALID_SHIP_TYPES = {'Bulk Carrier', 'Container', 'Tanker'}


def validate_and_clip(data: dict):
    """Validate incoming request data and clip numeric fields to domain bounds.

    Returns (cleaned_data, error_message). If error_message is not None the
    request should be rejected before touching the model.
    """
    # 1. Required-field presence check
    missing = [f for f in REQUIRED_FIELDS if f not in data or data[f] is None or data[f] == '']
    if missing:
        return None, f"Missing required fields: {', '.join(missing)}"

    # 2. Numeric validation for all non-categorical fields
    cleaned = {}
    for field in FEATURE_BOUNDS:
        try:
            value = float(data[field])
        except (TypeError, ValueError):
            return None, f"Field '{field}' must be a valid number."
        lo, hi = FEATURE_BOUNDS[field]
        cleaned[field] = float(np.clip(value, lo, hi))

    # 3. Ship-type validation
    ship_type = str(data.get('ship_type', '')).strip()
    if ship_type not in VALID_SHIP_TYPES:
        return None, f"Invalid ship_type '{ship_type}'. Must be one of: {', '.join(sorted(VALID_SHIP_TYPES))}"
    cleaned['ship_type'] = ship_type

    # 4. Monsoon season (optional boolean flag)
    try:
        cleaned['monsoon_season'] = int(bool(int(data.get('monsoon_season', 0))))
    except (TypeError, ValueError):
        return None, "Field 'monsoon_season' must be 0 or 1."

    return cleaned, None

# Load the trained model and feature columns
model_path = os.path.join(os.path.dirname(__file__), "fuel_model.pkl")
model = joblib.load(model_path)
features_path = os.path.join(os.path.dirname(__file__), "model_features.pkl")
model_features = joblib.load(features_path)

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/predict_fuel', methods=['POST'])
def predict_fuel():
    try:
        data = request.json

        if not data:
            return jsonify({"error": "Request body is empty or not valid JSON."}), 400

        # --- Preprocessing: validate inputs and clip to domain bounds ---
        cleaned, err = validate_and_clip(data)
        if err:
            return jsonify({"error": err}), 400

        # Prepare input dictionary with default 0s
        input_data = {feature: 0 for feature in model_features}

        # Map validated + clipped values to model features
        input_data['engine_power_kw']   = cleaned['engine_power_kw']
        input_data['sfoc']              = cleaned['sfoc']
        input_data['cargo_load_pct']    = cleaned['cargo_load_pct']
        input_data['avg_speed_knots']   = cleaned['avg_speed_knots']
        input_data['distance_nm']       = cleaned['distance_nm']
        input_data['wave_height_m']     = cleaned['wave_height_m']
        input_data['wind_speed_mps']    = cleaned['wind_speed_mps']
        input_data['current_speed_mps'] = cleaned['current_speed_mps']
        input_data['monsoon_season']    = cleaned['monsoon_season']

        # Handle ship_type one-hot encoding (unchanged logic)
        ship_type_feature = f"ship_type_{cleaned['ship_type']}"
        if ship_type_feature in input_data:
            input_data[ship_type_feature] = 1

        # Create DataFrame with ordered features
        input_df = pd.DataFrame([input_data])

        # Predict using the model (output is log-transformed tons)
        prediction_log = model.predict(input_df)[0]
        # Inverse transform: exp(x) - 1
        prediction_tons = np.expm1(prediction_log)

        return jsonify({"predicted_fuel_tons": round(prediction_tons, 2)})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)
