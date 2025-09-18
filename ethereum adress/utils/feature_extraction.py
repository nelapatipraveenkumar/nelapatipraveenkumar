import pandas as pd
from datetime import datetime

def extract_features(address, transactions, token_transfers, contract_interactions):
    """
    Extract features from Ethereum blockchain data for the given address
    """
    features = {}
    
    # Number of transactions
    features['num_transactions'] = len(transactions)
    
    # Time difference between first and last transaction
    if len(transactions) >= 2:
        first_tx_time = int(transactions[0]['timeStamp'])
        last_tx_time = int(transactions[-1]['timeStamp'])
        time_diff_seconds = last_tx_time - first_tx_time
        features['time_diff_days'] = time_diff_seconds / (60 * 60 * 24)  # Convert to days
    else:
        features['time_diff_days'] = 0
    
    # Number of unique sending and receiving addresses
    sending_addresses = set()
    receiving_addresses = set()
    
    for tx in transactions:
        if tx['from'].lower() == address.lower():
            receiving_addresses.add(tx['to'].lower())
        else:
            sending_addresses.add(tx['from'].lower())
    
    features['num_unique_senders'] = len(sending_addresses)
    features['num_unique_receivers'] = len(receiving_addresses)
    
    # Total ERC20 tokens received
    erc20_received = 0
    for tx in token_transfers:
        if tx['to'].lower() == address.lower():
            erc20_received += 1
    
    features['total_erc20_received'] = erc20_received
    
    # 0 ETH transfers count
    zero_eth_transfers = 0
    for tx in transactions:
        if float(tx['value']) == 0:
            zero_eth_transfers += 1
    
    features['zero_eth_transfers'] = zero_eth_transfers
    
    # Additional features that might be useful
    features['contract_interactions'] = len(contract_interactions)
    
    # Calculate ratio features
    if features['num_transactions'] > 0:
        features['zero_eth_ratio'] = features['zero_eth_transfers'] / features['num_transactions']
    else:
        features['zero_eth_ratio'] = 0
    
    if features['num_unique_receivers'] > 0:
        features['sender_receiver_ratio'] = features['num_unique_senders'] / features['num_unique_receivers']
    else:
        features['sender_receiver_ratio'] = 0
    
    return features