from typing import List, Optional
from app.repositories.item_repository import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate, ItemResponse, ItemStatus


class ItemService:
    """Сервис для работы с товарами"""
    
    def __init__(self, repository: ItemRepository):
        self.repository = repository
    
    def get_all_items(self) -> List[ItemResponse]:
        """Получить все товары"""
        items = self.repository.get_all()
        return [ItemResponse.model_validate(item) for item in items]
    
    def get_item_by_id(self, item_id: int) -> Optional[ItemResponse]:
        """Получить товар по ID"""
        item = self.repository.get_by_id(item_id)
        if item:
            return ItemResponse.model_validate(item)
        return None
    
    def get_items_by_category(self, category: str) -> List[ItemResponse]:
        """Получить товары по категории"""
        items = self.repository.get_by_category(category)
        return [ItemResponse.model_validate(item) for item in items]
    
    def create_item(self, item_data: ItemCreate) -> ItemResponse:
        """Создать новый товар"""
        # Бизнес-логика: проверка цены
        if item_data.price > 1000000:
            raise ValueError("Цена товара не может превышать 1,000,000")
        
        # Бизнес-логика: проверка количества
        if item_data.quantity > 10000:
            raise ValueError("Количество товара не может превышать 10,000")
        
        # Автоматическое обновление статуса при нулевом количестве
        if item_data.quantity == 0:
            item_data.status = ItemStatus.OUT_OF_STOCK
        
        item = self.repository.create(item_data)
        return ItemResponse.model_validate(item)
    
    def update_item(self, item_id: int, item_data: ItemUpdate) -> Optional[ItemResponse]:
        """Обновить товар"""
        # Бизнес-логика: проверка цены
        if item_data.price is not None and item_data.price > 1000000:
            raise ValueError("Цена товара не может превышать 1,000,000")
        
        # Бизнес-логика: проверка количества
        if item_data.quantity is not None and item_data.quantity > 10000:
            raise ValueError("Количество товара не может превышать 10,000")
        
        # Автоматическое обновление статуса
        if item_data.quantity is not None:
            if item_data.quantity == 0:
                item_data.status = ItemStatus.OUT_OF_STOCK
            elif item_data.quantity > 0 and (item_data.status is None or item_data.status != ItemStatus.DISCONTINUED):
                item_data.status = ItemStatus.AVAILABLE
        
        item = self.repository.update(item_id, item_data)
        if item:
            return ItemResponse.model_validate(item)
        return None
    
    def delete_item(self, item_id: int) -> bool:
        """Удалить товар"""
        return self.repository.delete(item_id)