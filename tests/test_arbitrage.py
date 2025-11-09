"""
Unit tests for arbitrage calculation logic
"""

import pytest
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from arbitrage import ArbitrageCalculator


class TestArbitrageCalculator:
    """Test ArbitrageCalculator class"""

    def setup_method(self):
        """Setup test fixtures"""
        self.calculator = ArbitrageCalculator(
            commission_rate=0.02,
            min_edge=0.01,
            name_match_threshold=0.8,
            time_match_threshold=6
        )

    def test_initialization(self):
        """Test calculator initialization"""
        assert self.calculator.commission_rate == 0.02
        assert self.calculator.min_edge == 0.01
        assert self.calculator.name_match_threshold == 0.8
        assert self.calculator.time_match_threshold == 6

    def test_calculate_arbitrage_profitable(self):
        """Test arbitrage calculation with profitable opportunity"""
        result = self.calculator.calculate_arbitrage(
            betfair_back_odds=1.94,
            betfair_liquidity=1000.0,
            polymarket_no_price=0.49,
            polymarket_liquidity=1000.0,
            base_stake=100.0
        )

        assert result is not None
        assert result['edge'] > 0
        assert result['min_profit'] > 0
        assert result['outcome_win'] > 0
        assert result['outcome_lose'] > 0

    def test_calculate_arbitrage_no_edge(self):
        """Test arbitrage calculation with no edge"""
        result = self.calculator.calculate_arbitrage(
            betfair_back_odds=2.00,
            betfair_liquidity=1000.0,
            polymarket_no_price=0.52,  # Higher than implied prob
            polymarket_liquidity=1000.0,
            base_stake=100.0
        )

        # Should return None when edge is too small
        assert result is None

    def test_calculate_arbitrage_insufficient_liquidity(self):
        """Test arbitrage calculation with insufficient liquidity"""
        result = self.calculator.calculate_arbitrage(
            betfair_back_odds=1.94,
            betfair_liquidity=50.0,  # Not enough
            polymarket_no_price=0.49,
            polymarket_liquidity=1000.0,
            base_stake=100.0
        )

        # Should return None when liquidity is insufficient
        assert result is None

    def test_normalize_text(self):
        """Test text normalization for market matching"""
        text1 = "Man City vs Liverpool"
        text2 = "Manchester City vs Liverpool FC"

        normalized1 = self.calculator._normalize_text(text1)
        normalized2 = self.calculator._normalize_text(text2)

        assert "manchester city" in normalized1
        assert "manchester city" in normalized2

    def test_optimize_position_size(self):
        """Test position size optimization"""
        arb = {
            'betfair_stake': 1000.0,
            'polymarket_cost': 500.0,
            'total_investment': 1500.0,
            'min_profit': 150.0,
            'outcome_win': 160.0,
            'outcome_lose': 155.0,
        }

        max_position = 750.0  # Half of current
        optimized = self.calculator.optimize_position_size(arb, max_position)

        # Should scale down to max_position
        assert optimized['total_investment'] == max_position
        assert optimized['betfair_stake'] == 500.0  # Half of original
        assert optimized['polymarket_cost'] == 250.0  # Half of original
        assert optimized['min_profit'] == 75.0  # Half of original

    def test_match_markets_empty(self):
        """Test market matching with empty lists"""
        betfair_markets = []
        polymarket_markets = []

        matched = self.calculator.match_markets(betfair_markets, polymarket_markets)
        assert len(matched) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
