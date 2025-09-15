from enum import Enum


class OrderStatusEnum(str, Enum):
    """Enum for order status values"""

    PENDING = "PENDING"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    PARTIAL_FILL = "PARTIAL_FILL"
    FAILED = "FAILED"
