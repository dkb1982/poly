# Quick Start Guide

Get the Betfair-Polymarket Arbitrage Bot running in 5 minutes!

## Prerequisites

- Python 3.10+ installed
- Betfair account with API access
- Polymarket account (optional for Phase 1)

## Installation Steps

### 1. Clone and Setup

```bash
cd poly
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Credentials

Edit `config.yaml`:

```yaml
betfair:
  username: "YOUR_USERNAME"
  password: "YOUR_PASSWORD"
  app_key: "YOUR_APP_KEY"
  sandbox: true  # Use test environment

polymarket:
  # Can use placeholder values for Phase 1 (scanner only)
  private_key: "PLACEHOLDER"
  wallet_address: "PLACEHOLDER"
```

### 3. Run the Scanner

```bash
python scanner.py
```

## What You'll See

The bot will:
1. Connect to Betfair and Polymarket APIs
2. Fetch active football markets
3. Match markets between platforms
4. Calculate arbitrage opportunities
5. Display profitable trades in the console

## Example Output

```
======================================================================
ARBITRAGE OPPORTUNITY #1
======================================================================

Market: Man City vs Liverpool
Betfair: Back @ 1.94 (£620 available)
Polymarket: Buy NO @ 49¢ ($800 available)

Profit: 18.3% | Locked Profit: £183
Recommended: £610 Betfair + £389 Polymarket NO
======================================================================
```

## Configuration Tips

### For Testing
- Keep `auto_execute: false` (Phase 1)
- Use `sandbox: true` for Betfair
- Start with `min_edge: 0.01` (1%)

### For Production
- Get real API credentials
- Set `sandbox: false`
- Configure alert channels
- Adjust `max_position` based on bankroll

## Common Issues

### "Failed to connect to Betfair"
- Check username/password
- Verify app_key is correct
- Ensure sandbox mode matches your account

### "No markets found"
- Normal if no matches between platforms
- Try different time of day
- Check if football matches are scheduled

### "No arbitrage opportunities"
- This is normal! Arbs are rare
- Markets are efficient
- Keep scanning during peak hours

## Next Steps

1. ✅ Get scanner running
2. ✅ Verify market matching works
3. ✅ Monitor for opportunities
4. ⏳ Test with small positions (Phase 2)
5. ⏳ Scale up gradually

## Getting Help

- Check README.md for full documentation
- Review logs in `logs/arbitrage_bot.log`
- Ensure config.yaml syntax is correct

## Safety First

⚠️ **Important:**
- Always test in sandbox mode first
- Never commit credentials to git
- Start with small position sizes
- Understand the risks

---

Happy scanning! 🎯
