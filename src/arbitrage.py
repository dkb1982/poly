"""
Arbitrage Calculation Logic
Handles market matching and arbitrage opportunity detection
"""

import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from difflib import SequenceMatcher


logger = logging.getLogger(__name__)


class ArbitrageCalculator:
    """Calculate and detect arbitrage opportunities"""

    def __init__(self, commission_rate: float = 0.02, min_edge: float = 0.01,
                 name_match_threshold: float = 0.8, time_match_threshold: int = 6):
        """
        Initialize arbitrage calculator

        Args:
            commission_rate: Betfair commission rate (default 2%)
            min_edge: Minimum profit edge required (default 1%)
            name_match_threshold: Minimum similarity for matching market names (0-1)
            time_match_threshold: Maximum time difference for matching markets (hours)
        """
        self.commission_rate = commission_rate
        self.min_edge = min_edge
        self.name_match_threshold = name_match_threshold
        self.time_match_threshold = time_match_threshold

    def match_markets(self, betfair_markets: List[Dict],
                     polymarket_markets: List[Dict]) -> List[Dict]:
        """
        Match Betfair markets with Polymarket markets

        Args:
            betfair_markets: List of Betfair market dictionaries
            polymarket_markets: List of Polymarket market dictionaries

        Returns:
            List of matched market pairs
        """
        matched_pairs = []

        for bf_market in betfair_markets:
            best_match = None
            best_score = 0.0

            for pm_market in polymarket_markets:
                # Check time compatibility first
                if not self._times_compatible(bf_market, pm_market):
                    continue

                # Calculate name similarity
                score = self._calculate_similarity(bf_market, pm_market)

                if score > best_score and score >= self.name_match_threshold:
                    best_score = score
                    best_match = pm_market

            if best_match:
                matched_pairs.append({
                    'betfair_market': bf_market,
                    'polymarket_market': best_match,
                    'match_score': best_score
                })

        logger.info(f"Matched {len(matched_pairs)} markets between platforms")
        return matched_pairs

    def calculate_arbitrage(self, betfair_back_odds: float, betfair_liquidity: float,
                           polymarket_no_price: float, polymarket_liquidity: float,
                           base_stake: float = 100.0) -> Optional[Dict]:
        """
        Calculate arbitrage opportunity

        Strategy: Back on Betfair + Buy NO on Polymarket

        Args:
            betfair_back_odds: Betfair back odds (decimal)
            betfair_liquidity: Available liquidity on Betfair
            polymarket_no_price: Polymarket NO price (0-1)
            polymarket_liquidity: Available liquidity on Polymarket
            base_stake: Base stake amount for calculations

        Returns:
            Arbitrage details if opportunity exists, None otherwise
        """
        # Convert Betfair odds to implied probability
        betfair_implied_prob = 1 / betfair_back_odds

        # Calculate if there's an edge
        # Edge exists when: betfair_implied_prob > polymarket_no_price
        edge = betfair_implied_prob - polymarket_no_price

        if edge < self.min_edge:
            return None

        # Calculate optimal position sizes
        betfair_stake = base_stake
        polymarket_no_shares = (betfair_back_odds - 1) * betfair_stake
        polymarket_cost = polymarket_no_shares * polymarket_no_price

        # Calculate outcomes
        # Outcome 1: Betfair bet wins (event happens)
        betfair_win_profit = betfair_stake * (betfair_back_odds - 1)
        betfair_win_commission = betfair_win_profit * self.commission_rate
        net_betfair_win = betfair_win_profit - betfair_win_commission
        polymarket_win_loss = -polymarket_cost
        outcome_win = net_betfair_win + polymarket_win_loss

        # Outcome 2: Betfair bet loses (event doesn't happen)
        betfair_lose = -betfair_stake
        polymarket_lose_profit = polymarket_no_shares  # NO shares pay out 1:1
        outcome_lose = betfair_lose + polymarket_lose_profit

        # Check if both outcomes are profitable
        if outcome_win <= 0 or outcome_lose <= 0:
            return None

        # Calculate minimum guaranteed profit
        min_profit = min(outcome_win, outcome_lose)
        profit_percentage = (min_profit / (betfair_stake + polymarket_cost)) * 100

        # Check liquidity constraints
        if betfair_liquidity < betfair_stake or polymarket_liquidity < polymarket_cost:
            return None

        return {
            'edge': edge,
            'profit_percentage': profit_percentage,
            'min_profit': min_profit,
            'betfair_stake': betfair_stake,
            'polymarket_cost': polymarket_cost,
            'total_investment': betfair_stake + polymarket_cost,
            'outcome_win': outcome_win,
            'outcome_lose': outcome_lose,
            'betfair_odds': betfair_back_odds,
            'polymarket_no_price': polymarket_no_price,
            'betfair_liquidity': betfair_liquidity,
            'polymarket_liquidity': polymarket_liquidity
        }

    def find_arbitrage_opportunities(self, matched_markets: List[Dict],
                                    betfair_prices: Dict[str, Dict],
                                    polymarket_prices: Dict[str, Dict]) -> List[Dict]:
        """
        Find arbitrage opportunities from matched markets

        Args:
            matched_markets: List of matched market pairs
            betfair_prices: Betfair price data
            polymarket_prices: Polymarket price data

        Returns:
            List of arbitrage opportunities
        """
        opportunities = []

        for match in matched_markets:
            bf_market = match['betfair_market']
            pm_market = match['polymarket_market']

            bf_market_id = bf_market['market_id']
            pm_market_id = pm_market['market_id']

            # Get prices
            if bf_market_id not in betfair_prices or pm_market_id not in polymarket_prices:
                continue

            bf_price_data = betfair_prices[bf_market_id]
            pm_price_data = polymarket_prices[pm_market_id]

            # For each runner in Betfair market
            for runner in bf_price_data.get('runners', []):
                # Get best back price
                best_back = runner.get('best_back_prices', [])
                if not best_back:
                    continue

                back_price = best_back[0]['price']
                back_size = best_back[0]['size']

                # Get corresponding NO price from Polymarket
                pm_no_data = pm_price_data.get('NO', {})
                no_price = pm_no_data.get('best_ask', {}).get('price', 0)
                no_size = pm_no_data.get('best_ask', {}).get('size', 0)

                if not no_price:
                    continue

                # Calculate arbitrage
                arb = self.calculate_arbitrage(
                    betfair_back_odds=back_price,
                    betfair_liquidity=back_size,
                    polymarket_no_price=no_price,
                    polymarket_liquidity=no_size
                )

                if arb:
                    opportunities.append({
                        'betfair_market': bf_market,
                        'polymarket_market': pm_market,
                        'runner': runner,
                        'arbitrage': arb,
                        'match_score': match['match_score'],
                        'timestamp': datetime.utcnow()
                    })

        logger.info(f"Found {len(opportunities)} arbitrage opportunities")
        return opportunities

    def _calculate_similarity(self, bf_market: Dict, pm_market: Dict) -> float:
        """
        Calculate similarity between Betfair and Polymarket markets

        Args:
            bf_market: Betfair market data
            pm_market: Polymarket market data

        Returns:
            Similarity score (0-1)
        """
        # Extract relevant text
        bf_text = f"{bf_market.get('event_name', '')} {bf_market.get('market_name', '')}".lower()
        pm_text = f"{pm_market.get('question', '')} {pm_market.get('description', '')}".lower()

        # Clean and normalize
        bf_text = self._normalize_text(bf_text)
        pm_text = self._normalize_text(pm_text)

        # Calculate sequence similarity
        similarity = SequenceMatcher(None, bf_text, pm_text).ratio()

        return similarity

    def _normalize_text(self, text: str) -> str:
        """Normalize text for comparison"""
        # Common replacements
        replacements = {
            'man city': 'manchester city',
            'man utd': 'manchester united',
            'man united': 'manchester united',
            'spurs': 'tottenham',
            'tottenham hotspur': 'tottenham',
            'newcastle utd': 'newcastle united',
            'west ham utd': 'west ham united',
            'leeds utd': 'leeds united',
            'nott\'m forest': 'nottingham forest',
            'notts forest': 'nottingham forest',
        }

        text = text.lower().strip()

        for old, new in replacements.items():
            text = text.replace(old, new)

        return text

    def _times_compatible(self, bf_market: Dict, pm_market: Dict) -> bool:
        """
        Check if market start times are compatible

        Args:
            bf_market: Betfair market
            pm_market: Polymarket market

        Returns:
            True if times are within threshold
        """
        try:
            # Parse Betfair time
            bf_time = bf_market.get('market_start_time')
            if isinstance(bf_time, str):
                bf_time = datetime.fromisoformat(bf_time.replace('Z', '+00:00'))

            # Parse Polymarket time
            pm_time = pm_market.get('end_date')
            if isinstance(pm_time, str):
                pm_time = datetime.fromisoformat(pm_time.replace('Z', '+00:00'))

            if not bf_time or not pm_time:
                return False

            # Check time difference
            time_diff = abs((bf_time - pm_time).total_seconds() / 3600)  # Convert to hours

            return time_diff <= self.time_match_threshold

        except Exception as e:
            logger.error(f"Error comparing times: {e}")
            return False

    def optimize_position_size(self, arb: Dict, max_position: float) -> Dict:
        """
        Optimize position size based on constraints

        Args:
            arb: Arbitrage opportunity dictionary
            max_position: Maximum position size allowed

        Returns:
            Optimized arbitrage with adjusted stakes
        """
        current_investment = arb['total_investment']

        if current_investment <= max_position:
            return arb

        # Scale down proportionally
        scale_factor = max_position / current_investment

        return {
            **arb,
            'betfair_stake': arb['betfair_stake'] * scale_factor,
            'polymarket_cost': arb['polymarket_cost'] * scale_factor,
            'total_investment': max_position,
            'min_profit': arb['min_profit'] * scale_factor,
            'outcome_win': arb['outcome_win'] * scale_factor,
            'outcome_lose': arb['outcome_lose'] * scale_factor,
        }
