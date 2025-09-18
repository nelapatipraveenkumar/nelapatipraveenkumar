import pickle
import numpy as np
import pandas as pd
import shap

def load_model(model_path):
    """
    Load the pre-trained XGBoost model
    """
    try:
        model = pickle.load(open(model_path, 'rb'))
        return model
    except Exception as e:
        print(f"Error loading model: {e}")
        # Return a dummy model for development if the real model isn't available
        import xgboost as xgb
        return xgb.XGBClassifier()

def predict_poisoning(model, features):
    """
    Predict if an address is poisoned using the pre-trained model
    """
    # Convert features to DataFrame with proper column order
    feature_df = pd.DataFrame([features])
    
    # Make prediction
    try:
        probability = model.predict_proba(feature_df)[0, 1]  # Probability of being poisoned
        prediction = "Poisoned" if probability >= 0.5 else "Clean"
        return prediction, float(probability)
    except:
        # If model isn't properly trained, return a dummy prediction
        # In a real application, you'd want to handle this more gracefully
        return "Unknown", 0.5

def get_shap_values(explainer, model, features):
    """
    Get SHAP values for feature importance explanation
    """
    try:
        # Convert features to DataFrame
        feature_df = pd.DataFrame([features])
        
        # Calculate SHAP values
        shap_values = explainer.shap_values(feature_df)
        
        # Create a dictionary of feature importance
        feature_importance = {}
        for i, col in enumerate(feature_df.columns):
            feature_importance[col] = float(shap_values[0][i])
        
        return feature_importance
    except Exception as e:
        print(f"Error calculating SHAP values: {e}")
        return {}