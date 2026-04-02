"""
Pydantic модели
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from enum import Enum

class PriorityEnum(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class CategoryEnum(str, Enum):
    WORK = "work"
    STUDY = "study"
    HEALTH = "health"
    GENERAL = "general"

class UserCreate(BaseModel):
    email: str = Field(...)
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    
    @validator('password')
    def validate_password(cls, v):
        if not any(c.isdigit() for c in v):
            raise ValueError('Пароль должен содержать цифру')
        if not any(c.isupper() for c in v):
            raise ValueError('Пароль должен содержать заглавную букву')
        return v

class UserLogin(BaseModel):
    email: str
    password: str

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    task_time: str = Field(..., pattern=r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$')
    priority: PriorityEnum
    category: CategoryEnum = CategoryEnum.GENERAL
    day_of_week: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    task_time: Optional[str] = None
    priority: Optional[PriorityEnum] = None
    category: Optional[CategoryEnum] = None
    completed: Optional[bool] = None

class AIAnalysisRequest(BaseModel):
    title: str
    description: Optional[str] = ""

class AIFeedback(BaseModel):
    prediction_id: int
    chosen_category: Optional[str] = None
    chosen_priority: Optional[str] = None
    accepted: bool = False