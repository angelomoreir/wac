"""
QCS - QuantumCare Suite - Database Module
"""
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
from backend.config import settings

DATABASE_PATH = settings.DATABASE_PATH


def init_database():
    """Initialize the SQLite database with required tables"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    # Logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            level TEXT NOT NULL,
            category TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            status TEXT DEFAULT 'success',
            user_ip TEXT
        )
    """)
    
    # Startup entries backup table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS startup_backups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            name TEXT NOT NULL,
            path TEXT NOT NULL,
            location TEXT NOT NULL,
            enabled INTEGER DEFAULT 1,
            backup_name TEXT
        )
    """)
    
    # Registry backups table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS registry_backups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            description TEXT,
            size_bytes INTEGER
        )
    """)
    
    # Scheduled tasks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            name TEXT NOT NULL,
            task_type TEXT NOT NULL,
            schedule TEXT NOT NULL,
            enabled INTEGER DEFAULT 1,
            last_run DATETIME,
            next_run DATETIME,
            config TEXT
        )
    """)
    
    # System snapshots table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            cpu_percent REAL,
            memory_percent REAL,
            disk_percent REAL,
            network_sent BIGINT,
            network_recv BIGINT,
            processes_count INTEGER
        )
    """)
    
    # Cleanup history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cleanup_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            cleanup_type TEXT NOT NULL,
            files_count INTEGER DEFAULT 0,
            size_cleaned BIGINT DEFAULT 0,
            details TEXT,
            status TEXT DEFAULT 'success'
        )
    """)
    
    conn.commit()
    conn.close()


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def log_action(level: str, category: str, action: str, details: str = None, 
               status: str = "success", user_ip: str = None):
    """Log an action to the database"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO logs (level, category, action, details, status, user_ip)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (level, category, action, details, status, user_ip))
        conn.commit()


def get_logs(limit: int = 100, category: str = None, level: str = None):
    """Retrieve logs from the database"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM logs"
        params = []
        conditions = []
        
        if category:
            conditions.append("category = ?")
            params.append(category)
        if level:
            conditions.append("level = ?")
            params.append(level)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def save_system_snapshot(cpu: float, memory: float, disk: float, 
                         net_sent: int, net_recv: int, processes: int):
    """Save a system snapshot"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO system_snapshots 
            (cpu_percent, memory_percent, disk_percent, network_sent, network_recv, processes_count)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (cpu, memory, disk, net_sent, net_recv, processes))
        conn.commit()


def save_cleanup_history(cleanup_type: str, files_count: int, size_cleaned: int, 
                         details: str = None, status: str = "success"):
    """Save cleanup history"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO cleanup_history (cleanup_type, files_count, size_cleaned, details, status)
            VALUES (?, ?, ?, ?, ?)
        """, (cleanup_type, files_count, size_cleaned, details, status))
        conn.commit()


def save_startup_backup(name: str, path: str, location: str, enabled: bool, backup_name: str):
    """Save startup entry backup"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO startup_backups (name, path, location, enabled, backup_name)
            VALUES (?, ?, ?, ?, ?)
        """, (name, path, location, 1 if enabled else 0, backup_name))
        conn.commit()


def get_startup_backups():
    """Get all startup backups"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM startup_backups ORDER BY timestamp DESC")
        return [dict(row) for row in cursor.fetchall()]


def save_registry_backup(name: str, file_path: str, description: str, size_bytes: int):
    """Save registry backup info"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO registry_backups (name, file_path, description, size_bytes)
            VALUES (?, ?, ?, ?)
        """, (name, file_path, description, size_bytes))
        conn.commit()
        return cursor.lastrowid


def get_registry_backups():
    """Get all registry backups"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM registry_backups ORDER BY timestamp DESC")
        return [dict(row) for row in cursor.fetchall()]


def save_scheduled_task(name: str, task_type: str, schedule: str, config: dict = None):
    """Save a scheduled task"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO scheduled_tasks (name, task_type, schedule, config)
            VALUES (?, ?, ?, ?)
        """, (name, task_type, schedule, json.dumps(config) if config else None))
        conn.commit()
        return cursor.lastrowid


def get_scheduled_tasks():
    """Get all scheduled tasks"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM scheduled_tasks ORDER BY timestamp DESC")
        return [dict(row) for row in cursor.fetchall()]


def update_scheduled_task(task_id: int, enabled: bool = None, last_run: datetime = None):
    """Update a scheduled task"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        updates = []
        params = []
        
        if enabled is not None:
            updates.append("enabled = ?")
            params.append(1 if enabled else 0)
        if last_run is not None:
            updates.append("last_run = ?")
            params.append(last_run.isoformat())
        
        if updates:
            params.append(task_id)
            cursor.execute(f"UPDATE scheduled_tasks SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()


def delete_scheduled_task(task_id: int):
    """Delete a scheduled task"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM scheduled_tasks WHERE id = ?", (task_id,))
        conn.commit()


def get_cleanup_history(limit: int = 50):
    """Get cleanup history"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM cleanup_history ORDER BY timestamp DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def get_system_snapshots(limit: int = 60):
    """Get recent system snapshots for charts"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM system_snapshots ORDER BY timestamp DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


# Initialize database on import
init_database()
