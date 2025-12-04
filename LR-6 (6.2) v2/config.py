"""
Конфигурация приложения чата.
"""


class Config:
    """Конфигурация приложения."""
    
    # Настройки сервера
    HOST = "127.0.0.1"
    PORT = 8000
    DEBUG = True
    
    # Настройки чата
    MAX_MESSAGE_LENGTH = 1000
    MAX_USERNAME_LENGTH = 20
    MESSAGE_HISTORY_LIMIT = 500
    PING_INTERVAL = 30  # секунды
    
    # Настройки WebSocket
    WEBSOCKET_PING_TIMEOUT = 5
    WEBSOCKET_CLOSE_TIMEOUT = 10


class DevelopmentConfig(Config):
    """Конфигурация для разработки."""
    DEBUG = True


class ProductionConfig(Config):
    """Конфигурация для продакшена."""
    DEBUG = False