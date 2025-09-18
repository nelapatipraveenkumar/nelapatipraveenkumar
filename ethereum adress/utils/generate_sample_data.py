import pandas as pd
import numpy as np
import pickle
import xgboost as xgb
import shap
import os

def generate_sample_data():
    """
    Generate sample data and a pre-trained model for testing
    """
    # Create directory if it doesn't exist
    os.makedirs('models', exist_ok=True)
    os.makedirs('data', exist_ok=True)
    
    # Generate synthetic features
    np.random.seed(42)
    n_samples = 1000
    
    data = {
        'num_transactions': np.random.randint(1, 500, n_samples),
        'time_diff_days': np.random.uniform(0, 365, n_samples),
        'num_unique_senders': np.random.randint(1, 100, n_samples),
        'num_unique_receivers': np.random.randint(1, 100, n_samples),
        'total_erc20_received': np.random.randint(0, 50, n_samples),
        'zero_eth_transfers': np.random.randint(0, 100, n_samples),
        'contract_interactions': np.random.randint(0, 30, n_samples),
        'zero_eth_ratio': np.random.uniform(0, 1, n_samples),
        'sender_receiver_ratio': np.random.uniform(0, 10, n_samples)
    }
    
    # Create DataFrame
    df = pd.DataFrame(data)
    
    # Generate synthetic labels (poisoned or clean)
    # Higher zero_eth_ratio and more ERC20 tokens tend to indicate poisoning
    poisoning_score = (
        df['zero_eth_ratio'] * 0.4 + 
        (df['total_erc20_received'] / 50) * 0.3 + 
        (df['contract_interactions'] / 30) * 0.3
    )
    df['is_poisoned'] = (poisoning_score > 0.6).astype(int)
    
    # Save sample data
    df.to_csv('data/sample_addresses.csv', index=False)
    
    # Generate sample addresses
    addresses = []
    for i in range(n_samples):
        addr = '0x' + ''.join(np.random.choice(list('0123456789abcdef'), 40))
        addresses.append(addr)
    
    df['address'] = addresses
    
    # Train a simple XGBoost model
    X = df.drop(['is_poisoned', 'address'], axis=1)
    y = df['is_poisoned']
    
    model = xgb.XGBClassifier(n_estimators=100, max_depth=3)
    model.fit(X, y)
    
    # Save the model
    with open('models/xgboost_model.pkl', 'wb') as f:
        pickle.dump(model, f)
    
    # Create SHAP explainer
    explainer = shap.TreeExplainer(model)
    
    # Save the explainer
    with open('models/shap_explainer.pkl', 'wb') as f:
        pickle.dump(explainer, f)
    
    print("Sample data and model generated successfully!")
    
    # Create a sample of addresses for testing
    sample_df = df.sample(10)
    sample_df[['address', 'is_poisoned']].to_csv('data/test_addresses.csv', index=False)
    
    return df

if __name__ == "__main__":
    generate_sample_data()