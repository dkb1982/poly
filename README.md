# Betfair-Polymarket Arbitrage Bot

A Python-based arbitrage bot that scans for profitable opportunities between Betfair (traditional betting exchange) and Polymarket (crypto prediction market).

## Overview

This bot implements a specific arbitrage strategy:
- **Back** on Betfair (bet on outcome to happen)
- **Buy NO** on Polymarket (bet on outcome NOT to happen)

When the implied probability from Betfair odds is higher than the Polymarket NO price, we have an arbitrage opportunity where both outcomes are profitable.

### Example
- Betfair: Back Team A at 1.94 (51.5% implied probability)
- Polymarket: Buy NO at 49¢
- **Arbitrage Edge:** 2.5% guaranteed profit regardless of outcome

## Project Status

### ✅ Phase 1: Scanner & Alert System (Complete)
- ✅ Betfair API integration
- ✅ Polymarket API integration
- ✅ Market matching logic
- ✅ Arbitrage calculation
- ✅ Alert system (console, Telegram, Discord)
- ✅ Comprehensive logging

### 🔄 Phase 2: Auto-Execution (Coming Soon)
- ⏳ Automated order placement
- ⏳ Position tracking
- ⏳ Error handling and retries
- ⏳ Risk management

## Features

- **Real-time Market Scanning**: Continuously scans football markets on both platforms
- **Intelligent Market Matching**: Uses fuzzy matching to pair equivalent markets
- **Arbitrage Detection**: Calculates profitable opportunities accounting for:
  - Betfair 2% commission on winnings
  - Optimal position sizing
  - Liquidity constraints
- **Multi-Channel Alerts**: Console, Telegram, Discord, Email
- **Risk Management**: Configurable limits on position size, minimum edge, liquidity
- **Comprehensive Logging**: All operations logged for audit and debugging

## Installation

### Prerequisites
- Python 3.10 or higher
- Betfair account with API access
- Polymarket account with wallet setup
- (Optional) Telegram bot token for alerts

### Setup Steps

1. **Clone the repository**
```bash
git clone <repository-url>
cd poly
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure the bot**

Edit `config.yaml` and fill in your credentials:

```yaml
betfair:
  username: "your_betfair_username"
  password: "your_betfair_password"
  app_key: "your_betfair_app_key"
  sandbox: true  # Set to false for live trading

polymarket:
  private_key: "your_wallet_private_key"
  wallet_address: "your_wallet_address"

trading:
  min_edge: 0.01      # Minimum 1% profit required
  max_position: 1000  # Max £1000 per market
  min_liquidity: 500  # Min £500 available
  auto_execute: false # IMPORTANT: Keep false for Phase 1
```

**Security Note:** Never commit credentials to git. Use environment variables or `.env` file for production.

## Configuration

### Betfair Settings

- `username`, `password`, `app_key`: Your Betfair credentials
- `sandbox`: Use test environment (recommended for initial testing)
- `commission_rate`: Default 2% (0.02)

### Polymarket Settings

- `api_url`: CLOB API endpoint (default: https://clob.polymarket.com)
- `private_key`: Your wallet private key (keep secure!)
- `wallet_address`: Your wallet address
- `chain_id`: 137 for Polygon mainnet, 80001 for Mumbai testnet

### Trading Parameters

- `min_edge`: Minimum profit edge required (0.01 = 1%)
- `max_position`: Maximum stake per market in base currency
- `min_liquidity`: Minimum liquidity required on each side
- `scan_interval`: Seconds between scans (default: 30)
- `auto_execute`: Enable automatic trading (Phase 2 only)
- `min_time_to_expiry`: Minimum hours before market expires to trade

### Alert Configuration

Enable/disable different alert channels:

```yaml
alerts:
  console: true
  telegram:
    enabled: true
    bot_token: "YOUR_BOT_TOKEN"
    chat_id: "YOUR_CHAT_ID"
  discord:
    enabled: true
    webhook_url: "YOUR_WEBHOOK_URL"
```

## Usage

### Running the Scanner

```bash
python scanner.py
```

### Expected Output

```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     Betfair-Polymarket Arbitrage Scanner v1.0                ║
║     Phase 1: Market Scanner & Alert System                   ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

[2025-11-09 14:32:15] Starting Betfair-Polymarket Arbitrage Scanner...
[2025-11-09 14:32:16] Connecting to Betfair API...
[2025-11-09 14:32:17] Connecting to Polymarket API...
[2025-11-09 14:32:18] Scanning markets...

Found 47 Betfair markets, 12 Polymarket markets
Matched 8 markets

======================================================================
ARBITRAGE OPPORTUNITY #1
======================================================================

Market: Man City vs Liverpool
Competition: Premier League
Start Time: 2025-11-09 16:30:00
Runner: Manchester City

Betfair:
  Back @ 1.94 (£620 available)

Polymarket:
  Buy NO @ 49¢ ($800 available)

Profit Analysis:
  Edge: 2.50%
  Profit: 18.30%
  Locked Profit: £183

Recommended Position:
  Back £610 on Betfair
  Buy £389 Polymarket NO
  Total Investment: £999

Outcomes:
  If Manchester City wins: £183.20 profit
  If Manchester City loses: £183.40 profit

Match Score: 92.3%
======================================================================
```

## Architecture

### Project Structure

```
poly/
├── scanner.py              # Main bot script
├── config.yaml            # Configuration file
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── src/
│   ├── betfair_client.py    # Betfair API wrapper
│   ├── polymarket_client.py # Polymarket API wrapper
│   └── arbitrage.py         # Arbitrage calculation logic
├── logs/                    # Log files
└── tests/                   # Unit tests (coming soon)
```

### Core Components

1. **BetfairClient** (`src/betfair_client.py`)
   - Wraps `betfairlightweight` library
   - Fetches football markets
   - Gets real-time prices
   - Places back bets (Phase 2)
   - Handles commission calculations

2. **PolymarketClient** (`src/polymarket_client.py`)
   - Integrates with Polymarket CLOB API
   - Fetches prediction markets
   - Gets orderbook data
   - Places NO buy orders (Phase 2)
   - Handles Web3 wallet signing

3. **ArbitrageCalculator** (`src/arbitrage.py`)
   - Matches markets between platforms
   - Calculates arbitrage opportunities
   - Optimizes position sizing
   - Validates profitability across outcomes

4. **Scanner** (`scanner.py`)
   - Main orchestration loop
   - Coordinates market scanning
   - Triggers alerts
   - Manages logging

## Arbitrage Calculation

### Formula

For a back bet on Betfair at odds `O` with stake `S`:

1. **Betfair Stake:** `S`
2. **Polymarket NO Shares:** `(O - 1) × S`
3. **Polymarket Cost:** `NO_shares × NO_price`

### Outcomes

**If event happens (Betfair wins):**
- Betfair profit: `S × (O - 1) × (1 - commission)`
- Polymarket loss: `-NO_cost`
- Net: `Betfair_profit - NO_cost`

**If event doesn't happen (Polymarket wins):**
- Betfair loss: `-S`
- Polymarket profit: `NO_shares` (pays 1:1)
- Net: `-S + NO_shares`

**Arbitrage exists when both outcomes are positive!**

## API Rate Limits

### Betfair
- Market data: ~120 requests/minute
- Order placement: ~60 requests/minute

### Polymarket
- Market data: ~600 requests/minute
- Order placement: Varies by endpoint

**Bot implements automatic rate limiting and retry logic.**

## Security Best Practices

1. **Never commit credentials** to version control
2. **Use environment variables** for sensitive data
3. **Enable 2FA** on all exchange accounts
4. **Start with sandbox/testnet** before live trading
5. **Keep private keys encrypted** at rest
6. **Use separate wallets** for trading vs storage
7. **Monitor positions** regularly
8. **Set position limits** to control risk

## Troubleshooting

### Connection Issues

**Betfair connection fails:**
- Verify username, password, and app_key
- Check if using correct endpoint (live vs sandbox)
- Ensure API key is activated
- Check firewall/VPN settings

**Polymarket connection fails:**
- Verify API endpoint is correct
- Check internet connection
- Try different RPC endpoint if using Web3

### No Markets Found

- Check time range (`hours_ahead` parameter)
- Verify market types being scanned
- Ensure sports filter is correct
- Check if markets are actually available

### No Arbitrage Opportunities

This is normal! Arbitrage opportunities are rare and fleeting. Factors:
- Markets are efficient
- Liquidity is limited
- Odds move quickly
- Need larger edge threshold

**Suggestions:**
- Reduce `min_edge` slightly (but stay >0.5%)
- Increase `scan_interval` to catch more moments
- Scan more market types
- Check if markets are properly matched

## Testing

### Sandbox Mode

Always test with sandbox/testnet first:

```yaml
betfair:
  sandbox: true

polymarket:
  chain_id: 80001  # Mumbai testnet
```

### Unit Tests (Coming Soon)

```bash
pytest tests/
```

## Roadmap

- [x] Phase 1: Scanner and alerts
- [ ] Phase 2: Auto-execution
- [ ] Phase 3: Multi-sport support
- [ ] Phase 4: Advanced strategies (lay betting, etc.)
- [ ] Phase 5: Web dashboard
- [ ] Phase 6: Backtesting framework

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## Disclaimer

**This software is for educational purposes only.**

- Arbitrage trading involves financial risk
- No guarantee of profits
- Exchange rules may prohibit certain activities
- You are responsible for compliance with terms of service
- Tax implications vary by jurisdiction
- Author assumes no liability for losses

**Always do your own research and trade responsibly.**

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- Open an issue on GitHub
- Check documentation at [docs link]
- Review Betfair API docs: https://docs.developer.betfair.com
- Review Polymarket docs: https://docs.polymarket.com

## Acknowledgments

- Built with `betfairlightweight` by @liampauling
- Polymarket CLOB API
- Web3.py for Ethereum integration

---

**Happy arbitrage hunting! 🚀**
