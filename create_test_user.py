"""
Создание тестового пользователя
"""

from database import get_db, init_db
from auth import hash_password

def create_test_user():
    init_db()
    conn = get_db()
    
    # Проверяем есть ли уже
    existing = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("test@example.com",)
    ).fetchone()
    
    if existing:
        print("✅ Тестовый пользователь уже существует")
    else:
        # Создаем
        password_hash = hash_password("Test123!")
        conn.execute(
            "INSERT INTO users (email, username, password_hash) VALUES (?, ?, ?)",
            ("test@example.com", "Тестовый", password_hash)
        )
        
        # Добавляем тестовые задачи
        user_id = conn.execute(
            "SELECT id FROM users WHERE email = ?", ("test@example.com",)
        ).fetchone()['id']
        
        test_tasks = [
            ("Подготовить отчет", "Собрать данные за неделю", "10:00", "high", "work", "monday"),
            ("Совещание с командой", "Обсудить планы", "14:00", "high", "work", "monday"),
            ("Английский язык", "Урок 15", "18:00", "medium", "study", "monday"),
            ("Зарядка", "Утренняя разминка", "07:30", "medium", "health", "tuesday"),
            ("Купить продукты", "Молоко, хлеб, яйца", "18:30", "low", "general", "tuesday"),
            ("Встреча с клиентом", "Презентация проекта", "11:00", "high", "work", "wednesday"),
            ("Тренировка", "Спортзал", "19:00", "medium", "health", "wednesday"),
            ("Дедлайн проекта", "Сдать отчет", "17:00", "high", "work", "friday"),
            ("Уборка", "Убраться в квартире", "11:00", "low", "general", "saturday"),
        ]
        
        for task in test_tasks:
            conn.execute("""
                INSERT INTO tasks (title, description, task_time, priority, category, day_of_week, user_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (*task, user_id))
        
        conn.commit()
        print("✅ Тестовый пользователь создан!")
        print("✅ Добавлено тестовых задач:", len(test_tasks))
    
    conn.close()
    
    print("\n" + "=" * 40)
    print("📧 Email: test@example.com")
    print("🔑 Пароль: Test123!")
    print("=" * 40)

if __name__ == "__main__":
    create_test_user()