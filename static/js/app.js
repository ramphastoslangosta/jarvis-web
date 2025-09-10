/**
 * Main Application JavaScript
 * Global functions and utilities for the Jarvis Web Interface
 */

// Global application state
window.JarvisApp = {
    data: {
        dashboardData: null,
        tasks: [],
        workflows: {},
        lastUpdate: null
    },
    
    // API request wrapper
    async api(endpoint, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
        };
        
        const config = { ...defaultOptions, ...options };
        
        try {
            const response = await fetch(`/api${endpoint}`, config);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error(`API request failed for ${endpoint}:`, error);
            this.showError(`API Error: ${error.message}`);
            throw error;
        }
    },
    
    // Show error message
    showError(message) {
        if (window.jarvisWS) {
            window.jarvisWS.showNotification(message, 'error');
        } else {
            alert(message); // Fallback
        }
    },
    
    // Show success message
    showSuccess(message) {
        if (window.jarvisWS) {
            window.jarvisWS.showNotification(message, 'success');
        }
    },
    
    // Format date/time
    formatDateTime(dateString) {
        if (!dateString) return 'Never';
        
        const date = new Date(dateString);
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMins / 60);
        const diffDays = Math.floor(diffHours / 24);
        
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        if (diffDays < 7) return `${diffDays}d ago`;
        
        return date.toLocaleDateString();
    },
    
    // Format duration
    formatDuration(hours) {
        if (hours < 1) return `${Math.round(hours * 60)}m`;
        if (hours < 24) return `${hours}h`;
        return `${Math.round(hours / 24)}d`;
    },
    
    // Get priority color class
    getPriorityColor(priority) {
        const colors = {
            'critical': 'text-red-600 bg-red-100',
            'high': 'text-orange-600 bg-orange-100',
            'medium': 'text-yellow-600 bg-yellow-100',
            'low': 'text-gray-600 bg-gray-100'
        };
        return colors[priority] || colors['medium'];
    },
    
    // Get status color class
    getStatusColor(status) {
        const colors = {
            'todo': 'text-gray-600 bg-gray-100',
            'in_progress': 'text-blue-600 bg-blue-100',
            'blocked': 'text-red-600 bg-red-100',
            'in_review': 'text-purple-600 bg-purple-100',
            'done': 'text-green-600 bg-green-100',
            'cancelled': 'text-gray-400 bg-gray-50'
        };
        return colors[status] || colors['todo'];
    },
    
    // Update timestamp
    updateTimestamp() {
        const timestampElement = document.getElementById('last-update');
        if (timestampElement) {
            timestampElement.textContent = `Last updated: ${new Date().toLocaleTimeString()}`;
        }
        this.data.lastUpdate = new Date();
    }
};

// Global functions for workflow execution
async function runWorkflow(workflowName) {
    try {
        const button = event.target;
        const originalText = button.textContent;
        
        // Update button state
        button.disabled = true;
        button.textContent = '⏳ Running...';
        button.className = button.className.replace(/bg-\w+-600/, 'bg-gray-400');
        
        // Make API call
        const result = await JarvisApp.api(`/workflows/${workflowName}/run`, {
            method: 'POST'
        });
        
        JarvisApp.showSuccess(`Workflow ${workflowName} started successfully`);
        
        // Reset button after delay
        setTimeout(() => {
            button.disabled = false;
            button.textContent = originalText;
            button.className = button.className.replace('bg-gray-400', getOriginalButtonColor(workflowName));
        }, 3000);
        
    } catch (error) {
        console.error('Workflow execution failed:', error);
        
        // Reset button on error
        const button = event.target;
        button.disabled = false;
        button.textContent = button.textContent.replace('⏳ Running...', '❌ Failed');
        
        setTimeout(() => {
            button.textContent = getOriginalButtonText(workflowName);
            button.className = button.className.replace('bg-gray-400', getOriginalButtonColor(workflowName));
        }, 3000);
    }
}

function getOriginalButtonColor(workflowName) {
    const colors = {
        'sprint_coach': 'bg-jarvis-600',
        'goal_analysis': 'bg-green-600',
        'morning_briefing': 'bg-blue-600'
    };
    return colors[workflowName] || 'bg-gray-600';
}

function getOriginalButtonText(workflowName) {
    const texts = {
        'sprint_coach': '🎯 Run Sprint Coach',
        'goal_analysis': '📊 Run Goal Analysis',
        'morning_briefing': '🌅 Run Morning Brief'
    };
    return texts[workflowName] || '▶️ Run Workflow';
}

// Global task management functions
async function updateTaskStatus(taskId, newStatus) {
    try {
        await JarvisApp.api(`/tasks/${taskId}`, {
            method: 'PUT',
            body: JSON.stringify({ status: newStatus })
        });
        
        JarvisApp.showSuccess('Task status updated successfully');
        
        // Refresh data if we're on a page that shows tasks
        if (typeof refreshTasksData === 'function') {
            refreshTasksData();
        }
        if (typeof refreshDashboardData === 'function') {
            refreshDashboardData();
        }
        
    } catch (error) {
        console.error('Failed to update task status:', error);
    }
}

// Page-specific data refresh (will be overridden by page scripts)
window.refreshPageData = function() {
    console.log('Base refresh function - should be overridden by page-specific script');
};

// Auto-refresh functionality
let autoRefreshInterval = null;

function startAutoRefresh(intervalMs = 30000) { // 30 seconds default
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
    
    autoRefreshInterval = setInterval(() => {
        if (typeof window.refreshPageData === 'function') {
            window.refreshPageData();
        }
    }, intervalMs);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    console.log('Jarvis Web Interface initialized');
    
    // Start auto-refresh for most pages
    if (!window.location.pathname.includes('/settings')) {
        startAutoRefresh();
    }
    
    // Update timestamp initially
    JarvisApp.updateTimestamp();
    
    // Listen for WebSocket events if available
    if (window.jarvisWS) {
        window.jarvisWS.on('workflow_completed', (data) => {
            // Refresh page data when workflows complete
            setTimeout(() => {
                if (typeof window.refreshPageData === 'function') {
                    window.refreshPageData();
                }
            }, 1000);
        });
        
        window.jarvisWS.on('task_updated', (data) => {
            // Refresh task data when tasks are updated
            if (typeof refreshTasksData === 'function') {
                refreshTasksData();
            }
            if (typeof refreshDashboardData === 'function') {
                refreshDashboardData();
            }
        });
    }
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopAutoRefresh();
});