"""
Unit tests for DatabaseManager
"""
import os
import sys
import tempfile
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.database import DatabaseManager


def test_database_initialization():
    """Test that database initializes with correct schema"""
    # Create temporary database
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Verify tables exist by querying sqlite_master
        tables = db.query(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        )
        table_names = [row['name'] for row in tables]
        
        assert 'users' in table_names
        assert 'posts' in table_names
        assert 'likes' in table_names
        assert 'videos' in table_names
        assert 'sessions' in table_names
        
        print("✓ Database initialization test passed")
        
        db.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_query_and_execute():
    """Test query and execute methods with parameter binding"""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        db = DatabaseManager(db_path)
        db.initialize()
        
        # Test execute - insert a user
        timestamp = int(time.time())
        result = db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hashed_password', timestamp, timestamp)
        )
        
        assert result['lastrowid'] > 0
        assert result['rowcount'] == 1
        
        # Test query - retrieve the user
        users = db.query("SELECT * FROM users WHERE username = ?", ('testuser',))
        
        assert len(users) == 1
        assert users[0]['username'] == 'testuser'
        assert users[0]['password_hash'] == 'hashed_password'
        
        print("✓ Query and execute test passed")
        
        db.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_transaction_commit():
    """Test transaction support with successful commit"""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        db = DatabaseManager(db_path)
        db.initialize()
        
        timestamp = int(time.time())
        
        # Execute multiple operations in a transaction
        with db.transaction():
            db.execute(
                "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
                ('user1', 'hash1', timestamp, timestamp)
            )
            db.execute(
                "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
                ('user2', 'hash2', timestamp, timestamp)
            )
        
        # Verify both users were inserted
        users = db.query("SELECT COUNT(*) as count FROM users")
        assert users[0]['count'] == 2
        
        print("✓ Transaction commit test passed")
        
        db.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_transaction_rollback():
    """Test transaction support with rollback on error"""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        db = DatabaseManager(db_path)
        db.initialize()
        
        timestamp = int(time.time())
        
        # First insert a user successfully
        db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('user1', 'hash1', timestamp, timestamp)
        )
        
        # Try to execute a transaction that will fail
        try:
            with db.transaction():
                db.execute(
                    "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    ('user2', 'hash2', timestamp, timestamp)
                )
                # This should fail due to duplicate username
                db.execute(
                    "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    ('user1', 'hash1', timestamp, timestamp)
                )
        except Exception:
            pass  # Expected to fail
        
        # Verify only the first user exists (transaction rolled back)
        users = db.query("SELECT COUNT(*) as count FROM users")
        assert users[0]['count'] == 1
        
        users = db.query("SELECT username FROM users")
        assert users[0]['username'] == 'user1'
        
        print("✓ Transaction rollback test passed")
        
        db.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_parameter_binding():
    """Test that parameter binding prevents SQL injection"""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as tmp:
        db_path = tmp.name
    
    try:
        db = DatabaseManager(db_path)
        db.initialize()
        
        timestamp = int(time.time())
        
        # Insert a user
        db.execute(
            "INSERT INTO users (username, password_hash, created_at, updated_at) VALUES (?, ?, ?, ?)",
            ('testuser', 'hash', timestamp, timestamp)
        )
        
        # Try to query with potentially malicious input (should be safely escaped)
        malicious_input = "testuser' OR '1'='1"
        users = db.query("SELECT * FROM users WHERE username = ?", (malicious_input,))
        
        # Should return no results (not all users)
        assert len(users) == 0
        
        print("✓ Parameter binding test passed")
        
        db.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


if __name__ == '__main__':
    print("Running DatabaseManager tests...\n")
    
    test_database_initialization()
    test_query_and_execute()
    test_transaction_commit()
    test_transaction_rollback()
    test_parameter_binding()
    
    print("\n✅ All tests passed!")
