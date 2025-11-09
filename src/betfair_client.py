"""
Betfair API Client Wrapper
Handles all interactions with Betfair Exchange API using betfairlightweight
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import betfairlightweight
from betfairlightweight import APIClient
from betfairlightweight.filters import (
    market_filter,
    price_projection,
    streaming_market_filter
)
from betfairlightweight.resources import MarketBook, MarketCatalogue


logger = logging.getLogger(__name__)


class BetfairClient:
    """Wrapper for Betfair API operations"""

    def __init__(self, username: str, password: str, app_key: str,
                 cert_file: Optional[str] = None, sandbox: bool = True,
                 commission_rate: float = 0.02):
        """
        Initialize Betfair API client

        Args:
            username: Betfair username
            password: Betfair password
            app_key: Betfair application key
            cert_file: Path to certificate file (for cert auth)
            sandbox: Use sandbox environment
            commission_rate: Commission rate (default 2%)
        """
        self.username = username
        self.app_key = app_key
        self.commission_rate = commission_rate
        self.sandbox = sandbox

        # Initialize API client
        self.client: APIClient = betfairlightweight.APIClient(
            username=username,
            password=password,
            app_key=app_key,
            certs=cert_file,
            locale=None
        )

        self.connected = False

    def connect(self) -> bool:
        """
        Connect to Betfair API

        Returns:
            True if connection successful
        """
        try:
            self.client.login()
            self.connected = True
            logger.info("Successfully connected to Betfair API")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Betfair: {e}")
            self.connected = False
            return False

    def disconnect(self):
        """Disconnect from Betfair API"""
        try:
            if self.connected:
                self.client.logout()
                self.connected = False
                logger.info("Disconnected from Betfair API")
        except Exception as e:
            logger.error(f"Error disconnecting from Betfair: {e}")

    def get_football_markets(self, hours_ahead: int = 48) -> List[Dict]:
        """
        Get all active football markets

        Args:
            hours_ahead: Look for markets starting within this many hours

        Returns:
            List of market dictionaries with relevant info
        """
        if not self.connected:
            logger.error("Not connected to Betfair API")
            return []

        try:
            # Define time range
            time_from = datetime.utcnow()
            time_to = time_from + timedelta(hours=hours_ahead)

            # Create market filter for football
            filter = market_filter(
                event_type_ids=['1'],  # 1 = Soccer/Football
                market_type_codes=['MATCH_ODDS'],  # Win/Draw/Win markets
                market_start_time={
                    'from': time_from.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    'to': time_to.strftime('%Y-%m-%dT%H:%M:%SZ')
                }
            )

            # Get market catalogues
            market_catalogues = self.client.betting.list_market_catalogue(
                filter=filter,
                market_projection=[
                    'COMPETITION',
                    'EVENT',
                    'EVENT_TYPE',
                    'MARKET_START_TIME',
                    'MARKET_DESCRIPTION',
                    'RUNNER_DESCRIPTION'
                ],
                max_results=200,
                sort='FIRST_TO_START'
            )

            markets = []
            for catalogue in market_catalogues:
                market_info = self._parse_market_catalogue(catalogue)
                if market_info:
                    markets.append(market_info)

            logger.info(f"Found {len(markets)} football markets on Betfair")
            return markets

        except Exception as e:
            logger.error(f"Error fetching football markets: {e}")
            return []

    def get_market_prices(self, market_ids: List[str]) -> Dict[str, Dict]:
        """
        Get current prices for markets

        Args:
            market_ids: List of market IDs to get prices for

        Returns:
            Dictionary mapping market_id to price data
        """
        if not self.connected:
            logger.error("Not connected to Betfair API")
            return {}

        try:
            price_filter = price_projection(
                price_data=['EX_BEST_OFFERS'],
                ex_best_offers_overrides={
                    'bestPricesDepth': 3,
                    'rollupModel': 'STAKE'
                }
            )

            market_books = self.client.betting.list_market_book(
                market_ids=market_ids,
                price_projection=price_filter
            )

            prices = {}
            for book in market_books:
                market_id = book.market_id
                prices[market_id] = self._parse_market_book(book)

            return prices

        except Exception as e:
            logger.error(f"Error fetching market prices: {e}")
            return {}

    def get_market_liquidity(self, market_id: str, selection_id: int) -> Tuple[float, float]:
        """
        Get available liquidity for a selection

        Args:
            market_id: Market ID
            selection_id: Runner selection ID

        Returns:
            Tuple of (best_back_price, available_back_amount)
        """
        prices = self.get_market_prices([market_id])

        if market_id not in prices:
            return 0.0, 0.0

        runners = prices[market_id].get('runners', [])
        for runner in runners:
            if runner['selection_id'] == selection_id:
                best_back = runner.get('best_back_prices', [])
                if best_back:
                    return best_back[0]['price'], best_back[0]['size']

        return 0.0, 0.0

    def place_back_bet(self, market_id: str, selection_id: int,
                       stake: float, price: float) -> Optional[str]:
        """
        Place a back bet

        Args:
            market_id: Market ID
            selection_id: Runner selection ID
            stake: Stake amount
            price: Odds to back at

        Returns:
            Bet ID if successful, None otherwise
        """
        if not self.connected:
            logger.error("Not connected to Betfair API")
            return None

        try:
            from betfairlightweight.resources import LimitOrder

            instruction = {
                'selection_id': selection_id,
                'handicap': '0',
                'side': 'BACK',
                'order_type': 'LIMIT',
                'limit_order': {
                    'size': stake,
                    'price': price,
                    'persistence_type': 'LAPSE'
                }
            }

            place_response = self.client.betting.place_orders(
                market_id=market_id,
                instructions=[instruction]
            )

            if place_response.status == 'SUCCESS':
                bet_id = place_response.instruction_reports[0].bet_id
                logger.info(f"Placed back bet: {bet_id} on market {market_id}")
                return bet_id
            else:
                logger.error(f"Failed to place bet: {place_response.error_code}")
                return None

        except Exception as e:
            logger.error(f"Error placing back bet: {e}")
            return None

    def _parse_market_catalogue(self, catalogue: MarketCatalogue) -> Optional[Dict]:
        """Parse market catalogue into simplified dictionary"""
        try:
            # Extract team names from runners
            runners = []
            for runner in catalogue.runners:
                runners.append({
                    'selection_id': runner.selection_id,
                    'name': runner.runner_name,
                    'sort_priority': runner.sort_priority
                })

            # Filter for 2-way markets (team1 vs team2, excluding draw)
            if len(runners) < 2:
                return None

            return {
                'market_id': catalogue.market_id,
                'market_name': catalogue.market_name,
                'event_name': catalogue.event.name if catalogue.event else '',
                'competition': catalogue.competition.name if catalogue.competition else '',
                'market_start_time': catalogue.market_start_time,
                'runners': runners,
                'total_matched': catalogue.total_matched if hasattr(catalogue, 'total_matched') else 0
            }
        except Exception as e:
            logger.error(f"Error parsing market catalogue: {e}")
            return None

    def _parse_market_book(self, book: MarketBook) -> Dict:
        """Parse market book into simplified dictionary"""
        try:
            runners = []
            for runner in book.runners:
                runner_data = {
                    'selection_id': runner.selection_id,
                    'status': runner.status,
                    'last_price_traded': runner.last_price_traded,
                    'total_matched': runner.total_matched,
                    'best_back_prices': [],
                    'best_lay_prices': []
                }

                # Extract best back prices
                if hasattr(runner, 'ex') and runner.ex and runner.ex.available_to_back:
                    for price_size in runner.ex.available_to_back[:3]:
                        runner_data['best_back_prices'].append({
                            'price': price_size.price,
                            'size': price_size.size
                        })

                # Extract best lay prices
                if hasattr(runner, 'ex') and runner.ex and runner.ex.available_to_lay:
                    for price_size in runner.ex.available_to_lay[:3]:
                        runner_data['best_lay_prices'].append({
                            'price': price_size.price,
                            'size': price_size.size
                        })

                runners.append(runner_data)

            return {
                'market_id': book.market_id,
                'status': book.status,
                'total_matched': book.total_matched,
                'runners': runners
            }
        except Exception as e:
            logger.error(f"Error parsing market book: {e}")
            return {'market_id': book.market_id, 'runners': []}

    def calculate_net_profit(self, stake: float, odds: float, won: bool) -> float:
        """
        Calculate net profit after commission

        Args:
            stake: Bet stake
            odds: Bet odds
            won: Whether the bet won

        Returns:
            Net profit (positive or negative)
        """
        if won:
            gross_profit = stake * (odds - 1)
            commission = gross_profit * self.commission_rate
            return gross_profit - commission
        else:
            return -stake
