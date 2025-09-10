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
        console.log('📝 Loaded tasks:', allTasks.length, 'total tasks');
        console.log('📊 Task statuses:', allTasks.map(t => `${t.title}: ${t.status}`));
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
    
    console.log('Updating task board with', filteredTasks.length, 'filtered tasks');
    
    statuses.forEach(status => {
        // Map status to correct container ID
        const statusMap = {
            'todo': 'todo-tasks',
            'in_progress': 'inprogress-tasks', 
            'blocked': 'blocked-tasks',
            'in_review': 'inreview-tasks',
            'done': 'done-tasks'
        };
        
        const countMap = {
            'todo': 'todo-count',
            'in_progress': 'inprogress-count',
            'blocked': 'blocked-count', 
            'in_review': 'inreview-count',
            'done': 'done-count'
        };
        
        const containerId = statusMap[status];
        const countId = countMap[status];
        const container = document.getElementById(containerId);
        const countElement = document.getElementById(countId);
        
        // Detailed container debugging
        console.log(`🎯 Targeting container: ${containerId}`);
        if (container) {
            console.log(`  ✅ Container found: tagName=${container.tagName}, className="${container.className}"`);
            console.log(`  📏 Container parent: ${container.parentElement ? container.parentElement.tagName + '.' + container.parentElement.className : 'none'}`);
            console.log(`  📍 Container position in DOM: ${Array.from(document.querySelectorAll(`#${containerId}`)).length} elements with this ID`);
        } else {
            console.warn(`Container not found: ${containerId}`);
            return;
        }
        
        const statusTasks = filteredTasks.filter(task => task.status === status);
        console.log(`Status ${status}: found ${statusTasks.length} tasks`);
        
        // Update count
        if (countElement) {
            countElement.textContent = statusTasks.length;
        } else {
            console.warn(`Count element not found: ${countId}`);
        }
        
        // Update tasks
        if (statusTasks.length === 0) {
            container.innerHTML = '<div class="text-center text-gray-500 py-8 text-sm">No tasks</div>';
        } else {
            console.log(`Rendering ${statusTasks.length} tasks for status ${status}`);
            try {
                const taskCards = statusTasks.map(task => {
                    console.log(`Creating card for task: ${task.title}`);
                    return createTaskCard(task);
                });
                const htmlContent = taskCards.join('');
                console.log(`Generated HTML length: ${htmlContent.length} characters`);
                container.innerHTML = htmlContent;
                
                // Immediate verification
                const actualContent = container.innerHTML;
                console.log(`✅ Successfully rendered ${statusTasks.length} tasks in ${containerId}`);
                console.log(`🔍 Container content after rendering (first 200 chars): ${actualContent.substring(0, 200)}...`);
                console.log(`📊 Container child count: ${container.children.length}`);
                
                // Check again after a brief delay
                setTimeout(() => {
                    const delayedContent = document.getElementById(containerId).innerHTML;
                    if (delayedContent !== actualContent) {
                        console.warn(`⚠️ Container content changed! Now: ${delayedContent.substring(0, 100)}...`);
                    } else {
                        console.log(`✅ Container content stable after 100ms`);
                    }
                }, 100);
                
            } catch (error) {
                console.error(`❌ Error rendering tasks for ${status}:`, error);
                container.innerHTML = `<div class="text-red-500 p-4">Error rendering tasks: ${error.message}</div>`;
            }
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
    
    // Update stats display (separate IDs from container IDs)
    document.getElementById('total-tasks-stat').textContent = stats.total;
    document.getElementById('inprogress-tasks-stat').textContent = stats.inprogress;
    document.getElementById('done-tasks-stat').textContent = stats.done;
    
    console.log('📈 Task stats updated:', stats);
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
    console.log('🔧 Tasks script loaded v2.0 - with debugging');
    console.log('🔍 Available elements:');
    console.log('  - inprogress-tasks container:', document.getElementById('inprogress-tasks') ? 'FOUND' : 'NOT FOUND');
    console.log('  - todo-tasks container:', document.getElementById('todo-tasks') ? 'FOUND' : 'NOT FOUND');
    
    // Initial data load
    console.log('🚀 Starting initial data load...');
    refreshTasksData();
    
    // Set up drag and drop (placeholder for future enhancement)
    setupDragAndDrop();
});

// Manual debug function for testing
window.manualDebugTest = function() {
    console.log('🐛 MANUAL DEBUG TEST STARTED');
    console.log('='.repeat(50));
    
    // 1. Test all containers
    const containers = ['todo-tasks', 'inprogress-tasks', 'blocked-tasks', 'inreview-tasks', 'done-tasks'];
    console.log('📋 Container Check:');
    containers.forEach(id => {
        const element = document.getElementById(id);
        console.log(`  ${id}: ${element ? '✅ FOUND' : '❌ NOT FOUND'}`);
        if (element) {
            console.log(`    Current content: ${element.innerHTML.substring(0, 100)}...`);
        }
    });
    
    // 2. Test current data state
    console.log('\n📊 Data State:');
    console.log(`  allTasks.length: ${allTasks.length}`);
    console.log(`  filteredTasks.length: ${filteredTasks.length}`);
    
    if (allTasks.length > 0) {
        const statusCounts = {};
        allTasks.forEach(task => {
            statusCounts[task.status] = (statusCounts[task.status] || 0) + 1;
        });
        console.log('  Task status breakdown:', statusCounts);
        
        // Show sample tasks
        const inProgressTasks = allTasks.filter(t => t.status === 'in_progress');
        console.log(`  Sample in_progress tasks:`);
        inProgressTasks.slice(0, 3).forEach(task => {
            console.log(`    - "${task.title}" (ID: ${task.id}, Status: ${task.status})`);
        });
    }
    
    // 3. Test manual container injection
    console.log('\n🧪 Manual Container Test:');
    const container = document.getElementById('inprogress-tasks');
    if (container) {
        const originalContent = container.innerHTML;
        container.innerHTML = `
            <div class="task-card bg-gray-50 rounded-lg border p-3 mb-3" style="border: 2px solid red;">
                <h4 class="font-medium text-sm text-gray-900">🔴 DEBUG TEST TASK</h4>
                <p class="text-xs text-gray-600">This is a manual test injection</p>
                <span class="text-xs text-blue-600">Status: in_progress</span>
            </div>
        `;
        console.log('✅ Manual injection successful - check the UI!');
        
        // Restore after 5 seconds
        setTimeout(() => {
            container.innerHTML = originalContent;
            console.log('🔄 Restored original content');
        }, 5000);
    }
    
    // 4. Test createTaskCard function directly
    console.log('\n🧪 Testing createTaskCard function:');
    const inProgressTasks = allTasks.filter(t => t.status === 'in_progress');
    if (inProgressTasks.length > 0) {
        const testTask = inProgressTasks[0];
        console.log('Testing with task:', testTask.title);
        try {
            const cardHTML = createTaskCard(testTask);
            console.log('✅ createTaskCard succeeded');
            console.log('Generated HTML preview:', cardHTML.substring(0, 200) + '...');
            
            // Test if the HTML is valid by trying to create an element
            const tempDiv = document.createElement('div');
            tempDiv.innerHTML = cardHTML;
            console.log('✅ Generated HTML is valid');
        } catch (error) {
            console.error('❌ createTaskCard failed:', error);
        }
    }
    
    // 5. Test the actual update function
    console.log('\n🔄 Testing updateTaskBoard function:');
    try {
        updateTaskBoard();
        console.log('✅ updateTaskBoard() executed without errors');
    } catch (error) {
        console.error('❌ updateTaskBoard() failed:', error);
    }
    
    // 5. API Test
    console.log('\n🌐 API Test:');
    fetch('/api/tasks')
        .then(response => response.json())
        .then(data => {
            const inProgress = data.tasks.filter(t => t.status === 'in_progress');
            console.log(`✅ API returned ${data.tasks.length} total tasks`);
            console.log(`✅ API returned ${inProgress.length} in-progress tasks`);
            if (inProgress.length > 0) {
                console.log('Sample in-progress from API:', inProgress[0]);
            }
        })
        .catch(error => console.error('❌ API Error:', error));
    
    console.log('='.repeat(50));
    console.log('🐛 DEBUG TEST COMPLETE - Check console output above!');
    
    // Also show some key info in the UI
    const debugInfo = `
        Containers found: ${containers.filter(id => document.getElementById(id)).length}/${containers.length}<br>
        Total tasks: ${allTasks.length}<br>
        Filtered tasks: ${filteredTasks.length}<br>
        In-progress tasks: ${allTasks.filter(t => t.status === 'in_progress').length}
    `;
    
    // Show debug info in a temporary overlay
    const overlay = document.createElement('div');
    overlay.style.cssText = `
        position: fixed; top: 20px; right: 20px; z-index: 9999;
        background: white; border: 2px solid red; padding: 15px;
        border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        font-family: monospace; font-size: 12px;
    `;
    overlay.innerHTML = `<strong>🐛 Debug Info:</strong><br>${debugInfo}<br><button onclick="this.parentElement.remove()">Close</button>`;
    document.body.appendChild(overlay);
    
    setTimeout(() => {
        if (overlay.parentElement) overlay.remove();
    }, 10000);
}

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
