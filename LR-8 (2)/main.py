from fastapi import FastAPI
from fastapi.responses import JSONResponse
from app.api.routes import router
import uvicorn


# Создание приложения FastAPI
app = FastAPI(
    title="Online Store API",
    description="Простой API для интернет-магазина с использованием Pydantic схем",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Подключение роутера
app.include_router(router, prefix="/api/v1")

# Глобальный обработчик ошибок
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": str(exc),
            "path": request.url.path
        }
    )

# Стартовая страница
@app.get("/")
async def root():
    return {
        "message": "Добро пожаловать в Online Store API!",
        "docs": "/docs",
        "api_version": "1.0",
        "endpoints": [
            "/api/v1/items - Работа с товарами",
            "/docs - Интерактивная документация"
        ]
    }


if __name__ == "__main__":
    print("🚀 Запуск Online Store API...")
    print("📚 Документация: http://localhost:8000/docs")
    print("🌐 API: http://localhost:8000/api/v1/items")
    
    uvicorn.run(
        "main:app",  # <-- Измените эту строку!
        host="0.0.0.0",
        port=8000,
        reload=True
    )