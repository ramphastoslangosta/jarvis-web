/**
 * WebSocket client for real-time updates
 * Handles connection, reconnection, and message broadcasting
 */

class JarvisWebSocket {
    constructor() {
        this.ws = null;
        this.reconnectInterval = 5000; // 5 seconds
        this.maxReconnectAttempts = 10;
        this.reconnectAttempts = 0;
        this.listeners = {};
        
        this.connect();
    }

    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        try {
            this.ws = new WebSocket(wsUrl);
            this.setupEventHandlers();
        } catch (error) {
            console.error('WebSocket connection failed:', error);
            this.scheduleReconnect();
        }
    }

    setupEventHandlers() {
        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.reconnectAttempts = 0;
            this.updateConnectionStatus(true);
            this.emit('connected');
        };

        this.ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.handleMessage(data);
            } catch (error) {
                console.error('Failed to parse WebSocket message:', error);
            }
        };

        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            this.updateConnectionStatus(false);
            this.emit('disconnected');
            this.scheduleReconnect();
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.emit('error', error);
        };
    }

    handleMessage(data) {
        console.log('WebSocket message received:', data);
        
        switch (data.type) {
            case 'workflow_started':
                this.showNotification(`🔄 Workflow ${data.workflow} started`, 'info');
                this.emit('workflow_started', data);
                break;
                
            case 'workflow_completed':
                if (data.success) {
                    this.showNotification(`✅ Workflow ${data.workflow} completed`, 'success');
                } else {
                    this.showNotification(`❌ Workflow ${data.workflow} failed: ${data.error}`, 'error');
                }
                this.emit('workflow_completed', data);
                break;
                
            case 'task_updated':
                this.showNotification(`📝 Task updated: ${data.status}`, 'info');
                this.emit('task_updated', data);
                break;
                
            default:
                this.emit('message', data);
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Scheduling reconnect attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts} in ${this.reconnectInterval}ms`);
            
            setTimeout(() => {
                this.connect();
            }, this.reconnectInterval);
        } else {
            console.error('Max reconnection attempts reached');
            this.showNotification('Connection lost. Please refresh the page.', 'error');
        }
    }

    updateConnectionStatus(connected) {
        const statusElement = document.getElementById('connection-status');
        if (statusElement) {
            const dot = statusElement.querySelector('div');
            const text = statusElement.querySelector('span');
            
            if (connected) {
                dot.className = 'h-2 w-2 bg-green-400 rounded-full';
                text.textContent = 'Connected';
            } else {
                dot.className = 'h-2 w-2 bg-red-400 rounded-full';
                text.textContent = 'Disconnected';
            }
        }
    }

    showNotification(message, type = 'info') {
        const notificationsContainer = document.getElementById('notifications');
        if (!notificationsContainer) return;

        const notification = document.createElement('div');
        notification.className = this.getNotificationClasses(type);
        notification.innerHTML = `
            <span>${message}</span>
            <button onclick="this.parentElement.remove()" class="ml-2 text-gray-400 hover:text-gray-600">×</button>
        `;

        notificationsContainer.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }

    getNotificationClasses(type) {
        const baseClasses = 'flex items-center px-3 py-2 text-sm rounded-md mb-2';
        
        switch (type) {
            case 'success':
                return `${baseClasses} bg-green-100 text-green-800`;
            case 'error':
                return `${baseClasses} bg-red-100 text-red-800`;
            case 'warning':
                return `${baseClasses} bg-yellow-100 text-yellow-800`;
            default:
                return `${baseClasses} bg-blue-100 text-blue-800`;
        }
    }

    // Event system
    on(event, callback) {
        if (!this.listeners[event]) {
            this.listeners[event] = [];
        }
        this.listeners[event].push(callback);
    }

    emit(event, data = null) {
        if (this.listeners[event]) {
            this.listeners[event].forEach(callback => callback(data));
        }
    }

    // Send message to server
    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        } else {
            console.warn('WebSocket not connected, cannot send message');
        }
    }
}

// Initialize global WebSocket instance
let jarvisWS = null;

document.addEventListener('DOMContentLoaded', () => {
    jarvisWS = new JarvisWebSocket();
    
    // Make it globally available
    window.jarvisWS = jarvisWS;
});