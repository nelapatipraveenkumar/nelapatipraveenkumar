import requests
import pandas as pd
import json
from pathlib import Path

class DataSourceCollector:
    def __init__(self):
        self.data_dir = Path('data')
        self.data_dir.mkdir(exist_ok=True)
        
    def fetch_cryptoscamdb(self):
        """Fetch scam addresses from CryptoScamDB"""
        try:
            response = requests.get('https://api.cryptoscamdb.org/v1/addresses')
            if response.status_code == 200:
                data = response.json()
                addresses = []
                for addr in data.get('result', []):
                    if addr.startswith('0x'):  # Only Ethereum addresses
                        addresses.append({
                            'address': addr.lower(),
                            'source': 'cryptoscamdb',
                            'is_poisoned': 1
                        })
                return addresses
        except Exception as e:
            print(f"Error fetching from CryptoScamDB: {e}")
        return []

    def fetch_etherscan_verified_contracts(self, api_key):
        """Fetch verified contract addresses from Etherscan as clean addresses"""
        url = "https://api.etherscan.io/api"
        params = {
            'module': 'contract',
            'action': 'listverifiedcontracts',
            'page': 1,
            'offset': 100,
            'apikey': api_key
        }
        
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                addresses = []
                for contract in data.get('result', []):
                    addresses.append({
                        'address': contract['ContractAddress'].lower(),
                        'source': 'etherscan_verified',
                        'is_poisoned': 0
                    })
                return addresses
        except Exception as e:
            print(f"Error fetching from Etherscan: {e}")
        return []

    def fetch_mew_blacklist(self):
        """Fetch MyEtherWallet's blacklist"""
        try:
            response = requests.get('https://raw.githubusercontent.com/MyEtherWallet/ethereum-lists/master/src/addresses/addresses-darklist.json')
            if response.status_code == 200:
                data = response.json()
                addresses = []
                for entry in data:
                    addresses.append({
                        'address': entry['address'].lower(),
                        'source': 'mew_blacklist',
                        'is_poisoned': 1
                    })
                return addresses
        except Exception as e:
            print(f"Error fetching MEW blacklist: {e}")
        return []

    def collect_all_sources(self, etherscan_api_key):
        """Collect addresses from all sources"""
        all_addresses = []
        
        # Collect scam addresses
        all_addresses.extend(self.fetch_cryptoscamdb())
        all_addresses.extend(self.fetch_mew_blacklist())
        
        # Collect clean addresses
        all_addresses.extend(self.fetch_etherscan_verified_contracts(etherscan_api_key))
        
        # Save to CSV
        df = pd.DataFrame(all_addresses)
        df.drop_duplicates(subset=['address'], inplace=True)
        df.to_csv(self.data_dir / 'training_addresses.csv', index=False)
        
        return df 