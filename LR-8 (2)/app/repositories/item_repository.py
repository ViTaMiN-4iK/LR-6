from typing import List, Optional, Dict
from datetime import datetime
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemUpdate, ItemStatus


class ItemRepository:
    """Репозиторий для работы с товарами"""
    
    def __init__(self):
        self._items: Dict[int, Item] = {}
        self._counter = 1
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        """Инициализация тестовыми данными"""
        sample_items = [
            ItemCreate(
                name="Ноутбук Gaming",
                description="Игровой ноутбук с RTX 4060",
                price=89999.99,
                quantity=10,
                category="Электроника",
                status=ItemStatus.AVAILABLE
            ),
            ItemCreate(
                name="Смартфон",
                description="Флагманский смартфон",
                price=69999.99,
                quantity=0,
                category="Электроника",
                status=ItemStatus.OUT_OF_STOCK
            ),
            ItemCreate(
                name="Книга по Python",
                description="Программирование на Python",
                price=1999.99,
                quantity=50,
                category="Книги",
                status=ItemStatus.AVAILABLE
            ),
        ]
        
        for item_data in sample_items:
            self.create(item_data)
    
    def get_all(self) -> List[Item]:
        """Получить все товары"""
        return list(self._items.values())
    
    def get_by_id(self, item_id: int) -> Optional[Item]:
        """Получить товар по ID"""
        return self._items.get(item_id)
    
    def get_by_category(self, category: str) -> List[Item]:
        """Получить товары по категории"""
        return [item for item in self._items.values() 
                if item.category.lower() == category.lower()]
    
    def create(self, item_data: ItemCreate) -> Item:
        """Создать новый товар"""
        item_id = self._counter
        self._counter += 1
        
        now = datetime.now()
        item = Item(
            id=item_id,
            name=item_data.name,
            description=item_data.description,
            price=item_data.price,
            quantity=item_data.quantity,
            category=item_data.category,
            status=item_data.status.value,
            created_at=now,
            updated_at=now
        )
        
        self._items[item_id] = item
        return item
    
    def update(self, item_id: int, item_data: ItemUpdate) -> Optional[Item]:
        """Обновить товар"""
        if item_id not in self._items:
            return None
        
        item = self._items[item_id]
        
        # Обновляем только переданные поля
        if item_data.name is not None:
            item.name = item_data.name
        if item_data.description is not None:
            item.description = item_data.description
        if item_data.price is not None:
            item.price = item_data.price
        if item_data.quantity is not None:
            item.quantity = item_data.quantity
        if item_data.status is not None:
            item.status = item_data.status.value
        if item_data.category is not None:
            item.category = item_data.category
        
        item.updated_at = datetime.now()
        return item
    
    def delete(self, item_id: int) -> bool:
        """Удалить товар"""
        if item_id in self._items:
            del self._items[item_id]
            return True
        return False