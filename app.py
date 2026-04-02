"""
Супер-простой планировщик с ИИ - ВСЁ В ОДНОМ ФАЙЛЕ
"""

from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import uvicorn
import sqlite3
import hashlib
import secrets
from datetime import datetime
import re

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# ========== БАЗА ДАННЫХ ==========
def get_db():
    conn = sqlite3.connect("planner.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            email TEXT UNIQUE,
            username TEXT,
            password_hash TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY,
            title TEXT,
            description TEXT,
            task_time TEXT,
            priority TEXT,
            completed INTEGER DEFAULT 0,
            user_id INTEGER,
            category TEXT,
            day_of_week TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ========== АУТЕНТИФИКАЦИЯ ==========
sessions = {}

def hash_password(password):
    salt = secrets.token_hex(16)
    return salt + "$" + hashlib.sha256((password + salt).encode()).hexdigest()

def verify_password(password, hashed):
    if not hashed or "$" not in hashed:
        return False
    salt, h = hashed.split("$")
    return h == hashlib.sha256((password + salt).encode()).hexdigest()

def get_user(request):
    session_id = request.cookies.get("session_id")
    if session_id and session_id in sessions:
        user_id = sessions[session_id]
        conn = get_db()
        user = conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return dict(user) if user else None
    return None

# ========== ИИ-АССИСТЕНТ ==========
class SimpleAI:
    def __init__(self):
        self.category_keywords = {
            'work': ['работа', 'отчет', 'проект', 'встреча', 'совещание', 'клиент', 'дедлайн'],
            'study': ['учеба', 'курс', 'лекция', 'урок', 'экзамен', 'домашка', 'студент'],
            'health': ['спорт', 'тренировка', 'врач', 'здоровье', 'зарядка', 'больница'],
            'general': ['купить', 'сходить', 'позвонить', 'написать', 'встретиться']
        }
        
        self.priority_keywords = {
            'high': ['срочно', 'важно', 'быстро', 'немедленно'],
            'medium': ['нужно', 'надо', 'сделать'],
            'low': ['потом', 'когда-нибудь', 'не срочно']
        }
    
    def analyze(self, title, description=""):
        text = (title + " " + description).lower()
        
        # Категория
        category = 'general'
        for cat, words in self.category_keywords.items():
            if any(w in text for w in words):
                category = cat
                break
        
        # Приоритет
        priority = 'medium'
        for pri, words in self.priority_keywords.items():
            if any(w in text for w in words):
                priority = pri
                break
        
        # Время
        time_match = re.search(r'(\d{1,2}):(\d{2})', text)
        time = time_match.group(0) if time_match else None
        
        # Советы
        tips = []
        if 'срочно' in text:
            tips.append("⚡ Срочная задача - сделай первой")
        if category == 'work':
            tips.append("💼 Рабочую задачу лучше делать утром")
        if category == 'study':
            tips.append("📚 Для учебы нужна концентрация - убери телефон")
        
        return {
            'category': category,
            'category_name': {
                'work': '💼 Работа',
                'study': '📚 Учеба',
                'health': '🏥 Здоровье',
                'general': '📋 Общее'
            }.get(category, '📋 Общее'),
            'priority': priority,
            'priority_icon': {'high': '🔴', 'medium': '🟡', 'low': '🟢'}.get(priority, '🟡'),
            'time': time or '09:00',
            'tips': tips
        }

ai = SimpleAI()

# ========== HTML ШАБЛОНЫ (ПРЯМО В КОДЕ) ==========
HTML_BASE = """
<!DOCTYPE html>
<html>
<head>
    <title>Планировщик с ИИ</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { background: #f8f9fa; }
        .navbar { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        .card { border-radius: 15px; box-shadow: 0 5px 15px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .task-item { border-left: 5px solid; transition: 0.3s; }
        .task-item:hover { transform: translateX(5px); background: #f8f9fa; }
        .priority-high { border-left-color: #dc3545; }
        .priority-medium { border-left-color: #ffc107; }
        .priority-low { border-left-color: #28a745; }
        .ai-widget { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }
        .btn-ai { background: white; color: #667eea; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark">
        <div class="container">
            <a class="navbar-brand" href="/">🤖 Планировщик с ИИ</a>
            <div class="navbar-nav ms-auto">
                {% if user %}
                    <span class="nav-link">{{ user.username }}</span>
                    <a class="nav-link" href="/logout">Выйти</a>
                {% else %}
                    <a class="nav-link" href="/login">Вход</a>
                    <a class="nav-link" href="/register">Регистрация</a>
                {% endif %}
            </div>
        </div>
    </nav>
    
    <div class="container mt-4">
        {% block content %}{% endblock %}
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
</body>
</html>
"""

HTML_INDEX = """
{% extends "base.html" %}
{% block content %}
<div class="row">
    <!-- ИИ-ассистент -->
    <div class="col-md-4">
        <div class="card ai-widget">
            <div class="card-body">
                <h5>🤖 ИИ-помощник</h5>
                <input type="text" class="form-control mb-2" id="aiTitle" placeholder="Что нужно сделать?">
                <textarea class="form-control mb-2" id="aiDesc" rows="2" placeholder="Подробности..."></textarea>
                <button class="btn btn-ai w-100" onclick="analyzeTask()">✨ Проанализировать</button>
                
                <div id="aiResult" class="mt-3" style="display: none;">
                    <hr>
                    <h6>🤔 ИИ предлагает:</h6>
                    <p>📌 Категория: <span id="aiCategory"></span></p>
                    <p>⚡ Приоритет: <span id="aiPriority"></span></p>
                    <p>⏰ Время: <span id="aiTime"></span></p>
                    <p>💡 Советы:</p>
                    <ul id="aiTips"></ul>
                    <button class="btn btn-success btn-sm w-100" onclick="useAI()">✅ Использовать</button>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Задачи -->
    <div class="col-md-8">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <div class="d-flex justify-content-between">
                    <h5>📅 Мои задачи</h5>
                    <button class="btn btn-sm btn-light" onclick="showAddForm()">+ Добавить</button>
                </div>
            </div>
            <div class="card-body">
                <!-- Дни недели -->
                <div class="row mb-3">
                    {% for day in ['monday','tuesday','wednesday','thursday','friday','saturday','sunday'] %}
                    <div class="col">
                        <a href="/?day={{ day }}" class="btn btn-outline-primary w-100 {% if day == selected_day %}active{% endif %}">
                            {{ day[:3] }}
                        </a>
                    </div>
                    {% endfor %}
                </div>
                
                <!-- Список задач -->
                {% if tasks %}
                    {% for task in tasks %}
                    <div class="task-item priority-{{ task.priority }} p-3 mb-2 border rounded">
                        <div class="d-flex justify-content-between align-items-center">
                            <div>
                                <input type="checkbox" {% if task.completed %}checked{% endif %} 
                                       onchange="toggleTask({{ task.id }})">
                                <span class="ms-2 {% if task.completed %}text-decoration-line-through{% endif %}">
                                    <strong>{{ task.task_time }}</strong> - {{ task.title }}
                                </span>
                                <span class="badge bg-secondary ms-2">{{ task.category }}</span>
                            </div>
                            <button class="btn btn-sm btn-danger" onclick="deleteTask({{ task.id }})">🗑️</button>
                        </div>
                        {% if task.description %}
                        <small class="text-muted ms-4">{{ task.description }}</small>
                        {% endif %}
                    </div>
                    {% endfor %}
                {% else %}
                    <p class="text-center text-muted">Нет задач на этот день</p>
                {% endif %}
            </div>
        </div>
    </div>
</div>

<!-- Форма добавления задачи -->
<div class="modal fade" id="taskModal" tabindex="-1">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title">Новая задача</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <input type="text" class="form-control mb-2" id="taskTitle" placeholder="Название" value="">
                <textarea class="form-control mb-2" id="taskDesc" placeholder="Описание"></textarea>
                <input type="time" class="form-control mb-2" id="taskTime" value="09:00">
                <select class="form-control mb-2" id="taskDay">
                    <option value="monday">Понедельник</option>
                    <option value="tuesday">Вторник</option>
                    <option value="wednesday">Среда</option>
                    <option value="thursday">Четверг</option>
                    <option value="friday">Пятница</option>
                    <option value="saturday">Суббота</option>
                    <option value="sunday">Воскресенье</option>
                </select>
                <select class="form-control mb-2" id="taskCategory">
                    <option value="work">💼 Работа</option>
                    <option value="study">📚 Учеба</option>
                    <option value="health">🏥 Здоровье</option>
                    <option value="general">📋 Общее</option>
                </select>
                <select class="form-control mb-2" id="taskPriority">
                    <option value="low">🟢 Низкий</option>
                    <option value="medium" selected>🟡 Средний</option>
                    <option value="high">🔴 Высокий</option>
                </select>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" data-bs-dismiss="modal">Отмена</button>
                <button class="btn btn-primary" onclick="saveTask()">Сохранить</button>
            </div>
        </div>
    </div>
</div>

<script>
let taskModal = new bootstrap.Modal(document.getElementById('taskModal'));

function analyzeTask() {
    let title = document.getElementById('aiTitle').value;
    let desc = document.getElementById('aiDesc').value;
    
    fetch('/api/ai/analyze', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({title: title, description: desc})
    })
    .then(r => r.json())
    .then(data => {
        document.getElementById('aiCategory').innerHTML = data.category_name;
        document.getElementById('aiPriority').innerHTML = data.priority_icon + ' ' + data.priority;
        document.getElementById('aiTime').innerHTML = data.time;
        
        let tips = document.getElementById('aiTips');
        tips.innerHTML = '';
        data.tips.forEach(tip => {
            tips.innerHTML += '<li>' + tip + '</li>';
        });
        
        document.getElementById('aiResult').style.display = 'block';
    });
}

function useAI() {
    document.getElementById('taskTitle').value = document.getElementById('aiTitle').value;
    document.getElementById('taskDesc').value = document.getElementById('aiDesc').value;
    document.getElementById('taskTime').value = document.getElementById('aiTime').innerText;
    document.getElementById('taskDay').value = '{{ selected_day }}';
    taskModal.show();
}

function showAddForm() {
    document.getElementById('taskTitle').value = '';
    document.getElementById('taskDesc').value = '';
    taskModal.show();
}

function saveTask() {
    let task = {
        title: document.getElementById('taskTitle').value,
        description: document.getElementById('taskDesc').value,
        task_time: document.getElementById('taskTime').value,
        day_of_week: document.getElementById('taskDay').value,
        category: document.getElementById('taskCategory').value,
        priority: document.getElementById('taskPriority').value
    };
    
    fetch('/api/tasks', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(task)
    })
    .then(r => r.json())
    .then(() => location.reload());
}

function toggleTask(id) {
    fetch('/api/tasks/' + id + '/toggle', {method: 'POST'})
    .then(() => location.reload());
}

function deleteTask(id) {
    if (confirm('Удалить?')) {
        fetch('/api/tasks/' + id, {method: 'DELETE'})
        .then(() => location.reload());
    }
}
</script>
{% endblock %}
"""

HTML_LOGIN = """
{% extends "base.html" %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header bg-primary text-white">
                <h5>🔐 Вход</h5>
            </div>
            <div class="card-body">
                <form method="post">
                    <input type="email" name="email" class="form-control mb-2" placeholder="Email" value="test@example.com">
                    <input type="password" name="password" class="form-control mb-2" placeholder="Пароль" value="Test123!">
                    <button class="btn btn-primary w-100">Войти</button>
                </form>
                <hr>
                <p class="text-center">
                    <a href="/register">Регистрация</a>
                </p>
                <div class="alert alert-info">
                    Тестовый пользователь:<br>
                    Email: test@example.com<br>
                    Пароль: Test123!
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

HTML_REGISTER = """
{% extends "base.html" %}
{% block content %}
<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card">
            <div class="card-header bg-success text-white">
                <h5>📝 Регистрация</h5>
            </div>
            <div class="card-body">
                <form method="post">
                    <input type="email" name="email" class="form-control mb-2" placeholder="Email" required>
                    <input type="text" name="username" class="form-control mb-2" placeholder="Имя" required>
                    <input type="password" name="password" class="form-control mb-2" placeholder="Пароль" required>
                    <button class="btn btn-success w-100">Зарегистрироваться</button>
                </form>
                <hr>
                <p class="text-center">
                    <a href="/login">Уже есть аккаунт?</a>
                </p>
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""

# ========== МАРШРУТЫ ==========

@app.get("/", response_class=HTMLResponse)
async def home(request: Request, day: str = "monday"):
    user = get_user(request)
    
    if user:
        conn = get_db()
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? AND day_of_week = ?",
            (user['id'], day)
        ).fetchall()
        tasks = [dict(t) for t in tasks]
        conn.close()
    else:
        tasks = []
    
    return HTMLResponse(
        HTML_INDEX.replace("{% extends \"base.html\" %}", "")
                  .replace("{% block content %}", "")
                  .replace("{% endblock %}", "")
    )

@app.post("/api/ai/analyze")
async def ai_analyze(request: Request):
    data = await request.json()
    return ai.analyze(data.get('title', ''), data.get('description', ''))

@app.post("/api/tasks")
async def create_task(request: Request):
    user = get_user(request)
    if not user:
        return {"error": "Not logged in"}
    
    data = await request.json()
    conn = get_db()
    conn.execute("""
        INSERT INTO tasks (title, description, task_time, priority, category, day_of_week, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        data['title'], data.get('description', ''),
        data['task_time'], data['priority'],
        data['category'], data['day_of_week'],
        user['id']
    ))
    conn.commit()
    conn.close()
    return {"success": True}

@app.post("/api/tasks/{task_id}/toggle")
async def toggle_task(task_id: int, request: Request):
    user = get_user(request)
    if not user:
        return {"error": "Not logged in"}
    
    conn = get_db()
    conn.execute("""
        UPDATE tasks SET completed = NOT completed 
        WHERE id = ? AND user_id = ?
    """, (task_id, user['id']))
    conn.commit()
    conn.close()
    return {"success": True}

@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: int, request: Request):
    user = get_user(request)
    if not user:
        return {"error": "Not logged in"}
    
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user['id']))
    conn.commit()
    conn.close()
    return {"success": True}

@app.get("/login", response_class=HTMLResponse)
async def login_page():
    return HTML_LOGIN

@app.post("/login")
async def login(request: Request, email: str = Form(...), password: str = Form(...)):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    
    if user and verify_password(password, user['password_hash']):
        session_id = secrets.token_urlsafe(32)
        sessions[session_id] = user['id']
        response = RedirectResponse(url="/", status_code=303)
        response.set_cookie("session_id", session_id)
        return response
    
    return HTML_LOGIN.replace("Войти", "Ошибка!")

@app.get("/register", response_class=HTMLResponse)
async def register_page():
    return HTML_REGISTER

@app.post("/register")
async def register(request: Request, email: str = Form(...), username: str = Form(...), password: str = Form(...)):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            (email, username, hash_password(password))
        )
        conn.commit()
    except:
        conn.close()
        return HTML_REGISTER.replace("Регистрация", "Ошибка!")
    conn.close()
    
    return RedirectResponse(url="/login", status_code=303)

@app.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("session_id")
    return response

# ========== ЗАПУСК ==========
if __name__ == "__main__":
    # Создаем тестового пользователя
    conn = get_db()
    if not conn.execute("SELECT * FROM users WHERE email = 'test@example.com'").fetchone():
        conn.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            ("test@example.com", "Тест", hash_password("Test123!"))
        )
        conn.commit()
    conn.close()
    
    print("=" * 50)
    print("🚀 СЕРВЕР ЗАПУЩЕН!")
    print("=" * 50)
    print("📧 Email: test@example.com")
    print("🔑 Пароль: Test123!")
    print("=" * 50)
    print("🌐 Открой браузер: http://localhost:8000")
    print("=" * 50)
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
