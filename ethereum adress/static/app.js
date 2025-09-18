function App() {
    const [address, setAddress] = React.useState('');
    const [loading, setLoading] = React.useState(false);
    const [error, setError] = React.useState('');
    const [result, setResult] = React.useState(null);

    const validateAddress = (addr) => {
        return addr.match(/^0x[a-fA-F0-9]{40}$/);
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setResult(null);

        if (!validateAddress(address)) {
            setError('Invalid Ethereum address format');
            return;
        }

        setLoading(true);
        try {
            const response = await fetch('/api/check_address', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ address }),
            });

            const data = await response.json();
            if (response.ok) {
                setResult(data);
                if (data.feature_importance) {
                    createFeatureImportancePlot(data.feature_importance, data.prediction);
                }
            } else {
                setError(data.error || 'An error occurred');
            }
        } catch (err) {
            setError('Failed to check address');
        } finally {
            setLoading(false);
        }
    };

    const createFeatureImportancePlot = (featureImportance, prediction) => {
        // Sort features by importance
        const sortedFeatures = Object.entries(featureImportance)
            .sort((a, b) => b[1] - a[1])
            .reduce((obj, [key, value]) => {
                obj[key] = value;
                return obj;
            }, {});

        const features = Object.keys(sortedFeatures);
        const values = Object.values(sortedFeatures);
        
        // Format feature names for better readability
        const formattedFeatures = features.map(feature => 
            feature.replace(/_/g, ' ')
                  .split(' ')
                  .map(word => word.charAt(0).toUpperCase() + word.slice(1))
                  .join(' ')
        );

        // Define colors based on prediction
        const barColor = prediction === 'Clean' ? 
            ['rgba(39, 174, 96, 0.8)', 'rgba(39, 174, 96, 0.6)', 'rgba(39, 174, 96, 0.4)'] : 
            ['rgba(231, 76, 60, 0.8)', 'rgba(231, 76, 60, 0.6)', 'rgba(231, 76, 60, 0.4)'];
            
        // Create gradient colors for bars based on importance
        const colorScale = values.map((val, i) => {
            const colorIndex = Math.min(Math.floor(i / (values.length / 3)), 2);
            return barColor[colorIndex];
        });

        const data = [{
            type: 'bar',
            x: values,
            y: formattedFeatures,
            orientation: 'h',
            marker: {
                color: colorScale,
                line: {
                    color: prediction === 'Clean' ? 'rgba(39, 174, 96, 1)' : 'rgba(231, 76, 60, 1)',
                    width: 1
                }
            },
            hovertemplate: '<b>%{y}</b><br>Importance: %{x:.4f}<extra></extra>'
        }];

        const layout = {
            title: {
                text: 'Feature Importance Analysis',
                font: { size: 18, color: '#2c3e50' }
            },
            font: { family: 'Segoe UI, Tahoma, Geneva, Verdana, sans-serif', size: 12 },
            height: 500,
            margin: { l: 220, r: 30, t: 50, b: 50 },
            xaxis: {
                title: 'Importance Score',
                titlefont: { size: 14 },
                showgrid: true,
                gridcolor: 'rgba(0,0,0,0.1)'
            },
            yaxis: {
                title: '',
                titlefont: { size: 14 },
                automargin: true
            },
            plot_bgcolor: 'rgba(255,255,255,0.95)',
            paper_bgcolor: 'rgba(255,255,255,0)',
            annotations: [{
                x: 0,
                y: -0.15,
                xref: 'paper',
                yref: 'paper',
                text: 'Higher values indicate stronger influence on the prediction',
                showarrow: false,
                font: {
                    size: 12,
                    color: '#7f8c8d'
                }
            }]
        };

        const config = {
            responsive: true,
            displayModeBar: true,
            modeBarButtonsToRemove: ['lasso2d', 'select2d'],
            displaylogo: false
        };

        Plotly.newPlot('featureImportancePlot', data, layout, config);
    };

    return (
        <div className="min-h-screen py-12 px-4 sm:px-6 lg:px-8">
            <div className="max-w-md mx-auto bg-white rounded-lg shadow-lg p-6">
                <div className="text-center mb-8">
                    <h2 className="text-3xl font-bold text-gray-900">
                        Ethereum Address Poisoning Detector
                    </h2>
                    <p className="mt-2 text-sm text-gray-600">
                        Check if an Ethereum address shows signs of poisoning
                    </p>
                </div>

                <form onSubmit={handleSubmit} className="space-y-6">
                    <div>
                        <label htmlFor="address" className="block text-sm font-medium text-gray-700">
                            Ethereum Address
                        </label>
                        <input
                            type="text"
                            id="address"
                            value={address}
                            onChange={(e) => setAddress(e.target.value)}
                            placeholder="0x..."
                            className="mt-1 block w-full border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-indigo-500 focus:border-indigo-500"
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className={`w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white ${
                            loading ? 'bg-indigo-400' : 'bg-indigo-600 hover:bg-indigo-700'
                        } focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500`}
                    >
                        {loading ? 'Checking...' : 'Check Address'}
                    </button>
                </form>

                {error && (
                    <div className="mt-4 bg-red-50 border border-red-200 rounded-md p-4">
                        <p className="text-sm text-red-600">{error}</p>
                    </div>
                )}

                {result && (
                    <div className="mt-6 space-y-4">
                        <div className={`p-4 rounded-md ${
                            result.prediction === 'Clean' ? 'bg-green-50' : 'bg-red-50'
                        }`}>
                            <h3 className="text-lg font-medium">
                                Result: {result.prediction}
                            </h3>
                            <p className="mt-1 text-sm">
                                Confidence: {(result.confidence * 100).toFixed(2)}%
                            </p>
                        </div>
                        
                        <div className="mt-6">
                            <h4 className="text-md font-medium mb-2">Feature Analysis</h4>
                            <p className="text-sm text-gray-600 mb-3">
                                This graph shows which features most influenced the prediction
                            </p>
                            <div id="featureImportancePlot" className="mt-4 border border-gray-200 rounded-lg p-2"></div>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

ReactDOM.render(<App />, document.getElementById('root'));