"""
Простое FastAPI приложение с JSON endpoint.
Соответствует PEP8, использует ООП и функциональный подход.
"""

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from enum import Enum
import uvicorn


class Status(str, Enum):
    """Статус для JSON ответа."""
    SUCCESS = "success"
    ERROR = "error"


class DataModel(BaseModel):
    """Модель данных для JSON ответа."""
    id: int
    name: str
    description: Optional[str] = None
    is_active: bool = True


class JsonResponse(BaseModel):
    """Базовая модель JSON ответа."""
    status: Status
    message: str
    timestamp: datetime
    data: Optional[dict] = None


class FastAPIApp:
    """Основной класс FastAPI приложения."""
    
    def __init__(self):
        """Инициализация приложения."""
        self.app = FastAPI(
            title="JSON API",
            description="Простое FastAPI приложение с JSON endpoint",
            version="1.0.0"
        )
        
        self._setup_routes()
        self._setup_sample_data()
    
    def _setup_sample_data(self):
        """Инициализация тестовых данных."""
        self.sample_items = [
            DataModel(id=1, name="Item 1", description="Первый элемент"),
            DataModel(id=2, name="Item 2", description="Второй элемент"),
            DataModel(id=3, name="Item 3", is_active=False),
        ]
    
    def _setup_routes(self):
        """Настройка маршрутов приложения."""
        
        @self.app.get("/", response_model=JsonResponse)
        async def root():
            """
            Корневой endpoint.
            
            Returns:
                JSON с приветственным сообщением
            """
            return self._create_response(
                message="Добро пожаловать в JSON API",
                data={"endpoints": ["/", "/items", "/items/{id}", "/health"]}
            )
        
        @self.app.get("/items", response_model=JsonResponse)
        async def get_items(
            active_only: bool = Query(False, description="Только активные элементы"),
            limit: int = Query(10, ge=1, le=100, description="Лимит элементов")
        ):
            """
            Получить список элементов.
            
            Args:
                active_only: Фильтр по активности
                limit: Максимальное количество элементов
                
            Returns:
                JSON со списком элементов
            """
            items = self.sample_items
            
            if active_only:
                items = self._filter_active_items(items)
            
            items = items[:limit]
            
            return self._create_response(
                message=f"Найдено {len(items)} элементов",
                data={"items": [item.dict() for item in items]}
            )
        
        @self.app.get("/items/{item_id}", response_model=JsonResponse)
        async def get_item(item_id: int):
            """
            Получить элемент по ID.
            
            Args:
                item_id: ID элемента
                
            Returns:
                JSON с элементом или ошибкой
            """
            item = self._find_item_by_id(item_id)
            
            if not item:
                raise HTTPException(
                    status_code=404,
                    detail="Элемент не найден"
                )
            
            return self._create_response(
                message="Элемент найден",
                data={"item": item.dict()}
            )
        
        @self.app.get("/health", response_model=JsonResponse)
        async def health_check():
            """
            Проверка здоровья приложения.
            
            Returns:
                JSON с состоянием приложения
            """
            return self._create_response(
                message="Приложение работает",
                data={
                    "status": "healthy",
                    "timestamp": datetime.now().isoformat()
                }
            )
    
    def _create_response(
        self,
        message: str,
        status: Status = Status.SUCCESS,
        data: Optional[dict] = None
    ) -> JsonResponse:
        """
        Создать JSON ответ.
        
        Args:
            message: Сообщение ответа
            status: Статус ответа
            data: Данные ответа
            
        Returns:
            Объект JSON ответа
        """
        return JsonResponse(
            status=status,
            message=message,
            timestamp=datetime.now(),
            data=data
        )
    
    def _find_item_by_id(self, item_id: int) -> Optional[DataModel]:
        """
        Найти элемент по ID.
        
        Args:
            item_id: ID элемента
            
        Returns:
            Найденный элемент или None
        """
        for item in self.sample_items:
            if item.id == item_id:
                return item
        return None
    
    def _filter_active_items(self, items: List[DataModel]) -> List[DataModel]:
        """
        Отфильтровать активные элементы.
        
        Args:
            items: Список элементов
            
        Returns:
            Отфильтрованный список активных элементов
        """
        # Функциональный подход с filter
        return list(filter(lambda item: item.is_active, items))
    
    def run(self, host: str = "127.0.0.1", port: int = 8000):
        """
        Запуск приложения.
        
        Args:
            host: Хост для запуска
            port: Порт для запуска
        """
        print(f"🚀 Запуск FastAPI приложения")
        print(f"🌐 Адрес: http://{host}:{port}")
        print(f"📖 Документация:")
        print(f"  Swagger UI: http://{host}:{port}/docs")
        print(f"  ReDoc: http://{host}:{port}/redoc")
        print(f"\n📡 Доступные endpoints:")
        print(f"  GET /          - Корневой endpoint")
        print(f"  GET /items     - Список элементов")
        print(f"  GET /items/{{id}} - Элемент по ID")
        print(f"  GET /health    - Проверка здоровья")
        
        uvicorn.run(self.app, host=host, port=port)


# Функциональный подход для утилит
def format_datetime(dt: datetime) -> str:
    """
    Форматирование даты для вывода.
    
    Args:
        dt: Объект datetime
        
    Returns:
        Отформатированная строка
    """
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def validate_item_data(data: dict) -> tuple[bool, List[str]]:
    """
    Валидация данных элемента.
    
    Args:
        data: Данные для валидации
        
    Returns:
        Кортеж (валидность, список ошибок)
    """
    errors = []
    
    # Использование map для проверки обязательных полей
    required_fields = ["id", "name"]
    missing_fields = list(
        filter(lambda field: field not in data, required_fields)
    )
    
    if missing_fields:
        errors.append(f"Отсутствуют поля: {', '.join(missing_fields)}")
    
    # Проверка типов
    if "id" in data and not isinstance(data["id"], int):
        errors.append("Поле 'id' должно быть числом")
    
    if "name" in data and not isinstance(data["name"], str):
        errors.append("Поле 'name' должно быть строкой")
    
    return len(errors) == 0, errors


if __name__ == "__main__":
    # Демонстрация функционального подхода
    print("🔧 Демонстрация функционального программирования:")
    
    # Тест валидации
    test_data = [
        {"id": 1, "name": "Test"},
        {"id": "invalid", "name": 123},
        {"name": "Missing ID"}
    ]
    
    for i, data in enumerate(test_data, 1):
        is_valid, errors = validate_item_data(data)
        print(f"  Тест {i}: {data}")
        print(f"    Валидность: {is_valid}")
        print(f"    Ошибки: {errors if errors else 'Нет'}")
    
    print()
    
    # Создание и запуск приложения
    app = FastAPIApp()
    app.run()