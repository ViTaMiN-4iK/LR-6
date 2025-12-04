"""
Простое Flask приложение с Bootstrap.
Исправленная версия с правильной обработкой шаблонов.
"""

from flask import Flask, render_template, g
import datetime


class Config:
    """Простая конфигурация."""
    SITE_NAME = "Мой Bootstrap сайт"
    SITE_YEAR = 2024
    BOOTSTRAP_VERSION = "5.3.0"
    DEBUG = True


class SimpleFlaskApp:
    """Простой класс Flask приложения."""
    
    def __init__(self):
        """Инициализация приложения."""
        self.app = Flask(__name__)
        self.config = Config()
        self._setup_app()
        self._setup_routes()
    
    def _setup_app(self):
        """Настройка приложения."""
        self.app.config.from_object(self.config)
        
        @self.app.context_processor
        def inject_config():
            """Добавить конфигурацию во все шаблоны."""
            return {
                'config': self.config,
                'current_year': datetime.datetime.now().year
            }
    
    def _setup_routes(self):
        """Настройка маршрутов."""
        
        @self.app.route('/')
        def home():
            """Главная страница."""
            cards = self._get_sample_cards()
            return render_template('index.html', cards=cards)
        
        @self.app.route('/about')
        def about():
            """Страница 'О нас'."""
            team_members = [
                {'name': 'Алексей', 'role': 'Разработчик'},
                {'name': 'Мария', 'role': 'Дизайнер'},
                {'name': 'Иван', 'role': 'Тестировщик'}
            ]
            return render_template('about.html', team=team_members)
        
        @self.app.route('/contact')
        def contact():
            """Страница 'Контакты'."""
            return render_template('contact.html')
    
    @staticmethod
    def _get_sample_cards():
        """Получить пример карточек."""
        return [
            {
                'title': 'Карточка 1',
                'description': 'Содержимое первой карточки. Bootstrap делает создание сайтов простым и быстрым.',
                'col_class': 'col-12 col-md-8 col-lg-12',
                'buttons': [
                    {'text': 'Подробнее', 'class': 'btn-primary'},
                    {'text': 'Дополнительно', 'class': 'btn-outline-secondary'}
                ]
            },
            {
                'title': 'Карточка 2',
                'description': 'Содержимое второй карточки. Кнопки теперь по центру.',
                'col_class': 'col-12 col-md-8 col-lg-6',
                'buttons': [
                    {'text': 'Большая кнопка', 'class': 'btn-success btn-lg'}
                ]
            },
            {
                'title': 'Карточка 3',
                'description': 'Содержимое третьей карточки. Все элементы выровнены по центру.',
                'col_class': 'col-12 col-md-8 col-lg-6',
                'buttons': [
                    {'text': 'Предупреждение', 'class': 'btn-warning'},
                    {'text': 'Опасность', 'class': 'btn-danger'},
                    {'text': 'Информация', 'class': 'btn-info'}
                ]
            }
        ]
    
    def run(self, host='127.0.0.1', port=5000):
        """Запуск приложения."""
        print(f"🚀 Запуск приложения на http://{host}:{port}")
        print("📁 Проверьте структуру папок:")
        print("  simple_bootstrap/")
        print("  ├── app.py")
        print("  └── templates/")
        print("      ├── base.html")
        print("      ├── index.html")
        print("      ├── about.html")
        print("      └── contact.html")
        print()
        print("🔄 Перезапустите сервер после создания файлов!")
        self.app.run(debug=self.config.DEBUG, host=host, port=port)


# Функциональный подход для демонстрации
def format_cards_info(cards):
    """Форматирование информации о карточках."""
    total_cards = len(cards)
    total_buttons = sum(len(card.get('buttons', [])) for card in cards)
    avg_buttons = total_buttons / total_cards if total_cards > 0 else 0
    
    return {
        'total_cards': total_cards,
        'total_buttons': total_buttons,
        'avg_buttons': avg_buttons
    }


if __name__ == '__main__':
    # Создаем экземпляр приложения
    app = SimpleFlaskApp()
    
    # Демонстрация функционального подхода
    sample_cards = app._get_sample_cards()
    cards_info = format_cards_info(sample_cards)
    
    print("📊 Информация о карточках:")
    print(f"  Всего карточек: {cards_info['total_cards']}")
    print(f"  Всего кнопок: {cards_info['total_buttons']}")
    print(f"  Среднее кнопок на карточку: {cards_info['avg_buttons']:.1f}")
    print()
    
    # Запускаем приложение
    app.run()