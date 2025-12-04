# save_as: start_chat_final.py
"""
Упрощенный запуск чата для России
"""

import socket
import webbrowser
import os
import sys
import threading
import time
from http.server import HTTPServer, SimpleHTTPRequestHandler
import urllib.request

def get_local_ip():
    """Получить локальный IP адрес"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def check_port_in_use(port=8000):
    """Проверить, занят ли порт"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def start_chat_server(host="0.0.0.0", port=8000):
    """Запуск чата"""
    print(f"🚀 Запуск чата на {host}:{port}...")
    
    # Изменяем app.py чтобы запускался с правильными параметрами
    import subprocess
    
    # Сначала останавливаем если уже запущено
    if check_port_in_use(port):
        print(f"⚠️ Порт {port} занят, пробую другой...")
        port = 8001
    
    # Запускаем чат
    cmd = [sys.executable, "app.py", "--host", host, "--port", str(port)]
    
    # Для Windows нужно правильное экранирование
    if os.name == 'nt':
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        subprocess.Popen(cmd)
    
    return port

def create_simple_redirect(ip, port):
    """Создать простую HTML страницу с инструкциями"""
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>WebSocket Chat</title>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            .container {{ max-width: 800px; margin: 0 auto; }}
            .card {{ border: 1px solid #ddd; border-radius: 10px; padding: 20px; margin: 20px 0; }}
            .qr-section {{ text-align: center; }}
            .url-box {{ background: #f5f5f5; padding: 10px; border-radius: 5px; font-family: monospace; }}
            .btn {{ background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; margin: 10px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🌐 WebSocket Chat</h1>
            
            <div class="card">
                <h2>📱 Как подключиться:</h2>
                <ol>
                    <li>Вы должны быть в ОДНОЙ WiFi сети с создателем чата</li>
                    <li>Откройте ссылку ниже на телефоне/компьютере</li>
                    <li>Введите имя пользователя (2-20 символов)</li>
                    <li>Нажмите "Подключиться к чату"</li>
                </ol>
            </div>
            
            <div class="card">
                <h2>🔗 Ссылки для доступа:</h2>
                <p><strong>На этом компьютере:</strong></p>
                <p class="url-box">http://localhost:{port}/chat</p>
                
                <p><strong>На других устройствах в сети:</strong></p>
                <p class="url-box">http://{ip}:{port}/chat</p>
                
                <p>
                    <a href="http://localhost:{port}/chat" class="btn">Открыть здесь</a>
                    <a href="http://{ip}:{port}/chat" class="btn">Ссылка для друзей</a>
                </p>
            </div>
            
            <div class="card">
                <h2>📲 Быстрый доступ с телефона:</h2>
                <p>Откройте камеру телефона и наведите на QR-код:</p>
                <div class="qr-section">
                    <img src="https://api.qrserver.com/v1/create-qr-code/?size=200x200&data=http://{ip}:{port}/chat" 
                         alt="QR Code" width="200" height="200">
                    <p>Или вручную введите: <code>http://{ip}:{port}/chat</code></p>
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    
    # Сохраняем HTML
    with open("chat_access.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    return f"chat_access.html"

def check_internet():
    """Проверить доступ в интернет"""
    try:
        urllib.request.urlopen('http://google.com', timeout=1)
        return True
    except:
        return False

def main():
    print("=" * 60)
    print("🇷🇺 WEB SOCKET CHAT - РОССИЙСКАЯ ВЕРСИЯ")
    print("=" * 60)
    
    # Получаем IP
    ip = get_local_ip()
    print(f"\n🌐 Ваш локальный IP: {ip}")
    print(f"💻 Компьютер в сети: {socket.gethostname()}")
    
    # Выбор порта
    port = 8000
    if check_port_in_use(port):
        print(f"⚠️ Порт {port} занят, использую 8001")
        port = 8001
    
    # Создаем страницу с инструкциями
    html_file = create_simple_redirect(ip, port)
    
    print("\n" + "═" * 60)
    print("🎯 ИНСТРУКЦИЯ:")
    print("═" * 60)
    print(f"1. На ЭТОМ компьютере: http://localhost:{port}/chat")
    print(f"2. Для ДРУЗЕЙ в той же WiFi: http://{ip}:{port}/chat")
    print("3. Скопируйте ссылку выше и отправьте друзьям")
    print("4. Или откройте файл 'chat_access.html' для QR-кода")
    print("═" * 60)
    
    # Открываем страницу с инструкциями
    webbrowser.open(f"file://{os.path.abspath(html_file)}")
    
    # Запускаем чат
    print(f"\n🚀 Запускаю чат на порту {port}...")
    
    # Модифицируем app.py на лету для работы с нужным портом
    original_app = None
    try:
        with open("app.py", "r", encoding="utf-8") as f:
            original_app = f.read()
        
        # Заменяем порт по умолчанию
        modified_app = original_app.replace('port=8000', f'port={port}')
        
        # Сохраняем временную версию
        with open("app_temp.py", "w", encoding="utf-8") as f:
            f.write(modified_app)
        
        # Импортируем и запускаем
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        
        # Динамически импортируем
        import importlib.util
        spec = importlib.util.spec_from_file_location("chat_app", "app_temp.py")
        chat_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(chat_module)
        
        # Запускаем
        chat_module.ChatApp().run(host="0.0.0.0", port=port)
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        print("\n🔧 Запускаю стандартным способом...")
        os.system(f'python app.py')
    
    finally:
        # Удаляем временный файл
        try:
            if os.path.exists("app_temp.py"):
                os.remove("app_temp.py")
        except:
            pass

if __name__ == "__main__":
    main()