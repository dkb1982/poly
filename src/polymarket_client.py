"""
Polymarket API Client Wrapper
Handles all interactions with Polymarket CLOB (Central Limit Order Book) API
"""

import logging
import time
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import requests
import json
from web3 import Web3
from eth_account import Account
from eth_account.messages import encode_defunct


logger = logging.getLogger(__name__)


class PolymarketClient:
    """Wrapper for Polymarket CLOB API operations"""

    def __init__(self, api_url: str, private_key: str, wallet_address: str,
                 chain_id: int = 137, usdc_address: str = None):
        """
        Initialize Polymarket API client

        Args:
            api_url: Polymarket CLOB API URL
            private_key: Private key for wallet
            wallet_address: Wallet address
            chain_id: Chain ID (137 for Polygon mainnet)
            usdc_address: USDC contract address on Polygon
        """
        self.api_url = api_url.rstrip('/')
        self.private_key = private_key
        self.wallet_address = wallet_address
        self.chain_id = chain_id
        self.usdc_address = usdc_address or "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"

        # Initialize Web3 account for signing
        if private_key and private_key != "PLACEHOLDER":
            self.account = Account.from_key(private_key)
        else:
            self.account = None

        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json'
        })

        self.connected = False

    def connect(self) -> bool:
        """
        Test connection to Polymarket API

        Returns:
            True if connection successful
        """
        try:
            # Test API by fetching server time
            response = self.session.get(f"{self.api_url}/time")
            if response.status_code == 200:
                self.connected = True
                logger.info("Successfully connected to Polymarket API")
                return True
            else:
                logger.error(f"Failed to connect to Polymarket: {response.status_code}")
                self.connected = False
                return False
        except Exception as e:
            logger.error(f"Failed to connect to Polymarket: {e}")
            self.connected = False
            return False

    def get_markets(self, active_only: bool = True) -> List[Dict]:
        """
        Get all available markets from Polymarket

        Args:
            active_only: Only return active markets

        Returns:
            List of market dictionaries
        """
        try:
            # Polymarket markets endpoint
            url = f"{self.api_url}/markets"
            params = {}
            if active_only:
                params['active'] = 'true'

            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            markets = response.json()
            logger.info(f"Found {len(markets)} markets on Polymarket")

            # Parse and filter for sports markets
            sports_markets = []
            for market in markets:
                parsed = self._parse_market(market)
                if parsed and self._is_sports_market(parsed):
                    sports_markets.append(parsed)

            logger.info(f"Found {len(sports_markets)} sports markets on Polymarket")
            return sports_markets

        except Exception as e:
            logger.error(f"Error fetching Polymarket markets: {e}")
            return []

    def get_market_orderbook(self, token_id: str) -> Dict:
        """
        Get orderbook for a specific market token

        Args:
            token_id: Token ID for the market outcome

        Returns:
            Orderbook data with bids and asks
        """
        try:
            url = f"{self.api_url}/book"
            params = {'token_id': token_id}

            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()

            orderbook = response.json()
            return self._parse_orderbook(orderbook)

        except Exception as e:
            logger.error(f"Error fetching orderbook for {token_id}: {e}")
            return {'bids': [], 'asks': []}

    def get_market_prices(self, market_id: str) -> Dict[str, Dict]:
        """
        Get current prices for a market (YES and NO tokens)

        Args:
            market_id: Market ID

        Returns:
            Dictionary with YES and NO token prices
        """
        try:
            # First get market details to find token IDs
            url = f"{self.api_url}/markets/{market_id}"
            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            market = response.json()

            prices = {}
            # Get orderbook for each outcome token
            for token in market.get('tokens', []):
                token_id = token.get('token_id')
                outcome = token.get('outcome', 'UNKNOWN')

                orderbook = self.get_market_orderbook(token_id)

                # Get best bid/ask
                best_bid = orderbook['bids'][0] if orderbook['bids'] else None
                best_ask = orderbook['asks'][0] if orderbook['asks'] else None

                prices[outcome] = {
                    'token_id': token_id,
                    'best_bid': best_bid,
                    'best_ask': best_ask,
                    'orderbook': orderbook
                }

            return prices

        except Exception as e:
            logger.error(f"Error fetching market prices for {market_id}: {e}")
            return {}

    def get_no_price(self, market_id: str) -> Tuple[float, float]:
        """
        Get best NO price and available liquidity

        Args:
            market_id: Market ID

        Returns:
            Tuple of (no_price, available_liquidity)
        """
        prices = self.get_market_prices(market_id)

        no_data = prices.get('NO', {})
        best_ask = no_data.get('best_ask')

        if best_ask:
            # NO price is the ask price (we're buying NO)
            price = float(best_ask['price'])
            size = float(best_ask['size'])
            return price, size

        return 0.0, 0.0

    def place_buy_order(self, token_id: str, side: str, price: float,
                        size: float) -> Optional[str]:
        """
        Place a buy order for a token

        Args:
            token_id: Token ID to buy
            side: 'BUY' or 'SELL'
            price: Price per token (0-1)
            size: Number of tokens to buy

        Returns:
            Order ID if successful, None otherwise
        """
        if not self.account:
            logger.error("No account configured for trading")
            return None

        try:
            # Create order payload
            order = {
                'token_id': token_id,
                'side': side,
                'price': str(price),
                'size': str(size),
                'timestamp': int(time.time() * 1000),
                'maker': self.wallet_address
            }

            # Sign the order
            signature = self._sign_order(order)
            order['signature'] = signature

            # Submit order
            url = f"{self.api_url}/order"
            response = self.session.post(url, json=order, timeout=10)
            response.raise_for_status()

            result = response.json()
            order_id = result.get('order_id')

            logger.info(f"Placed {side} order: {order_id} for token {token_id}")
            return order_id

        except Exception as e:
            logger.error(f"Error placing order: {e}")
            return None

    def buy_no_shares(self, market_id: str, price: float, size: float) -> Optional[str]:
        """
        Buy NO shares for a market

        Args:
            market_id: Market ID
            price: Price per NO share (0-1)
            size: Number of shares to buy

        Returns:
            Order ID if successful
        """
        # Get NO token ID
        prices = self.get_market_prices(market_id)
        no_token_id = prices.get('NO', {}).get('token_id')

        if not no_token_id:
            logger.error(f"Could not find NO token for market {market_id}")
            return None

        return self.place_buy_order(no_token_id, 'BUY', price, size)

    def _parse_market(self, market: Dict) -> Optional[Dict]:
        """Parse market data into simplified format"""
        try:
            return {
                'market_id': market.get('id'),
                'question': market.get('question', ''),
                'description': market.get('description', ''),
                'end_date': market.get('end_date_iso'),
                'category': market.get('category', ''),
                'tags': market.get('tags', []),
                'tokens': market.get('tokens', []),
                'active': market.get('active', False),
                'closed': market.get('closed', False),
                'volume': float(market.get('volume', 0)),
                'liquidity': float(market.get('liquidity', 0))
            }
        except Exception as e:
            logger.error(f"Error parsing market: {e}")
            return None

    def _parse_orderbook(self, orderbook: Dict) -> Dict:
        """Parse orderbook data"""
        try:
            bids = []
            asks = []

            for bid in orderbook.get('bids', []):
                bids.append({
                    'price': float(bid.get('price', 0)),
                    'size': float(bid.get('size', 0))
                })

            for ask in orderbook.get('asks', []):
                asks.append({
                    'price': float(ask.get('price', 0)),
                    'size': float(ask.get('size', 0))
                })

            # Sort bids descending, asks ascending
            bids.sort(key=lambda x: x['price'], reverse=True)
            asks.sort(key=lambda x: x['price'])

            return {
                'bids': bids,
                'asks': asks
            }
        except Exception as e:
            logger.error(f"Error parsing orderbook: {e}")
            return {'bids': [], 'asks': []}

    def _is_sports_market(self, market: Dict) -> bool:
        """Check if market is sports-related"""
        category = market.get('category', '').lower()
        question = market.get('question', '').lower()
        tags = [tag.lower() for tag in market.get('tags', [])]

        sports_keywords = [
            'football', 'soccer', 'premier league', 'champions league',
            'la liga', 'bundesliga', 'serie a', 'match', 'win', 'score'
        ]

        # Check category
        if 'sports' in category or 'football' in category or 'soccer' in category:
            return True

        # Check tags
        for tag in tags:
            if any(keyword in tag for keyword in sports_keywords):
                return True

        # Check question
        if any(keyword in question for keyword in sports_keywords):
            return True

        return False

    def _sign_order(self, order: Dict) -> str:
        """
        Sign an order with the account private key

        Args:
            order: Order dictionary to sign

        Returns:
            Signature string
        """
        if not self.account:
            raise Exception("No account configured for signing")

        # Create message to sign (order hash)
        message = json.dumps(order, sort_keys=True)
        message_hash = encode_defunct(text=message)

        # Sign message
        signed_message = self.account.sign_message(message_hash)

        return signed_message.signature.hex()

    def disconnect(self):
        """Disconnect from Polymarket API"""
        self.session.close()
        self.connected = False
        logger.info("Disconnected from Polymarket API")
