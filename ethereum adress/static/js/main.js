document.addEventListener('DOMContentLoaded', function() {
    const addressInput = document.getElementById('eth-address');
    const checkButton = document.getElementById('check-button');
    const loadingSection = document.getElementById('loading');
    const resultSection = document.getElementById('result-section');
    const predictionElement = document.getElementById('prediction');
    const probabilityFill = document.getElementById('probability-fill');
    const probabilityText = document.getElementById('probability-text');
    const featuresList = document.getElementById('features-list');
    const errorMessage = document.getElementById('error-message');
    
    let shapChart = null;
    
    // Add event listener to the check button
    checkButton.addEventListener('click', checkAddress);
    
    // Also check when Enter key is pressed in the input field
    addressInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            checkAddress();
        }
    });
    
    function checkAddress() {
        const address = addressInput.value.trim();
        
        // Basic validation
        if (!address) {
            showError('Please enter an Ethereum address');
            return;
        }
        
        if (!address.startsWith('0x') || address.length !== 42) {
            showError('Invalid Ethereum address format. It should start with 0x and be 42 characters long.');
            return;
        }
        
        // Hide previous results and errors
        resultSection.classList.add('hidden');
        errorMessage.classList.add('hidden');
        
        // Show loading indicator
        loadingSection.classList.remove('hidden');
        
        // Make API request
        fetch('/api/check_address', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ address: address }),
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(data => {
                    throw new Error(data.error || 'Network response was not ok');
                });
            }
            return response.json();
        })
        .then(data => {
            // Hide loading indicator
            loadingSection.classList.add('hidden');
            
            // Display results
            displayResults(data);
        })
        .catch(error => {
            // Hide loading indicator
            loadingSection.classList.add('hidden');
            
            // Show error message
            showError(error.message || 'An error occurred while checking the address');
        });
    }
    
    function displayResults(data) {
        // Set prediction text and class
        predictionElement.textContent = data.prediction;
        predictionElement.className = data.prediction === 'Clean' ? 'prediction-clean' : 'prediction-poisoned';
        
        // Set probability bar
        const probability = data.probability * 100;
        probabilityFill.style.width = `${probability}%`;
        probabilityText.textContent = `${probability.toFixed(2)}%`;
        
        // Display features
        featuresList.innerHTML = '';
        for (const [key, value] of Object.entries(data.features)) {
            const featureItem = document.createElement('div');
            featureItem.className = 'feature-item';
            
            const featureName = document.createElement('div');
            featureName.className = 'feature-name';
            featureName.textContent = formatFeatureName(key);
            
            const featureValue = document.createElement('div');
            featureValue.className = 'feature-value';
            featureValue.textContent = formatFeatureValue(key, value);
            
            featureItem.appendChild(featureName);
            featureItem.appendChild(featureValue);
            featuresList.appendChild(featureItem);
        }
        
        // Display SHAP values if available
        if (data.feature_importance && Object.keys(data.feature_importance).length > 0) {
            displayShapValues(data.feature_importance);
        }
        
        // Show result section
        resultSection.classList.remove('hidden');
    }
    
    function displayShapValues(featureImportance) {
        const ctx = document.getElementById('shap-chart').getContext('2d');
        
        // Sort features by absolute importance
        const sortedFeatures = Object.entries(featureImportance)
            .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
        
        const labels = sortedFeatures.map(([key]) => formatFeatureName(key));
        const values = sortedFeatures.map(([_, value]) => value);
        
        // Determine colors based on positive/negative values
        const colors = values.map(value => 
            value >= 0 ? 'rgba(231, 76, 60, 0.7)' : 'rgba(39, 174, 96, 0.7)'
        );
        
        // Destroy previous chart if it exists
        if (shapChart) {
            shapChart.destroy();
        }
        
        // Create new chart
        shapChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Feature Impact',
                    data: values,
                    backgroundColor: colors,
                    borderColor: colors.map(color => color.replace('0.7', '1')),
                    borderWidth: 1
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const value = context.raw;
                                return `Impact: ${value.toFixed(4)} (${value >= 0 ? 'increases' : 'decreases'} poisoning probability)`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'SHAP Value (Impact on Prediction)'
                        }
                    }
                }
            }
        });
    }
    
    function formatFeatureName(key) {
        // Convert snake_case to Title Case with spaces
        return key
            .split('_')
            .map(word => word.charAt(0).toUpperCase() + word.slice(1))
            .join(' ');
    }
    
    function formatFeatureValue(key, value) {
        // Format values based on feature type
        if (key.includes('ratio')) {
            return (value * 100).toFixed(2) + '%';
        } else if (key.includes('time_diff')) {
            return value.toFixed(2) + ' days';
        } else {
            return value.toString();
        }
    }
    
    function showError(message) {
        errorMessage.textContent = message;
        errorMessage.classList.remove('hidden');
    }
});