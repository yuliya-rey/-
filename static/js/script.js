/**
 * ИИ-ассистент - клиентская часть
 */

// Глобальные переменные
let taskModal = null;
let statsModal = null;

// Инициализация при загрузке
document.addEventListener('DOMContentLoaded', function() {
    // Инициализация модальных окон
    const taskModalEl = document.getElementById('taskModal');
    const statsModalEl = document.getElementById('statsModal');
    
    if (taskModalEl) {
        taskModal = new bootstrap.Modal(taskModalEl);
    }
    
    if (statsModalEl) {
        statsModal = new bootstrap.Modal(statsModalEl);
    }
    
    // Обновление счетчиков задач
    updateTaskCounts();
});

/**
 * Анализ задачи с помощью ИИ
 */
function analyzeTask() {
    const title = document.getElementById('aiTitle').value;
    const desc = document.getElementById('aiDesc').value;
    
    if (!title || title.length < 3) {
        showNotification('Введите название задачи (минимум 3 символа)', 'warning');
        return;
    }
    
    // Показываем загрузку
    const btn = document.querySelector('button[onclick="analyzeTask()"]');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<span class="loading-spinner"></span> Анализ...';
    btn.disabled = true;
    
    fetch('/api/ai/analyze', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            title: title,
            description: desc
        })
    })
    .then(response => response.json())
    .then(data => {
        displayAnalysis(data);
        document.getElementById('currentPredictionId').value = data.prediction_id;
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Ошибка при анализе задачи', 'error');
    })
    .finally(() => {
        btn.innerHTML = originalText;
        btn.disabled = false;
    });
}

/**
 * Отображение результатов анализа
 */
function displayAnalysis(data) {
    const resultDiv = document.getElementById('aiResult');
    
    // Категория
    document.getElementById('aiCategory').textContent = data.category_name;
    
    // Приоритет
    const prioritySpan = document.getElementById('aiPriority');
    prioritySpan.textContent = data.priority_icon + ' ' + data.priority;
    prioritySpan.className = 'badge fs-6';
    if (data.priority === 'high') {
        prioritySpan.classList.add('bg-danger');
    } else if (data.priority === 'medium') {
        prioritySpan.classList.add('bg-warning');
    } else {
        prioritySpan.classList.add('bg-success');
    }
    
    // Время
    document.getElementById('aiTime').textContent = data.estimated_time;
    
    // Советы
    const tipsList = document.getElementById('aiTips');
    tipsList.innerHTML = '';
    data.tips.forEach(tip => {
        const li = document.createElement('li');
        li.className = 'mb-1';
        li.innerHTML = '<i class="fas fa-check-circle text-success me-2"></i>' + tip;
        tipsList.appendChild(li);
    });
    
    // Показываем результат
    resultDiv.style.display = 'block';
    resultDiv.classList.add('fade-in');
}

/**
 * Использовать предложения ИИ
 */
function useAISuggestions() {
    const title = document.getElementById('aiTitle').value;
    const desc = document.getElementById('aiDesc').value;
    const predictionId = document.getElementById('currentPredictionId').value;
    
    // Заполняем форму
    document.getElementById('taskTitle').value = title;
    document.getElementById('taskDesc').value = desc;
    
    // Устанавливаем категорию
    const categoryText = document.getElementById('aiCategory').textContent;
    const categorySelect = document.getElementById('taskCategory');
    for (let i = 0; i < categorySelect.options.length; i++) {
        if (categorySelect.options[i].text === categoryText) {
            categorySelect.selectedIndex = i;
            break;
        }
    }
    
    // Устанавливаем приоритет
    const priorityText = document.getElementById('aiPriority').textContent.split(' ')[1];
    const prioritySelect = document.getElementById('taskPriority');
    prioritySelect.value = priorityText;
    
    // Отправляем фидбек
    sendFeedback(predictionId, true, 
                categorySelect.value, prioritySelect.value);
    
    // Показываем модальное окно
    if (taskModal) {
        taskModal.show();
    }
    
    // Скрываем результат
    hideAIResult();
}

/**
 * Отправка обратной связи ИИ
 */
function sendFeedback(predictionId, accepted, category = null, priority = null) {
    fetch('/api/ai/feedback', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            prediction_id: predictionId,
            chosen_category: category,
            chosen_priority: priority,
            accepted: accepted
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            console.log('Feedback sent');
        }
    })
    .catch(error => console.error('Error:', error));
}

/**
 * Скрыть результаты ИИ
 */
function hideAIResult() {
    document.getElementById('aiResult').style.display = 'none';
}

/**
 * Показать форму добавления задачи
 */
function showAddTaskForm() {
    document.getElementById('taskTitle').value = '';
    document.getElementById('taskDesc').value = '';
    document.getElementById('taskTime').value = '09:00';
    document.getElementById('taskPriority').value = 'medium';
    
    if (taskModal) {
        taskModal.show();
    }
}

/**
 * Сохранить задачу
 */
function saveTask() {
    const taskData = {
        title: document.getElementById('taskTitle').value,
        description: document.getElementById('taskDesc').value,
        task_time: document.getElementById('taskTime').value,
        day_of_week: document.getElementById('taskDay').value,
        category: document.getElementById('taskCategory').value,
        priority: document.getElementById('taskPriority').value
    };
    
    if (!taskData.title) {
        showNotification('Введите название задачи', 'warning');
        return;
    }
    
    fetch('/api/tasks', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(taskData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Задача успешно создана!', 'success');
            if (taskModal) {
                taskModal.hide();
            }
            // Обновляем страницу через секунду
            setTimeout(() => location.reload(), 1000);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Ошибка при создании задачи', 'error');
    });
}

/**
 * Переключить статус задачи
 */
function toggleTask(taskId) {
    fetch(`/api/tasks/${taskId}/toggle`, {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            location.reload();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Ошибка при обновлении задачи', 'error');
    });
}

/**
 * Удалить задачу
 */
function deleteTask(taskId) {
    if (!confirm('Вы уверены, что хотите удалить эту задачу?')) {
        return;
    }
    
    fetch(`/api/tasks/${taskId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Задача удалена', 'info');
            location.reload();
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Ошибка при удалении задачи', 'error');
    });
}

/**
 * Обновить счетчики задач по дням
 */
function updateTaskCounts() {
    fetch('/api/tasks')
    .then(response => response.json())
    .then(tasks => {
        const counts = {};
        tasks.forEach(task => {
            const day = task.day_of_week;
            counts[day] = (counts[day] || 0) + 1;
        });
        
        for (const [day, count] of Object.entries(counts)) {
            const badge = document.getElementById(`task-count-${day}`);
            if (badge) {
                badge.textContent = count;
            }
        }
    })
    .catch(error => console.error('Error:', error));
}

/**
 * Клик по рекомендации
 */
function recommendationClicked(recId) {
    fetch(`/api/ai/recommendations/${recId}/click`, {
        method: 'POST'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Рекомендация отмечена', 'info');
        }
    })
    .catch(error => console.error('Error:', error));
}

/**
 * Показать статистику
 */
function showStats() {
    if (!statsModal) return;
    
    // Получаем данные
    fetch('/api/tasks')
    .then(response => response.json())
    .then(tasks => {
        // Группируем по дням
        const days = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'];
        const dayNames = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
        const completedData = [];
        const totalData = [];
        
        days.forEach(day => {
            const dayTasks = tasks.filter(t => t.day_of_week === day);
            const completed = dayTasks.filter(t => t.completed).length;
            totalData.push(dayTasks.length);
            completedData.push(completed);
        });
        
        // Создаем график
        const ctx = document.getElementById('statsChart').getContext('2d');
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: dayNames,
                datasets: [
                    {
                        label: 'Всего задач',
                        data: totalData,
                        backgroundColor: 'rgba(54, 162, 235, 0.5)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    },
                    {
                        label: 'Выполнено',
                        data: completedData,
                        backgroundColor: 'rgba(75, 192, 192, 0.5)',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        borderWidth: 1
                    }
                ]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        stepSize: 1
                    }
                }
            }
        });
        
        statsModal.show();
    })
    .catch(error => console.error('Error:', error));
}

/**
 * Показать уведомление
 */
function showNotification(message, type = 'info') {
    // Создаем контейнер
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    
    // Создаем уведомление
    const toast = document.createElement('div');
    toast.className = `toast show align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="fas me-2 ${
                    type === 'success' ? 'fa-check-circle' :
                    type === 'warning' ? 'fa-exclamation-triangle' :
                    type === 'error' ? 'fa-times-circle' : 'fa-info-circle'
                }"></i>
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" 
                    data-bs-dismiss="toast"></button>
        </div>
    `;
    
    container.appendChild(toast);
    
    // Автоматическое скрытие через 3 секунды
    setTimeout(() => {
        toast.remove();
    }, 3000);
}