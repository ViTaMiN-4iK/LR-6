"""
Приложение чат на WebSocket с использованием FastAPI.
Улучшенная версия с комнатами и объединенным интерфейсом.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Optional, Set
from uuid import uuid4

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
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
    current_room: Optional[str] = None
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
            "current_room": self.current_room,
            "is_online": self.is_online
        }


class Message(BaseModel):
    """Модель сообщения в чате."""
    id: str
    user_id: str
    username: str
    text: str
    timestamp: datetime
    room_id: str
    message_type: str = "message"  # message, join, leave, system, room_create, room_delete
    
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
            "room_id": self.room_id,
            "message_type": self.message_type
        }


class ChatRoom(BaseModel):
    """Модель комнаты чата."""
    id: str
    name: str
    created_at: datetime
    creator_id: Optional[str] = None
    is_private: bool = False
    password: Optional[str] = None
    users: Dict[str, User] = {}
    messages: List[Message] = []
    max_users: int = 50
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    def to_dict(self) -> dict:
        """Конвертация в словарь."""
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "creator_id": self.creator_id,
            "is_private": self.is_private,
            "users_count": len(self.users),
            "max_users": self.max_users
        }


# ==================== МЕНЕДЖЕР СОЕДИНЕНИЙ ====================

class ConnectionManager:
    """Менеджер WebSocket соединений с поддержкой комнат."""
    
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
            id="main",
            name="📢 Общий чат",
            created_at=datetime.now()
        )
        self.chat_rooms[default_room.id] = default_room
    
    def create_room(self, name: str, creator_id: Optional[str] = None, is_private: bool = False, password: Optional[str] = None) -> ChatRoom:
        """Создание новой комнаты."""
        room_id = str(uuid4())[:8]
        room = ChatRoom(
            id=room_id,
            name=name,
            created_at=datetime.now(),
            creator_id=creator_id,
            is_private=is_private,
            password=password
        )
        self.chat_rooms[room_id] = room
        return room
    
    def delete_room(self, room_id: str, user_id: str) -> bool:
        """Удаление комнаты (только создателем)."""
        if room_id == "main":
            return False  # Нельзя удалить главную комнату
        
        if room_id in self.chat_rooms:
            room = self.chat_rooms[room_id]
            if room.creator_id == user_id:
                # Перемещаем всех пользователей в главную комнату
                for user in list(room.users.values()):
                    if user.id in self.user_to_connection:
                        connection_id = self.user_to_connection[user.id]
                        websocket = self.active_connections.get(connection_id)
                        if websocket:
                            asyncio.create_task(self.switch_room(websocket, user.id, "main"))
                
                # Удаляем комнату
                del self.chat_rooms[room_id]
                return True
        return False
    
    async def switch_room(self, websocket: WebSocket, user_id: str, new_room_id: str) -> bool:
        """Переключение пользователя в другую комнату."""
        if new_room_id not in self.chat_rooms:
            return False
        
        user = None
        old_room_id = None
        
        # Находим пользователя и текущую комнату
        for room in self.chat_rooms.values():
            if user_id in room.users:
                user = room.users[user_id]
                old_room_id = room.id
                break
        
        if not user:
            return False
        
        # Если пользователь уже в этой комнате
        if old_room_id == new_room_id:
            return True
        
        # Удаляем из старой комнаты
        old_room = self.chat_rooms[old_room_id]
        del old_room.users[user_id]
        
        # Сообщение об уходе
        leave_message = Message(
            id=str(uuid4()),
            user_id=user_id,
            username=user.username,
            text=f"{user.username} покинул комнату",
            timestamp=datetime.now(),
            room_id=old_room_id,
            message_type="leave"
        )
        old_room.messages.append(leave_message)
        
        # Добавляем в новую комнату
        new_room = self.chat_rooms[new_room_id]
        user.current_room = new_room_id
        new_room.users[user_id] = user
        
        # Сообщение о входе
        join_message = Message(
            id=str(uuid4()),
            user_id=user_id,
            username=user.username,
            text=f"{user.username} присоединился к комнате",
            timestamp=datetime.now(),
            room_id=new_room_id,
            message_type="join"
        )
        new_room.messages.append(join_message)
        
        # Отправляем обновления
        await self.broadcast_to_room(
            room_id=old_room_id,
            message=leave_message.to_dict(),
            exclude_user_id=user_id
        )
        
        await self.broadcast_to_room(
            room_id=new_room_id,
            message=join_message.to_dict(),
            exclude_user_id=user_id
        )
        
        # Отправляем историю новой комнаты
        await self.send_personal_history(websocket, new_room.messages[-50:])
        
        # Отправляем обновленные списки пользователей
        await self.send_online_users(old_room_id)
        await self.send_online_users(new_room_id)
        
        # Отправляем обновленный список комнат
        await self.send_room_list(user_id)
        
        return True
    
    async def connect(self, websocket: WebSocket, user_id: str, username: str) -> None:
        """
        Подключение нового пользователя.
        """
        await websocket.accept()
        connection_id = str(uuid4())
        
        # Сохраняем соединение
        self.active_connections[connection_id] = websocket
        self.user_to_connection[user_id] = connection_id
        self.connection_to_user[connection_id] = user_id
        
        # Добавляем пользователя в главную комнату
        room = self.chat_rooms["main"]
        
        user = User(
            id=user_id,
            username=username,
            joined_at=datetime.now(),
            current_room="main"
        )
        
        room.users[user_id] = user
        
        print(f"✅ Пользователь подключен: {username}")
        
        # Сообщение о подключении
        join_message = Message(
            id=str(uuid4()),
            user_id=user_id,
            username=username,
            text=f"{username} присоединился к чату",
            timestamp=datetime.now(),
            room_id="main",
            message_type="join"
        )
        
        room.messages.append(join_message)
        
        # Отправляем уведомление
        await self.broadcast_to_room(
            room_id="main",
            message=join_message.to_dict(),
            exclude_user_id=user_id
        )
        
        # Отправляем историю и данные
        await self.send_personal_history(websocket, room.messages[-50:])
        await self.send_online_users("main")
        await self.send_room_list(user_id)
    
    async def disconnect(self, connection_id: str) -> None:
        """
        Отключение пользователя.
        """
        if connection_id in self.connection_to_user:
            user_id = self.connection_to_user[connection_id]
            
            # Находим пользователя и комнату
            for room in self.chat_rooms.values():
                if user_id in room.users:
                    user = room.users[user_id]
                    
                    # Сообщение об отключении
                    leave_message = Message(
                        id=str(uuid4()),
                        user_id=user_id,
                        username=user.username,
                        text=f"{user.username} покинул чат",
                        timestamp=datetime.now(),
                        room_id=room.id,
                        message_type="leave"
                    )
                    
                    room.messages.append(leave_message)
                    
                    # Удаляем пользователя
                    del room.users[user_id]
                    
                    # Отправляем уведомление
                    await self.broadcast_to_room(
                        room_id=room.id,
                        message=leave_message.to_dict()
                    )
                    
                    # Обновляем список онлайн
                    await self.send_online_users(room.id)
                    break
            
            # Удаляем соединение
            if user_id in self.user_to_connection:
                del self.user_to_connection[user_id]
            del self.connection_to_user[connection_id]
        
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]
        
        print(f"❌ Пользователь отключен")
    
    async def send_personal_message(self, websocket: WebSocket, message: dict) -> None:
        """Отправка личного сообщения."""
        await websocket.send_json(message)
    
    async def send_personal_history(self, websocket: WebSocket, messages: List[Message]) -> None:
        """Отправка истории сообщений."""
        history_data = [msg.to_dict() for msg in messages]
        
        history_message = {
            "type": "history",
            "data": history_data
        }
        await websocket.send_json(history_message)
    
    async def send_room_list(self, user_id: str) -> None:
        """Отправка списка комнат пользователю."""
        if user_id not in self.user_to_connection:
            return
        
        connection_id = self.user_to_connection[user_id]
        if connection_id not in self.active_connections:
            return
        
        rooms_list = [room.to_dict() for room in self.chat_rooms.values()]
        
        room_message = {
            "type": "room_list",
            "data": rooms_list
        }
        
        try:
            await self.active_connections[connection_id].send_json(room_message)
        except:
            pass
    
    async def broadcast_to_room(self, room_id: str, message: dict, exclude_user_id: Optional[str] = None) -> None:
        """Рассылка сообщения всем в комнате."""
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
        """Отправка списка онлайн пользователей в комнате."""
        if room_id not in self.chat_rooms:
            return
        
        room = self.chat_rooms[room_id]
        
        online_users = []
        for user in room.users.values():
            if user.id in self.user_to_connection:
                online_users.append(user.to_dict())
        
        online_message = {
            "type": "online_users",
            "data": online_users,
            "room_id": room_id
        }
        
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
        """Обработка входящего сообщения."""
        connection_id = None
        for cid, ws in self.active_connections.items():
            if ws == websocket:
                connection_id = cid
                break
        
        if not connection_id or connection_id not in self.connection_to_user:
            return
        
        user_id = self.connection_to_user[connection_id]
        
        # Находим пользователя
        user = None
        current_room_id = None
        for room in self.chat_rooms.values():
            if user_id in room.users:
                user = room.users[user_id]
                current_room_id = room.id
                break
        
        if not user or not current_room_id:
            return
        
        # Обработка разных типов сообщений
        message_type = data.get("type", "message")
        
        if message_type == "message":
            # Обычное сообщение
            text = data.get("text", "").strip()
            if not text:
                return
            
            message = Message(
                id=str(uuid4()),
                user_id=user_id,
                username=user.username,
                text=text,
                timestamp=datetime.now(),
                room_id=current_room_id,
                message_type="message"
            )
            
            room = self.chat_rooms[current_room_id]
            room.messages.append(message)
            
            if len(room.messages) > 1000:
                room.messages = room.messages[-500:]
            
            await self.broadcast_to_room(
                room_id=current_room_id,
                message=message.to_dict()
            )
        
        elif message_type == "create_room":
            # Создание новой комнаты
            room_name = data.get("room_name", "").strip()
            if room_name and len(room_name) >= 2:
                new_room = self.create_room(room_name, user_id)
                
                # Системное сообщение
                system_message = Message(
                    id=str(uuid4()),
                    user_id=user_id,
                    username=user.username,
                    text=f"Создана новая комната: {room_name}",
                    timestamp=datetime.now(),
                    room_id=current_room_id,
                    message_type="system"
                )
                
                room = self.chat_rooms[current_room_id]
                room.messages.append(system_message)
                
                await self.broadcast_to_room(
                    room_id=current_room_id,
                    message=system_message.to_dict()
                )
                
                # Отправляем обновленный список комнат всем
                for room in self.chat_rooms.values():
                    for uid in room.users:
                        await self.send_room_list(uid)
        
        elif message_type == "switch_room":
            # Переключение комнаты
            target_room_id = data.get("room_id", "")
            if target_room_id and target_room_id in self.chat_rooms:
                await self.switch_room(websocket, user_id, target_room_id)
        
        elif message_type == "rename_room":
            # Переименование комнаты
            room_id = data.get("room_id", "")
            new_name = data.get("new_name", "").strip()
            
            if room_id in self.chat_rooms and new_name and len(new_name) >= 2:
                room = self.chat_rooms[room_id]
                if room.creator_id == user_id:  # Только создатель может переименовать
                    old_name = room.name
                    room.name = new_name
                    
                    # Системное сообщение
                    system_message = Message(
                        id=str(uuid4()),
                        user_id=user_id,
                        username=user.username,
                        text=f"Комната переименована: {old_name} → {new_name}",
                        timestamp=datetime.now(),
                        room_id=room_id,
                        message_type="system"
                    )
                    
                    room.messages.append(system_message)
                    
                    await self.broadcast_to_room(
                        room_id=room_id,
                        message=system_message.to_dict()
                    )
                    
                    # Обновляем список комнат для всех
                    for room in self.chat_rooms.values():
                        for uid in room.users:
                            await self.send_room_list(uid)


# ==================== ПРИЛОЖЕНИЕ FASTAPI ====================

class ChatApp:
    """Основной класс приложения чата."""
    
    def __init__(self):
        """Инициализация приложения."""
        self.app = FastAPI(
            title="WebSocket Chat with Rooms",
            description="Приложение чата на WebSocket с поддержкой комнат",
            version="2.0.0"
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
            """Главная страница с объединенным интерфейсом."""
            try:
                return self.templates.TemplateResponse(
                    "chat_enhanced.html",  # Новый шаблон
                    {"request": request}
                )
            except Exception:
                return HTMLResponse("""
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>WebSocket Chat with Rooms</title>
                        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
                        <style>
                            :root {
                                --primary-color: #0d6efd;
                                --secondary-color: #6c757d;
                                --success-color: #198754;
                                --danger-color: #dc3545;
                                --dark-color: #212529;
                                --light-color: #f8f9fa;
                            }
                            
                            body {
                                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                                min-height: 100vh;
                            }
                            
                            .chat-container {
                                max-width: 1400px;
                                margin: 20px auto;
                                background: white;
                                border-radius: 20px;
                                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                                overflow: hidden;
                            }
                            
                            .welcome-section {
                                background: linear-gradient(135deg, var(--primary-color), #0b5ed7);
                                color: white;
                                padding: 40px;
                            }
                            
                            .qr-section {
                                background: var(--light-color);
                                padding: 30px;
                                border-radius: 15px;
                            }
                        </style>
                    </head>
                    <body>
                        <div class="container py-5">
                            <div class="chat-container">
                                <!-- Шапка с приветствием -->
                                <div class="welcome-section text-center">
                                    <h1 class="display-4 fw-bold mb-3">
                                        <i class="bi bi-chat-dots-fill"></i> WebSocket Chat
                                    </h1>
                                    <p class="lead mb-4">Реальный чат с комнатами и WebSocket</p>
                                </div>
                                
                                <div class="row g-0">
                                    <!-- Левая часть: информация и QR-код -->
                                    <div class="col-lg-4 p-4 border-end">
                                        <div id="loginForm">
                                            <h3 class="mb-4"><i class="bi bi-person-circle"></i> Вход в чат</h3>
                                            <div class="mb-3">
                                                <input type="text" class="form-control form-control-lg" 
                                                       id="username" placeholder="Ваше имя" maxlength="20">
                                                <div class="form-text">2-20 символов (только буквы, цифры, пробелы)</div>
                                            </div>
                                            <button id="connectButton" class="btn btn-primary btn-lg w-100">
                                                <i class="bi bi-plug"></i> Подключиться
                                            </button>
                                        </div>
                                        
                                        <hr class="my-4">
                                        
                                        <div class="qr-section">
                                            <h4><i class="bi bi-qr-code"></i> QR-код для друзей</h4>
                                            <div id="qrCodeContainer" class="text-center my-3">
                                                <!-- QR-код будет сгенерирован JavaScript -->
                                            </div>
                                            <div class="input-group">
                                                <input type="text" class="form-control" id="shareUrl" readonly>
                                                <button class="btn btn-outline-secondary" onclick="copyShareUrl()">
                                                    <i class="bi bi-copy"></i>
                                                </button>
                                            </div>
                                        </div>
                                        
                                        <div class="mt-4">
                                            <h5><i class="bi bi-info-circle"></i> Инструкция:</h5>
                                            <ol class="small">
                                                <li class="mb-2">Введите имя пользователя</li>
                                                <li class="mb-2">Нажмите "Подключиться"</li>
                                                <li class="mb-2">Создавайте комнаты или выбирайте существующие</li>
                                                <li>Отправьте QR-код друзьям</li>
                                            </ol>
                                        </div>
                                    </div>
                                    
                                    <!-- Правая часть: чат -->
                                    <div class="col-lg-8 p-4">
                                        <div id="chatInterface" style="display: none;">
                                            <!-- Здесь будет загружен основной интерфейс чата -->
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                        
                        <script src="/static/js/chat_enhanced.js"></script>
                    </body>
                    </html>
                """)
        
        @self.app.get("/api/rooms")
        async def get_rooms():
            """Получить список всех комнат."""
            rooms_list = [room.to_dict() for room in self.manager.chat_rooms.values()]
            return JSONResponse({
                "status": "success",
                "rooms": rooms_list
            })
        
        @self.app.get("/api/room/{room_id}")
        async def get_room_info(room_id: str):
            """Получить информацию о комнате."""
            if room_id in self.manager.chat_rooms:
                room = self.manager.chat_rooms[room_id]
                return JSONResponse(room.to_dict())
            raise HTTPException(status_code=404, detail="Комната не найдена")
        
        @self.app.post("/api/room/create")
        async def create_room(request: Request):
            """Создать новую комнату (HTTP API)."""
            data = await request.json()
            room_name = data.get("name", "").strip()
            creator_id = data.get("creator_id")
            
            if not room_name or len(room_name) < 2:
                raise HTTPException(status_code=400, detail="Название комнаты должно быть минимум 2 символа")
            
            room = self.manager.create_room(room_name, creator_id)
            return JSONResponse({"status": "success", "room": room.to_dict()})
        
        @self.app.websocket("/ws/{user_id}/{username}")
        async def websocket_endpoint(
            websocket: WebSocket,
            user_id: str,
            username: str
        ):
            """
            WebSocket endpoint для чата.
            """
            import urllib.parse
            username = urllib.parse.unquote(username)
            
            print(f"🔗 Подключение: {username}")
            
            await self.manager.connect(websocket, user_id, username)
            
            try:
                while True:
                    data = await websocket.receive_json()
                    await self.manager.handle_message(websocket, data)
                    
            except WebSocketDisconnect as e:
                print(f"🔌 Отключение: {username}")
                connection_id = None
                for cid, ws in self.manager.active_connections.items():
                    if ws == websocket:
                        connection_id = cid
                        break
                
                if connection_id:
                    await self.manager.disconnect(connection_id)
            except Exception as e:
                print(f"❌ Ошибка: {e}")
                connection_id = None
                for cid, ws in self.manager.active_connections.items():
                    if ws == websocket:
                        connection_id = cid
                        break
                
                if connection_id:
                    await self.manager.disconnect(connection_id)
    
    def run(self, host: str = "0.0.0.0", port: int = 8000):
        """
        Запуск приложения.
        """
        print("🚀 Запуск WebSocket Chat с комнатами")
        print(f"🌐 Адрес: http://{host}:{port}")
        print(f"💬 Чат: http://{host}:{port}")
        print("\n🎯 Особенности:")
        print("  • Объединенный интерфейс")
        print("  • Система комнат")
        print("  • Создание/переименование комнат")
        print("  • QR-код для доступа")
        
        uvicorn.run(self.app, host=host, port=port)


# ==================== ФУНКЦИОНАЛЬНЫЙ ПОДХОД ====================

def validate_username(username: str) -> tuple[bool, str]:
    """
    Валидация имени пользователя.
    """
    if not username or len(username.strip()) == 0:
        return False, "Имя пользователя не может быть пустым"
    
    username = username.strip()
    
    if len(username) < 2:
        return False, "Имя пользователя должно содержать минимум 2 символа"
    
    if len(username) > 20:
        return False, "Имя пользователя не должно превышать 20 символов"
    
    import re
    if not re.match(r'^[a-zA-Z0-9_\- ]+$', username):
        return False, "Имя пользователя может содержать только буквы, цифры, пробелы, дефисы и подчеркивания"
    
    return True, ""


def filter_rooms_by_creator(rooms: List[ChatRoom], creator_id: str) -> List[ChatRoom]:
    """Фильтрация комнат по создателю."""
    return list(filter(lambda room: room.creator_id == creator_id, rooms))


# ==================== ЗАПУСК ПРИЛОЖЕНИЯ ====================

if __name__ == "__main__":
    print("🔧 Демонстрация функционального программирования:")
    
    test_usernames = ["", "a", "valid_user", "user@name", "very_long_username_that_exceeds_limit"]
    
    for username in test_usernames:
        is_valid, error = validate_username(username)
        print(f"  '{username}': {'✓' if is_valid else '✗'} {error}")
    
    print()
    
    app = ChatApp()
    app.run()