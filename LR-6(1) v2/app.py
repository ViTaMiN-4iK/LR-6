"""
Flask приложение "Hello World".
Соответствует PEP8, использует ООП и функциональный подход.
"""

from flask import Flask, render_template, jsonify, request
from typing import Dict, Any, Optional
from functools import wraps
from datetime import datetime


class Config:
    """Конфигурация приложения."""
    
    # Базовые настройки
    APP_NAME = "Hello World Flask"
    DEBUG = True
    SECRET_KEY = "hello-world-secret-key-123"
    
    # Настройки сообщений
    DEFAULT_GREETING = "Hello, World!"
    SUPPORTED_LANGUAGES = ["en", "ru", "es", "fr", "de"]


class HelloWorldApp:
    """Основной класс приложения Hello World."""
    
    def __init__(self, config_class: type = Config):
        """
        Инициализация приложения.
        
        Args:
            config_class: Класс конфигурации
        """
        self.config = config_class()
        self.app = Flask(__name__)
        self.app.config.from_object(self.config)
        
        self._setup_routes()
        self._setup_template_filters()
        self._setup_error_handlers()
    
    def _setup_routes(self) -> None:
        """Настройка маршрутов приложения."""
        
        # ========== GET / - Главная страница ==========
        @self.app.route('/')
        def home() -> str:
            """
            Главная страница с приветствием.
            
            Returns:
                HTML страница с приветствием
            """
            greeting = self._get_greeting(request)
            return render_template('index.html', greeting=greeting)
        
        # ========== GET /api/hello - JSON API ==========
        @self.app.route('/api/hello')
        def api_hello() -> Dict[str, Any]:
            """
            API endpoint для получения приветствия.
            
            Returns:
                JSON с приветствием и метаданными
            """
            greeting = self._get_greeting(request)
            
            return {
                'status': 'success',
                'message': greeting,
                'timestamp': datetime.now().isoformat(),
                'language': request.args.get('lang', 'en'),
                'app': self.config.APP_NAME
            }
        
        # ========== POST /api/hello - Создание кастомного приветствия ==========
        @self.app.route('/api/hello', methods=['POST'])
        def api_create_greeting() -> Dict[str, Any]:
            """
            API endpoint для создания кастомного приветствия.
            
            Returns:
                JSON с созданным приветствием
            """
            data = request.get_json()
            
            if not data or 'name' not in data:
                return {
                    'status': 'error',
                    'message': 'Поле "name" обязательно',
                    'code': 400
                }, 400
            
            name = data.get('name', '').strip()
            language = data.get('lang', 'en')
            
            greeting = self._format_greeting(name, language)
            
            return {
                'status': 'success',
                'message': greeting,
                'created': True,
                'timestamp': datetime.now().isoformat(),
                'code': 201
            }, 201
        
        # ========== GET /health - Проверка состояния ==========
        @self.app.route('/health')
        def health_check() -> Dict[str, Any]:
            """
            Endpoint для проверки здоровья приложения.
            
            Returns:
                JSON с состоянием приложения
            """
            return {
                'status': 'healthy',
                'app': self.config.APP_NAME,
                'timestamp': datetime.now().isoformat(),
                'version': '1.0.0'
            }
    
    def _setup_template_filters(self) -> None:
        """Настройка фильтров для шаблонов."""
        
        @self.app.template_filter('format_datetime')
        def format_datetime(value: datetime, fmt: str = '%Y-%m-%d %H:%M:%S') -> str:
            """
            Форматирование даты для шаблонов.
            
            Args:
                value: Объект datetime
                fmt: Строка формата
                
            Returns:
                Отформатированная строка даты
            """
            return value.strftime(fmt) if value else ''
    
    def _setup_error_handlers(self) -> None:
        """Настройка обработчиков ошибок."""
        
        @self.app.errorhandler(404)
        def page_not_found(error) -> tuple:
            """Обработка ошибки 404."""
            return jsonify({
                'status': 'error',
                'code': 404,
                'message': 'Страница не найдена',
                'timestamp': datetime.now().isoformat()
            }), 404
        
        @self.app.errorhandler(500)
        def internal_error(error) -> tuple:
            """Обработка ошибки 500."""
            return jsonify({
                'status': 'error',
                'code': 500,
                'message': 'Внутренняя ошибка сервера',
                'timestamp': datetime.now().isoformat()
            }), 500
    
    def _get_greeting(self, req) -> str:
        """
        Получить приветствие на основе запроса.
        
        Args:
            req: Объект запроса Flask
            
        Returns:
            Строка приветствия
        """
        name = req.args.get('name', '').strip()
        language = req.args.get('lang', 'en')
        
        if name:
            return self._format_greeting(name, language)
        
        return self.config.DEFAULT_GREETING
    
    def _format_greeting(self, name: str, language: str = 'en') -> str:
        """
        Форматировать приветствие с именем.
        
        Args:
            name: Имя для приветствия
            language: Язык приветствия
            
        Returns:
            Отформатированное приветствие
        """
        greetings = {
            'en': f"Hello, {name}!",
            'ru': f"Привет, {name}!",
            'es': f"¡Hola, {name}!",
            'fr': f"Bonjour, {name}!",
            'de': f"Hallo, {name}!"
        }
        
        return greetings.get(language, f"Hello, {name}!")
    
    def run(self, host: str = '127.0.0.1', port: int = 5000) -> None:
        """
        Запуск приложения.
        
        Args:
            host: Хост для запуска
            port: Порт для запуска
        """
        print(f"🚀 Запуск {self.config.APP_NAME}")
        print(f"🌐 Адрес: http://{host}:{port}")
        print(f"📡 Доступные endpoints:")
        print(f"  GET  /              - Главная страница")
        print(f"  GET  /api/hello     - API приветствие")
        print(f"  POST /api/hello     - Создание приветствия")
        print(f"  GET  /health        - Проверка состояния")
        print(f"\n🔧 Примеры запросов:")
        print(f"  http://{host}:{port}/?name=John&lang=ru")
        print(f"  http://{host}:{port}/api/hello?name=Jane&lang=es")
        
        self.app.run(host=host, port=port, debug=self.config.DEBUG)


# ==================== ФУНКЦИОНАЛЬНЫЙ ПОДХОД ====================

def validate_language(lang: str, supported_langs: list) -> bool:
    """
    Проверка поддерживаемого языка.
    
    Args:
        lang: Код языка для проверки
        supported_langs: Список поддерживаемых языков
        
    Returns:
        True если язык поддерживается, иначе False
    """
    return lang in supported_langs


def process_greeting_request(params: Dict[str, str], config: Config) -> Dict[str, Any]:
    """
    Обработка параметров запроса для приветствия.
    
    Args:
        params: Параметры запроса
        config: Конфигурация приложения
        
    Returns:
        Словарь с результатами обработки
    """
    # Использование map для обработки параметров
    cleaned_params = {k: v.strip() for k, v in params.items()}
    
    # Использование filter для валидации
    valid_params = dict(filter(lambda item: item[1], cleaned_params.items()))
    
    name = valid_params.get('name', '')
    language = valid_params.get('lang', 'en')
    
    is_valid_lang = validate_language(language, config.SUPPORTED_LANGUAGES)
    
    if name:
        greeting = f"Hello, {name}!" if language == 'en' else f"Привет, {name}!"
    else:
        greeting = config.DEFAULT_GREETING
    
    return {
        'greeting': greeting,
        'name_provided': bool(name),
        'language': language if is_valid_lang else 'en',
        'is_valid_language': is_valid_lang,
        'timestamp': datetime.now()
    }


# ==================== ДЕКОРАТОРЫ ====================

def log_request(func):
    """
    Декоратор для логирования запросов.
    
    Args:
        func: Функция для декорирования
        
    Returns:
        Обернутая функция
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        print(f"[{datetime.now()}] {request.method} {request.path}")
        return func(*args, **kwargs)
    return wrapper


# ==================== ЗАПУСК ПРИЛОЖЕНИЯ ====================

def create_app(config_class=Config):
    """
    Фабрика приложений для использования с WSGI серверами.
    
    Args:
        config_class: Класс конфигурации
        
    Returns:
        Flask приложение
    """
    app_instance = HelloWorldApp(config_class)
    return app_instance.app


def demonstrate_functional_approach():
    """Демонстрация функционального подхода."""
    print("\n🔧 Демонстрация функционального программирования:")
    
    config = Config()
    test_params = [
        {'name': 'John', 'lang': 'en'},
        {'name': '', 'lang': 'ru'},
        {'name': 'Maria', 'lang': 'es'},
        {'name': 'Hans', 'lang': 'xx'}  # Неподдерживаемый язык
    ]
    
    # Использование map для обработки всех тестовых параметров
    results = list(map(lambda p: process_greeting_request(p, config), test_params))
    
    for i, result in enumerate(results, 1):
        print(f"  Тест {i}:")
        print(f"    Приветствие: {result['greeting']}")
        print(f"    Имя указано: {result['name_provided']}")
        print(f"    Язык валиден: {result['is_valid_language']}")
        print(f"    Время: {result['timestamp'].strftime('%H:%M:%S')}")


if __name__ == '__main__':
    # Демонстрация функционального подхода
    demonstrate_functional_approach()
    print()
    
    # Создание и запуск приложения
    hello_app = HelloWorldApp()
    hello_app.run()