"""
Простая конфигурация приложения.
"""


class Config:
    """Класс конфигурации."""
    
    # Настройки Bootstrap
    BOOTSTRAP_VERSION = '5.3.0'
    BOOTSTRAP_CSS = f'https://cdn.jsdelivr.net/npm/bootstrap@{BOOTSTRAP_VERSION}/dist/css/bootstrap.min.css'
    BOOTSTRAP_JS = f'https://cdn.jsdelivr.net/npm/bootstrap@{BOOTSTRAP_VERSION}/dist/js/bootstrap.bundle.min.js'
    
    # Настройки сайта
    SITE_NAME = 'Мой Bootstrap сайт'
    SITE_YEAR = 2024
    DEBUG = True