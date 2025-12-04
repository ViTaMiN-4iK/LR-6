from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from enum import Enum


class ItemStatus(str, Enum):
    AVAILABLE = "available"
    OUT_OF_STOCK = "out_of_stock"
    DISCONTINUED = "discontinued"


class ItemBase(BaseModel):
    """Базовая схема товара"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: float = Field(..., gt=0)
    quantity: int = Field(..., ge=0)
    category: str = Field(..., min_length=1, max_length=50)


class ItemCreate(ItemBase):
    """Схема для создания товара"""
    status: ItemStatus = ItemStatus.AVAILABLE


class ItemUpdate(BaseModel):
    """Схема для обновления товара"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: Optional[float] = Field(None, gt=0)
    quantity: Optional[int] = Field(None, ge=0)
    status: Optional[ItemStatus] = None
    category: Optional[str] = Field(None, min_length=1, max_length=50)


class ItemResponse(ItemBase):
    """Схема для ответа с товаром"""
    id: int
    status: ItemStatus
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)