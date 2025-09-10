/**
 * Tasks page JavaScript
 * Handles task management, kanban board, and filtering
 */

let allTasks = [];
let filteredTasks = [];

// Tasks data refresh function
async function refreshTasksData() {
    try {
        const response = await JarvisApp.api('/tasks');
        allTasks = response.tasks || [];
        applyFilters();
        updateTaskStats();
        JarvisApp.updateTimestamp();
    } catch (error) {
        console.error('Failed to refresh tasks data:', error);
    }
}

// Apply filters and update display
function applyFilters() {
    const statusFilter = document.getElementById('status-filter').value;
    const priorityFilter = document.getElementById('priority-filter').value;
    const searchInput = document.getElementById('search-input').value.toLowerCase();
    
    filteredTasks = allTasks.filter(task => {
        const statusMatch = !statusFilter || task.status === statusFilter;
        const priorityMatch = !priorityFilter || task.priority === priorityFilter;
        const searchMatch = !searchInput || 
            task.title.toLowerCase().includes(searchInput) ||
            task.description.toLowerCase().includes(searchInput);
        
        return statusMatch && priorityMatch && searchMatch;
    });
    
    updateTaskBoard();
    updateTaskStats();
}

// Update task board with filtered tasks
function updateTaskBoard() {
    const statuses = ['todo', 'in_progress', 'blocked', 'in_review', 'done'];
    
    statuses.forEach(status => {
        const container = document.getElementById(`${status.replace('_', '')}-tasks`);
        const countElement = document.getElementById(`${status.replace('_', '')}-count`);
        
        if (!container) return;
        
        const statusTasks = filteredTasks.filter(task => task.status === status);
        
        // Update count
        if (countElement) {
            countElement.textContent = statusTasks.length;
        }
        
        // Update tasks
        if (statusTasks.length === 0) {
            container.innerHTML = '<div class="text-center text-gray-500 py-8 text-sm">No tasks</div>';
        } else {
            container.innerHTML = statusTasks.map(task => createTaskCard(task)).join('');
        }
    });
}

// Create HTML for a task card
function createTaskCard(task) {
    const priorityClass = JarvisApp.getPriorityColor(task.priority);
    const timeInfo = getTimeInfo(task);
    
    return `
        <div class="task-card bg-gray-50 rounded-lg border p-3 hover:shadow-md cursor-pointer" 
             onclick="showTaskDetails('${task.id}')"
             draggable="true" 
             data-task-id="${task.id}">
            
            <!-- Priority and Type -->
            <div class="flex items-center justify-between mb-2">
                <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${priorityClass}">
                    ${task.priority}
                </span>
                <span class="text-xs text-gray-500 bg-gray-200 px-2 py-1 rounded">
                    ${task.type}
                </span>
            </div>
            
            <!-- Title -->
            <h4 class="font-medium text-sm text-gray-900 mb-2 line-clamp-2" title="${task.title}">
                ${task.title}
            </h4>
            
            <!-- Description -->
            <p class="text-xs text-gray-600 mb-3 line-clamp-2" title="${task.description}">
                ${task.description}
            </p>
            
            <!-- Time and Tags -->
            <div class="space-y-2">
                <div class="flex items-center justify-between text-xs text-gray-500">
                    <span>⏱️ ${task.estimated_hours}h est.</span>
                    ${timeInfo ? `<span>${timeInfo}</span>` : ''}
                </div>
                
                ${task.tags && task.tags.length > 0 ? `
                    <div class="flex flex-wrap gap-1">
                        ${task.tags.slice(0, 3).map(tag => `
                            <span class="bg-blue-100 text-blue-800 text-xs px-2 py-1 rounded">
                                ${tag}
                            </span>
                        `).join('')}
                        ${task.tags.length > 3 ? `<span class="text-xs text-gray-500">+${task.tags.length - 3}</span>` : ''}
                    </div>
                ` : ''}
            </div>
            
            <!-- Quick Actions -->
            <div class="mt-3 flex space-x-2" onclick="event.stopPropagation()">
                ${getQuickActions(task)}
            </div>
        </div>
    `;
}

// Get time information for a task
function getTimeInfo(task) {
    if (task.status === 'done' && task.completed_at) {
        return `✅ ${JarvisApp.formatDateTime(task.completed_at)}`;
    } else if (task.status === 'in_progress' && task.started_at) {
        const startTime = new Date(task.started_at);
        const hoursWorking = Math.round((new Date() - startTime) / (1000 * 60 * 60) * 10) / 10;
        return `⏰ ${hoursWorking}h`;
    } else if (task.created_at) {
        return `📅 ${JarvisApp.formatDateTime(task.created_at)}`;
    }
    return null;
}

// Get quick action buttons for a task
function getQuickActions(task) {
    const actions = [];
    
    switch (task.status) {
        case 'todo':
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'in_progress')" 
                        class="bg-blue-600 text-white px-2 py-1 text-xs rounded hover:bg-blue-700">
                    Start
                </button>
            `);
            break;
            
        case 'in_progress':
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'done')" 
                        class="bg-green-600 text-white px-2 py-1 text-xs rounded hover:bg-green-700">
                    Complete
                </button>
            `);
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'blocked')" 
                        class="bg-red-600 text-white px-2 py-1 text-xs rounded hover:bg-red-700">
                    Block
                </button>
            `);
            break;
            
        case 'blocked':
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'in_progress')" 
                        class="bg-blue-600 text-white px-2 py-1 text-xs rounded hover:bg-blue-700">
                    Unblock
                </button>
            `);
            break;
            
        case 'in_review':
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'done')" 
                        class="bg-green-600 text-white px-2 py-1 text-xs rounded hover:bg-green-700">
                    Approve
                </button>
            `);
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'in_progress')" 
                        class="bg-yellow-600 text-white px-2 py-1 text-xs rounded hover:bg-yellow-700">
                    Revise
                </button>
            `);
            break;
            
        case 'done':
            actions.push(`
                <button onclick="updateTaskStatus('${task.id}', 'in_progress')" 
                        class="bg-gray-600 text-white px-2 py-1 text-xs rounded hover:bg-gray-700">
                    Reopen
                </button>
            `);
            break;
    }
    
    return actions.join('');
}

// Update task statistics
function updateTaskStats() {
    const stats = {
        total: allTasks.length,
        inprogress: allTasks.filter(t => t.status === 'in_progress').length,
        done: allTasks.filter(t => t.status === 'done').length
    };
    
    document.getElementById('total-tasks').textContent = stats.total;
    document.getElementById('inprogress-tasks').textContent = stats.inprogress;
    document.getElementById('done-tasks').textContent = stats.done;
}

// Show task details modal
async function showTaskDetails(taskId) {
    const task = allTasks.find(t => t.id.startsWith(taskId));
    if (!task) return;
    
    const modal = document.getElementById('task-modal');
    const title = document.getElementById('modal-title');
    const content = document.getElementById('modal-content');
    
    title.textContent = task.title;
    
    content.innerHTML = `
        <div class="space-y-6">
            <!-- Basic Info -->
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700">Status</label>
                    <select id="modal-status" class="mt-1 block w-full rounded-md border-gray-300 text-sm">
                        <option value="todo" ${task.status === 'todo' ? 'selected' : ''}>Todo</option>
                        <option value="in_progress" ${task.status === 'in_progress' ? 'selected' : ''}>In Progress</option>
                        <option value="blocked" ${task.status === 'blocked' ? 'selected' : ''}>Blocked</option>
                        <option value="in_review" ${task.status === 'in_review' ? 'selected' : ''}>In Review</option>
                        <option value="done" ${task.status === 'done' ? 'selected' : ''}>Done</option>
                    </select>
                </div>
                
                <div>
                    <label class="block text-sm font-medium text-gray-700">Priority</label>
                    <span class="inline-flex items-center px-3 py-2 rounded-md text-sm font-medium ${JarvisApp.getPriorityColor(task.priority)} mt-1">
                        ${task.priority}
                    </span>
                </div>
            </div>
            
            <!-- Description -->
            <div>
                <label class="block text-sm font-medium text-gray-700">Description</label>
                <p class="mt-1 text-sm text-gray-900">${task.description}</p>
            </div>
            
            <!-- Time Info -->
            <div class="grid grid-cols-3 gap-4">
                <div>
                    <label class="block text-sm font-medium text-gray-700">Estimated Hours</label>
                    <p class="mt-1 text-sm text-gray-900">${task.estimated_hours}h</p>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700">Actual Hours</label>
                    <p class="mt-1 text-sm text-gray-900">${task.actual_hours}h</p>
                </div>
                <div>
                    <label class="block text-sm font-medium text-gray-700">Type</label>
                    <p class="mt-1 text-sm text-gray-900">${task.type}</p>
                </div>
            </div>
            
            <!-- Tags -->
            ${task.tags && task.tags.length > 0 ? `
                <div>
                    <label class="block text-sm font-medium text-gray-700">Tags</label>
                    <div class="mt-1 flex flex-wrap gap-2">
                        ${task.tags.map(tag => `
                            <span class="bg-blue-100 text-blue-800 text-sm px-2 py-1 rounded">
                                ${tag}
                            </span>
                        `).join('')}
                    </div>
                </div>
            ` : ''}
            
            <!-- Acceptance Criteria -->
            ${task.acceptance_criteria && task.acceptance_criteria.length > 0 ? `
                <div>
                    <label class="block text-sm font-medium text-gray-700">Acceptance Criteria</label>
                    <ul class="mt-1 list-disc list-inside text-sm text-gray-900 space-y-1">
                        ${task.acceptance_criteria.map(criteria => `
                            <li>${criteria}</li>
                        `).join('')}
                    </ul>
                </div>
            ` : ''}
            
            <!-- Timestamps -->
            <div class="border-t pt-4">
                <h4 class="text-sm font-medium text-gray-700 mb-2">Timeline</h4>
                <div class="space-y-2 text-sm text-gray-600">
                    <div>Created: ${JarvisApp.formatDateTime(task.created_at)}</div>
                    ${task.started_at ? `<div>Started: ${JarvisApp.formatDateTime(task.started_at)}</div>` : ''}
                    ${task.completed_at ? `<div>Completed: ${JarvisApp.formatDateTime(task.completed_at)}</div>` : ''}
                </div>
            </div>
            
            <!-- Actions -->
            <div class="border-t pt-4 flex justify-end space-x-3">
                <button onclick="closeTaskModal()" 
                        class="bg-gray-300 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-400">
                    Cancel
                </button>
                <button onclick="updateTaskFromModal('${task.id}')" 
                        class="bg-jarvis-600 text-white px-4 py-2 rounded-md hover:bg-jarvis-700">
                    Update Task
                </button>
            </div>
        </div>
    `;
    
    modal.classList.remove('hidden');
}

// Update task from modal
async function updateTaskFromModal(taskId) {
    const newStatus = document.getElementById('modal-status').value;
    await updateTaskStatus(taskId, newStatus);
    closeTaskModal();
}

// Close task modal
function closeTaskModal() {
    document.getElementById('task-modal').classList.add('hidden');
}

// Show add task modal (placeholder)
function showAddTaskModal() {
    JarvisApp.showSuccess('Add task functionality will be implemented in the next version');
}

// Override the global refresh function for this page
window.refreshPageData = refreshTasksData;

// Page-specific initialization
document.addEventListener('DOMContentLoaded', () => {
    console.log('Tasks script loaded');
    
    // Initial data load
    refreshTasksData();
    
    // Set up drag and drop (placeholder for future enhancement)
    setupDragAndDrop();
});

// Basic drag and drop setup (placeholder)
function setupDragAndDrop() {
    // This would implement full drag and drop functionality
    // For now, just adding the event listeners structure
    
    document.addEventListener('dragstart', (e) => {
        if (e.target.classList.contains('task-card')) {
            e.target.classList.add('dragging');
        }
    });
    
    document.addEventListener('dragend', (e) => {
        if (e.target.classList.contains('task-card')) {
            e.target.classList.remove('dragging');
        }
    });
}