from pydantic import BaseModel, Field
from typing import List
from datetime import datetime
from enum import Enum


class OrderStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class OrderItem(BaseModel):
    """Товар в заказе"""
    item_id: int
    quantity: int = Field(..., gt=0)
    price: float = Field(..., gt=0)


class OrderCreate(BaseModel):
    """Схема для создания заказа"""
    customer_name: str = Field(..., min_length=1, max_length=100)
    customer_email: str = Field(..., pattern=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    items: List[OrderItem] = Field(..., min_items=1)
    shipping_address: str = Field(..., min_length=5, max_length=200)


class OrderResponse(BaseModel):
    """Схема для ответа с заказом"""
    id: int
    customer_name: str
    customer_email: str
    items: List[OrderItem]
    total_amount: float
    status: OrderStatus
    shipping_address: str
    created_at: datetime
    updated_at: datetime | None = None