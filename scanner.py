#!/usr/bin/env python3
"""
Betfair-Polymarket Arbitrage Scanner
Main bot script that continuously scans for arbitrage opportunities
"""

import sys
import os
import time
import logging
from datetime import datetime
from pathlib import Path
import yaml
from colorama import Fore, Style, init

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from betfair_client import BetfairClient
from polymarket_client import PolymarketClient
from arbitrage import ArbitrageCalculator

# Initialize colorama for colored terminal output
init(autoreset=True)

# Configure logging
def setup_logging(config: dict):
    """Setup logging configuration"""
    log_config = config.get('logging', {})
    log_level = getattr(logging, log_config.get('level', 'INFO'))
    log_file = log_config.get('file', 'logs/arbitrage_bot.log')

    # Create logs directory if it doesn't exist
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format=log_config.get('format', '[%(asctime)s] %(levelname)s - %(name)s - %(message)s'),
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

    return logging.getLogger(__name__)


def load_config(config_path: str = 'config.yaml') -> dict:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except Exception as e:
        print(f"Error loading config: {e}")
        sys.exit(1)


def print_banner():
    """Print startup banner"""
    banner = f"""
{Fore.CYAN}╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     Betfair-Polymarket Arbitrage Scanner v1.0                ║
║     Phase 1: Market Scanner & Alert System                   ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""
    print(banner)


def print_arbitrage_opportunity(opp: dict, index: int):
    """Print arbitrage opportunity in formatted style"""
    bf_market = opp['betfair_market']
    pm_market = opp['polymarket_market']
    arb = opp['arbitrage']
    runner = opp['runner']

    print(f"\n{Fore.GREEN}{'='*70}")
    print(f"ARBITRAGE OPPORTUNITY #{index}")
    print(f"{'='*70}{Style.RESET_ALL}\n")

    # Market info
    print(f"{Fore.YELLOW}Market:{Style.RESET_ALL} {bf_market.get('event_name', 'N/A')}")
    print(f"{Fore.YELLOW}Competition:{Style.RESET_ALL} {bf_market.get('competition', 'N/A')}")
    print(f"{Fore.YELLOW}Start Time:{Style.RESET_ALL} {bf_market.get('market_start_time', 'N/A')}")
    print(f"{Fore.YELLOW}Runner:{Style.RESET_ALL} {runner.get('name', 'N/A')}")

    # Prices
    print(f"\n{Fore.CYAN}Betfair:{Style.RESET_ALL}")
    print(f"  Back @ {arb['betfair_odds']:.2f} (£{arb['betfair_liquidity']:.2f} available)")

    print(f"{Fore.CYAN}Polymarket:{Style.RESET_ALL}")
    print(f"  Buy NO @ {arb['polymarket_no_price']:.2f}¢ (${arb['polymarket_liquidity']:.2f} available)")

    # Profit details
    print(f"\n{Fore.GREEN}Profit Analysis:{Style.RESET_ALL}")
    print(f"  Edge: {arb['edge']*100:.2f}%")
    print(f"  Profit: {arb['profit_percentage']:.2f}%")
    print(f"  Locked Profit: £{arb['min_profit']:.2f}")

    # Recommended sizing
    print(f"\n{Fore.MAGENTA}Recommended Position:{Style.RESET_ALL}")
    print(f"  Back £{arb['betfair_stake']:.2f} on Betfair")
    print(f"  Buy £{arb['polymarket_cost']:.2f} Polymarket NO")
    print(f"  Total Investment: £{arb['total_investment']:.2f}")

    # Outcomes
    print(f"\n{Fore.BLUE}Outcomes:{Style.RESET_ALL}")
    print(f"  If {runner.get('name', 'N/A')} wins: £{arb['outcome_win']:.2f} profit")
    print(f"  If {runner.get('name', 'N/A')} loses: £{arb['outcome_lose']:.2f} profit")

    print(f"\n{Fore.YELLOW}Match Score:{Style.RESET_ALL} {opp['match_score']*100:.1f}%")
    print(f"{Fore.GREEN}{'='*70}{Style.RESET_ALL}\n")


def send_alert(opp: dict, config: dict, logger: logging.Logger):
    """Send alert for arbitrage opportunity"""
    alerts_config = config.get('alerts', {})

    # Console alert (always enabled if configured)
    if alerts_config.get('console', True):
        # Already printed in main loop
        pass

    # Telegram alert
    if alerts_config.get('telegram', {}).get('enabled', False):
        try:
            from telegram import Bot
            bot_token = alerts_config['telegram']['bot_token']
            chat_id = alerts_config['telegram']['chat_id']

            bot = Bot(token=bot_token)
            message = format_telegram_message(opp)
            bot.send_message(chat_id=chat_id, text=message, parse_mode='Markdown')
            logger.info("Telegram alert sent")
        except Exception as e:
            logger.error(f"Failed to send Telegram alert: {e}")

    # Discord alert
    if alerts_config.get('discord', {}).get('enabled', False):
        try:
            import requests
            webhook_url = alerts_config['discord']['webhook_url']
            message = format_discord_message(opp)

            requests.post(webhook_url, json={'content': message})
            logger.info("Discord alert sent")
        except Exception as e:
            logger.error(f"Failed to send Discord alert: {e}")


def format_telegram_message(opp: dict) -> str:
    """Format arbitrage opportunity as Telegram message"""
    bf_market = opp['betfair_market']
    arb = opp['arbitrage']
    runner = opp['runner']

    message = f"""
🚨 *ARBITRAGE OPPORTUNITY* 🚨

*Market:* {bf_market.get('event_name', 'N/A')}
*Runner:* {runner.get('name', 'N/A')}

*Betfair:* Back @ {arb['betfair_odds']:.2f}
*Polymarket:* Buy NO @ {arb['polymarket_no_price']:.2f}¢

*Profit:* {arb['profit_percentage']:.2f}% (£{arb['min_profit']:.2f})
*Investment:* £{arb['total_investment']:.2f}

*Recommended:*
  • Back £{arb['betfair_stake']:.2f} Betfair
  • Buy £{arb['polymarket_cost']:.2f} Polymarket NO
"""
    return message


def format_discord_message(opp: dict) -> str:
    """Format arbitrage opportunity as Discord message"""
    # Similar to Telegram but without Markdown
    bf_market = opp['betfair_market']
    arb = opp['arbitrage']
    runner = opp['runner']

    message = f"""
🚨 ARBITRAGE OPPORTUNITY 🚨

Market: {bf_market.get('event_name', 'N/A')}
Runner: {runner.get('name', 'N/A')}

Betfair: Back @ {arb['betfair_odds']:.2f}
Polymarket: Buy NO @ {arb['polymarket_no_price']:.2f}¢

Profit: {arb['profit_percentage']:.2f}% (£{arb['min_profit']:.2f})
"""
    return message


def main():
    """Main bot loop"""
    print_banner()

    # Load configuration
    logger = None
    try:
        config = load_config()
        logger = setup_logging(config)
        logger.info("Configuration loaded successfully")
    except Exception as e:
        print(f"Error loading configuration: {e}")
        sys.exit(1)

    # Initialize clients
    print(f"{Fore.CYAN}[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting Betfair-Polymarket Arbitrage Scanner...{Style.RESET_ALL}")

    # Betfair client
    bf_config = config['betfair']
    betfair = BetfairClient(
        username=bf_config['username'],
        password=bf_config['password'],
        app_key=bf_config['app_key'],
        cert_file=bf_config.get('cert_file'),
        sandbox=bf_config.get('sandbox', True),
        commission_rate=bf_config.get('commission_rate', 0.02)
    )

    # Polymarket client
    pm_config = config['polymarket']
    polymarket = PolymarketClient(
        api_url=pm_config['api_url'],
        private_key=pm_config['private_key'],
        wallet_address=pm_config['wallet_address'],
        chain_id=pm_config.get('chain_id', 137),
        usdc_address=pm_config.get('usdc_address')
    )

    # Arbitrage calculator
    trading_config = config['trading']
    markets_config = config['markets']
    calculator = ArbitrageCalculator(
        commission_rate=bf_config.get('commission_rate', 0.02),
        min_edge=trading_config['min_edge'],
        name_match_threshold=markets_config['name_match_threshold'],
        time_match_threshold=markets_config['time_match_threshold']
    )

    # Connect to APIs
    print(f"{Fore.CYAN}[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Connecting to Betfair API...{Style.RESET_ALL}")
    if not betfair.connect():
        logger.error("Failed to connect to Betfair API")
        print(f"{Fore.RED}Failed to connect to Betfair API{Style.RESET_ALL}")
        sys.exit(1)

    print(f"{Fore.CYAN}[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Connecting to Polymarket API...{Style.RESET_ALL}")
    if not polymarket.connect():
        logger.error("Failed to connect to Polymarket API")
        print(f"{Fore.RED}Failed to connect to Polymarket API{Style.RESET_ALL}")
        sys.exit(1)

    scan_interval = trading_config.get('scan_interval', 30)

    try:
        # Main scanning loop
        while True:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n{Fore.CYAN}[{timestamp}] Scanning markets...{Style.RESET_ALL}")
            logger.info("Starting market scan")

            # Fetch markets from both platforms
            betfair_markets = betfair.get_football_markets(hours_ahead=48)
            polymarket_markets = polymarket.get_markets(active_only=True)

            print(f"Found {len(betfair_markets)} Betfair markets, {len(polymarket_markets)} Polymarket markets")

            # Match markets
            matched_markets = calculator.match_markets(betfair_markets, polymarket_markets)
            print(f"Matched {len(matched_markets)} markets")

            if not matched_markets:
                print(f"{Fore.YELLOW}No matched markets found{Style.RESET_ALL}")
                logger.info("No matched markets found")
            else:
                # Get prices for matched markets
                bf_market_ids = [m['betfair_market']['market_id'] for m in matched_markets]
                betfair_prices = betfair.get_market_prices(bf_market_ids)

                polymarket_prices = {}
                for match in matched_markets:
                    pm_market_id = match['polymarket_market']['market_id']
                    polymarket_prices[pm_market_id] = polymarket.get_market_prices(pm_market_id)

                # Find arbitrage opportunities
                opportunities = calculator.find_arbitrage_opportunities(
                    matched_markets,
                    betfair_prices,
                    polymarket_prices
                )

                if opportunities:
                    print(f"\n{Fore.GREEN}Found {len(opportunities)} arbitrage opportunities!{Style.RESET_ALL}")

                    # Sort by profit percentage
                    opportunities.sort(key=lambda x: x['arbitrage']['profit_percentage'], reverse=True)

                    # Display opportunities
                    for i, opp in enumerate(opportunities, 1):
                        # Optimize position size
                        optimized_arb = calculator.optimize_position_size(
                            opp['arbitrage'],
                            trading_config['max_position']
                        )
                        opp['arbitrage'] = optimized_arb

                        # Print to console
                        print_arbitrage_opportunity(opp, i)

                        # Send alerts
                        send_alert(opp, config, logger)

                        logger.info(f"Arbitrage opportunity: {opp['betfair_market'].get('event_name')} - "
                                  f"{opp['arbitrage']['profit_percentage']:.2f}% profit")
                else:
                    print(f"{Fore.YELLOW}No arbitrage opportunities found{Style.RESET_ALL}")
                    logger.info("No arbitrage opportunities found")

            # Wait before next scan
            print(f"\n{Fore.CYAN}Waiting {scan_interval} seconds before next scan...{Style.RESET_ALL}")
            time.sleep(scan_interval)

    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Shutting down scanner...{Style.RESET_ALL}")
        logger.info("Scanner stopped by user")
    except Exception as e:
        print(f"\n{Fore.RED}Error in main loop: {e}{Style.RESET_ALL}")
        logger.error(f"Error in main loop: {e}", exc_info=True)
    finally:
        # Cleanup
        betfair.disconnect()
        polymarket.disconnect()
        print(f"{Fore.CYAN}Disconnected from APIs{Style.RESET_ALL}")
        logger.info("Scanner shutdown complete")


if __name__ == '__main__':
    main()
