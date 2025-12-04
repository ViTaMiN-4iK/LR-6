/**
 * Улучшенный WebSocket клиент для чата с комнатами
 */

class EnhancedChat {
    constructor() {
        this.socket = null;
        this.userId = null;
        this.username = null;
        this.isConnected = false;
        this.currentRoomId = null;
        this.rooms = [];
        this.totalOnlineUsers = [];
        this.pingInterval = null;
        
        this.initElements();
        this.initEventListeners();
        this.generateUserId();
        this.updateShareUrl();
    }
    
    initElements() {
        // Основные элементы
        this.loginForm = document.getElementById('loginForm');
        this.messageForm = document.getElementById('messageForm');
        this.roomsSection = document.getElementById('roomsSection');
        this.onlineSection = document.getElementById('onlineSection');
        this.roomHeader = document.getElementById('roomHeader');
        
        // Поля ввода
        this.usernameInput = document.getElementById('username');
        this.messageInput = document.getElementById('messageInput');
        this.roomNameInput = document.getElementById('roomName');
        this.newRoomNameInput = document.getElementById('newRoomName');
        this.shareUrlInput = document.getElementById('shareUrl');
        
        // Кнопки
        this.connectButton = document.getElementById('connectButton');
        this.sendButton = document.getElementById('sendButton');
        this.createRoomBtn = document.getElementById('createRoomBtn');
        this.renameRoomBtn = document.getElementById('renameRoomBtn');
        this.confirmCreateRoom = document.getElementById('confirmCreateRoom');
        this.confirmRenameRoom = document.getElementById('confirmRenameRoom');
        
        // Контейнеры
        this.chatMessages = document.getElementById('chatMessages');
        this.onlineUsersList = document.getElementById('onlineUsersList');
        this.roomsList = document.getElementById('roomsList');
        this.connectionStatus = document.getElementById('connectionStatus');
        this.onlineCount = document.getElementById('onlineCount');
        this.currentRoomName = document.getElementById('currentRoomName');
        this.roomInfo = document.getElementById('roomInfo');
        this.totalOnlineCount = document.getElementById('totalOnlineCount');
        this.totalOnlineHeader = document.getElementById('totalOnlineHeader');
    }
    
    initEventListeners() {
        // Подключение к чату
        this.connectButton.addEventListener('click', () => this.connect());
        this.usernameInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.connect();
        });
        
        // Отправка сообщения
        this.sendButton.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // Создание комнаты
        this.createRoomBtn.addEventListener('click', () => {
            window.createRoomModal.show();
        });
        
        this.confirmCreateRoom.addEventListener('click', () => {
            this.createRoom();
            window.createRoomModal.hide();
        });
        
        // Переименование комнаты
        this.renameRoomBtn.addEventListener('click', () => {
            if (this.currentRoomId) {
                const room = this.rooms.find(r => r.id === this.currentRoomId);
                if (room && room.creator_id === this.userId) {
                    this.newRoomNameInput.value = room.name;
                    window.renameRoomModal.show();
                }
            }
        });
        
        this.confirmRenameRoom.addEventListener('click', () => {
            this.renameRoom();
            window.renameRoomModal.hide();
        });
    }
    
    generateUserId() {
        this.userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    updateShareUrl() {
        const url = window.location.origin;
        this.shareUrlInput.value = url;
        // Убрана генерация QR-кода
    }
    
    async connect() {
        const username = this.usernameInput.value.trim();
        
        // Валидация имени
        if (!username || username.length < 2) {
            this.showError('Имя должно содержать минимум 2 символа');
            return;
        }
        
        if (username.length > 20) {
            this.showError('Имя не должно превышать 20 символов');
            return;
        }
        
        // Проверка символов
        const validRegex = /^[a-zA-Z0-9_\- ]+$/;
        if (!validRegex.test(username)) {
            this.showError('Только буквы, цифры, пробелы, дефисы и подчеркивания');
            return;
        }
        
        this.username = username;
        this.updateConnectionStatus('connecting', 'Подключение...');
        
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/${this.userId}/${encodeURIComponent(username)}`;
            
            this.socket = new WebSocket(wsUrl);
            
            this.socket.onopen = () => this.onSocketOpen();
            this.socket.onmessage = (event) => this.onSocketMessage(event);
            this.socket.onclose = () => this.onSocketClose();
            this.socket.onerror = (error) => this.onSocketError(error);
            
        } catch (error) {
            console.error('Ошибка подключения:', error);
            this.showError('Ошибка подключения к серверу');
            this.updateConnectionStatus('disconnected', 'Ошибка подключения');
        }
    }
    
    onSocketOpen() {
        console.log('WebSocket соединение установлено');
        this.isConnected = true;
        
        // Показываем интерфейс чата
        this.loginForm.style.display = 'none';
        this.roomsSection.style.display = 'block';
        this.onlineSection.style.display = 'block';
        this.messageForm.style.display = 'block';
        this.messageInput.focus();
        
        this.updateConnectionStatus('connected', 'Подключено');
        
        // Запускаем ping
        this.startPing();
        
        // Обновляем ссылку для приглашения
        this.shareUrlInput.value = window.location.origin;
    }
    
    onSocketMessage(event) {
        try {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        } catch (error) {
            console.error('Ошибка обработки сообщения:', error);
        }
    }
    
    onSocketClose() {
        console.log('WebSocket соединение закрыто');
        this.isConnected = false;
        
        // Возвращаем к форме входа
        this.loginForm.style.display = 'block';
        this.roomsSection.style.display = 'none';
        this.onlineSection.style.display = 'none';
        this.messageForm.style.display = 'none';
        this.renameRoomBtn.style.display = 'none';
        
        this.updateConnectionStatus('disconnected', 'Отключено');
        
        // Очищаем данные
        this.clearChat();
        this.clearOnlineUsers();
        this.clearRoomsList();
        
        // Сбрасываем общий онлайн
        this.updateTotalOnline([]);
        
        // Останавливаем ping
        this.stopPing();
    }
    
    onSocketError(error) {
        console.error('WebSocket ошибка:', error);
        this.showError('Ошибка соединения с сервером');
    }
    
    handleMessage(data) {
        console.log('📨 Получено:', data.type);
        
        switch (data.type) {
            case 'history':
                this.displayHistory(data.data);
                break;
                
            case 'message':
                this.displayMessage(data.data);
                break;
                
            case 'online_users':
                this.updateOnlineUsers(data.data);
                break;
                
            case 'total_online':
                this.updateTotalOnline(data.data);
                break;
                
            case 'room_list':
                this.updateRoomsList(data.data);
                break;
                
            case 'pong':
                break;
                
            default:
                console.log('Неизвестный тип:', data);
        }
    }
    
    sendMessage() {
        if (!this.isConnected || !this.socket || !this.currentRoomId) {
            this.showError('Не подключено к чату или не выбрана комната');
            return;
        }
        
        const messageText = this.messageInput.value.trim();
        
        if (!messageText) {
            return;
        }
        
        // Проверка команд
        if (messageText.startsWith('/')) {
            this.handleCommand(messageText);
            this.messageInput.value = '';
            return;
        }
        
        const message = {
            type: "message",
            text: messageText
        };
        
        this.socket.send(JSON.stringify(message));
        this.messageInput.value = '';
        this.messageInput.focus();
    }
    
    handleCommand(command) {
        const parts = command.substring(1).split(' ');
        const cmd = parts[0].toLowerCase();
        const args = parts.slice(1);
        
        switch (cmd) {
            case 'create':
                const roomName = args.join(' ');
                if (roomName) {
                    this.createRoom(roomName);
                } else {
                    window.createRoomModal.show();
                }
                break;
                
            case 'room':
                const roomId = args[0];
                if (roomId) {
                    this.switchRoom(roomId);
                }
                break;
                
            case 'help':
                this.displaySystemMessage('Доступные команды:<br>' +
                    '/create [название] - создать комнату<br>' +
                    '/room [id] - перейти в комнату<br>' +
                    '/help - показать эту справку');
                break;
                
            default:
                this.showError(`Неизвестная команда: ${cmd}`);
        }
    }
    
    createRoom(roomName = null) {
        if (!roomName) {
            roomName = this.roomNameInput.value.trim();
        }
        
        if (!roomName || roomName.length < 2) {
            this.showError('Название комнаты должно быть минимум 2 символа');
            return;
        }
        
        const message = {
            type: "create_room",
            room_name: roomName
        };
        
        this.socket.send(JSON.stringify(message));
        this.roomNameInput.value = '';
    }
    
    renameRoom() {
        const newName = this.newRoomNameInput.value.trim();
        
        if (!newName || newName.length < 2) {
            this.showError('Название комнаты должно быть минимум 2 символа');
            return;
        }
        
        const message = {
            type: "rename_room",
            room_id: this.currentRoomId,
            new_name: newName
        };
        
        this.socket.send(JSON.stringify(message));
        this.newRoomNameInput.value = '';
    }
    
    switchRoom(roomId) {
        if (!roomId || roomId === this.currentRoomId) {
            return;
        }
        
        const message = {
            type: "switch_room",
            room_id: roomId
        };
        
        this.socket.send(JSON.stringify(message));
        this.currentRoomId = roomId;
        
        // Обновляем интерфейс
        const room = this.rooms.find(r => r.id === roomId);
        if (room) {
            this.currentRoomName.innerHTML = `<i class="bi bi-door-closed"></i> ${room.name}`;
            this.roomInfo.textContent = `ID: ${room.id} • Создана: ${new Date(room.created_at).toLocaleDateString()}`;
            
            // Показываем кнопку переименования если пользователь создатель
            this.renameRoomBtn.style.display = room.creator_id === this.userId ? 'inline-block' : 'none';
        }
        
        // Очищаем чат
        this.clearChat();
        
        // Подсвечиваем активную комнату
        this.highlightActiveRoom(roomId);
    }
    
    displayHistory(messages) {
        this.clearChat();
        
        messages.forEach(message => {
            this.displayMessage(message);
        });
        
        this.scrollToBottom();
    }
    
    displayMessage(messageData) {
        // Показываем только сообщения из текущей комнаты
        if (messageData.room_id !== this.currentRoomId) {
            return;
        }
        
        const messageElement = this.createMessageElement(messageData);
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
    }
    
    displaySystemMessage(text) {
        const messageElement = document.createElement('div');
        messageElement.className = 'message system';
        messageElement.innerHTML = `
            <div class="message-header">
                <span class="message-username">
                    <i class="bi bi-info-circle"></i> Система
                </span>
                <span class="message-time">${new Date().toLocaleTimeString()}</span>
            </div>
            <div class="message-text">${text}</div>
        `;
        
        this.chatMessages.appendChild(messageElement);
        this.scrollToBottom();
    }
    
    createMessageElement(messageData) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${messageData.message_type || 'message'}`;
        
        // Заголовок сообщения
        const headerDiv = document.createElement('div');
        headerDiv.className = 'message-header';
        
        const usernameSpan = document.createElement('span');
        usernameSpan.className = 'message-username';
        
        // Иконка для типа сообщения
        let icon = 'bi-chat';
        if (messageData.message_type === 'system') icon = 'bi-info-circle';
        if (messageData.message_type === 'join') icon = 'bi-person-plus';
        if (messageData.message_type === 'leave') icon = 'bi-person-dash';
        
        usernameSpan.innerHTML = `<i class="bi ${icon}"></i> ${messageData.username || 'Неизвестный'}`;
        
        const timeSpan = document.createElement('span');
        timeSpan.className = 'message-time';
        
        if (messageData.timestamp) {
            const date = new Date(messageData.timestamp);
            timeSpan.textContent = date.toLocaleTimeString([], { 
                hour: '2-digit', 
                minute: '2-digit',
                second: '2-digit'
            });
        }
        
        headerDiv.appendChild(usernameSpan);
        headerDiv.appendChild(timeSpan);
        
        // Текст сообщения
        const textDiv = document.createElement('div');
        textDiv.className = 'message-text';
        textDiv.textContent = messageData.text || '';
        
        // Собираем сообщение
        messageDiv.appendChild(headerDiv);
        messageDiv.appendChild(textDiv);
        
        return messageDiv;
    }
    
    updateOnlineUsers(usersData) {
        const users = Array.isArray(usersData) ? usersData : usersData.data || [];
        const roomId = usersData.room_id;
        
        // Обновляем только если это текущая комната
        if (roomId !== this.currentRoomId) {
            return;
        }
        
        console.log('👥 Онлайн пользователи в комнате:', users.length);
        
        // Обновляем счетчик
        const count = users.length;
        this.onlineCount.textContent = count;
        
        // Очищаем список
        this.onlineUsersList.innerHTML = '';
        
        if (count === 0) {
            const emptyDiv = document.createElement('div');
            emptyDiv.className = 'text-center text-muted py-3';
            emptyDiv.textContent = 'Нет пользователей онлайн';
            this.onlineUsersList.appendChild(emptyDiv);
            return;
        }
        
        // Добавляем пользователей
        users.forEach(user => {
            const userDiv = document.createElement('div');
            userDiv.className = 'user-item';
            
            const userInfo = document.createElement('span');
            userInfo.className = 'user-online';
            
            // Подсвечиваем текущего пользователя
            if (user.id === this.userId) {
                userInfo.innerHTML = `<i class="bi bi-person-fill"></i> <strong>${user.username} (Вы)</strong>`;
            } else {
                userInfo.innerHTML = `<i class="bi bi-person"></i> ${user.username}`;
            }
            
            const userTime = document.createElement('small');
            userTime.className = 'text-muted';
            
            if (user.joined_at) {
                try {
                    const date = new Date(user.joined_at);
                    userTime.textContent = date.toLocaleTimeString([], { 
                        hour: '2-digit', 
                        minute: '2-digit'
                    });
                } catch (e) {
                    userTime.textContent = 'только что';
                }
            }
            
            userDiv.appendChild(userInfo);
            userDiv.appendChild(userTime);
            this.onlineUsersList.appendChild(userDiv);
        });
    }
    
    updateTotalOnline(users) {
        console.log('🌐 Общий онлайн:', users.length, 'пользователей');
        
        this.totalOnlineUsers = users;
        
        // Обновляем оба счетчика
        if (this.totalOnlineCount) {
            this.totalOnlineCount.textContent = users.length;
        }
        
        if (this.totalOnlineHeader) {
            this.totalOnlineHeader.textContent = users.length;
        }
    }
    
    updateRoomsList(roomsData) {
        console.log('🚪 Обновление списка комнат:', roomsData);
        
        this.rooms = roomsData;
        
        // Очищаем список
        this.roomsList.innerHTML = '';
        
        if (roomsData.length === 0) {
            const emptyDiv = document.createElement('div');
            emptyDiv.className = 'text-center text-muted py-3';
            emptyDiv.textContent = 'Нет доступных комнат';
            this.roomsList.appendChild(emptyDiv);
            return;
        }
        
        // Добавляем комнаты
        roomsData.forEach(room => {
            const roomDiv = document.createElement('div');
            roomDiv.className = `room-item ${room.id === this.currentRoomId ? 'active' : ''}`;
            roomDiv.dataset.roomId = room.id;
            
            const roomInfo = document.createElement('div');
            
            const roomName = document.createElement('div');
            roomName.className = 'fw-bold';
            roomName.textContent = room.name;
            
            const roomMeta = document.createElement('small');
            roomMeta.className = 'text-muted';
            roomMeta.textContent = `ID: ${room.id}`;
            
            roomInfo.appendChild(roomName);
            roomInfo.appendChild(roomMeta);
            
            const roomUsers = document.createElement('span');
            roomUsers.className = 'room-users';
            roomUsers.textContent = `${room.users_count || 0} / ${room.max_users}`;
            
            roomDiv.appendChild(roomInfo);
            roomDiv.appendChild(roomUsers);
            
            // Обработчик клика
            roomDiv.addEventListener('click', () => {
                this.switchRoom(room.id);
            });
            
            this.roomsList.appendChild(roomDiv);
        });
        
        // Автоматически выбираем первую комнату если еще не выбрана
        if (!this.currentRoomId && roomsData.length > 0) {
            this.switchRoom(roomsData[0].id);
        }
    }
    
    highlightActiveRoom(roomId) {
        // Убираем подсветку со всех комнат
        document.querySelectorAll('.room-item').forEach(item => {
            item.classList.remove('active');
        });
        
        // Подсвечиваем активную комнату
        const activeRoom = document.querySelector(`.room-item[data-room-id="${roomId}"]`);
        if (activeRoom) {
            activeRoom.classList.add('active');
        }
    }
    
    clearChat() {
        this.chatMessages.innerHTML = '';
    }
    
    clearOnlineUsers() {
        this.onlineUsersList.innerHTML = '';
        this.onlineCount.textContent = '0';
    }
    
    clearRoomsList() {
        this.roomsList.innerHTML = '';
        this.rooms = [];
    }
    
    updateConnectionStatus(status, message) {
        const statusMap = {
            'connected': {
                class: 'status-connected',
                icon: 'bi-check-circle'
            },
            'disconnected': {
                class: 'status-disconnected',
                icon: 'bi-x-circle'
            },
            'connecting': {
                class: 'status-connecting',
                icon: 'bi-arrow-clockwise'
            }
        };
        
        const statusInfo = statusMap[status] || statusMap.disconnected;
        
        this.connectionStatus.className = `status-${status}`;
        this.connectionStatus.innerHTML = `
            <i class="bi ${statusInfo.icon}"></i> ${message}
        `;
    }
    
    startPing() {
        this.pingInterval = setInterval(() => {
            if (this.isConnected && this.socket.readyState === WebSocket.OPEN) {
                this.socket.send(JSON.stringify({ type: 'ping' }));
            }
        }, 30000);
    }
    
    stopPing() {
        if (this.pingInterval) {
            clearInterval(this.pingInterval);
            this.pingInterval = null;
        }
    }
    
    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }
    
    showError(message) {
        const errorDiv = document.createElement('div');
        errorDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed top-0 end-0 m-3';
        errorDiv.style.zIndex = '1050';
        errorDiv.innerHTML = `
            <strong>Ошибка:</strong> ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(errorDiv);
        
        setTimeout(() => {
            if (errorDiv.parentNode) {
                errorDiv.parentNode.removeChild(errorDiv);
            }
        }, 5000);
    }
    
    disconnect() {
        if (this.socket) {
            this.socket.close();
        }
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    window.chatApp = new EnhancedChat();
    
    window.addEventListener('beforeunload', () => {
        if (window.chatApp) {
            window.chatApp.disconnect();
        }
    });
});