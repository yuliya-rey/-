"""
Конфигурация приложения
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
DB_PATH = BASE_DIR / "planner.db"

APP_NAME = "Планировщик задач с ИИ"
APP_VERSION = "2.0.0"
DEBUG = True
HOST = "0.0.0.0"
PORT = 8000

CATEGORIES = {
    'work': '💼 Работа',
    'study': '📚 Учеба',
    'health': '🏥 Здоровье',
    'general': '📋 Общее'
}

WEEK_DAYS = {
    'monday': 'Понедельник',
    'tuesday': 'Вторник',
    'wednesday': 'Среда',
    'thursday': 'Четверг',
    'friday': 'Пятница',
    'saturday': 'Суббота',
    'sunday': 'Воскресенье'
}

PRIORITIES = {
    'high': {'name': 'Высокий', 'icon': '🔴', 'color': '#dc3545'},
    'medium': {'name': 'Средний', 'icon': '🟡', 'color': '#ffc107'},
    'low': {'name': 'Низкий', 'icon': '🟢', 'color': '#28a745'}
}
