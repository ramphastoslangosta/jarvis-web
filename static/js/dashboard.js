/**
 * Dashboard-specific JavaScript
 * Handles dashboard data loading, charts, and real-time updates
 */

let dashboardChart = null;

// Dashboard data refresh function
async function refreshDashboardData() {
    try {
        const data = await JarvisApp.api('/dashboard');
        updateDashboardUI(data);
        JarvisApp.updateTimestamp();
    } catch (error) {
        console.error('Failed to refresh dashboard data:', error);
    }
}

// Update dashboard UI with new data
function updateDashboardUI(data) {
    JarvisApp.data.dashboardData = data;
    
    // Update system status cards
    updateSystemStatusCards(data);
    
    // Update today's metrics
    updateTodayMetrics(data.today_metrics);
    
    // Update task lists
    updateReadyTasks(data.recent_activity ? data.recent_activity.ready_tasks : []);
    updateActiveTasks(data.recent_activity ? data.recent_activity.active_tasks : []);
    
    // Update sprint info
    updateSprintInfo(data.sprint_info);
    
    console.log('Dashboard UI updated', data);
}

function updateSystemStatusCards(data) {
    const systemStatus = data.system_status;
    const tasks = data.tasks;
    const sprint = data.sprint_info;
    
    // Workflows count (placeholder - would need workflow data)
    const workflowsCount = document.getElementById('workflows-count');
    if (workflowsCount) {
        workflowsCount.textContent = '5/5'; // Placeholder
    }
    
    // Tasks count
    const tasksCount = document.getElementById('tasks-count');
    if (tasksCount && tasks) {
        tasksCount.textContent = `${tasks.in_progress}/${tasks.total}`;
    }
    
    // Tasks completed today
    const tasksCompletedToday = document.getElementById('tasks-completed-today');
    if (tasksCompletedToday && tasks) {
        tasksCompletedToday.textContent = tasks.completed || 0;
    }
    
    // Sprint progress
    const sprintProgress = document.getElementById('sprint-progress');
    if (sprintProgress && sprint) {
        sprintProgress.textContent = `${sprint.progress}%`;
    }
    
    // Sprint days remaining
    const sprintDaysRemaining = document.getElementById('sprint-days-remaining');
    if (sprintDaysRemaining && sprint) {
        sprintDaysRemaining.textContent = sprint.days_remaining;
    }
    
    // System health
    const systemHealth = document.getElementById('system-health');
    if (systemHealth && systemStatus) {
        systemHealth.textContent = (systemStatus.status || 'Unknown').charAt(0).toUpperCase() + (systemStatus.status || 'unknown').slice(1);
    }
}

function updateTodayMetrics(todayMetrics) {
    if (!todayMetrics) return;
    
    const elements = {
        'commits-today': todayMetrics.commits || 0,
        'focus-hours-today': `${todayMetrics.focus_hours || 0}h`,
        'tasks-completed-count': todayMetrics.issues_closed || 0,
        'velocity-score': todayMetrics.velocity_score || '-'
    };
    
    Object.entries(elements).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) {
            element.textContent = value;
        }
    });
}

function updateReadyTasks(readyTasks) {
    const container = document.getElementById('ready-tasks-list');
    if (!container) return;
    
    if (!readyTasks || readyTasks.length === 0) {
        container.innerHTML = '<div class="text-center text-gray-500 py-4">No ready tasks</div>';
        return;
    }
    
    const tasksHTML = readyTasks.map(task => `
        <div class="flex items-center justify-between py-3 border-b border-gray-100 last:border-b-0">
            <div class="flex-1 min-w-0">
                <div class="flex items-center space-x-2">
                    <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${JarvisApp.getPriorityColor(task.priority)}">
                        ${task.priority}
                    </span>
                    <span class="text-xs text-gray-500">${task.type}</span>
                </div>
                <p class="text-sm font-medium text-gray-900 truncate mt-1" title="${task.title}">
                    ${task.title}
                </p>
                <p class="text-xs text-gray-500">
                    ${task.estimated_hours}h estimated
                </p>
            </div>
            <div class="flex-shrink-0 ml-4">
                <button 
                    onclick="updateTaskStatus('${task.id}', 'in_progress')"
                    class="bg-jarvis-600 text-white px-3 py-1 text-xs rounded hover:bg-jarvis-700"
                >
                    Start
                </button>
            </div>
        </div>
    `).join('');
    
    container.innerHTML = tasksHTML;
}

function updateActiveTasks(activeTasks) {
    const container = document.getElementById('active-tasks-list');
    if (!container) return;
    
    if (!activeTasks || activeTasks.length === 0) {
        container.innerHTML = '<div class="text-center text-gray-500 py-4">No active tasks</div>';
        return;
    }
    
    const tasksHTML = activeTasks.map(task => {
        const startedAt = task.started_at ? new Date(task.started_at) : null;
        const timeWorking = startedAt ? 
            Math.round((new Date() - startedAt) / (1000 * 60 * 60 * 100)) / 10 : 0;
        
        return `
            <div class="flex items-center justify-between py-3 border-b border-gray-100 last:border-b-0">
                <div class="flex-1 min-w-0">
                    <div class="flex items-center space-x-2">
                        <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${JarvisApp.getPriorityColor(task.priority)}">
                            ${task.priority}
                        </span>
                        <span class="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${JarvisApp.getStatusColor('in_progress')}">
                            In Progress
                        </span>
                    </div>
                    <p class="text-sm font-medium text-gray-900 truncate mt-1" title="${task.title}">
                        ${task.title}
                    </p>
                    <p class="text-xs text-gray-500">
                        Working for ${timeWorking}h
                    </p>
                </div>
                <div class="flex-shrink-0 ml-4 space-x-2">
                    <button 
                        onclick="updateTaskStatus('${task.id}', 'done')"
                        class="bg-green-600 text-white px-3 py-1 text-xs rounded hover:bg-green-700"
                    >
                        Complete
                    </button>
                    <button 
                        onclick="updateTaskStatus('${task.id}', 'blocked')"
                        class="bg-red-600 text-white px-3 py-1 text-xs rounded hover:bg-red-700"
                    >
                        Block
                    </button>
                </div>
            </div>
        `;
    }).join('');
    
    container.innerHTML = tasksHTML;
}

function updateSprintInfo(sprintInfo) {
    // Sprint info updates are handled in updateSystemStatusCards
    // This function can be extended for more detailed sprint information
}

// Initialize mini chart
async function initializeMiniChart() {
    try {
        const metricsData = await JarvisApp.api('/metrics');
        createMiniChart(metricsData);
    } catch (error) {
        console.error('Failed to load metrics for chart:', error);
    }
}

function createMiniChart(metricsData) {
    const ctx = document.getElementById('mini-chart');
    if (!ctx) return;
    
    // Destroy existing chart if it exists
    if (dashboardChart) {
        dashboardChart.destroy();
    }
    
    const chartData = {
        labels: metricsData.dates || [],
        datasets: [{
            label: 'Commits',
            data: metricsData.commits || [],
            borderColor: 'rgb(14, 165, 233)',
            backgroundColor: 'rgba(14, 165, 233, 0.1)',
            tension: 0.1,
            fill: true
        }]
    };
    
    const chartOptions = {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
            y: {
                beginAtZero: true,
                grid: {
                    display: false
                },
                ticks: {
                    display: false
                }
            },
            x: {
                grid: {
                    display: false
                },
                ticks: {
                    maxTicksLimit: 7
                }
            }
        },
        plugins: {
            legend: {
                display: false
            }
        },
        elements: {
            point: {
                radius: 2
            }
        }
    };
    
    dashboardChart = new Chart(ctx, {
        type: 'line',
        data: chartData,
        options: chartOptions
    });
}

// Override the global refresh function for this page
window.refreshPageData = refreshDashboardData;

// Page-specific initialization
document.addEventListener('DOMContentLoaded', () => {
    console.log('Dashboard script loaded');
    
    // Initial data load
    refreshDashboardData();
    
    // Initialize chart
    initializeMiniChart();
    
    // Set up WebSocket listeners for dashboard-specific updates
    if (window.jarvisWS) {
        window.jarvisWS.on('workflow_completed', (data) => {
            // Add to recent activity
            addRecentActivity(`Workflow ${data.workflow} ${data.success ? 'completed' : 'failed'}`);
        });
        
        window.jarvisWS.on('task_updated', (data) => {
            // Add to recent activity
            addRecentActivity(`Task status updated to ${data.status}`);
        });
    }
});

function addRecentActivity(message) {
    const activityContainer = document.getElementById('recent-activity');
    if (!activityContainer) return;
    
    const activityList = activityContainer.querySelector('.space-y-3') || activityContainer;
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    const newActivity = document.createElement('div');
    newActivity.className = 'flex items-center text-sm';
    newActivity.innerHTML = `
        <span class="text-gray-500">${now}</span>
        <span class="ml-3">${message}</span>
    `;
    
    // Insert at the beginning
    activityList.insertBefore(newActivity, activityList.firstChild);
    
    // Keep only the last 10 activities
    const activities = activityList.querySelectorAll('.flex.items-center.text-sm');
    if (activities.length > 10) {
        activities[activities.length - 1].remove();
    }
}