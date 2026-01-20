// Основные JavaScript функции для платформы

document.addEventListener('DOMContentLoaded', function() {
    // Инициализация тултипов Bootstrap
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Инициализация поповеров Bootstrap
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Обработка форм с подтверждением
    const confirmForms = document.querySelectorAll('form[data-confirm]');
    confirmForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const message = this.getAttribute('data-confirm') || 'Вы уверены?';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });
    
    // Обновление времени на странице
    updateCurrentTime();
    setInterval(updateCurrentTime, 60000);
    
    // Инициализация функционала документов
    initDocumentFunctions();
    
    // Инициализация функционала оборудования
    initEquipmentFunctions();
    
    // Инициализация AI помощника
    initAIFunctions();
});

// Обновление текущего времени
function updateCurrentTime() {
    const timeElements = document.querySelectorAll('.current-time');
    if (timeElements.length > 0) {
        const now = new Date();
        const timeString = now.toLocaleTimeString('ru-RU', {
            hour: '2-digit',
            minute: '2-digit'
        });
        timeElements.forEach(el => {
            el.textContent = timeString;
        });
    }
}

// Функции для работы с документами
function initDocumentFunctions() {
    // Скачивание документа
    document.querySelectorAll('.btn-download').forEach(btn => {
        btn.addEventListener('click', function() {
            const documentId = this.dataset.documentId;
            downloadDocument(documentId);
        });
    });
    
    // Индексация документа
    document.querySelectorAll('.btn-index').forEach(btn => {
        btn.addEventListener('click', function() {
            const documentId = this.dataset.documentId;
            indexDocument(documentId, this);
        });
    });
    
    // Быстрый просмотр документа
    document.querySelectorAll('.document-preview').forEach(preview => {
        preview.addEventListener('click', function() {
            const documentId = this.dataset.documentId;
            showDocumentPreview(documentId);
        });
    });
}

// Функции для работы с оборудованием
function initEquipmentFunctions() {
    // Обновление статуса ТО
    document.querySelectorAll('.btn-update-maintenance').forEach(btn => {
        btn.addEventListener('click', function() {
            const equipmentId = this.dataset.equipmentId;
            updateMaintenance(equipmentId);
        });
    });
    
    // Просмотр документов оборудования
    document.querySelectorAll('.btn-equipment-documents').forEach(btn => {
        btn.addEventListener('click', function() {
            const equipmentId = this.dataset.equipmentId;
            showEquipmentDocuments(equipmentId);
        });
    });
}

// Функции для AI помощника
function initAIFunctions() {
    // Отправка вопроса AI
    const aiForm = document.getElementById('aiQuestionForm');
    if (aiForm) {
        aiForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const question = document.getElementById('aiQuestionInput').value;
            const conversationId = this.dataset.conversationId;
            askAIQuestion(question, conversationId);
        });
    }
    
    // Начало нового диалога
    const newConversationBtn = document.getElementById('newConversationBtn');
    if (newConversationBtn) {
        newConversationBtn.addEventListener('click', function() {
            startNewConversation();
        });
    }
}

// API функции
function downloadDocument(documentId) {
    showLoading('Скачивание документа...');
    fetch(`/documents/${documentId}/download/`)
        .then(response => {
            if (response.ok) {
                return response.blob();
            }
            throw new Error('Ошибка скачивания');
        })
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `document_${documentId}.pdf`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            showSuccess('Документ скачан');
        })
        .catch(error => {
            showError('Ошибка при скачивании документа: ' + error.message);
        })
        .finally(() => {
            hideLoading();
        });
}

function indexDocument(documentId, button) {
    if (button.disabled) return;
    
    const originalText = button.innerHTML;
    button.disabled = true;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Индексация...';
    
    fetch(`/documents/${documentId}/index/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken(),
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showSuccess('Документ успешно проиндексирован');
            // Обновляем статус на кнопке
            button.innerHTML = '<i class="fas fa-check"></i> Индексирован';
            button.classList.remove('btn-primary');
            button.classList.add('btn-success');
        } else {
            throw new Error(data.message || 'Ошибка индексации');
        }
    })
    .catch(error => {
        showError('Ошибка индексации: ' + error.message);
        button.disabled = false;
        button.innerHTML = originalText;
    });
}

function askAIQuestion(question, conversationId = null) {
    const responseDiv = document.getElementById('aiResponse');
    const messagesDiv = document.getElementById('aiMessages');
    
    // Добавляем вопрос пользователя
    const userMessage = createAIMessage('user', question);
    if (messagesDiv) {
        messagesDiv.appendChild(userMessage);
    }
    
    // Показываем индикатор загрузки
    const loadingMessage = createAIMessage('assistant', '<div class="ai-thinking"><i class="fas fa-spinner fa-spin"></i> AI думает...</div>');
    if (messagesDiv) {
        messagesDiv.appendChild(loadingMessage);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }
    
    // Отправляем запрос
    fetch('/ai/api/ask/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken(),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            question: question,
            conversation_id: conversationId
        })
    })
    .then(response => response.json())
    .then(data => {
        // Удаляем индикатор загрузки
        if (messagesDiv && loadingMessage.parentNode) {
            loadingMessage.remove();
        }
        
        if (data.success) {
            // Добавляем ответ AI
            const assistantMessage = createAIMessage('assistant', data.answer);
            if (messagesDiv) {
                messagesDiv.appendChild(assistantMessage);
                messagesDiv.scrollTop = messagesDiv.scrollHeight;
            }
            
            // Показываем метаданные
            if (responseDiv) {
                responseDiv.innerHTML = `
                    <div class="alert alert-info mt-3">
                        <small>
                            <i class="fas fa-info-circle"></i>
                            Использовано документов: ${data.used_documents} | 
                            Токенов: ${data.tokens_used} | 
                            Время: ${data.response_time.toFixed(2)}с
                        </small>
                    </div>
                `;
            }
            
            // Очищаем поле ввода
            const questionInput = document.getElementById('aiQuestionInput');
            if (questionInput) {
                questionInput.value = '';
            }
        } else {
            throw new Error(data.error || 'Неизвестная ошибка');
        }
    })
    .catch(error => {
        // Удаляем индикатор загрузки
        if (messagesDiv && loadingMessage.parentNode) {
            loadingMessage.remove();
        }
        
        // Показываем ошибку
        const errorMessage = createAIMessage('assistant', `<div class="text-danger"><i class="fas fa-exclamation-triangle"></i> Ошибка: ${error.message}</div>`);
        if (messagesDiv) {
            messagesDiv.appendChild(errorMessage);
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }
    });
}

function createAIMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `ai-message-${role} fade-in`;
    messageDiv.innerHTML = content;
    return messageDiv;
}

function showDocumentPreview(documentId) {
    // Реализация предпросмотра документа
    console.log('Просмотр документа:', documentId);
    // В реальном приложении здесь будет модальное окно с предпросмотром
}

function updateMaintenance(equipmentId) {
    const date = prompt('Введите дату ТО (ГГГГ-ММ-ДД):', new Date().toISOString().split('T')[0]);
    if (!date) return;
    
    fetch(`/equipment/${equipmentId}/update-maintenance/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken(),
            'Content-Type': 'application/x-www-form-urlencoded'
        },
        body: `date=${encodeURIComponent(date)}`
    })
    .then(response => response.json())
    .then(data => {
        if (data.status === 'success') {
            showSuccess('Дата ТО обновлена');
            // Обновляем интерфейс
            setTimeout(() => location.reload(), 1000);
        } else {
            throw new Error(data.message);
        }
    })
    .catch(error => {
        showError('Ошибка обновления ТО: ' + error.message);
    });
}

function showEquipmentDocuments(equipmentId) {
    fetch(`/equipment/${equipmentId}/documents/`)
        .then(response => response.json())
        .then(data => {
            // Создаем модальное окно с документами
            showEquipmentDocumentsModal(data);
        })
        .catch(error => {
            showError('Ошибка загрузки документов: ' + error.message);
        });
}

function startNewConversation() {
    const title = prompt('Введите название нового диалога (необязательно):', '');
    
    fetch('/ai/api/conversation/start/', {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken(),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            title: title || ''
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showSuccess('Новый диалог создан');
            // Перенаправляем на страницу диалога
            window.location.href = `/ai/conversation/${data.conversation_id}/`;
        } else {
            throw new Error(data.error);
        }
    })
    .catch(error => {
        showError('Ошибка создания диалога: ' + error.message);
    });
}

// Вспомогательные функции
function getCSRFToken() {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
    return csrfToken ? csrfToken.value : '';
}

function showLoading(message = 'Загрузка...') {
    // Создаем или показываем индикатор загрузки
    let loadingDiv = document.getElementById('loading-overlay');
    if (!loadingDiv) {
        loadingDiv = document.createElement('div');
        loadingDiv.id = 'loading-overlay';
        loadingDiv.className = 'loading-overlay';