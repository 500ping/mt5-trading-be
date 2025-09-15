from sqlalchemy import Enum, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.enums.order_enum import OrderStatusEnum
from src.models.base import BaseModel


class Order(BaseModel):
    __tablename__ = "orders"

    # MT5 Order Information
    order_id: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    deal_id: Mapped[str] = mapped_column(
        String(100), nullable=True, index=True
    )  # MT5 deal ID
    symbol: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    order_type: Mapped[str] = mapped_column(
        String(10), nullable=False
    )  # BUY, SELL, BUY_LIMIT, etc.
    volume: Mapped[float] = mapped_column(Float, nullable=False)

    # Price Information
    requested_price: Mapped[float] = mapped_column(
        Float, nullable=True
    )  # Originally requested price
    executed_price: Mapped[float] = mapped_column(
        Float, nullable=True
    )  # Actual execution price
    sl: Mapped[float] = mapped_column(Float, nullable=True)  # Stop Loss
    tp: Mapped[float] = mapped_column(Float, nullable=True)  # Take Profit

    # Order Parameters
    deviation: Mapped[int] = mapped_column(
        Integer, nullable=True, default=20
    )  # Deviation in points
    magic_number: Mapped[int] = mapped_column(Integer, nullable=True, default=234000)
    comment: Mapped[str] = mapped_column(String(255), nullable=True)

    # Trading Bot Context
    job_id: Mapped[int] = mapped_column(
        Integer, nullable=True, index=True
    )  # Link to job that created this order
    bot_decision: Mapped[str] = mapped_column(
        Text, nullable=True
    )  # JSON of the bot's decision data

    # Order Status and Results
    status: Mapped[str] = mapped_column(
        Enum(OrderStatusEnum),
        default=OrderStatusEnum.PENDING,
        nullable=False,
        index=True,
    )
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    # Financial Information
    profit: Mapped[float] = mapped_column(
        Float, nullable=True
    )  # Profit/Loss when closed
    commission: Mapped[float] = mapped_column(
        Float, nullable=True
    )  # Commission charged
    swap: Mapped[float] = mapped_column(Float, nullable=True)  # Swap charges

    def __repr__(self):
        return (
            f"<Order(id={self.order_id}, symbol={self.symbol}, type={self.order_type},"
            f" status={self.status})>"
        )
