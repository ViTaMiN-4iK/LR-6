/**
 * WebSocket клиент для чата.
 */

class WebSocketChat {
    constructor() {
        this.socket = null;
        this.userId = null;
        this.username = null;
        this.isConnected = false;
        this.pingInterval = null;
        
        this.initElements();
        this.initEventListeners();
        this.generateUserId();
    }
    
    initElements() {
        // Формы
        this.loginForm = document.getElementById('loginForm');
        this.messageForm = document.getElementById('messageForm');
        
        // Поля ввода
        this.usernameInput = document.getElementById('username');
        this.messageInput = document.getElementById('messageInput');
        
        // Кнопки
        this.connectButton = document.getElementById('connectButton');
        this.sendButton = document.getElementById('sendButton');
        
        // Контейнеры
        this.chatMessages = document.getElementById('chatMessages');
        this.onlineUsersList = document.getElementById('onlineUsersList');
        this.connectionStatus = document.getElementById('connectionStatus');
        this.onlineCount = document.getElementById('onlineCount');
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
    }
    
    generateUserId() {
        // Генерация уникального ID пользователя
        this.userId = 'user_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }
    
    async connect() {
        const username = this.usernameInput.value.trim();
        
        // Валидация имени пользователя
        if (!username) {
            this.showError('Введите имя пользователя');
            return;
        }
        
        if (username.length < 2) {
            this.showError('Имя должно содержать минимум 2 символа');
            return;
        }
        
        if (username.length > 20) {
            this.showError('Имя не должно превышать 20 символов');
            return;
        }
        
        this.username = username;
        this.updateConnectionStatus('connecting', 'Подключение...');
        
        try {
            // Создание WebSocket соединения
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/${this.userId}/${encodeURIComponent(username)}`;
            
            this.socket = new WebSocket(wsUrl);
            
            // Обработчики событий WebSocket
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
        
        // Показываем форму сообщения, скрываем форму входа
        this.loginForm.style.display = 'none';
        this.messageForm.style.display = 'block';
        this.messageInput.focus();
        
        this.updateConnectionStatus('connected', 'Подключено к чату');
        
        // Запускаем ping для поддержания соединения
        this.startPing();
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
        
        // Показываем форму входа, скрываем форму сообщения
        this.loginForm.style.display = 'block';
        this.messageForm.style.display = 'none';
        
        this.updateConnectionStatus('disconnected', 'Отключено от чата');
        
        // Очищаем список пользователей
        this.updateOnlineUsers([]);
        
        // Останавливаем ping
        this.stopPing();
    }
    
    onSocketError(error) {
        console.error('WebSocket ошибка:', error);
        this.showError('Ошибка соединения с сервером');
    }
    
handleMessage(data) {
    console.log('📨 Получено сообщение:', data);  // Для отладки
    
    switch (data.type) {
        case 'history':
            console.log('📜 История:', data.data.length, 'сообщений');
            this.displayHistory(data.data);
            break;
            
        case 'message':
            console.log('💬 Сообщение от:', data.data.username);
            this.displayMessage(data.data);
            break;
            
        case 'online_users':
            console.log('👥 Онлайн пользователи:', data.data);
            this.updateOnlineUsers(data.data);
            break;
            
        case 'pong':
            console.log('🏓 Получен pong');
            break;
            
        default:
            console.log('❓ Неизвестный тип сообщения:', data);
    }
}

// И метод updateOnlineUsers:
updateOnlineUsers(users) {
    console.log('👥 Обновление списка онлайн:', users);
    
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
        console.log('👤 Добавляем пользователя:', user);
        
        const userDiv = document.createElement('div');
        userDiv.className = 'user-item d-flex justify-content-between align-items-center';
        
        const userInfo = document.createElement('span');
        userInfo.className = 'user-online';
        userInfo.innerHTML = `<i class="bi bi-person-circle"></i> ${user.username}`;
        
        const userTime = document.createElement('small');
        userTime.className = 'text-muted';
        
        // Форматируем время подключения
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

    // Улучшенный метод updateOnlineUsers:
    updateOnlineUsers(users) {
        console.log('Обновление списка онлайн:', users);
        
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
            
            const userSpan = document.createElement('span');
            userSpan.className = 'user-online';
            userSpan.innerHTML = `<i class="bi bi-person-circle"></i> ${user.username}`;
            
            userDiv.appendChild(userSpan);
            this.onlineUsersList.appendChild(userDiv);
        });
    }
    
    sendMessage() {
        if (!this.isConnected || !this.socket) {
            this.showError('Не подключено к чату');
            return;
        }
        
        const messageText = this.messageInput.value.trim();
        
        if (!messageText) {
            return;
        }
        
        // Отправка сообщения через WebSocket
        const message = {
            type: 'message',
            text: messageText,
            timestamp: new Date().toISOString()
        };
        
        this.socket.send(JSON.stringify(message));
        
        // Очищаем поле ввода
        this.messageInput.value = '';
        
        // Фокус обратно на поле ввода
        this.messageInput.focus();
    }
    
    displayHistory(messages) {
        // Очищаем чат
        this.chatMessages.innerHTML = '';
        
        // Отображаем историю сообщений
        messages.forEach(message => {
            this.displayMessage(message);
        });
        
        // Прокручиваем вниз
        this.scrollToBottom();
    }
    
    displayMessage(messageData) {
        const messageElement = this.createMessageElement(messageData);
        this.chatMessages.appendChild(messageElement);
        
        // Прокручиваем вниз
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
        usernameSpan.textContent = messageData.username || 'Неизвестный';
        
        const timeSpan = document.createElement('span');
        timeSpan.className = 'message-time';
        
        // Форматирование времени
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
    
    updateOnlineUsers(users) {
        // Обновляем счетчик
        this.onlineCount.textContent = users.length;
        
        // Очищаем список
        this.onlineUsersList.innerHTML = '';
        
        if (users.length === 0) {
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
            
            const userSpan = document.createElement('span');
            userSpan.className = 'user-online';
            userSpan.innerHTML = `<i class="bi bi-person-circle"></i> ${user.username}`;
            
            userDiv.appendChild(userSpan);
            this.onlineUsersList.appendChild(userDiv);
        });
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
        // Отправляем ping каждые 30 секунд для поддержания соединения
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
        // Создаем временное уведомление об ошибке
        const errorDiv = document.createElement('div');
        errorDiv.className = 'alert alert-danger alert-dismissible fade show position-fixed top-0 end-0 m-3';
        errorDiv.style.zIndex = '1050';
        errorDiv.innerHTML = `
            <strong>Ошибка:</strong> ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(errorDiv);
        
        // Автоматически удаляем через 5 секунд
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

// Инициализация чата при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    window.chatApp = new WebSocketChat();
    
    // Отключение при закрытии страницы
    window.addEventListener('beforeunload', () => {
        if (window.chatApp) {
            window.chatApp.disconnect();
        }
    });
});