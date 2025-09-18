import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import xgboost as xgb
import joblib
import shap
import os
from pathlib import Path
from dotenv import load_dotenv

from utils.data_collector import EthereumDataCollector
from utils.data_sources import DataSourceCollector

# Load environment variables
load_dotenv()
ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY')
FLASK_ENV = os.getenv('FLASK_ENV')
FLASK_APP = os.getenv('FLASK_APP')

def collect_training_data():
    """Collect and prepare training data from various sources"""
    # Initialize collectors
    data_source = DataSourceCollector()
    eth_collector = EthereumDataCollector()
    
    # Collect addresses
    print("Collecting addresses from various sources...")
    addresses_df = data_source.collect_all_sources(ETHERSCAN_API_KEY)
    
    # Extract features for each address
    print("Extracting features from blockchain data...")
    features_df = eth_collector.collect_training_data(
        addresses_df['address'].tolist(),
        addresses_df['is_poisoned'].tolist()
    )
    
    # Save the complete dataset
    features_df.to_csv('data/training_data.csv', index=False)
    return features_df

def train_model(data=None):
    """Train the XGBoost model on real blockchain data"""
    if data is None:
        # Check if we have cached training data
        if os.path.exists('data/training_data.csv'):
            print("Loading cached training data...")
            data = pd.read_csv('data/training_data.csv')
        else:
            print("Collecting new training data...")
            data = collect_training_data()
    
    # Prepare features and target
    X = data.drop(['is_poisoned'], axis=1, errors='ignore')
    y = data['is_poisoned']
    
    # Split the data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train XGBoost model with more sophisticated parameters
    model = xgb.XGBClassifier(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=6,
        min_child_weight=2,
        gamma=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        objective='binary:logistic',
        random_state=42
    )
    
    # Train the model
    model.fit(
        X_train_scaled, 
        y_train,
        eval_set=[(X_test_scaled, y_test)],
        eval_metric='auc',
        early_stopping_rounds=20,
        verbose=True
    )
    
    # Save model artifacts
    models_dir = Path('models')
    models_dir.mkdir(exist_ok=True)
    
    joblib.dump(model, models_dir / 'xgboost_model.pkl')
    joblib.dump(scaler, models_dir / 'scaler.pkl')
    
    # Create and save SHAP explainer
    explainer = shap.TreeExplainer(model)
    joblib.dump(explainer, models_dir / 'shap_explainer.pkl')
    
    # Print model performance
    train_score = model.score(X_train_scaled, y_train)
    test_score = model.score(X_test_scaled, y_test)
    
    print(f"Train accuracy: {train_score:.4f}")
    print(f"Test accuracy: {test_score:.4f}")
    
    # Save feature names for later use
    feature_names = list(X.columns)
    with open(models_dir / 'feature_names.txt', 'w') as f:
        f.write('\n'.join(feature_names))

if __name__ == "__main__":
    train_model() 