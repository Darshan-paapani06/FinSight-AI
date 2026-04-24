import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash


DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "root",
    "database": "smart_expense_tracker",
}


def get_server_connection():
    """Connect without selecting a specific database."""
    return mysql.connector.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
    )


def get_db_connection():
    """Connect directly to the application database."""
    return mysql.connector.connect(**DB_CONFIG)


def init_database():
    """Create database and tables if they do not already exist."""
    server_conn = None
    server_cursor = None
    db_conn = None
    db_cursor = None

    try:
        server_conn = get_server_connection()
        server_cursor = server_conn.cursor()
        server_cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        server_conn.commit()

        db_conn = get_db_connection()
        db_cursor = db_conn.cursor()
        db_cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(120) NOT NULL,
                amount DECIMAL(10, 2) NOT NULL,
                category VARCHAR(80) NOT NULL,
                expense_date DATE NOT NULL,
                notes TEXT,
                user_id INT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_expense_user (user_id)
            );
            """
        )
        db_cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(120) NOT NULL,
                email VARCHAR(120) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                role ENUM('user', 'admin') NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        db_cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS budgets (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                monthly_limit DECIMAL(10, 2) NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            );
            """
        )

        # Automatic migration for existing databases where user_id column is missing.
        db_cursor.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s
              AND TABLE_NAME = 'expenses'
              AND COLUMN_NAME = 'user_id';
            """,
            (DB_CONFIG["database"],),
        )
        has_user_id = db_cursor.fetchone()[0] > 0
        if not has_user_id:
            db_cursor.execute("ALTER TABLE expenses ADD COLUMN user_id INT NULL;")
            db_cursor.execute("ALTER TABLE expenses ADD INDEX idx_expense_user (user_id);")

        # Ensure a default admin user exists.
        db_cursor.execute("SELECT id FROM users WHERE email = %s;", ("admin@tracker.local",))
        admin = db_cursor.fetchone()
        if not admin:
            db_cursor.execute(
                """
                INSERT INTO users (name, email, password_hash, role)
                VALUES (%s, %s, %s, %s);
                """,
                (
                    "Admin",
                    "admin@tracker.local",
                    generate_password_hash("Admin@123"),
                    "admin",
                ),
            )

        db_conn.commit()
    except Error as err:
        raise RuntimeError(f"Database initialization failed: {err}") from err
    finally:
        if db_cursor:
            db_cursor.close()
        if db_conn and db_conn.is_connected():
            db_conn.close()
        if server_cursor:
            server_cursor.close()
        if server_conn and server_conn.is_connected():
            server_conn.close()
