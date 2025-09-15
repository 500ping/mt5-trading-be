from datetime import datetime
from typing import Any, Dict, List, Optional

import MetaTrader5 as mt5
import pandas as pd

from src.commons.configs.settings import get_settings
from src.commons.trade_client.base_client import BaseClient

settings = get_settings()


class MT5Client(BaseClient):
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MT5Client, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        # Only initialize once
        if not self._initialized:
            self.connected = False
            self._initialized = True

    def connect(self) -> None:
        """Connect to MetaTrader 5 terminal"""
        try:
            # Initialize MT5 connection
            if not mt5.initialize():
                raise ConnectionError(f"MT5 initialization failed: {mt5.last_error()}")

            # Login with credentials from settings
            if not mt5.login(
                login=int(settings.MT5_USER),
                password=settings.MT5_PASSWORD,
                server=settings.MT5_SERVER,
            ):
                mt5.shutdown()
                raise ConnectionError(f"MT5 login failed: {mt5.last_error()}")

            self.connected = True
            print(f"Connected to MT5: {mt5.account_info()}")

        except Exception as e:
            self.connected = False
            raise ConnectionError(f"Failed to connect to MT5: {e}")

    def disconnect(self) -> None:
        """Disconnect from MetaTrader 5 terminal"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
            print("Disconnected from MT5")

    def is_connected(self) -> bool:
        """Check if connected to MT5"""
        return self.connected and mt5.terminal_info() is not None

    def get_current_price(self, symbol: str) -> float:
        """Get current price for a symbol"""
        if not self.connected:
            raise ConnectionError("Not connected to MT5")

        # First ensure the symbol is available in Market Watch
        if not mt5.symbol_select(symbol, True):
            raise ValueError(f"Failed to select symbol {symbol} in Market Watch")

        # Get symbol tick
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            raise ValueError(
                f"Failed to get tick for symbol {symbol}: {mt5.last_error()}"
            )

        return tick.bid  # Return bid price

    def place_order(
        self,
        symbol: str,
        volume: float,
        order_type: str,
        price: Optional[float] = None,
        sl: Optional[float] = None,
        tp: Optional[float] = None,
        comment: str = "",
    ) -> dict:
        """Place an order in MT5"""
        if not self.connected:
            raise ConnectionError("Not connected to MT5")

        # Map order types
        type_map = {
            "BUY": mt5.ORDER_TYPE_BUY,
            "SELL": mt5.ORDER_TYPE_SELL,
            "BUY_LIMIT": mt5.ORDER_TYPE_BUY_LIMIT,
            "SELL_LIMIT": mt5.ORDER_TYPE_SELL_LIMIT,
            "BUY_STOP": mt5.ORDER_TYPE_BUY_STOP,
            "SELL_STOP": mt5.ORDER_TYPE_SELL_STOP,
        }

        if order_type not in type_map:
            raise ValueError(f"Invalid order type: {order_type}")

        # Get symbol info for filling mode
        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            raise ValueError(f"Symbol {symbol} not found")

        # Determine appropriate filling mode - use FOK as default since it's most compatible
        filling_mode = mt5.ORDER_FILLING_FOK  # Fill or Kill (most compatible)

        # For market orders, try different filling modes based on common broker support
        if order_type in ["BUY", "SELL"]:
            # Most brokers support FOK for market orders
            filling_mode = mt5.ORDER_FILLING_FOK
        else:
            # For pending orders, use RETURN mode
            filling_mode = mt5.ORDER_FILLING_RETURN

        # If no price specified for market orders, use current price
        if price is None and order_type in ["BUY", "SELL"]:
            # Ensure symbol is in Market Watch
            if not mt5.symbol_select(symbol, True):
                raise ValueError(f"Failed to select symbol {symbol} in Market Watch")

            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                raise ValueError(
                    f"Failed to get current price for {symbol}: {mt5.last_error()}"
                )
            price = tick.ask if order_type == "BUY" else tick.bid

        # Prepare order request
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": volume,
            "type": type_map[order_type],
            "price": price,
            "sl": sl or 0.0,
            "tp": tp or 0.0,
            "deviation": 20,
            "magic": 234000,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling_mode,
        }

        # Send order
        result = mt5.order_send(request)

        if result.retcode != mt5.TRADE_RETCODE_DONE:
            raise Exception(f"Order failed: {result.retcode} - {result.comment}")

        return {
            "order_id": result.order,
            "deal_id": result.deal,
            "status": "filled",
            "price": result.price,
            "volume": result.volume,
            "comment": result.comment,
        }

    def get_price_in_range(
        self, symbol: str, timeframe: str, start: datetime, end: datetime
    ) -> List[Dict[str, Any]]:
        """Get price data in a given date range"""
        if not self.connected:
            raise ConnectionError("Not connected to MT5")

        # Map timeframe strings to MT5 constants
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1,
            "W1": mt5.TIMEFRAME_W1,
            "MN1": mt5.TIMEFRAME_MN1,
        }

        if timeframe not in timeframe_map:
            raise ValueError(f"Invalid timeframe: {timeframe}")

        # Get rates
        rates = mt5.copy_rates_range(symbol, timeframe_map[timeframe], start, end)

        if rates is None or len(rates) == 0:
            raise ValueError(f"No data returned for {symbol}: {mt5.last_error()}")

        # Convert to list of dictionaries
        df = pd.DataFrame(rates)
        df["time"] = pd.to_datetime(df["time"], unit="s")

        return df.to_dict("records")

    def get_account_info(self) -> Dict[str, Any]:
        """Get account information"""
        if not self.connected:
            raise ConnectionError("Not connected to MT5")

        account_info = mt5.account_info()
        if account_info is None:
            raise Exception(f"Failed to get account info: {mt5.last_error()}")

        return account_info._asdict()

    def get_positions(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get open positions"""
        if not self.connected:
            raise ConnectionError("Not connected to MT5")

        if symbol:
            positions = mt5.positions_get(symbol=symbol)
        else:
            positions = mt5.positions_get()

        if positions is None:
            return []

        return [pos._asdict() for pos in positions]

    def get_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get pending orders"""
        if not self.connected:
            raise ConnectionError("Not connected to MT5")

        if symbol:
            orders = mt5.orders_get(symbol=symbol)
        else:
            orders = mt5.orders_get()

        if orders is None:
            return []

        return [order._asdict() for order in orders]
