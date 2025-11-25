# QCS - QuantumCare Suite

A comprehensive Windows optimization and maintenance web application built with FastAPI and TailwindCSS.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## Features

### 🖥️ Dashboard
- Real-time CPU, RAM, and Disk monitoring
- System information display
- Process manager with kill functionality
- Historical resource usage charts

### 🧹 System Cleaner
- Temporary files cleanup
- Browser cache cleaning (Chrome, Edge, Firefox)
- Recycle bin management
- Cleanup history tracking

### 🚀 Startup Manager
- View all startup programs
- Enable/disable startup entries
- Backup and restore startup configurations
- Add/remove startup programs

### ⚙️ Services Manager
- List all Windows services
- Start, stop, restart services
- Monitor critical services status
- Search and filter services

### 🗄️ Registry Tools
- Export registry backups
- Scan for invalid registry entries
- Safe registry cleaning
- Restore from backups

### 🔧 Quick Fix
- Flush DNS cache
- Reset network configuration
- Clear Windows Update cache
- Run SFC and DISM repairs
- Create system restore points

### 📅 Task Scheduler
- Create automated cleanup tasks
- Manage scheduled maintenance
- Run tasks on demand

## Requirements

- Windows 10/11
- Python 3.9+
- Administrator privileges (for some features)

## Installation

1. **Clone or download the project:**
```bash
cd d:\wac
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv
venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Run the application:**
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

5. **Open in browser:**
```
http://localhost:8000
```

## Project Structure

```
wac/
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── database.py          # SQLite database operations
│   ├── routes/              # API route handlers
│   │   ├── system_routes.py
│   │   ├── cleaner_routes.py
│   │   ├── startup_routes.py
│   │   ├── services_routes.py
│   │   ├── registry_routes.py
│   │   ├── quickfix_routes.py
│   │   └── scheduler_routes.py
│   └── services/            # Business logic
│       ├── system_service.py
│       ├── cleaner_service.py
│       ├── startup_service.py
│       ├── services_service.py
│       ├── registry_service.py
│       ├── quickfix_service.py
│       └── scheduler_service.py
├── static/
│   ├── css/
│   │   └── styles.css
│   └── js/
│       └── app.js
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── cleaner.html
│   ├── startup.html
│   ├── services.html
│   ├── registry.html
│   ├── quickfix.html
│   ├── scheduler.html
│   └── logs.html
├── database/                # SQLite database files
├── logs/                    # Application logs
├── backups/                 # Registry and startup backups
├── requirements.txt
└── README.md
```

## API Endpoints

### System
- `GET /api/system/info` - System information
- `GET /api/system/dashboard` - Full dashboard data
- `GET /api/system/processes` - Process list
- `POST /api/system/process/{pid}/kill` - Kill process

### Cleaner
- `GET /api/cleaner/scan` - Scan all cleanable areas
- `POST /api/cleaner/clean` - Clean all
- `POST /api/cleaner/clean/temp` - Clean temp files
- `POST /api/cleaner/clean/browser` - Clean browser cache

### Startup
- `GET /api/startup/list` - List startup programs
- `POST /api/startup/toggle` - Enable/disable startup
- `POST /api/startup/backup` - Backup startup entries

### Services
- `GET /api/services/list` - List all services
- `POST /api/services/start` - Start service
- `POST /api/services/stop` - Stop service
- `POST /api/services/restart` - Restart service

### Registry
- `POST /api/registry/export` - Export registry backup
- `GET /api/registry/scan` - Scan for issues
- `POST /api/registry/clean` - Clean registry

### Quick Fix
- `POST /api/quickfix/dns/flush` - Flush DNS
- `POST /api/quickfix/network/reset` - Reset network
- `GET /api/quickfix/sfc/scan` - Run SFC scan
- `POST /api/quickfix/restore-point/create` - Create restore point

### Scheduler
- `GET /api/scheduler/tasks` - List scheduled tasks
- `POST /api/scheduler/tasks/create` - Create task
- `DELETE /api/scheduler/tasks/{name}` - Delete task

## WebSocket

Connect to `ws://localhost:8000/ws` for real-time system stats updates.

## Security Notes

- Some operations require Administrator privileges
- Always create backups before modifying registry
- Use caution with service management
- The application logs all operations

## License

MIT License - Feel free to use and modify.

## Disclaimer

This software modifies system settings. Use at your own risk. Always create system restore points before making changes.
