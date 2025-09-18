# Ethereum Address Poisoning Detector

## Overview
This application uses machine learning to detect potential address poisoning attacks in Ethereum transactions. It analyzes transaction patterns and provides predictions with explanations using SHAP values.

## Features
- Ethereum address validation and analysis
- XGBoost model for poisoning detection
- Feature importance visualization with SHAP
- User authentication system
- Responsive UI built with React

## Authentication System
The application now includes a complete authentication system with the following features:
- User registration with email and password
- Secure password hashing with bcrypt
- Login/logout functionality
- Protected routes requiring authentication
- User session management

## Setup and Installation

1. Clone the repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Set up environment variables in a `.env` file:
   ```
   ETHERSCAN_API_KEY=your_api_key_here
   SECRET_KEY=your_secret_key_here
   ```
4. Run the application:
   ```
   python app.py
   ```

## Usage
1. Register a new account or login with existing credentials
2. Enter an Ethereum address in the input field
3. Click "Check Address" to analyze the address
4. View the prediction results and feature importance