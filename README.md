# Melbourne House Price Prediction

End-to-end project: data cleaning → feature engineering → model training/tuning → Streamlit app + Flask API → Docker.

## Project Structure
```
melb_project/
├── melb_data.csv              # raw dataset
├── train_model.py             # cleaning, feature engineering, scaling, model training + tuning
├── preprocess.py              # shared preprocessing used by app.py and api.py
├── app.py                     # Streamlit web app
├── api.py                     # Flask REST API
├── model/                     # saved pickle artifacts (created by train_model.py)
│   ├── best_model.pkl
│   ├── scaler.pkl
│   ├── feature_columns.pkl
│   ├── needs_scaling.pkl
│   ├── suburb_freq.pkl
│   ├── council_freq.pkl
│   └── model_comparison.csv
├── requirements.txt
├── Dockerfile                 # Flask API container
├── Dockerfile.streamlit       # Streamlit container
└── docker-compose.yml         # runs both together
```

## 1. Train the model
```bash
pip install -r requirements.txt
python train_model.py
```
This cleans the data, engineers features, trains **Linear Regression, Ridge, Random Forest, and XGBoost**,
tunes hyperparameters with `GridSearchCV`, compares R²/MAE/RMSE, and saves the best model (XGBoost, R² ≈ 0.85) to `model/`.

## 2. Run the Streamlit app (localhost)
```bash
streamlit run app.py
```
Open **http://localhost:8501** — fill in property details and get an instant price prediction.

## 3. Run the Flask REST API
```bash
python api.py
```
API available at **http://localhost:5000**. Example request:
```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "Rooms": 3, "Distance": 10.0, "Postcode": 3121,
    "Bedroom2": 3, "Bathroom": 1, "Car": 1,
    "Landsize": 400.0, "BuildingArea": 150.0, "YearBuilt": 1990,
    "Lattitude": -37.80, "Longtitude": 145.00, "Propertycount": 6000,
    "SaleYear": 2017, "SaleMonth": 6,
    "Suburb": "Richmond", "CouncilArea": "Yarra City Council",
    "Type": "h", "Method": "S", "Regionname": "Northern Metropolitan"
  }'
```
Response: `{"predicted_price": 801821.94}`

## 4. Docker (containerization)
Build and run both services:
```bash
docker-compose up --build
```
- Flask API → http://localhost:5000
- Streamlit app → http://localhost:8501

Or individually:
```bash
docker build -f Dockerfile -t melb-api .
docker run -p 5000:5000 melb-api

docker build -f Dockerfile.streamlit -t melb-streamlit .
docker run -p 8501:8501 melb-streamlit
```

## Model Comparison (test set)
| Model | MAE | RMSE | R² |
|---|---|---|---|
| XGBoost | ~141,033 | ~212,935 | **0.846** |
| Random Forest | ~148,491 | ~223,273 | 0.831 |
| Ridge Regression | ~227,375 | ~313,501 | 0.667 |
| Linear Regression | ~227,558 | ~313,620 | 0.666 |

XGBoost was selected as the final deployed model.
