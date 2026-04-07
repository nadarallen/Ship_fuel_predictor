import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error, median_absolute_error, max_error
import joblib
import numpy as np
import warnings

warnings.filterwarnings('ignore')

try:
    augmented_csv = "augmented_fuel_data.csv"
    df = pd.read_csv(augmented_csv)
    X = df.drop("fuel_consumption_tons", axis=1)
    y = df["fuel_consumption_tons"]
    
    X = pd.get_dummies(X, columns=["ship_type"])
    
    model = joblib.load("fuel_model.pkl")
    
    # Use features from the trained model
    if hasattr(model, "feature_names_in_"):
        feature_columns = model.feature_names_in_
    else:
        # Fallback if no feature names are stored
        feature_columns = X.columns
        
    X = X.reindex(columns=feature_columns, fill_value=0)
    
    # Needs 42 random state for the exact test set evaluation
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    y_pred_log = model.predict(X_test)
    predictions = np.expm1(y_pred_log)
    
    mae = mean_absolute_error(y_test, predictions)
    r2 = r2_score(y_test, predictions)
    mape = np.mean(np.abs((y_test - predictions) / y_test)) * 100
    mse = mean_squared_error(y_test, predictions)
    rmse = np.sqrt(mse)
    medae = median_absolute_error(y_test, predictions)
    max_err = max_error(y_test, predictions)
    
    print(f"MAE:{mae}")
    print(f"MAPE:{mape}")
    print(f"R2:{r2}")
    print(f"MSE:{mse}")
    print(f"RMSE:{rmse}")
    print(f"MedAE:{medae}")
    print(f"MaxError:{max_err}")

except Exception as e:
    print(f"Error: {e}")
