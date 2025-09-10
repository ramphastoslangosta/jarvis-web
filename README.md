# Jarvis Web Interface

A modern web interface for managing and monitoring the Jarvis AI personal assistant system. Built with FastAPI, this dashboard provides real-time insights into your AI assistant's activities, tasks, and workflows.

## 🚀 Features

- **Real-time Dashboard**: Monitor system status, active tasks, and workflow execution
- **Task Management**: Create, update, and track tasks with priority and status management
- **Workflow Control**: Manually trigger and monitor automated workflows
- **Sprint Tracking**: View sprint progress, goals, and daily metrics
- **GitHub Integration**: Track commits, PRs, and repository activities
- **Calendar Integration**: View today's schedule and upcoming events
- **Live Updates**: WebSocket-powered real-time updates
- **Analytics & Reports**: Visual charts and metrics for productivity insights

## 📋 Prerequisites

- Python 3.8 or higher
- Access to a Jarvis data directory (`jarvis-data`)
- Required Python packages (see `requirements.txt`)

## 🛠️ Installation

1. **Clone this repository:**
   ```bash
   git clone <repository-url>
   cd jarvis-web
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the data directory:**
   
   Ensure you have a `jarvis-data` directory at the same level as this project containing:
   ```
   ../jarvis-data/
   ├── config.yaml          # Jarvis configuration
   ├── data/
   │   ├── current_sprint.yaml
   │   ├── tasks.yaml
   │   └── metrics/
   └── prompts/
       ├── morning_briefing.md
       └── other_templates.md
   ```

## 🏃‍♂️ Running the Application

1. **Start the web server:**
   ```bash
   python main.py
   ```

2. **Access the dashboard:**
   Open your browser and navigate to: `http://localhost:8000`

## 📚 Available Pages

| Page | URL | Description |
|------|-----|-------------|
| Dashboard | `/` | Main overview with system status and metrics |
| Tasks | `/tasks` | Task management and tracking |
| Workflows | `/workflows` | Workflow control and monitoring |
| Reports | `/reports` | Analytics and productivity reports |
| Settings | `/settings` | Configuration management |

## 🔧 API Endpoints

### System Status
- `GET /api/status` - Get overall system health
- `GET /api/dashboard` - Get dashboard data
- `GET /api/metrics` - Get time series metrics

### Task Management
- `GET /api/tasks` - List all tasks (supports filtering)
- `PUT /api/tasks/{task_id}` - Update a specific task

### Workflow Control
- `POST /api/workflows/{workflow_name}/run` - Trigger a workflow

### Real-time Updates
- `WebSocket /ws` - Live updates for dashboard changes

## 🎯 Task Management

The interface supports full task lifecycle management:

- **Create** new tasks with priorities and estimates
- **Track** progress with status updates
- **Filter** tasks by status, priority, or type
- **Monitor** active work and upcoming priorities
- **Analytics** on completion rates and time tracking

### Task Statuses
- `todo` - Ready to be worked on
- `in_progress` - Currently being worked on
- `blocked` - Waiting for dependencies
- `completed` - Successfully finished
- `cancelled` - No longer needed

### Priority Levels
- `critical` - Must be done immediately
- `high` - Important and urgent
- `medium` - Standard priority
- `low` - Nice to have

## 🔄 Workflow System

Manage and monitor automated workflows:

- **Morning Briefing** - Daily weather, calendar, and task overview
- **Evening Review** - End-of-day summary and tomorrow's prep
- **Sprint Planning** - Weekly goal setting and review
- **GitHub Tracking** - Automated commit and PR monitoring

## 📊 Dashboard Widgets

### System Health
- Overall system status indicator
- Active workflow count
- Task completion metrics

### Today's Focus
- Current sprint information
- Priority tasks for today
- Calendar events and deadlines

### Productivity Metrics
- Daily commit goals and progress
- Focus time tracking
- Task completion trends

### Quick Actions
- Start/stop workflows
- Update task statuses
- View detailed reports

## 🔧 Configuration

The application reads configuration from `../jarvis-data/config.yaml`. Key sections include:

```yaml
# System settings
user:
  name: Your Name
  timezone: America/New_York

# API integrations
apis:
  github:
    repositories:
      - name: your-repo
        owner: your-username
  weather:
    location: \"Your City\"

# Workflows
workflows:
  morning_briefing:
    enabled: true
    schedule: \"08:00\"
```

## 🐛 Troubleshooting

### Common Issues

**\"Error loading config\" messages:**
- Ensure `../jarvis-data/config.yaml` exists and is readable
- Check file permissions and path structure

**Template not found errors:**
- Verify `../jarvis-data/prompts/` directory contains required templates
- Check that template files have `.md` extension

**Module import errors:**
- Ensure `atomic_task_system.py` and `jarvis_system.py` are in the current directory
- Verify all dependencies are installed via `pip install -r requirements.txt`

**Connection refused on port 8000:**
- Check if another service is using port 8000
- Try running with a different port: `uvicorn main:app --port 8001`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes and test thoroughly
4. Commit your changes: `git commit -m 'Add some feature'`
5. Push to the branch: `git push origin feature-name`
6. Submit a pull request

## 📝 License

This project is part of the Jarvis AI Assistant system. See the main Jarvis repository for license information.

## 🔗 Related Projects

- **Jarvis Core** - Main AI assistant system
- **Jarvis CLI** - Command-line interface
- **Jarvis Mobile** - Mobile companion app (planned)

## 📞 Support

For issues and questions:
1. Check the troubleshooting section above
2. Review existing GitHub issues
3. Create a new issue with detailed description and logs

---

**Made with ❤️ for productivity enthusiasts and AI-powered workflow automation.**
