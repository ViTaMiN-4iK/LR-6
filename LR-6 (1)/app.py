"""
Простое Flask приложение "Hello World".
Соответствует PEP8 и использует ООП.
"""

from flask import Flask, render_template


class HelloWorldApp:
    """Простой класс приложения Hello World."""
    
    def __init__(self):
        """Инициализация приложения."""
        self.app = Flask(__name__)
        self._setup_routes()
    
    def _setup_routes(self):
        """Настройка маршрутов."""
        
        @self.app.route('/')
        def home():
            """Главная страница."""
            return render_template('index.html')
    
    def run(self, host='127.0.0.1', port=5000):
        """Запуск приложения."""
        print(f"🚀 Запуск Hello World приложения")
        print(f"🌐 Адрес: http://{host}:{port}")
        self.app.run(host=host, port=port, debug=True)


if __name__ == '__main__':
    app = HelloWorldApp()
    app.run()