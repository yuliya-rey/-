from fastapi import FastAPI, Request, Form, HTTPException, Path, Query
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, JSONResponse
import uvicorn
import sqlite3
import hashlib
import secrets
from datetime import datetime
import re
import random
from typing import Optional, List
from pydantic import BaseModel, Field

# ========== PYDANTIC МОДЕЛИ (для Swagger) ==========
class TaskCreate(BaseModel):
    """Модель для создания новой задачи"""
    title: str = Field(..., min_length=1, max_length=200, description="Название задачи")
    description: Optional[str] = Field(None, max_length=1000, description="Описание задачи")
    task_time: str = Field(..., pattern=r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$', description="Время в формате ЧЧ:ММ")
    priority: str = Field(..., description="Приоритет: low/medium/high")
    category: str = Field(..., description="Категория: work/study/health/general")
    day_of_week: str = Field(..., description="День недели: monday/tuesday/wednesday/thursday/friday/saturday/sunday")

class TaskResponse(BaseModel):
    """Модель ответа с задачей"""
    id: int
    title: str
    description: Optional[str]
    task_time: str
    priority: str
    completed: bool
    category: str
    day_of_week: str
    created_at: str

class AIAnalysisRequest(BaseModel):
    """Запрос на анализ задачи ИИ"""
    title: str = Field(..., min_length=1, description="Название задачи для анализа")
    description: Optional[str] = Field("", description="Подробное описание задачи")

class AIAnalysisResponse(BaseModel):
    """Ответ ИИ с анализом задачи"""
    category: str
    category_name: str
    priority: str
    priority_icon: str
    extracted_time: Optional[str]
    estimated_time: str
    tips: List[str]

class AIAskRequest(BaseModel):
    """Вопрос к ИИ о статистике"""
    question: str = Field(..., min_length=1, description="Вопрос о статистике (например: 'какой прогресс?')")

class AIAskResponse(BaseModel):
    """Ответ ИИ на вопрос"""
    response: str

class AIStatsResponse(BaseModel):
    """Статистика от ИИ"""
    stats: dict
    ai_response: List[str]

class UserLogin(BaseModel):
    """Данные для входа"""
    email: str = Field(..., description="Email пользователя")
    password: str = Field(..., min_length=6, description="Пароль")

class UserRegister(BaseModel):
    """Данные для регистрации"""
    email: str = Field(..., description="Email пользователя")
    username: str = Field(..., min_length=3, max_length=50, description="Имя пользователя")
    password: str = Field(..., min_length=6, description="Пароль")

class UserResponse(BaseModel):
    """Ответ с данными пользователя"""
    id: int
    email: str
    username: str

# ========== ОСНОВНОЕ ПРИЛОЖЕНИЕ ==========
app = FastAPI(
    title="🤖 Планировщик задач с ИИ",
    description="""
    ## Полноценный планировщик задач с искусственным интеллектом!
    
    ### Возможности:
    * 📝 **Управление задачами** - создание, редактирование, удаление
    * 🤖 **ИИ-ассистент** - анализ задач, советы, прогноз времени
    * 📊 **Статистика** - анализ продуктивности, рекомендации
    * 💬 **Чат с ИИ** - задавай вопросы о своей продуктивности
    
    ### Быстрый старт:
    1. Зарегистрируйся или войди как test@example.com/Test123!
    2. Добавляй задачи
    3. Спрашивай ИИ о статистике
    """,
    version="3.0.0",
    contact={
        "name": "ИИ-помощник",
        "email": "ai@planner.com",
    },
    license_info={
        "name": "MIT License",
    },
    openapi_tags=[
        {
            "name": "tasks",
            "description": "🔨 **Управление задачами** - создание, получение, обновление, удаление"
        },
        {
            "name": "ai",
            "description": "🤖 **ИИ-ассистент** - анализ задач, статистика, чат"
        },
        {
            "name": "auth",
            "description": "🔐 **Аутентификация** - вход, регистрация, выход"
        },
        {
            "name": "pages",
            "description": "📄 **Веб-страницы** - HTML интерфейс"
        }
    ]
)

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# ========== БАЗА ДАННЫХ ==========
def get_db():
    conn = sqlite3.connect("planner.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            username TEXT NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            task_time TEXT NOT NULL,
            priority TEXT NOT NULL,
            completed INTEGER DEFAULT 0,
            user_id INTEGER NOT NULL,
            category TEXT DEFAULT 'general',
            day_of_week TEXT DEFAULT 'monday',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ========== АУТЕНТИФИКАЦИЯ ==========
sessions = {}

def hash_password(password):
    salt = secrets.token_hex(16)
    return f"{salt}${hashlib.sha256((password + salt).encode()).hexdigest()}"

def verify_password(password, hashed):
    if not hashed or '$' not in hashed:
        return False
    salt, h = hashed.split('$')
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
def analyze_task(title, description=""):
    text = (title + " " + description).lower()
    
    # Расширенный словарь ключевых слов
    work_words = ['работа', 'отчет', 'проект', 'встреча', 'совещание', 'клиент', 
                  'дедлайн', 'презентация', 'письмо', 'звонок', 'переговоры',
                  'договор', 'контракт', 'офис', 'коллега', 'начальник',
                  'зарплата', 'бизнес', 'продажи', 'план', 'задача']
    
    study_words = ['учеба', 'курс', 'лекция', 'урок', 'экзамен', 'зачет',
                   'студент', 'университет', 'институт', 'школа', 'домашка',
                   'лабораторная', 'курсовая', 'диплом', 'реферат', 'доклад',
                   'преподаватель', 'группа', 'пара', 'семинар', 'учиться']
    
    health_words = ['спорт', 'врач', 'здоровье', 'тренировка', 'больница',
                    'лекарство', 'таблетки', 'анализы', 'поликлиника', 'зарядка',
                    'фитнес', 'бассейн', 'йога', 'бег', 'прогулка', 'диета',
                    'витамины', 'массаж', 'отдых', 'сон', 'вода']
    
    general_words = ['купить', 'магазин', 'продукты', 'уборка', 'стирка',
                     'позвонить', 'написать', 'встретиться', 'сходить', 'посмотреть',
                     'починить', 'приготовить', 'забрать', 'отправить', 'помыть',
                     'убрать', 'прибрать', 'погладить', 'приготовить']
    
    high_words = ['срочно', 'важно', 'быстро', 'немедленно', 'критично',
                  'горящий', 'дедлайн', 'завтра', 'сегодня', 'срочный']
    
    low_words = ['потом', 'когда-нибудь', 'не срочно', 'можно позже',
                 'отложить', 'не важно', 'по возможности']
    
    # Определение категории
    work_count = sum(1 for word in work_words if word in text)
    study_count = sum(1 for word in study_words if word in text)
    health_count = sum(1 for word in health_words if word in text)
    general_count = sum(1 for word in general_words if word in text)
    
    counts = {
        'work': work_count,
        'study': study_count,
        'health': health_count,
        'general': general_count
    }
    
    category = max(counts, key=counts.get)
    if counts[category] == 0:
        category = 'general'
    
    # Определение приоритета
    high_count = sum(1 for word in high_words if word in text)
    low_count = sum(1 for word in low_words if word in text)
    
    if high_count > 0:
        priority = 'high'
    elif low_count > 0:
        priority = 'low'
    else:
        priority = 'medium'
    
    # База советов
    tips_db = {
        'work': [
            "💼 Разбей большую задачу на несколько маленьких",
            "💼 Используй технику Pomodoro: 25 мин работы, 5 отдыха",
            "💼 Самые сложные задачи делай утром",
            "💼 Не планируй больше 8 часов в день",
            "💼 Оставляй буфер между встречами 15 минут"
        ],
        'study': [
            "📚 Повторяй материал через день для лучшего запоминания",
            "📚 Делай перерывы каждые 45 минут",
            "📚 Учись в одно и то же время - выработай привычку",
            "📚 Объясняй материал другим - так лучше запоминается",
            "📚 Используй mind maps для сложных тем"
        ],
        'health': [
            "🏥 Пей воду в течение дня - 8 стаканов",
            "🏥 Спортом лучше заниматься утром",
            "🏥 Сон не меньше 7-8 часов",
            "🏥 Ешь больше овощей и фруктов",
            "🏥 Гуляй на свежем воздухе минимум 30 минут"
        ],
        'general': [
            "📋 Составляй список покупок перед походом в магазин",
            "📋 Убирай по 15 минут каждый день, а не всё в выходной",
            "📋 Планируй дела на выходные заранее",
            "📋 Звонки лучше делать в первой половине дня",
            "📋 Готовь еду на несколько дней вперед"
        ],
        'high_priority': [
            "⚡ Сделай эту задачу первой!",
            "⚡ Не откладывай - приступай сразу",
            "⚡ Убери все отвлекающие факторы",
            "⚡ Сосредоточься только на этой задаче"
        ],
        'time_suggestions': [
            "⏰ Лучшее время для сложных задач - 10:00-12:00",
            "⏰ После обеда планируй рутинные дела",
            "⏰ Утром ты продуктивнее на 30%",
            "⏰ Во вторник пик продуктивности"
        ]
    }
    
    # Собираем советы
    tips = []
    if category in tips_db:
        tips.append(random.choice(tips_db[category]))
    tips.append(random.choice(tips_db['time_suggestions']))
    if priority == 'high':
        tips.append(random.choice(tips_db['high_priority']))
    
    # Прогноз времени
    time_map = {
        'work': random.choice([45, 60, 90, 120]),
        'study': random.choice([60, 90, 120, 180]),
        'health': random.choice([30, 45, 60]),
        'general': random.choice([15, 30, 45])
    }
    
    base_time = time_map.get(category, 45)
    
    if priority == 'high':
        base_time = base_time * 0.8
    elif priority == 'low':
        base_time = base_time * 1.2
    
    word_count = len(text.split())
    if word_count > 20:
        base_time += 30
    elif word_count > 10:
        base_time += 15
    
    estimated_time = round(base_time / 5) * 5
    if estimated_time < 60:
        time_str = f"{estimated_time} мин"
    else:
        hours = estimated_time // 60
        minutes = estimated_time % 60
        time_str = f"{hours} ч {minutes} мин" if minutes else f"{hours} ч"
    
    # Извлечение времени
    time_match = re.search(r'(\d{1,2}):(\d{2})', text)
    extracted_time = time_match.group(0) if time_match else None
    
    category_names = {
        'work': '💼 Работа',
        'study': '📚 Учеба',
        'health': '🏥 Здоровье',
        'general': '📋 Общее'
    }
    
    priority_icons = {
        'high': '🔴',
        'medium': '🟡',
        'low': '🟢'
    }
    
    return {
        'category': category,
        'category_name': category_names.get(category, '📋 Общее'),
        'priority': priority,
        'priority_icon': priority_icons.get(priority, '🟡'),
        'extracted_time': extracted_time,
        'estimated_time': time_str,
        'tips': tips
    }

# ========== ФУНКЦИЯ СТАТИСТИКИ ==========
def get_ai_stats(user_id):
    conn = get_db()
    
    total = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ?", (user_id,)).fetchone()['cnt']
    completed = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND completed = 1", (user_id,)).fetchone()['cnt']
    
    categories = {}
    for cat in ['work', 'study', 'health', 'general']:
        cat_total = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND category = ?", (user_id, cat)).fetchone()['cnt']
        cat_done = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND category = ? AND completed = 1", (user_id, cat)).fetchone()['cnt']
        categories[cat] = {'total': cat_total, 'completed': cat_done}
    
    days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
    day_names = {'monday': 'Пн', 'tuesday': 'Вт', 'wednesday': 'Ср', 'thursday': 'Чт', 'friday': 'Пт', 'saturday': 'Сб', 'sunday': 'Вс'}
    day_stats = {}
    for day in days:
        day_total = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND day_of_week = ?", (user_id, day)).fetchone()['cnt']
        day_done = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND day_of_week = ? AND completed = 1", (user_id, day)).fetchone()['cnt']
        day_stats[day_names[day]] = {'total': day_total, 'completed': day_done}
    
    priority_stats = {}
    for pri in ['high', 'medium', 'low']:
        pri_total = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND priority = ?", (user_id, pri)).fetchone()['cnt']
        pri_done = conn.execute("SELECT COUNT(*) as cnt FROM tasks WHERE user_id = ? AND priority = ? AND completed = 1", (user_id, pri)).fetchone()['cnt']
        priority_stats[pri] = {'total': pri_total, 'completed': pri_done}
    
    conn.close()
    
    response = []
    if total > 0:
        percent = (completed / total) * 100
        response.append(f"📊 Всего задач: {total}, выполнено: {completed} ({percent:.1f}%)")
    else:
        response.append("📊 У тебя пока нет задач. Добавь первую!")
    
    for cat, name in [('work', 'Работа'), ('study', 'Учеба'), ('health', 'Здоровье'), ('general', 'Общее')]:
        if categories[cat]['total'] > 0:
            cat_percent = (categories[cat]['completed'] / categories[cat]['total']) * 100
            response.append(f"  • {name}: {categories[cat]['completed']}/{categories[cat]['total']} ({cat_percent:.1f}%)")
    
    best_day = None
    best_day_count = 0
    for day_name, stats in day_stats.items():
        if stats['completed'] > best_day_count:
            best_day_count = stats['completed']
            best_day = day_name
    
    if best_day:
        response.append(f"📅 Самый продуктивный день: {best_day} ({best_day_count} задач)")
    
    return {
        'stats': {
            'total': total,
            'completed': completed,
            'percent': round(percent, 1) if total > 0 else 0,
            'categories': categories,
            'days': day_stats,
            'priorities': priority_stats
        },
        'ai_response': response
    }

# ========== API ЭНДПОИНТЫ ==========

# ----- СТРАНИЦЫ (HTML) -----
@app.get("/", tags=["pages"], summary="Главная страница", description="Возвращает HTML главной страницы с задачами и ИИ")
async def home(request: Request, day: str = Query("monday", description="День недели для отображения")):
    user = get_user(request)
    
    if user:
        conn = get_db()
        tasks = conn.execute(
            "SELECT * FROM tasks WHERE user_id = ? AND day_of_week = ? ORDER BY task_time",
            (user['id'], day)
        ).fetchall()
        tasks = [dict(t) for t in tasks]
        conn.close()
    else:
        tasks = []
    
    week_days = {
        'monday': 'Понедельник', 'tuesday': 'Вторник', 'wednesday': 'Среда',
        'thursday': 'Четверг', 'friday': 'Пятница', 'saturday': 'Суббота', 'sunday': 'Воскресенье'
    }
    
    categories = {
        'work': '💼 Работа', 'study': '📚 Учеба',
        'health': '🏥 Здоровье', 'general': '📋 Общее'
    }
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "user": user,
        "tasks": tasks,
        "selected_day": day,
        "week_days": week_days,
        "categories": categories
    })

@app.get("/login", tags=["pages"], summary="Страница входа", description="Возвращает HTML страницы входа")
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", tags=["pages"], summary="Страница регистрации", description="Возвращает HTML страницы регистрации")
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

# ----- АУТЕНТИФИКАЦИЯ (API) -----
@app.post("/login", tags=["auth"], summary="Вход пользователя", description="Аутентификация и создание сессии")
async def login(
    request: Request, 
    email: str = Form(..., description="Email пользователя"),
    password: str = Form(..., description="Пароль")
):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    conn.close()
    
    if not user or not verify_password(password, user['password_hash']):
        return templates.TemplateResponse("login.html", {
            "request": request,
            "error": "Неверный email или пароль"
        })
    
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = user['id']
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie("session_id", session_id)
    return response

@app.post("/register", tags=["auth"], summary="Регистрация пользователя", description="Создание нового аккаунта")
async def register(
    request: Request,
    email: str = Form(..., description="Email"),
    username: str = Form(..., description="Имя пользователя"),
    password: str = Form(..., description="Пароль")
):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            (email, username, hash_password(password))
        )
        conn.commit()
    except:
        conn.close()
        return templates.TemplateResponse("register.html", {
            "request": request,
            "error": "Email уже зарегистрирован"
        })
    conn.close()
    
    return RedirectResponse(url="/login", status_code=303)

@app.get("/logout", tags=["auth"], summary="Выход из системы", description="Завершение сессии")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("session_id")
    return response

# ----- ЗАДАЧИ (API) -----
@app.get("/api/tasks", tags=["tasks"], summary="Получить все задачи", description="Возвращает список всех задач текущего пользователя")
async def get_all_tasks(request: Request):
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    conn = get_db()
    tasks = conn.execute("SELECT * FROM tasks WHERE user_id = ?", (user['id'],)).fetchall()
    conn.close()
    
    return JSONResponse([dict(t) for t in tasks])

@app.get("/api/tasks/{task_id}", tags=["tasks"], summary="Получить задачу по ID", description="Возвращает конкретную задачу")
async def get_task(
    request: Request,
    task_id: int = Path(..., description="ID задачи")
):
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    conn = get_db()
    task = conn.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user['id'])).fetchone()
    conn.close()
    
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    return JSONResponse(dict(task))

@app.post("/api/tasks", tags=["tasks"], summary="Создать задачу", description="Создает новую задачу")
async def create_task(request: Request, task: TaskCreate):
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    conn = get_db()
    conn.execute("""
        INSERT INTO tasks (title, description, task_time, priority, category, day_of_week, user_id)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        task.title,
        task.description or '',
        task.task_time,
        task.priority,
        task.category,
        task.day_of_week,
        user['id']
    ))
    conn.commit()
    conn.close()
    
    return JSONResponse({"success": True, "message": "Задача создана"})

@app.put("/api/tasks/{task_id}", tags=["tasks"], summary="Обновить задачу", description="Обновляет существующую задачу")
async def update_task(
    request: Request,
    task_id: int = Path(..., description="ID задачи"),
    task: TaskCreate = None
):
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    if not task:
        raise HTTPException(status_code=400, detail="Нет данных для обновления")
    
    conn = get_db()
    # Проверяем существование задачи
    existing = conn.execute("SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user['id'])).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    conn.execute("""
        UPDATE tasks 
        SET title = ?, description = ?, task_time = ?, priority = ?, category = ?, day_of_week = ?
        WHERE id = ? AND user_id = ?
    """, (
        task.title,
        task.description or '',
        task.task_time,
        task.priority,
        task.category,
        task.day_of_week,
        task_id,
        user['id']
    ))
    conn.commit()
    conn.close()
    
    return JSONResponse({"success": True, "message": "Задача обновлена"})

@app.delete("/api/tasks/{task_id}", tags=["tasks"], summary="Удалить задачу", description="Удаляет задачу по ID")
async def delete_task(
    request: Request,
    task_id: int = Path(..., description="ID задачи для удаления")
):
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    conn = get_db()
    conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user['id']))
    conn.commit()
    conn.close()
    
    return JSONResponse({"success": True, "message": "Задача удалена"})

@app.post("/api/tasks/{task_id}/toggle", tags=["tasks"], summary="Переключить статус", description="Отметить задачу как выполненную/невыполненную")
async def toggle_task(
    request: Request,
    task_id: int = Path(..., description="ID задачи")
):
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    conn = get_db()
    conn.execute(
        "UPDATE tasks SET completed = NOT completed WHERE id = ? AND user_id = ?",
        (task_id, user['id'])
    )
    conn.commit()
    conn.close()
    
    return JSONResponse({"success": True, "message": "Статус изменен"})

# ----- ИИ-АССИСТЕНТ (API) -----
@app.post("/api/ai/analyze", tags=["ai"], summary="Анализ задачи", description="ИИ анализирует задачу и предлагает категорию, приоритет и советы")
async def ai_analyze(request: AIAnalysisRequest):
    """
    **Анализирует текст задачи и возвращает:**
    * Категорию (работа/учеба/здоровье/общее)
    * Приоритет (высокий/средний/низкий)
    * Прогноз времени выполнения
    * Персональные советы
    """
    result = analyze_task(request.title, request.description or '')
    return JSONResponse(result)

@app.post("/api/ai/ask", tags=["ai"], summary="Задать вопрос ИИ", description="Задай вопрос о своей статистике и получи ответ")
async def ai_ask(request: Request, question: AIAskRequest):
    """
    **Примеры вопросов:**
    * "Какой у меня прогресс?"
    * "Какие категории задач?"
    * "Какой самый продуктивный день?"
    * "Дай совет по продуктивности"
    """
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    q = question.question.lower()
    stats_data = get_ai_stats(user['id'])
    stats = stats_data['stats']
    
    if 'категори' in q:
        response = "📊 По категориям:\n"
        for cat, name in [('work', 'Работа'), ('study', 'Учеба'), ('health', 'Здоровье'), ('general', 'Общее')]:
            if stats['categories'][cat]['total'] > 0:
                percent = (stats['categories'][cat]['completed'] / stats['categories'][cat]['total']) * 100
                response += f"  • {name}: {stats['categories'][cat]['completed']}/{stats['categories'][cat]['total']} ({percent:.1f}%)\n"
    
    elif 'день' in q:
        best_day = None
        best_count = 0
        for day, count in stats['days'].items():
            if count['completed'] > best_count:
                best_count = count['completed']
                best_day = day
        if best_day:
            response = f"📅 Лучший день: {best_day} ({best_count} задач выполнено)"
        else:
            response = "📅 Пока нет данных по дням"
    
    elif 'приоритет' in q:
        response = "⚡ По приоритетам:\n"
        for pri, name in [('high', 'Высокий'), ('medium', 'Средний'), ('low', 'Низкий')]:
            if stats['priorities'][pri]['total'] > 0:
                percent = (stats['priorities'][pri]['completed'] / stats['priorities'][pri]['total']) * 100
                response += f"  • {name}: {stats['priorities'][pri]['completed']}/{stats['priorities'][pri]['total']} ({percent:.1f}%)\n"
    
    elif 'прогресс' in q or 'сколько' in q:
        response = f"📊 Прогресс: {stats['completed']}/{stats['total']} задач ({stats['percent']}%)"
    
    elif 'совет' in q:
        if stats['percent'] < 50:
            response = "💡 Совет: Начинай день с самой важной задачи. Разбивай большие задачи на маленькие."
        elif stats['percent'] < 80:
            response = "💡 Совет: Хороший темп! Добавь еще немного усилий и достигнешь цели."
        else:
            response = "💡 Совет: Отличный результат! Не забывай про отдых между задачами."
    
    else:
        response = random.choice([
            "🤖 Я могу рассказать о твоем прогрессе, категориях задач, лучших днях. Просто спроси!",
            "🤖 Спроси меня о статистике, например: 'какой прогресс?' или 'какие категории?'",
            "🤖 Я помогу проанализировать твою продуктивность. Задай вопрос!"
        ])
    
    return JSONResponse({"response": response})

@app.get("/api/ai/stats", tags=["ai"], summary="Получить статистику", description="Возвращает полную статистику продуктивности с анализом ИИ")
async def ai_stats(request: Request):
    """
    **Возвращает:**
    * Общую статистику (всего задач, выполнено, процент)
    * Статистику по категориям
    * Статистику по дням недели
    * Статистику по приоритетам
    * Анализ от ИИ с рекомендациями
    """
    user = get_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")
    
    stats = get_ai_stats(user['id'])
    return JSONResponse(stats)

# ========== СОЗДАНИЕ ТЕСТОВОГО ПОЛЬЗОВАТЕЛЯ ==========
def create_test_user():
    conn = get_db()
    if not conn.execute("SELECT * FROM users WHERE email = 'test@example.com'").fetchone():
        conn.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            ("test@example.com", "Тест", hash_password("Test123!"))
        )
        
        user_id = conn.execute("SELECT id FROM users WHERE email = 'test@example.com'").fetchone()['id']
        
        test_tasks = [
            ("Совещание с командой", "Обсудить планы", "10:00", "high", "work", "monday", 1),
            ("Подготовить отчет", "Собрать данные", "14:00", "high", "work", "monday", 1),
            ("Английский язык", "Урок 15", "18:00", "medium", "study", "monday", 1),
            ("Зарядка", "Утренняя разминка", "07:30", "medium", "health", "tuesday", 1),
            ("Купить продукты", "Молоко, хлеб", "18:30", "low", "general", "tuesday", 0),
            ("Встреча с клиентом", "Презентация", "11:00", "high", "work", "wednesday", 0),
            ("Тренировка", "Спортзал", "19:00", "medium", "health", "wednesday", 1),
            ("Дедлайн проекта", "Сдать отчет", "17:00", "high", "work", "friday", 0),
        ]
        
        for task in test_tasks:
            conn.execute("""
                INSERT INTO tasks (title, description, task_time, priority, category, day_of_week, completed, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (*task, user_id))
        
        conn.commit()
        print("✅ Тестовый пользователь и задачи созданы")
    conn.close()

create_test_user()

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Планировщик с ИИ запущен!")
    print("=" * 60)
    print("📧 Email: test@example.com")
    print("🔑 Пароль: Test123!")
    print("=" * 60)
    print("🌐 Веб-интерфейс: http://localhost:8000")
    print("📚 Swagger UI: http://localhost:8000/docs")
    print("📋 ReDoc: http://localhost:8000/redoc")
    print("=" * 60)
    print("🤖 Доступные API эндпоинты:")
    print("   • POST   /api/tasks           - создать задачу")
    print("   • GET    /api/tasks            - все задачи")
    print("   • GET    /api/tasks/{id}       - задача по ID")
    print("   • PUT    /api/tasks/{id}       - обновить задачу")
    print("   • DELETE /api/tasks/{id}       - удалить задачу")
    print("   • POST   /api/tasks/{id}/toggle - переключить статус")
    print("   • POST   /api/ai/analyze       - анализ задачи")
    print("   • POST   /api/ai/ask           - задать вопрос")
    print("   • GET    /api/ai/stats         - статистика")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)