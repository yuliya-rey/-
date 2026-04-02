"""
ИИ-ассистент для анализа задач
"""

import re
from typing import Dict, List, Any
from datetime import datetime

class AIAssistant:
    def __init__(self):
        self.category_keywords = {
            'work': [
                'работа', 'проект', 'отчет', 'встреча', 'совещание', 'клиент',
                'дедлайн', 'офис', 'презентация', 'письмо', 'звонок', 'переговоры'
            ],
            'study': [
                'учеба', 'курс', 'лекция', 'урок', 'экзамен', 'зачет',
                'студент', 'университет', 'школа', 'домашка', 'лабораторная'
            ],
            'health': [
                'здоровье', 'спорт', 'тренировка', 'врач', 'больница',
                'лекарство', 'анализы', 'зарядка', 'фитнес', 'йога', 'бег'
            ],
            'general': [
                'купить', 'магазин', 'продукты', 'уборка', 'позвонить',
                'встретиться', 'сходить', 'посмотреть', 'приготовить'
            ]
        }
        
        self.priority_keywords = {
            'high': ['срочно', 'важно', 'критично', 'немедленно', 'быстро', 'горящий'],
            'medium': ['нужно', 'надо', 'сделать', 'запланировать'],
            'low': ['когда-нибудь', 'потом', 'не срочно', 'по возможности']
        }
        
        self.tips = {
            'work': [
                '💼 Рабочие задачи лучше делать с 10 до 12',
                '💼 Не планируйте встречи на обед',
                '💼 Оставляйте время на неожиданные задачи'
            ],
            'study': [
                '📚 Для учебы лучше всего подходит утро',
                '📚 Делайте перерывы каждые 45 минут',
                '📚 Повторяйте материал через день'
            ],
            'health': [
                '🏥 Спортом лучше заниматься в одно и то же время',
                '🏥 Планируйте прием лекарств заранее',
                '🏥 Не забывайте пить воду'
            ],
            'general': [
                '📋 Продукты лучше покупать по списку',
                '📋 Домашние дела планируйте на выходные',
                '📋 Звонки лучше делать в первой половине дня'
            ]
        }
    
    def analyze(self, title: str, description: str = "") -> Dict[str, Any]:
        text = f"{title} {description}".lower()
        
        # Категория
        category = self._detect_category(text)
        
        # Приоритет
        priority = self._detect_priority(text)
        
        # Время из текста
        time_match = re.search(r'(\d{1,2}):(\d{2})', text)
        extracted_time = time_match.group(0) if time_match else None
        
        # Оценка времени
        estimated = self._estimate_time(text, category)
        
        # Советы
        tips = self._get_tips(category, priority, text)
        
        return {
            'category': category,
            'category_name': self._get_category_name(category),
            'priority': priority,
            'priority_icon': self._get_priority_icon(priority),
            'extracted_time': extracted_time,
            'estimated_minutes': estimated,
            'estimated_time': self._minutes_to_str(estimated),
            'tips': tips,
            'confidence': {
                'category': self._get_confidence(text, category),
                'priority': self._get_priority_confidence(text, priority)
            }
        }
    
    def _detect_category(self, text: str) -> str:
        scores = {cat: 0 for cat in self.category_keywords}
        for cat, keywords in self.category_keywords.items():
            for kw in keywords:
                if kw in text:
                    scores[cat] += 1
        if max(scores.values()) == 0:
            return 'general'
        return max(scores, key=scores.get)
    
    def _detect_priority(self, text: str) -> str:
        for pri, keywords in self.priority_keywords.items():
            for kw in keywords:
                if kw in text:
                    return pri
        return 'medium'
    
    def _estimate_time(self, text: str, category: str) -> int:
        base = {'work': 60, 'study': 90, 'health': 45, 'general': 30}.get(category, 45)
        words = len(text.split())
        if words > 20:
            base += 30
        elif words > 10:
            base += 15
        if 'срочно' in text:
            base = int(base * 0.7)
        return base
    
    def _get_tips(self, category: str, priority: str, text: str) -> List[str]:
        tips = []
        if category in self.tips:
            tips.append(self.tips[category][0])
            tips.append(self.tips[category][1])
        if priority == 'high':
            tips.append('⚡ Высокоприоритетную задачу сделай первой')
        if 'завтра' in text:
            tips.append('📅 Задача на завтра - поставь напоминание')
        return tips[:3]
    
    def _get_category_name(self, cat: str) -> str:
        names = {'work': '💼 Работа', 'study': '📚 Учеба', 
                'health': '🏥 Здоровье', 'general': '📋 Общее'}
        return names.get(cat, '📋 Общее')
    
    def _get_priority_icon(self, pri: str) -> str:
        icons = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}
        return icons.get(pri, '🟡')
    
    def _minutes_to_str(self, minutes: int) -> str:
        if minutes < 60:
            return f"{minutes} мин"
        return f"{minutes // 60} ч {minutes % 60} мин"
    
    def _get_confidence(self, text: str, cat: str) -> float:
        words = text.split()
        matches = sum(1 for w in words for kw in self.category_keywords[cat] if kw in w)
        return round(min(0.5 + matches / max(len(words), 1), 0.95), 2)
    
    def _get_priority_confidence(self, text: str, pri: str) -> float:
        matches = sum(1 for kw in self.priority_keywords[pri] if kw in text)
        return round(min(0.6 + matches * 0.1, 0.95), 2)