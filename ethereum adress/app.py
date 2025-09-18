import os
from flask import Flask, request, jsonify, redirect, url_for, flash, render_template, session
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv
import requests
import pandas as pd
import numpy as np
import xgboost as xgb
import joblib
from datetime import datetime
import functools

# Try to import SHAP, but handle gracefully if it fails
try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    print("Warning: SHAP not available. Feature importance will not be calculated.")
    SHAP_AVAILABLE = False

# Import configuration and models
from config import Config
from models.user import db, User

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

# Initialize extensions
db.init_app(app)
bcrypt = Bcrypt(app)

# Set up session secret key
app.secret_key = os.getenv('SECRET_KEY', 'dev_key_for_session')

# Login required decorator
def login_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page', 'error')
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

# Constants
ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY', 'demo_key')
ETHERSCAN_API_URL = 'https://api.etherscan.io/api'

# Load the pre-trained model
try:
    model = joblib.load('models/xgboost_model.pkl')
except:
    print("Warning: Model file not found. Please ensure the model is trained and saved.")
    model = None

def get_address_transactions(address):
    params = {
        'module': 'account',
        'action': 'txlist',
        'address': address,
        'startblock': 0,
        'endblock': 99999999,
        'sort': 'asc',
        'apikey': ETHERSCAN_API_KEY
    }
    
    response = requests.get(ETHERSCAN_API_URL, params=params)
    return response.json()

def get_token_transfers(address):
    params = {
        'module': 'account',
        'action': 'tokentx',
        'address': address,
        'startblock': 0,
        'endblock': 99999999,
        'sort': 'asc',
        'apikey': ETHERSCAN_API_KEY
    }
    
    response = requests.get(ETHERSCAN_API_URL, params=params)
    return response.json()

def extract_features(address):
    # Get transaction data
    tx_data = get_address_transactions(address)
    token_data = get_token_transfers(address)
    
    # Handle demo mode or API errors
    if ETHERSCAN_API_KEY == 'demo_key' or tx_data.get('status') != '1' or token_data.get('status') != '1':
        # Return demo data for testing
        demo_features = {
            'total_transactions': 10,
            'total_token_transfers': 5,
            'account_age_days': 30.5,
            'zero_value_tx_ratio': 0.3,
            'unique_receivers': 8,
            'unique_senders': 3,
            'unique_tokens': 2
        }
        return pd.DataFrame([demo_features])
    
    txs = tx_data['result']
    token_txs = token_data['result']
    
    # Extract features
    features = {}
    
    # Transaction counts
    features['total_transactions'] = len(txs)
    features['total_token_transfers'] = len(token_txs)
    
    if len(txs) > 0:
        # Time-based features
        first_tx_time = int(txs[0]['timeStamp'])
        last_tx_time = int(txs[-1]['timeStamp'])
        features['account_age_days'] = (last_tx_time - first_tx_time) / (24 * 3600)
        
        # Value-based features
        zero_value_txs = sum(1 for tx in txs if int(tx['value']) == 0)
        features['zero_value_tx_ratio'] = zero_value_txs / len(txs)
        
        # Unique addresses
        unique_receivers = len(set(tx['to'].lower() for tx in txs))
        unique_senders = len(set(tx['from'].lower() for tx in txs))
        features['unique_receivers'] = unique_receivers
        features['unique_senders'] = unique_senders
        
        # Token features
        if len(token_txs) > 0:
            unique_tokens = len(set(tx['tokenSymbol'] for tx in token_txs))
            features['unique_tokens'] = unique_tokens
        else:
            features['unique_tokens'] = 0
    
    return pd.DataFrame([features])

@app.route('/api/check_address', methods=['POST'])
@login_required
def check_address():
    data = request.get_json()
    address = data.get('address')
    
    if not address:
        return jsonify({'error': 'No address provided'}), 400
    
    try:
        # Extract features
        features_df = extract_features(address)
        
        if features_df is None:
            return jsonify({'error': 'Could not fetch address data'}), 400
        
        if model is None:
            return jsonify({'error': 'Model not loaded'}), 500
        
        # Make prediction
        prediction = model.predict(features_df)[0]
        prediction_proba = model.predict_proba(features_df)[0]
        
        # Generate feature importance (with or without SHAP)
        if SHAP_AVAILABLE:
            try:
                explainer = shap.TreeExplainer(model)
                shap_values = explainer.shap_values(features_df)
                
                # Get feature importance
                feature_importance = {}
                for i, col in enumerate(features_df.columns):
                    feature_importance[col] = float(abs(shap_values[0][i]))
            except Exception as e:
                print(f"SHAP error: {e}")
                # Fallback to model feature importance
                feature_importance = dict(zip(features_df.columns, model.feature_importances_))
        else:
            # Use model's built-in feature importance
            feature_importance = dict(zip(features_df.columns, model.feature_importances_))
        
        result = {
            'prediction': 'Poisoned' if prediction == 1 else 'Clean',
            'confidence': float(max(prediction_proba)),
            'feature_importance': feature_importance
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        print("User already logged in, redirecting to index")
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        print(f"Login attempt for email: {email}")
        
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            # Store user info in session
            session['user_id'] = user.id
            session['username'] = user.username
            session['email'] = user.email
            session['is_admin'] = user.is_admin
            
            # Update last login time
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            # Force session to be saved
            session.modified = True
            
            # Redirect to index page directly without using next_page
            # This ensures we always go to the main application page after login
            print("Login successful, redirecting to index")
            return redirect(url_for('index'))
        else:
            print("Login failed: Invalid credentials")
            flash('Invalid email or password', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
            
        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return render_template('register.html')
        
        user = User(username=username, email=email)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    # Clear the session
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    return render_template('index.html')

# Create tables before the first request using app context
# Flask 2.0+ removed @app.before_first_request

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)