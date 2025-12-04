"""
Конфигурация приложения Hello World.
"""


class Config:
    """Основная конфигурация."""
    
    # Основные настройки
    APP_NAME = "Hello World Flask"
    DEBUG = True
    SECRET_KEY = "hello-world-secret-key-123"
    
    # Настройки сообщений
    DEFAULT_GREETING = "Hello, World!"
    SUPPORTED_LANGUAGES = ["en", "ru", "es", "fr", "de"]
    
    # Настройки сервера
    HOST = "127.0.0.1"
    PORT = 5000


class DevelopmentConfig(Config):
    """Конфигурация для разработки."""
    DEBUG = True


class ProductionConfig(Config):
    """Конфигурация для продакшена."""
    DEBUG = False
    SECRET_KEY = "change-this-in-production"