import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse
from brokers.zerodha import ZerodhaBroker
from logger import logger

def create_argument_parser():
    """Create and configure argument parser with detailed help"""
    parser = argparse.ArgumentParser(
        description="Sensex Options Price Comparator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
# Compare options for the current Sensex series
python strategy/sensex_options.py --symbol-initials SENSEX24DEC

# Specify a different index symbol
python strategy/sensex_options.py --symbol-initials SENSEX24DEC --index-symbol BSE:SENSEX
        """
    )

    parser.add_argument('--symbol-initials', type=str, required=True,
                        help='Option series identifier (e.g., SENSEX24DEC).')

    parser.add_argument('--index-symbol', type=str, default='BSE:SENSEX',
                        help='Underlying index symbol for price tracking.')

    return parser

def main():
    """
    Main function to compare Sensex option prices.
    """
    parser = create_argument_parser()
    args = parser.parse_args()

    logger.info(f"Starting Sensex option price comparison for {args.symbol_initials}")

    try:
        broker = ZerodhaBroker(without_totp=True)
        broker.download_instruments()
        instruments_df = broker.get_instruments()

        sensex_quote = broker.get_quote(args.index_symbol)
        sensex_ltp = sensex_quote[args.index_symbol]['last_price']
        logger.info(f"Current Sensex LTP: {sensex_ltp}")

        # Determine ATM strike (assuming 100 point strike difference)
        strike_difference = 100
        atm_strike = round(sensex_ltp / strike_difference) * strike_difference
        logger.info(f"ATM Strike: {atm_strike}")

        # Find ITM options
        itm_ce_strikes = [atm_strike - (i * strike_difference) for i in range(1, 3)]
        itm_pe_strikes = [atm_strike + (i * strike_difference) for i in range(1, 3)]

        option_symbols = {
            "ATM": {},
            "ITM_CE": [],
            "ITM_PE": []
        }

        # Find ATM symbols
        atm_ce_symbol = instruments_df[(instruments_df['tradingsymbol'].str.startswith(args.symbol_initials)) & (instruments_df['instrument_type'] == 'CE') & (instruments_df['strike'] == atm_strike)]
        atm_pe_symbol = instruments_df[(instruments_df['tradingsymbol'].str.startswith(args.symbol_initials)) & (instruments_df['instrument_type'] == 'PE') & (instruments_df['strike'] == atm_strike)]
        if not atm_ce_symbol.empty:
            option_symbols["ATM"]["CE"] = atm_ce_symbol.iloc[0]['tradingsymbol']
        if not atm_pe_symbol.empty:
            option_symbols["ATM"]["PE"] = atm_pe_symbol.iloc[0]['tradingsymbol']

        # Find ITM CE symbols
        for strike in itm_ce_strikes:
            symbol_info = instruments_df[(instruments_df['tradingsymbol'].str.startswith(args.symbol_initials)) & (instruments_df['instrument_type'] == 'CE') & (instruments_df['strike'] == strike)]
            if not symbol_info.empty:
                option_symbols["ITM_CE"].append(symbol_info.iloc[0]['tradingsymbol'])

        # Find ITM PE symbols
        for strike in itm_pe_strikes:
            symbol_info = instruments_df[(instruments_df['tradingsymbol'].str.startswith(args.symbol_initials)) & (instruments_df['instrument_type'] == 'PE') & (instruments_df['strike'] == strike)]
            if not symbol_info.empty:
                option_symbols["ITM_PE"].append(symbol_info.iloc[0]['tradingsymbol'])

        logger.info(f"Identified option symbols: {option_symbols}")

        # Fetch and display prices
        print("\n--- Sensex Option Prices ---")
        print(f"Sensex LTP: {sensex_ltp}\n")

        # ATM Options
        print("ATM Options:")
        if "CE" in option_symbols["ATM"]:
            price = broker.get_quote(f"BFO:{option_symbols['ATM']['CE']}")[f"BFO:{option_symbols['ATM']['CE']}"]['last_price']
            print(f"  {option_symbols['ATM']['CE']}: {price}")
        if "PE" in option_symbols["ATM"]:
            price = broker.get_quote(f"BFO:{option_symbols['ATM']['PE']}")[f"BFO:{option_symbols['ATM']['PE']}"]['last_price']
            print(f"  {option_symbols['ATM']['PE']}: {price}")

        # ITM Call Options
        print("\nITM Call Options (+2):")
        for symbol in option_symbols["ITM_CE"]:
            price = broker.get_quote(f"BFO:{symbol}")[f"BFO:{symbol}"]['last_price']
            print(f"  {symbol}: {price}")

        # ITM Put Options
        print("\nITM Put Options (+2):")
        for symbol in option_symbols["ITM_PE"]:
            price = broker.get_quote(f"BFO:{symbol}")[f"BFO:{symbol}"]['last_price']
            print(f"  {symbol}: {price}")

    except Exception as e:
        logger.error(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
