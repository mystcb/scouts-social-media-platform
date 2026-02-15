"""
Database Manager for Scouts Social Platform
Handles SQLite connection management, schema initialization, and query execution
"""
import sqlite3
import os
from typing import Any, List, Dict, Optional, Callable
from contextlib import contextmanager


class DatabaseManager:
    """
    Manages SQLite database connections and operations.
    Provides methods for querying, executing statements, and transaction management.
    """
    
    def __init__(self, db_path: str):
        """
        Initialize the DatabaseManager with a database file path.
        
        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = db_path
        self.connection: Optional[sqlite3.Connection] = None
        
    def _get_connection(self) -> sqlite3.Connection:
        """
        Get or create a database connection.
        
        Returns:
            SQLite connection object
        """
        if self.connection is None:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row  # Enable column access by name
        return self.connection
    
    def initialize(self) -> None:
        """
        Initialize the database with the required schema.
        Creates all tables if they don't exist.
        """
        schema = """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            avatar_type TEXT,
            avatar_path TEXT,
            role TEXT NOT NULL DEFAULT 'scout',
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            content TEXT NOT NULL CHECK(length(content) <= 280),
            video_id INTEGER,
            parent_post_id INTEGER,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL,
            FOREIGN KEY (parent_post_id) REFERENCES posts(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            post_id INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            UNIQUE(user_id, post_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            file_path TEXT NOT NULL,
            thumbnail_path TEXT,
            file_size INTEGER NOT NULL,
            duration INTEGER,
            mime_type TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            device_id TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS hashtags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tag TEXT UNIQUE NOT NULL,
            created_at INTEGER NOT NULL,
            use_count INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS post_hashtags (
            post_id INTEGER NOT NULL,
            hashtag_id INTEGER NOT NULL,
            PRIMARY KEY (post_id, hashtag_id),
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
            FOREIGN KEY (hashtag_id) REFERENCES hashtags(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_posts_user_id ON posts(user_id);
        CREATE INDEX IF NOT EXISTS idx_posts_parent_id ON posts(parent_post_id);
        CREATE INDEX IF NOT EXISTS idx_posts_created_at ON posts(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_likes_post_id ON likes(post_id);
        CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);
        CREATE INDEX IF NOT EXISTS idx_hashtags_tag ON hashtags(tag);
        CREATE INDEX IF NOT EXISTS idx_hashtags_use_count ON hashtags(use_count DESC);
        """
        
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Execute schema creation
        cursor.executescript(schema)
        conn.commit()
        
        # Migrate existing databases to add role column if it doesn't exist
        self._migrate_add_role_column()
        
        # Migrate to add new profile fields
        self._migrate_add_profile_fields()
    
    def _migrate_add_role_column(self) -> None:
        """
        Migration to add role column to existing users table.
        Checks if role column exists, and adds it with default value 'scout' if not.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Check if role column exists
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        if 'role' not in column_names:
            # Add role column with default value
            cursor.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'scout'")
            conn.commit()
    
    def _migrate_add_profile_fields(self) -> None:
        """
        Migration to add display_name, hobbies, and patrol columns to users table.
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Check which columns exist
        cursor.execute("PRAGMA table_info(users)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        # Add display_name if it doesn't exist
        if 'display_name' not in column_names:
            cursor.execute("ALTER TABLE users ADD COLUMN display_name TEXT")
            conn.commit()
        
        # Add hobbies if it doesn't exist
        if 'hobbies' not in column_names:
            cursor.execute("ALTER TABLE users ADD COLUMN hobbies TEXT")
            conn.commit()
        
        # Add patrol if it doesn't exist
        if 'patrol' not in column_names:
            cursor.execute("ALTER TABLE users ADD COLUMN patrol TEXT")
            conn.commit()
    
    def query(self, sql: str, params: tuple = ()) -> List[sqlite3.Row]:
        """
        Execute a SELECT query and return results.
        
        Args:
            sql: SQL query string with ? placeholders for parameters
            params: Tuple of parameters to bind to the query
            
        Returns:
            List of Row objects representing query results
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        return cursor.fetchall()
    
    def execute(self, sql: str, params: tuple = ()) -> Dict[str, Any]:
        """
        Execute an INSERT, UPDATE, or DELETE statement.
        
        Args:
            sql: SQL statement string with ? placeholders for parameters
            params: Tuple of parameters to bind to the statement
            
        Returns:
            Dictionary containing 'lastrowid' and 'rowcount' from the execution
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        
        # Only commit if not in a transaction (isolation_level is not None)
        if conn.isolation_level is not None:
            conn.commit()
        
        return {
            'lastrowid': cursor.lastrowid,
            'rowcount': cursor.rowcount
        }
    
    @contextmanager
    def transaction(self):
        """
        Context manager for executing multiple statements in a transaction.
        Automatically commits on success or rolls back on error.
        
        Usage:
            with db.transaction():
                db.execute("INSERT INTO users ...", (...))
                db.execute("INSERT INTO posts ...", (...))
        
        Yields:
            The DatabaseManager instance for chaining operations
        """
        conn = self._get_connection()
        # Disable autocommit by setting isolation level
        old_isolation = conn.isolation_level
        conn.isolation_level = None
        
        try:
            conn.execute("BEGIN")
            yield self
            conn.execute("COMMIT")
        except Exception as e:
            conn.execute("ROLLBACK")
            raise e
        finally:
            conn.isolation_level = old_isolation
    
    def close(self) -> None:
        """
        Close the database connection.
        Should be called when the application shuts down.
        """
        if self.connection:
            self.connection.close()
            self.connection = None
