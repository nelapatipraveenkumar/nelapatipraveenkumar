from utils.data_collector import EthereumDataCollector

def main():
    # Initialize the data collector
    collector = EthereumDataCollector()
    
    # Ethereum Foundation's address
    test_address = "0xde0B295669a9FD93d5F28D9Ec85E40f4cb697BAe"
    
    print("Extracting features for the Ethereum Foundation address...")
    features = collector.extract_features(test_address)
    
    if features:
        print("\nFeatures extracted successfully!")
        print("\nSummary of features:")
        for key, value in features.items():
            print(f"{key}: {value}")
    else:
        print("Failed to extract features. Please check your API key and internet connection.")

if __name__ == "__main__":
    main() 