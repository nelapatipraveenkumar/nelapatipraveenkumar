import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

ETHERSCAN_API_KEY = os.getenv('ETHERSCAN_API_KEY')
ETHERSCAN_API_URL = 'https://api.etherscan.io/api'

def get_transaction_history(address):
    """
    Fetch normal transactions for an Ethereum address
    """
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
    data = response.json()
    
    if data['status'] == '1':
        return data['result']
    else:
        return []

def get_token_transfers(address):
    """
    Fetch ERC20 token transfers for an Ethereum address
    """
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
    data = response.json()
    
    if data['status'] == '1':
        return data['result']
    else:
        return []

def get_contract_interactions(address):
    """
    Fetch internal transactions (contract interactions) for an Ethereum address
    """
    params = {
        'module': 'account',
        'action': 'txlistinternal',
        'address': address,
        'startblock': 0,
        'endblock': 99999999,
        'sort': 'asc',
        'apikey': ETHERSCAN_API_KEY
    }
    
    response = requests.get(ETHERSCAN_API_URL, params=params)
    data = response.json()
    
    if data['status'] == '1':
        return data['result']
    else:
        return []