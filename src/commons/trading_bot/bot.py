import json
import random
from typing import Optional

from src.commons.db.session import get_db_session
from src.commons.handlers.log_handler import get_logger
from src.commons.trade_client.base_client import BaseClient
from src.enums.order_enum import OrderStatusEnum
from src.models.order import Order

logger = get_logger(__name__)


class Bot:
    def __init__(self, client: BaseClient):
        self.client = client
        self.current_job_id: Optional[int] = None

    def start(self, symbol: str = "AUDUSD", job_id: Optional[int] = None) -> None:
        """
        Start the trading bot with random buy/sell behavior.
        This will be replaced with real trading signals from third party later.
        """
        try:
            # Store job_id for order history tracking
            self.current_job_id = job_id

            # Ensure client is connected
            if not self.client.is_connected():
                logger.info("Connecting to MT5...")
                self.client.connect()

            logger.info(f"Trading bot started for symbol: {symbol}")

            # Get current price for reference
            current_price = self.client.get_current_price(symbol)
            logger.info(f"Current price for {symbol}: {current_price}")

            # Mock trading decision (random buy/sell)
            trade_decision = self._make_random_trade_decision()

            if trade_decision["action"] == "BUY":
                self._execute_buy_order(symbol, trade_decision)
            elif trade_decision["action"] == "SELL":
                self._execute_sell_order(symbol, trade_decision)
            else:
                logger.info("No trade signal generated - staying out of market")

        except Exception as e:
            logger.error(f"Error in trading bot: {e}")
            raise

    def _make_random_trade_decision(self) -> dict:
        """
        Mock trading decision logic - generates random buy/sell signals.
        This will be replaced with real third-party trading signals.
        """
        # Random decision: 40% buy, 40% sell, 20% no trade
        decision_roll = random.random()

        if decision_roll < 0.4:
            action = "BUY"
        elif decision_roll < 0.8:
            action = "SELL"
        else:
            action = "HOLD"

        # Random volume between 0.01 and 0.1 lots
        volume = round(random.uniform(0.01, 0.1), 2)

        # Random stop loss and take profit distances (in pips)
        sl_pips = random.randint(20, 50)
        tp_pips = random.randint(30, 80)

        decision = {
            "action": action,
            "volume": volume,
            "sl_pips": sl_pips,
            "tp_pips": tp_pips,
            "comment": f"Bot-{action}-{random.randint(1000, 9999)}",
        }

        logger.info(f"Trade decision: {decision}")
        return decision

    def _execute_buy_order(self, symbol: str, decision: dict) -> None:
        """Execute a buy order with the given parameters"""
        order_record = None
        try:
            current_price = self.client.get_current_price(symbol)

            # Calculate SL and TP prices (assuming 4-digit broker for major pairs)
            pip_value = 0.0001 if "JPY" not in symbol else 0.01
            sl_price = current_price - (decision["sl_pips"] * pip_value)
            tp_price = current_price + (decision["tp_pips"] * pip_value)

            # Create order record before execution
            order_record = self._create_order_record(
                symbol=symbol,
                order_type="BUY",
                volume=decision["volume"],
                requested_price=current_price,
                sl=sl_price,
                tp=tp_price,
                comment=decision["comment"],
                decision=decision,
            )

            # Execute the order
            order_result = self.client.place_order(
                symbol=symbol,
                volume=decision["volume"],
                order_type="BUY",
                sl=sl_price,
                tp=tp_price,
                comment=decision["comment"],
            )

            # Update order record with execution results
            self._update_order_record(
                order_record, order_result, OrderStatusEnum.FILLED
            )

            logger.info(f"BUY order executed: {order_result}")

        except Exception as e:
            logger.error(f"Failed to execute BUY order: {e}")
            if order_record:
                self._update_order_record(
                    order_record, None, OrderStatusEnum.FAILED, str(e)
                )
            raise

    def _execute_sell_order(self, symbol: str, decision: dict) -> None:
        """Execute a sell order with the given parameters"""
        order_record = None
        try:
            current_price = self.client.get_current_price(symbol)

            # Calculate SL and TP prices (assuming 4-digit broker for major pairs)
            pip_value = 0.0001 if "JPY" not in symbol else 0.01
            sl_price = current_price + (decision["sl_pips"] * pip_value)
            tp_price = current_price - (decision["tp_pips"] * pip_value)

            # Create order record before execution
            order_record = self._create_order_record(
                symbol=symbol,
                order_type="SELL",
                volume=decision["volume"],
                requested_price=current_price,
                sl=sl_price,
                tp=tp_price,
                comment=decision["comment"],
                decision=decision,
            )

            # Execute the order
            order_result = self.client.place_order(
                symbol=symbol,
                volume=decision["volume"],
                order_type="SELL",
                sl=sl_price,
                tp=tp_price,
                comment=decision["comment"],
            )

            # Update order record with execution results
            self._update_order_record(
                order_record, order_result, OrderStatusEnum.FILLED
            )

            logger.info(f"SELL order executed: {order_result}")

        except Exception as e:
            logger.error(f"Failed to execute SELL order: {e}")
            if order_record:
                self._update_order_record(
                    order_record, None, OrderStatusEnum.FAILED, str(e)
                )
            raise

    def _create_order_record(
        self,
        symbol: str,
        order_type: str,
        volume: float,
        requested_price: float,
        sl: float,
        tp: float,
        comment: str,
        decision: dict,
    ) -> Order:
        """Create an order record in the database"""
        try:
            with get_db_session() as session:
                order = Order(
                    order_id=f"PENDING-{random.randint(100000, 999999)}",  # Temporary ID
                    symbol=symbol,
                    order_type=order_type,
                    volume=volume,
                    requested_price=requested_price,
                    sl=sl,
                    tp=tp,
                    comment=comment,
                    job_id=self.current_job_id,
                    bot_decision=json.dumps(decision),
                    status=OrderStatusEnum.PENDING,
                )
                session.add(order)
                session.commit()
                session.refresh(order)
                return order
        except Exception as e:
            logger.error(f"Failed to create order record: {e}")
            raise

    def _update_order_record(
        self,
        order: Order,
        order_result: Optional[dict],
        status: OrderStatusEnum,
        error_message: Optional[str] = None,
    ) -> None:
        """Update order record with execution results"""
        try:
            with get_db_session() as session:
                # Get the order from database
                db_order = session.query(Order).filter(Order.id == order.id).first()
                if db_order:
                    # Update status
                    db_order.status = status

                    # Update with MT5 results if successful
                    if order_result:
                        db_order.order_id = str(
                            order_result.get("order_id", db_order.order_id)
                        )
                        db_order.deal_id = str(order_result.get("deal_id", ""))
                        db_order.executed_price = order_result.get("price")
                        db_order.profit = order_result.get("profit", 0.0)
                        db_order.commission = order_result.get("commission", 0.0)

                    # Set error message if failed
                    if error_message:
                        db_order.error_message = error_message

                    session.add(db_order)
                    session.commit()

        except Exception as e:
            logger.error(f"Failed to update order record: {e}")
            # Don't raise here to avoid masking the original error
