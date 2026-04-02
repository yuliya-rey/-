"""
База данных для ИИ-ассистента
"""

import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from database import get_db

class AIDatabase:
    def __init__(self):
        self._init_tables()
    
    def _init_tables(self):
        conn = get_db()
        cursor = conn.cursor()
        
        # Таблица предсказаний
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task_text TEXT NOT NULL,
                suggested_category TEXT,
                suggested_priority TEXT,
                confidence_category REAL,
                confidence_priority REAL,
                chosen_category TEXT,
                chosen_priority TEXT,
                feedback_received BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица статистики
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                date DATE NOT NULL,
                total_requests INTEGER DEFAULT 0,
                accepted INTEGER DEFAULT 0,
                UNIQUE(user_id, date)
            )
        ''')
        
        # Таблица рекомендаций
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ai_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                rec_text TEXT NOT NULL,
                rec_type TEXT NOT NULL,
                shown_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                clicked_at TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_prediction(self, user_id: int, task_text: str, 
                       suggestions: Dict) -> int:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO ai_predictions (
                user_id, task_text, suggested_category, suggested_priority,
                confidence_category, confidence_priority
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            user_id, task_text[:500],
            suggestions.get('category'),
            suggestions.get('priority'),
            suggestions.get('confidence', {}).get('category', 0),
            suggestions.get('confidence', {}).get('priority', 0)
        ))
        pred_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return pred_id
    
    def update_feedback(self, pred_id: int, category: str = None, 
                       priority: str = None, accepted: bool = False):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE ai_predictions 
            SET chosen_category = ?, chosen_priority = ?, feedback_received = TRUE
            WHERE id = ?
        ''', (category, priority, pred_id))
        conn.commit()
        conn.close()
        
        # Обновляем статистику
        self._update_stats(1, accepted)
    
    def _update_stats(self, user_id: int, accepted: bool):
        conn = get_db()
        cursor = conn.cursor()
        today = datetime.now().date()
        
        cursor.execute('''
            INSERT INTO ai_stats (user_id, date, total_requests, accepted)
            VALUES (?, ?, 1, ?)
            ON CONFLICT(user_id, date) DO UPDATE SET
                total_requests = total_requests + 1,
                accepted = accepted + ?
        ''', (user_id, today, 1 if accepted else 0, 1 if accepted else 0))
        
        conn.commit()
        conn.close()
    
    def add_recommendation(self, user_id: int, text: str, type: str = 'tip'):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO ai_recommendations (user_id, rec_text, rec_type)
            VALUES (?, ?, ?)
        ''', (user_id, text, type))
        conn.commit()
        conn.close()
    
    def get_recommendations(self, user_id: int, limit: int = 3) -> List[Dict]:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, rec_text, rec_type FROM ai_recommendations
            WHERE user_id = ? AND clicked_at IS NULL
            ORDER BY shown_at DESC LIMIT ?
        ''', (user_id, limit))
        recs = cursor.fetchall()
        conn.close()
        return [dict(r) for r in recs]
    
    def mark_clicked(self, rec_id: int):
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE ai_recommendations SET clicked_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (rec_id,))
        conn.commit()
        conn.close()