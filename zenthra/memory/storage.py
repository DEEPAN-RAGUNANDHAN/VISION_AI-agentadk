import sqlite3
from datetime import datetime
from pathlib import Path


class MemoryStore:
    """Enhanced persistent memory for ZENTRA"""

    def __init__(self, db_path="zentra_memory.db"):
        self.db_path = Path(db_path)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._init_db()

    def _init_db(self):
        """Create enhanced tables"""
        cursor = self.conn.cursor()

        # Enhanced memories table with categories
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                key TEXT,
                value TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                importance INTEGER DEFAULT 5
            )
        """)

        # Tasks table with due dates
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                due_date TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        # Conversation context table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS context (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT,
                summary TEXT,
                timestamp TEXT NOT NULL
            )
        """)

        # User preferences table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        # Workflow execution log (NEW - track automation history)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workflow_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_description TEXT NOT NULL,
                steps_taken TEXT,
                success INTEGER DEFAULT 1,
                timestamp TEXT NOT NULL
            )
        """)

        self.conn.commit()

    # === MEMORY METHODS ===

    def add_memory(self, info: str, category: str = "general", key: str = None, importance: int = 5):
        """Store a categorized memory"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO memories (category, key, value, timestamp, importance) VALUES (?, ?, ?, ?, ?)",
            (category, key, info, datetime.now().isoformat(), importance)
        )
        self.conn.commit()

    def get_all_memories(self):
        """Retrieve all memories"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT category, key, value FROM memories ORDER BY importance DESC, id DESC")
        return cursor.fetchall()

    def get_memories_by_category(self, category: str):
        """Get memories filtered by category"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT key, value FROM memories WHERE category = ? ORDER BY importance DESC",
            (category,)
        )
        return cursor.fetchall()

    def search_memory(self, query: str):
        """Search memories by content"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT category, key, value FROM memories WHERE value LIKE ? ORDER BY importance DESC LIMIT 5",
            (f"%{query}%",)
        )
        return cursor.fetchall()

    # === TASK METHODS ===

    def add_task(self, task: str, due_date: str = None):
        """Add a task with optional due date"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO tasks (task, due_date, created_at) VALUES (?, ?, ?)",
            (task, due_date, datetime.now().isoformat())
        )
        self.conn.commit()
        return cursor.lastrowid

    def get_tasks(self, status="pending"):
        """Get tasks by status"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT id, task, due_date FROM tasks WHERE status = ? ORDER BY due_date, id",
            (status,)
        )
        return cursor.fetchall()

    def complete_task(self, task_id: int):
        """Mark task as complete"""
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE tasks SET status = 'completed', completed_at = ? WHERE id = ?",
            (datetime.now().isoformat(), task_id)
        )
        self.conn.commit()

    def delete_task(self, task_id: int):
        """Delete a task"""
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    # === CONTEXT METHODS ===

    def save_context(self, topic: str, summary: str):
        """Save conversation context"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO context (topic, summary, timestamp) VALUES (?, ?, ?)",
            (topic, summary, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_recent_context(self, limit: int = 5):
        """Get recent conversation topics"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT topic, summary FROM context ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return cursor.fetchall()

    # === PREFERENCE METHODS ===

    def set_preference(self, key: str, value: str):
        """Set a user preference"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT OR REPLACE INTO preferences (key, value, updated_at) VALUES (?, ?, ?)",
            (key, value, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_preference(self, key: str):
        """Get a specific preference"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM preferences WHERE key = ?", (key,))
        result = cursor.fetchone()
        return result[0] if result else None

    def get_all_preferences(self):
        """Get all preferences"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT key, value FROM preferences")
        return cursor.fetchall()

    # === WORKFLOW LOGGING (NEW) ===

    def log_workflow(self, task_description: str, steps_taken: str, success: bool = True):
        """Log a workflow execution for history tracking"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO workflow_log (task_description, steps_taken, success, timestamp) VALUES (?, ?, ?, ?)",
            (task_description, steps_taken, 1 if success else 0, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_workflow_history(self, limit: int = 10):
        """Get recent workflow executions"""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT task_description, steps_taken, success, timestamp FROM workflow_log ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return cursor.fetchall()