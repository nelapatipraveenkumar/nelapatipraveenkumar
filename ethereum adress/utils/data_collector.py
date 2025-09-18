import os
import requests
import pandas as pd
from datetime import datetime, timedelta
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY')
ETHERSCAN_API_URL = 'https://api.etherscan.io/api'

class EthereumDataCollector:
    def __init__(self):      
        self.api_key = ETHERSCAN_API_KEY
        self.known_scam_addresses = self._load_known_scams()
        
    def _load_known_scams(self):
        """Load known scam addresses from various sources"""
        # TODO: Implement loading from:
        # 1. CryptoScamDB
        # 2. Exchange blacklists
        # 3. Community-maintained lists
        return set()
    
    def _make_api_request(self, params):
        """Make API request with rate limiting"""
        try:
            response = requests.get(ETHERSCAN_API_URL, params=params)
            response.raise_for_status()
            # Rate limit: max 5 calls per second
            time.sleep(0.2)
            return response.json()
        except Exception as e:
            print(f"API request failed: {e}")
            return None

    def get_transaction_history(self, address, startblock=0):
        """Get normal transactions for an address"""
        params = {
            'module': 'account',
            'action': 'txlist',
            'address': address,
            'startblock': startblock,
            'endblock': 99999999,
            'sort': 'asc',
            'apikey': self.api_key
        }
        return self._make_api_request(params)

    def get_token_transfers(self, address, startblock=0):
        """Get ERC20 token transfers for an address"""
        params = {
            'module': 'account',
            'action': 'tokentx',
            'address': address,
            'startblock': startblock,
            'endblock': 99999999,
            'sort': 'asc',
            'apikey': self.api_key
        }
        return self._make_api_request(params)

    def get_internal_transactions(self, address, startblock=0):
        """Get internal transactions for an address"""
        params = {
            'module': 'account',
            'action': 'txlistinternal',
            'address': address,
            'startblock': startblock,
            'endblock': 99999999,
            'sort': 'asc',
            'apikey': self.api_key
        }
        return self._make_api_request(params)

    def extract_features(self, address):
        """Extract comprehensive feature set from address data"""
        features = {}
        unique_receivers = set()
        unique_senders = set()
        
        # Get all types of transactions
        txs = self.get_transaction_history(address)
        token_txs = self.get_token_transfers(address)
        internal_txs = self.get_internal_transactions(address)
        
        if not all([txs, token_txs, internal_txs]):
            return None
            
        # Basic transaction features
        tx_list = txs.get('result', [])
        features['total_transactions'] = len(tx_list)
        
        if features['total_transactions'] > 0:
            # Time-based features
            timestamps = [int(tx['timeStamp']) for tx in tx_list]
            features['account_age_days'] = (max(timestamps) - min(timestamps)) / (24 * 3600)
            
            if len(timestamps) > 1:
                time_diffs = [timestamps[i+1] - timestamps[i] for i in range(len(timestamps)-1)]
                features['avg_time_between_txs'] = sum(time_diffs) / len(time_diffs)
                features['min_time_between_txs'] = min(time_diffs)
                features['max_time_between_txs'] = max(time_diffs)
            else:
                features['avg_time_between_txs'] = 0
                features['min_time_between_txs'] = 0
                features['max_time_between_txs'] = 0
            
            # Value-based features
            values = [float(tx['value']) / 1e18 for tx in tx_list]  # Convert to ETH
            features['total_eth_sent'] = sum(values)
            features['avg_eth_per_tx'] = features['total_eth_sent'] / len(values)
            features['zero_value_tx_ratio'] = sum(1 for v in values if v == 0) / len(values)
            
            # Counterparty features
            unique_receivers = set(tx['to'].lower() for tx in tx_list if 'to' in tx)
            unique_senders = set(tx['from'].lower() for tx in tx_list if 'from' in tx)
            features['unique_receivers'] = len(unique_receivers)
            features['unique_senders'] = len(unique_senders)
            
            # Gas features
            gas_prices = [int(tx['gasPrice']) for tx in tx_list if 'gasPrice' in tx]
            if gas_prices:
                features['avg_gas_price'] = sum(gas_prices) / len(gas_prices)
                features['max_gas_price'] = max(gas_prices)
            else:
                features['avg_gas_price'] = 0
                features['max_gas_price'] = 0
        else:
            # Initialize features with default values when no transactions exist
            features.update({
                'account_age_days': 0,
                'avg_time_between_txs': 0,
                'min_time_between_txs': 0,
                'max_time_between_txs': 0,
                'total_eth_sent': 0,
                'avg_eth_per_tx': 0,
                'zero_value_tx_ratio': 0,
                'unique_receivers': 0,
                'unique_senders': 0,
                'avg_gas_price': 0,
                'max_gas_price': 0
            })
            
        # Token transaction features
        token_list = token_txs.get('result', [])
        features['total_token_transfers'] = len(token_list)
        
        if features['total_token_transfers'] > 0:
            unique_tokens = set(tx['tokenSymbol'] for tx in token_list if 'tokenSymbol' in tx)
            features['unique_tokens'] = len(unique_tokens)
            
            # Token value distribution
            token_values = [float(tx['value']) / (10 ** int(tx['tokenDecimal'])) 
                          for tx in token_list 
                          if 'value' in tx and 'tokenDecimal' in tx and tx['tokenDecimal']]
            if token_values:
                features['avg_token_value'] = sum(token_values) / len(token_values)
                features['max_token_value'] = max(token_values)
            else:
                features['avg_token_value'] = 0
                features['max_token_value'] = 0
        else:
            features.update({
                'unique_tokens': 0,
                'avg_token_value': 0,
                'max_token_value': 0
            })
        
        # Internal transaction features
        internal_list = internal_txs.get('result', [])
        features['total_internal_txs'] = len(internal_list)
        
        # Scam proximity features
        all_counterparties = unique_receivers.union(unique_senders)
        features['known_scam_interactions'] = len(all_counterparties.intersection(self.known_scam_addresses))
        
        return features

    def collect_training_data(self, addresses, labels=None):
        """Collect training data for a list of addresses"""
        data = []
        for i, address in enumerate(addresses):
            print(f"Processing address {i+1}/{len(addresses)}: {address}")
            features = self.extract_features(address)
            if features:
                if labels is not None:
                    features['is_poisoned'] = labels[i]
                data.append(features)
        
        return pd.DataFrame(data) 