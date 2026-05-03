import os
from web3 import Web3
from decouple import config

class BlockchainService:
    def __init__(self):
        self.rpc_url = config('BLOCKCHAIN_RPC_URL', default='https://polygon-rpc.com')
        self.private_key = config('BLOCKCHAIN_PRIVATE_KEY', default='')
        self.contract_address = config('BLOCKCHAIN_CONTRACT_ADDRESS', default='')
        
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))
        self.account = self.w3.eth.account.from_key(self.private_key) if self.private_key else None
        
        # Simple ABI for storeHash
        self.abi = [
            {
                "inputs": [{"internalType": "string", "name": "_fileHash", "type": "string"}],
                "name": "storeHash",
                "outputs": [],
                "stateMutability": "nonpayable",
                "type": "function"
            }
        ]
        
        if self.contract_address:
            self.contract = self.w3.eth.contract(address=self.contract_address, abi=self.abi)
        else:
            self.contract = None

    def store_hash_on_blockchain(self, file_hash):
        """Envoie le hash sur la blockchain et retourne le transaction_hash."""
        if not self.contract or not self.account:
            print("Blockchain service not configured (address or private key missing)")
            return "simulated_tx_" + file_hash[:10]

        try:
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            
            # Build transaction
            txn = self.contract.functions.storeHash(file_hash).build_transaction({
                'chainId': 137, # Polygon Mainnet (or 80001 for Mumbai / 80002 for Amoy)
                'gas': 200000,
                'gasPrice': self.w3.eth.gas_price,
                'nonce': nonce,
            })
            
            # Sign transaction
            signed_txn = self.w3.eth.account.sign_transaction(txn, private_key=self.private_key)
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
            
            return self.w3.to_hex(tx_hash)
        except Exception as e:
            print(f"Error storing hash on blockchain: {e}")
            return f"error_tx_{file_hash[:10]}"
