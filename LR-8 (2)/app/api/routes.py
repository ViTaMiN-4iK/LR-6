from fastapi import APIRouter, HTTPException, Depends, status
from typing import List, Optional
from app.services.item_service import ItemService
from app.repositories.item_repository import ItemRepository
from app.schemas.item import ItemCreate, ItemUpdate, ItemResponse


# Создаем роутер
router = APIRouter()

# Dependency Injection функции
def get_item_repository():
    """Получить репозиторий товаров"""
    return ItemRepository()

def get_item_service(repository: ItemRepository = Depends(get_item_repository)):
    """Получить сервис товаров"""
    return ItemService(repository)


@router.get("/")
async def read_root():
    """Корневой эндпоинт API"""
    return {
        "message": "Online Store API",
        "version": "1.0.0",
        "endpoints": {
            "items": "/api/v1/items",
            "docs": "/docs"
        }
    }


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check():
    """Проверка здоровья API"""
    return {"status": "healthy"}


@router.get("/items", response_model=List[ItemResponse])
async def get_items(
    service: ItemService = Depends(get_item_service),
    category: Optional[str] = None
):
    """
    Получить список товаров.
    
    - **category**: Фильтр по категории (опционально)
    """
    if category:
        return service.get_items_by_category(category)
    return service.get_all_items()


@router.get("/items/{item_id}", response_model=ItemResponse)
async def get_item(
    item_id: int,
    service: ItemService = Depends(get_item_service)
):
    """
    Получить товар по ID.
    
    - **item_id**: ID товара (целое число)
    """
    item = service.get_item_by_id(item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар с ID {item_id} не найден"
        )
    return item


@router.post("/items", 
             response_model=ItemResponse, 
             status_code=status.HTTP_201_CREATED)
async def create_item(
    item: ItemCreate,
    service: ItemService = Depends(get_item_service)
):
    """
    Создать новый товар.
    
    Требуемые поля:
    - **name**: Название товара (1-100 символов)
    - **price**: Цена (больше 0)
    - **quantity**: Количество (больше или равно 0)
    - **category**: Категория (1-50 символов)
    
    Опциональные поля:
    - **description**: Описание (до 500 символов)
    - **status**: Статус (available, out_of_stock, discontinued)
    """
    try:
        return service.create_item(item)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.put("/items/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: int,
    item_update: ItemUpdate,
    service: ItemService = Depends(get_item_service)
):
    """
    Обновить товар.
    
    Можно обновить любое поле частично.
    
    - **item_id**: ID товара для обновления
    """
    try:
        item = service.update_item(item_id, item_update)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Товар с ID {item_id} не найден"
            )
        return item
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/items/{item_id}", 
               status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: int,
    service: ItemService = Depends(get_item_service)
):
    """
    Удалить товар.
    
    - **item_id**: ID товара для удаления
    """
    if not service.delete_item(item_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар с ID {item_id} не найден"
        )