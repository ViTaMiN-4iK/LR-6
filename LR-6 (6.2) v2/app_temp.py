"""
Приложение чат на WebSocket с использованием FastAPI.
Соответствует PEP8, использует ООП и функциональный подход.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Optional, Set
from uuid import uuid4

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, ConfigDict
import uvicorn


# ==================== МОДЕЛИ ДАННЫХ ====================

class User(BaseModel):
    """Модель пользователя чата."""
    id: str
    username: str
    joined_at: datetime
    is_online: bool = True
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    def to_dict(self) -> dict:
        """Конвертация в словарь с сериализацией datetime."""
        return {
            "id": self.id,
            "username": self.username,
            "joined_at": self.joined_at.isoformat() if isinstance(self.joined_at, datetime) else self.joined_at,
            "is_online": self.is_online
        }


class Message(BaseModel):
    """Модель сообщения в чате."""
    id: str
    user_id: str
    username: str
    text: str
    timestamp: datetime
    message_type: str = "message"  # message, join, leave, system
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    def to_dict(self) -> dict:
        """Конвертация в словарь с сериализацией datetime."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "text": self.text,
            "timestamp": self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else self.timestamp,
            "message_type": self.message_type
        }


class ChatRoom(BaseModel):
    """Модель комнаты чата."""
    id: str
    name: str
    created_at: datetime
    users: Dict[str, User] = {}
    messages: List[Message] = []
    max_users: int = 50
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )


# ==================== МЕНЕДЖЕР СОЕДИНЕНИЙ ====================

class ConnectionManager:
    """Менеджер WebSocket соединений."""
    
    def __init__(self):
        """Инициализация менеджера."""
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_to_connection: Dict[str, str] = {}  # user_id -> connection_id
        self.connection_to_user: Dict[str, str] = {}  # connection_id -> user_id
        self.chat_rooms: Dict[str, ChatRoom] = {}
        
        # Создаем комнату по умолчанию
        self._create_default_room()
    
    def _create_default_room(self) -> None:
        """Создание комнаты чата по умолчанию."""
        default_room = ChatRoom(
            id=str(uuid4()),
            name="Основной чат",
            created_at=datetime.now()
        )
        self.chat_rooms[default_room.id] = default_room
    
    async def connect(self, websocket: WebSocket, user_id: str, username: str) -> None:
        """
        Подключение нового пользователя.
        
        Args:
            websocket: WebSocket соединение
            user_id: ID пользователя
            username: Имя пользователя
        """
        await websocket.accept()
        connection_id = str(uuid4())
        
        # Сохраняем соединение
        self.active_connections[connection_id] = websocket
        self.user_to_connection[user_id] = connection_id
        self.connection_to_user[connection_id] = user_id
        
        # Добавляем пользователя в комнату по умолчанию
        default_room_id = list(self.chat_rooms.keys())[0]
        room = self.chat_rooms[default_room_id]
        
        user = User(
            id=user_id,
            username=username,
            joined_at=datetime.now()
        )
        
        room.users[user_id] = user
        
        print(f"✅ Пользователь подключен: {username} (Всего онлайн: {len(self.active_connections)})")
        
        # Отправляем сообщение о подключении
        join_message = Message(
            id=str(uuid4()),
            user_id=user_id,
            username=username,
            text=f"{username} присоединился к чату",
            timestamp=datetime.now(),
            message_type="join"
        )
        
        room.messages.append(join_message)
        
        # Преобразуем сообщение для отправки
        message_dict = join_message.to_dict()
        
        # Отправляем уведомление всем в комнате
        await self.broadcast_to_room(
            room_id=default_room_id,
            message=message_dict,
            exclude_user_id=user_id
        )
        
        # Отправляем историю сообщений новому пользователю
        await self.send_personal_history(websocket, room.messages[-50:])
        
        # НЕМЕДЛЕННО отправляем список онлайн пользователей
        await self.send_online_users(room_id=default_room_id)
    
    async def disconnect(self, connection_id: str) -> None:
        """
        Отключение пользователя.
        
        Args:
            connection_id: ID соединения
        """
        if connection_id in self.connection_to_user:
            user_id = self.connection_to_user[connection_id]
            
            # Находим комнату пользователя
            for room in self.chat_rooms.values():
                if user_id in room.users:
                    user = room.users[user_id]
                    
                    # Создаем сообщение об отключении
                    leave_message = Message(
                        id=str(uuid4()),
                        user_id=user_id,
                        username=user.username,
                        text=f"{user.username} покинул чат",
                        timestamp=datetime.now(),
                        message_type="leave"
                    )
                    
                    room.messages.append(leave_message)
                    
                    # Удаляем пользователя из комнаты
                    del room.users[user_id]
                    
                    # Отправляем уведомление всем
                    await self.broadcast_to_room(
                        room_id=room.id,
                        message=leave_message.to_dict()
                    )
                    
                    # Обновляем список онлайн пользователей
                    await self.send_online_users(room_id=room.id)
                    break
            
            # Удаляем соединение
            if user_id in self.user_to_connection:
                del self.user_to_connection[user_id]
            del self.connection_to_user[connection_id]
        
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]
        
        print(f"❌ Пользователь отключен (Осталось онлайн: {len(self.active_connections)})")
    
    async def send_personal_message(self, websocket: WebSocket, message: dict) -> None:
        """
        Отправка личного сообщения.
        
        Args:
            websocket: WebSocket соединение
            message: Сообщение для отправки
        """
        await websocket.send_json(message)
    
    async def send_personal_history(self, websocket: WebSocket, messages: List[Message]) -> None:
        """
        Отправка истории сообщений.
        
        Args:
            websocket: WebSocket соединение
            messages: Список сообщений
        """
        # Преобразуем сообщения в JSON-сериализуемый формат
        history_data = []
        for msg in messages:
            history_data.append(msg.to_dict())
        
        history_message = {
            "type": "history",
            "data": history_data
        }
        await websocket.send_json(history_message)
    
    async def broadcast_to_room(self, room_id: str, message: dict, exclude_user_id: Optional[str] = None) -> None:
        """
        Рассылка сообщения всем в комнате.
        
        Args:
            room_id: ID комнаты
            message: Сообщение для рассылки
            exclude_user_id: ID пользователя для исключения
        """
        if room_id not in self.chat_rooms:
            return
        
        room = self.chat_rooms[room_id]
        disconnected_connections = []
        
        message_packet = {
            "type": "message",
            "data": message
        }
        
        for user_id in room.users:
            if exclude_user_id and user_id == exclude_user_id:
                continue
            
            if user_id in self.user_to_connection:
                connection_id = self.user_to_connection[user_id]
                if connection_id in self.active_connections:
                    try:
                        await self.active_connections[connection_id].send_json(message_packet)
                    except Exception:
                        disconnected_connections.append(connection_id)
        
        # Очищаем отключенные соединения
        for connection_id in disconnected_connections:
            await self.disconnect(connection_id)
    
    async def send_online_users(self, room_id: str) -> None:
        """
        Отправка списка онлайн пользователей.
        
        Args:
            room_id: ID комнаты
        """
        if room_id not in self.chat_rooms:
            return
        
        room = self.chat_rooms[room_id]
        
        # Преобразуем пользователей в JSON-сериализуемый формат
        online_users = []
        for user in room.users.values():
            # Проверяем, что пользователь действительно онлайн (есть активное соединение)
            if user.id in self.user_to_connection:
                user_dict = user.to_dict()
                online_users.append(user_dict)
        
        online_message = {
            "type": "online_users",
            "data": online_users
        }
        
        # Рассылаем всем в комнате
        disconnected_connections = []
        
        for user_id in room.users:
            if user_id in self.user_to_connection:
                connection_id = self.user_to_connection[user_id]
                if connection_id in self.active_connections:
                    try:
                        await self.active_connections[connection_id].send_json(online_message)
                    except Exception:
                        disconnected_connections.append(connection_id)
        
        # Очищаем отключенные соединения
        for connection_id in disconnected_connections:
            await self.disconnect(connection_id)
    
    async def handle_message(self, websocket: WebSocket, data: dict) -> None:
        """
        Обработка входящего сообщения.
        
        Args:
            websocket: WebSocket соединение
            data: Данные сообщения
        """
        connection_id = None
        for cid, ws in self.active_connections.items():
            if ws == websocket:
                connection_id = cid
                break
        
        if not connection_id or connection_id not in self.connection_to_user:
            return
        
        user_id = self.connection_to_user[connection_id]
        
        # Находим комнату пользователя
        user_room = None
        for room in self.chat_rooms.values():
            if user_id in room.users:
                user_room = room
                break
        
        if not user_room:
            return
        
        # Создаем сообщение
        message = Message(
            id=str(uuid4()),
            user_id=user_id,
            username=user_room.users[user_id].username,
            text=data.get("text", "").strip(),
            timestamp=datetime.now(),
            message_type="message"
        )
        
        # Проверяем сообщение
        if not message.text:
            return
        
        # Сохраняем сообщение
        user_room.messages.append(message)
        
        # Ограничиваем историю сообщений
        if len(user_room.messages) > 1000:
            user_room.messages = user_room.messages[-500:]
        
        # Преобразуем сообщение для отправки
        message_dict = message.to_dict()
        
        # Рассылаем сообщение
        await self.broadcast_to_room(
            room_id=user_room.id,
            message=message_dict
        )
    
    def get_room_info(self, room_id: str) -> Optional[dict]:
        """
        Получение информации о комнате.
        
        Args:
            room_id: ID комнаты
            
        Returns:
            Информация о комнате или None
        """
        if room_id in self.chat_rooms:
            room = self.chat_rooms[room_id]
            return {
                "id": room.id,
                "name": room.name,
                "users_count": len(room.users),
                "messages_count": len(room.messages),
                "created_at": room.created_at.isoformat()  # Преобразуем в строку
            }
        return None


# ==================== ПРИЛОЖЕНИЕ FASTAPI ====================

class ChatApp:
    """Основной класс приложения чата."""
    
    def __init__(self):
        """Инициализация приложения."""
        self.app = FastAPI(
            title="WebSocket Chat",
            description="Приложение чата на WebSocket",
            version="1.0.0"
        )
        
        self.manager = ConnectionManager()
        
        # Настройка статических файлов и шаблонов
        try:
            self.app.mount("/static", StaticFiles(directory="static"), name="static")
            self.templates = Jinja2Templates(directory="templates")
        except Exception as e:
            print(f"⚠️ Внимание: {e}")
            print("Создайте папки static/ и templates/ или используйте относительные пути")
        
        self._setup_routes()
    
    def _setup_routes(self):
        """Настройка маршрутов приложения."""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def home(request: Request):
            """Главная страница."""
            try:
                return self.templates.TemplateResponse(
                    "index.html",
                    {"request": request}
                )
            except Exception:
                return HTMLResponse("""
                    <html>
                        <head><title>WebSocket Chat</title></head>
                        <body>
                            <h1>WebSocket Chat</h1>
                            <p><a href="/chat">Перейти в чат</a></p>
                        </body>
                    </html>
                """)
        
        @self.app.get("/chat", response_class=HTMLResponse)
        async def chat_page(request: Request):
            """Страница чата."""
            try:
                return self.templates.TemplateResponse(
                    "chat.html",
                    {"request": request}
                )
            except Exception:
                return HTMLResponse("""
                    <html>
                        <head>
                            <title>Чат</title>
                            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                            <style>
                                body { padding: 20px; }
                                .chat-container { max-width: 800px; margin: 0 auto; }
                            </style>
                        </head>
                        <body>
                            <div class="chat-container">
                                <h1>Веб-чат</h1>
                                <p>Файл chat.html не найден. Создайте шаблон или используйте базовый интерфейс.</p>
                                <div id="chatApp"></div>
                            </div>
                            <script src="/static/js/chat.js"></script>
                        </body>
                    </html>
                """)
        
        @self.app.get("/api/rooms")
        async def get_rooms():
            """Получить список комнат."""
            rooms_info = [
                self.manager.get_room_info(room_id)
                for room_id in self.manager.chat_rooms
            ]
            return {
                "status": "success",
                "rooms": rooms_info
            }
        
        @self.app.get("/api/room/{room_id}")
        async def get_room_info(room_id: str):
            """Получить информацию о комнате."""
            room_info = self.manager.get_room_info(room_id)
            if not room_info:
                raise HTTPException(status_code=404, detail="Комната не найдена")
            return room_info
        
        @self.app.websocket("/ws/{user_id}/{username}")
        async def websocket_endpoint(
            websocket: WebSocket,
            user_id: str,
            username: str
        ):
            """
            WebSocket endpoint для чата.
            
            Args:
                websocket: WebSocket соединение
                user_id: ID пользователя
                username: Имя пользователя
            """
            # Декодируем username из URL
            import urllib.parse
            username = urllib.parse.unquote(username)
            
            print(f"🔗 Попытка подключения: {username} (ID: {user_id})")
            
            # Подключаем пользователя
            await self.manager.connect(websocket, user_id, username)
            
            try:
                while True:
                    # Ожидаем сообщения от клиента
                    data = await websocket.receive_json()
                    
                    # Обрабатываем сообщение
                    if data.get("type") == "message":
                        await self.manager.handle_message(websocket, data)
                    elif data.get("type") == "ping":
                        # Отвечаем на ping
                        await websocket.send_json({"type": "pong"})
                    
            except WebSocketDisconnect as e:
                print(f"🔌 Отключение: {username} - {e}")
                # Обработка отключения
                connection_id = None
                for cid, ws in self.manager.active_connections.items():
                    if ws == websocket:
                        connection_id = cid
                        break
                
                if connection_id:
                    await self.manager.disconnect(connection_id)
            except Exception as e:
                print(f"❌ Ошибка WebSocket: {e}")
                # Находим connection_id для отключения
                connection_id = None
                for cid, ws in self.manager.active_connections.items():
                    if ws == websocket:
                        connection_id = cid
                        break
                
                if connection_id:
                    await self.manager.disconnect(connection_id)
    
    def run(self, host: str = "127.0.0.1", port: int = 8000):
        """
        Запуск приложения.
        
        Args:
            host: Хост для запуска
            port: Порт для запуска
        """
        print("🚀 Запуск WebSocket Chat приложения")
        print(f"🌐 Адрес: http://{host}:{port}")
        print(f"📖 Документация: http://{host}:{port}/docs")
        print(f"💬 Чат: http://{host}:{port}/chat")
        print("\n🔧 Доступные endpoints:")
        print(f"  GET  /              - Главная страница")
        print(f"  GET  /chat          - Страница чата")
        print(f"  GET  /api/rooms     - Список комнат")
        print(f"  GET  /api/room/{{id}} - Информация о комнате")
        print(f"  WS   /ws/{{user_id}}/{{username}} - WebSocket для чата")
        
        uvicorn.run(self.app, host=host, port=port)


# ==================== ФУНКЦИОНАЛЬНЫЙ ПОДХОД ====================

def validate_username(username: str) -> tuple[bool, str]:
    """
    Валидация имени пользователя.
    
    Args:
        username: Имя пользователя для валидации
        
    Returns:
        Кортеж (валидность, сообщение об ошибке)
    """
    if not username or len(username.strip()) == 0:
        return False, "Имя пользователя не может быть пустым"
    
    username = username.strip()
    
    if len(username) < 2:
        return False, "Имя пользователя должно содержать минимум 2 символа"
    
    if len(username) > 20:
        return False, "Имя пользователя не должно превышать 20 символов"
    
    # Проверка на разрешенные символы
    import re
    if not re.match(r'^[a-zA-Z0-9_\- ]+$', username):
        return False, "Имя пользователя может содержать только буквы, цифры, пробелы, дефисы и подчеркивания"
    
    return True, ""


def filter_messages_by_user(messages: List[Message], user_id: str) -> List[Message]:
    """
    Фильтрация сообщений по пользователю.
    
    Args:
        messages: Список сообщений
        user_id: ID пользователя
        
    Returns:
        Отфильтрованный список сообщений
    """
    # Функциональный подход с filter
    return list(filter(lambda msg: msg.user_id == user_id, messages))


def format_message_for_display(message: Message) -> dict:
    """
    Форматирование сообщения для отображения.
    
    Args:
        message: Сообщение для форматирования
        
    Returns:
        Отформатированное сообщение
    """
    return {
        "id": message.id,
        "username": message.username,
        "text": message.text,
        "timestamp": message.timestamp.strftime("%H:%M:%S"),
        "type": message.message_type,
        "is_own": False  # Будет установлено на клиенте
    }


# ==================== ЗАПУСК ПРИЛОЖЕНИЯ ====================

if __name__ == "__main__":
    # Демонстрация функционального подхода
    print("🔧 Демонстрация функционального программирования:")
    
    # Тест валидации имен пользователей
    test_usernames = ["", "a", "valid_user", "user@name", "very_long_username_that_exceeds_limit"]
    
    for username in test_usernames:
        is_valid, error = validate_username(username)
        print(f"  '{username}': {'✓' if is_valid else '✗'} {error}")
    
    print()
    
    # Запуск приложения
    app = ChatApp()
    app.run()