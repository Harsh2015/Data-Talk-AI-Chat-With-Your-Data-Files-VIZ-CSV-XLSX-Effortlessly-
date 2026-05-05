# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                         auth_db.py                                     ║
# ║   MySQL authentication layer.                                          ║
# ║   Responsibilities:                                                    ║
# ║     • Create users table on first run                                  ║
# ║     • Register new users (bcrypt hashed password)                      ║
# ║     • Verify login credentials                                         ║
# ║     • No plaintext passwords ever stored or logged                     ║
# ╚══════════════════════════════════════════════════════════════════════════╝

import bcrypt
import mysql.connector
from mysql.connector import Error
from config.config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD


# ══════════════════════════════════════════════════════════════════════════════
#  CONNECTION
# ══════════════════════════════════════════════════════════════════════════════

def _get_connection():
    """Return a fresh MySQL connection. Raises on failure."""
    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        autocommit=True,
        connection_timeout=10,
    )


# ══════════════════════════════════════════════════════════════════════════════
#  SCHEMA  BOOTSTRAP
# ══════════════════════════════════════════════════════════════════════════════

def init_db() -> tuple[bool, str]:
    """
    Create the `users` table if it does not exist.
    Called once at app startup.

    Returns (success: bool, message: str)
    """
    sql = """
    CREATE TABLE IF NOT EXISTS users (
        id            INT          AUTO_INCREMENT PRIMARY KEY,
        email         VARCHAR(255) NOT NULL UNIQUE,
        password VARCHAR(255) NOT NULL,
        created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
    """
    try:
        conn   = _get_connection()
        cursor = conn.cursor()
        cursor.execute(sql)
        cursor.close()
        conn.close()
        return True, "Database ready."
    except Error as e:
        return False, f"DB init error: {e}"


# ══════════════════════════════════════════════════════════════════════════════
#  REGISTER
# ══════════════════════════════════════════════════════════════════════════════

def register_user(email: str, password: str) -> tuple[bool, str]:
    """
    Hash password with bcrypt and insert new user.

    Returns (success: bool, message: str)
    """
    email = email.strip().lower()

    # Basic validation
    if not email or "@" not in email or "." not in email.split("@")[-1]:
        return False, "Please enter a valid email address."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."

    # Hash the password — bcrypt auto-generates a salt
    pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())

    try:
        conn   = _get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (email, password) VALUES (%s, %s)",
            (email, pw_hash.decode("utf-8")),
        )
        cursor.close()
        conn.close()
        return True, "Account created successfully! Please log in."
    except mysql.connector.IntegrityError:
        return False, "An account with this email already exists."
    except Error as e:
        return False, f"Registration failed: {e}"


# ══════════════════════════════════════════════════════════════════════════════
#  LOGIN  VERIFICATION
# ══════════════════════════════════════════════════════════════════════════════

def verify_user(email: str, password: str) -> tuple[bool, str]:
    """
    Look up the user by email and verify password against bcrypt hash.

    Returns (success: bool, message: str)
    """
    email = email.strip().lower()

    if not email or not password:
        return False, "Email and password are required."

    try:
        conn   = _get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT password FROM users WHERE email = %s",
            (email,),
        )
        row = cursor.fetchone()
        cursor.close()
        conn.close()

        if row is None:
            return False, "No account found with this email."

        stored_hash = row["password"].encode("utf-8")
        if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
            return True, "Login successful."
        else:
            return False, "Incorrect password."

    except Error as e:
        return False, f"Login error: {e}"


# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def email_exists(email: str) -> bool:
    """Return True if the email is already registered."""
    try:
        conn   = _get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM users WHERE email = %s LIMIT 1",
            (email.strip().lower(),),
        )
        found = cursor.fetchone() is not None
        cursor.close()
        conn.close()
        return found
    except Error:
        return False