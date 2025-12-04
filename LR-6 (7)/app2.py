"""
Простое FastAPI приложение.
Возвращает JSON данные.
"""

from fastapi import FastAPI
import uvicorn

app = FastAPI()

# Данные для API
items = [
    {"id": 1, "name": "Item 1", "active": True},
    {"id": 2, "name": "Item 2", "active": True},
    {"id": 3, "name": "Item 3", "active": False},
]


@app.get("/")
async def root():
    """Главная страница."""
    return {"message": "Hello FastAPI"}


@app.get("/items")
async def get_items():
    """Получить все элементы."""
    return {"items": items}


@app.get("/items/{item_id}")
async def get_item(item_id: int):
    """Получить элемент по ID."""
    for item in items:
        if item["id"] == item_id:
            return {"item": item}
    return {"error": "Item not found"}


if __name__ == "__main__":
    print("🚀 FastAPI запущен: http://127.0.0.1:8000")
    print("📖 Документация: http://127.0.0.1:8000/docs")
    uvicorn.run(app, host="127.0.0.1", port=8000)