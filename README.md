# 🚢 Ship Fuel Predictor

> **AI-Powered Maritime Fuel Efficiency Estimation**
>
> Accurately predict fuel consumption for various vessel types using advanced machine learning.

![Ship Fuel Predictor UI](static/images/screenshot.png) 

## 👥 Project Context

Built by Allen Nadar with contributions from Gaurav Choithramani and another teammate.

## 🌟 Features

- **Multi-Parameter Analysis**: Considers Distance, Speed, Engine Power, SFOC, Weather (Wind, Current, Waves), and Cargo Load.
- **Physics-Informed AI**: Uses a **Gradient Boosting Regressor** trained on a hybrid of synthetic data and physics-based simulations.
- **Robust for All Ranges**: 
    - Handles long-haul voyages using data-driven patterns.
    - Correctly predicts short-distance trips using **Log-Linear Modeling** (preventing negative or zero predictions).
- **Modern UI**: Dark-themed, glassmorphic design for a premium user experience.

## 🛠️ Tech Stack

- **Frontend**: HTML5, CSS3 (Glassmorphism), JavaScript (Fetch API)
- **Backend**: Python, Flask
- **ML Engine**: Scikit-Learn (Gradient Boosting), Pandas, NumPy

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- pip

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/nadarallen/Ship_fuel_predictor.git
   cd Ship_fuel_predictor
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Application**:
   ```bash
   python app.py
   ```

4. **Open in Browser**:
   Navigate to `http://127.0.0.1:5000`

## 🧠 Model Training

The model is pre-trained and saved as `fuel_model.pkl`. However, if you have new data or want to retrain:

1. Place your data in `synthetic_ship_fuel_indian_ocean.csv`.
2. Run the training script:
   ```bash
   python train_model.py
   ```
   *This script automatically:*
   - Loads the dataset.
   - **Augments** it with 2,000+ synthetic short-trip records to ensure accuracy for short distances.
   - Performs **Grid Search** for hyperparameter optimization.
   - Log-transforms the target target to ensure positive predictions.
   - Saves the best model to `fuel_model.pkl`.

## 📊 Model Evaluation Performance

The `GradientBoostingRegressor` model performs exceptionally well on the test split, achieving a high degree of variance explanation and low margin of error.

| Metric | Value | Description |
|---|---|---|
| **R² Score** | `0.989` | Explains ~98.9% of the variability in fuel consumption, highly accurate. |
| **MAPE** | `5.66%` | Predictions deviate by just 5.66% from actual fuel consumption on average. |
| **MAE** | `53.51` Tons | Average magnitude of absolute error. |
| **MedAE** | `29.56` Tons | Robust against outliers (half of errors are smaller than this). |
| **RMSE** | `87.41` Tons | Accentuates large deviations mapping error distribution. |
| **MSE** | `7640.00` Tons² | The average squared difference between predictions and ground truths. |
| **Max Error** | `821.83` Tons | Largest anomaly error present, usually rare weather exceptions. |

## 📂 Project Structure

- `app.py`: Flask backend server.
- `train_model.py`: Training pipeline (Preprocessing, Augmentation, Training, Saving).
- `static/`: CSS and JavaScript files.
- `templates/`: HTML templates.
- `requirements.txt`: Python dependencies.

## 📄 License

Released under the MIT License. See `LICENSE`.

## 🤝 Contributing

Feel free to fork this project and submit pull requests. For major changes, please open an issue first to discuss what you would like to change.

---
*Built with ❤️ for Maritime Efficiency*
