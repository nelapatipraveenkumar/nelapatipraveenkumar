import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import os
from pathlib import Path

# Set style for a professional look
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_context("talk")

# Load the model and feature names
model_path = Path('models/xgboost_model.pkl')
feature_names_path = Path('models/feature_names.txt')

# Check if model exists
if not model_path.exists():
    print(f"Error: Model file not found at {model_path}")
    exit(1)

# Load the model
model = joblib.load(model_path)

# Get feature names
if feature_names_path.exists():
    with open(feature_names_path, 'r') as f:
        feature_names = [line.strip() for line in f.readlines()]
else:
    # If feature names file doesn't exist, try to get them from the model
    try:
        feature_names = model.feature_names_in_
    except AttributeError:
        print("Warning: Could not find feature names. Using generic feature names.")
        feature_names = [f"Feature {i}" for i in range(len(model.feature_importances_))]

# Get feature importances
feature_importances = model.feature_importances_

# Create a DataFrame for easier manipulation
fi_df = pd.DataFrame({
    'Feature': feature_names,
    'Importance': feature_importances
})

# Sort by importance in descending order
fi_df = fi_df.sort_values('Importance', ascending=False)

# Convert to percentages
fi_df['Importance_Pct'] = fi_df['Importance'] / fi_df['Importance'].sum() * 100

# Create the visualization
plt.figure(figsize=(12, 10))

# Create a color gradient based on importance
colors = plt.cm.viridis(np.linspace(0.1, 0.9, len(fi_df)))

# Create the horizontal bar chart
bars = plt.barh(fi_df['Feature'], fi_df['Importance_Pct'], color=colors)

# Add percentage labels on each bar
for i, bar in enumerate(bars):
    width = bar.get_width()
    plt.text(width + 0.5, bar.get_y() + bar.get_height()/2, 
             f'{width:.1f}%', 
             ha='left', va='center', fontweight='bold')

# Add title and labels with professional formatting
plt.title('Feature Importance Analysis', fontsize=18, fontweight='bold', pad=20)
plt.xlabel('Importance (%)', fontsize=14, fontweight='bold')
plt.ylabel('Features', fontsize=14, fontweight='bold')

# Set x-axis to percentage scale (0-100%)
plt.xlim(0, max(fi_df['Importance_Pct']) * 1.15)  # Add some padding for the labels
plt.xticks(np.arange(0, 101, 10))

# Adjust layout and add grid for readability
plt.grid(axis='x', linestyle='--', alpha=0.7)
plt.tight_layout()

# Save the figure
output_dir = Path('static')
output_dir.mkdir(exist_ok=True)
output_path = output_dir / 'feature_importance.png'
plt.savefig(output_path, dpi=300, bbox_inches='tight')

print(f"Feature importance visualization saved to {output_path}")

# Show the plot
plt.show()