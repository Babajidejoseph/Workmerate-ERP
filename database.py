"""
Workmerate ERP Suite - Database Module

Handles all database operations for the ERP system including:
- Inventory management
- Sales transactions
- Business profiles
- Chat history persistence

Uses SQLite for lightweight, file-based storage.
"""

import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Optional, Tuple

from logger import get_logger

# Module logger
log = get_logger("database")

# Database file path
DB_PATH = "workmerate.db"


class DatabaseError(Exception):
    """Custom exception for database-related errors."""
    pass


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager for database connections.
    
    Ensures connections are properly closed after use and handles
    commit/rollback on success/failure.
    
    Yields:
        SQLite connection object
        
    Raises:
        DatabaseError: If connection fails
    """
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        yield conn
        conn.commit()
    except sqlite3.Error as e:
        if conn:
            conn.rollback()
        log.error(f"Database error: {e}")
        raise DatabaseError(f"Database operation failed: {e}") from e
    finally:
        if conn:
            conn.close()


def init_db() -> None:
    """
    Initialize database schema.
    
    Creates all required tables if they don't exist and seeds
    initial inventory data for demonstration purposes.
    """
    log.info("Initializing database...")
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Inventory Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                quantity INTEGER DEFAULT 0 CHECK(quantity >= 0),
                price REAL DEFAULT 0.0 CHECK(price >= 0),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Sales/Transactions Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                total_price REAL NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES inventory(id)
            )
        ''')
        
        # Employees Table (for future HR features)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT,
                joining_date DATE DEFAULT CURRENT_DATE
            )
        ''')
        
        # Business Profile Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS business_profile (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_phone TEXT UNIQUE NOT NULL,
                company_name TEXT,
                industry TEXT,
                location TEXT,
                primary_goal TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Chat History Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_phone TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
                content TEXT NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create index for faster chat history queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_chat_history_phone 
            ON chat_history(user_phone, timestamp DESC)
        ''')
        
        # Seed inventory data if empty
        cursor.execute("SELECT COUNT(*) FROM inventory")
        if cursor.fetchone()[0] == 0:
            log.info("Seeding initial inventory data...")
            cursor.executemany(
                "INSERT INTO inventory (name, quantity, price) VALUES (?, ?, ?)",
                [
                    ("Laptop", 10, 150000.0),
                    ("Phone", 20, 80000.0),
                    ("Charger", 50, 5000.0),
                ]
            )
    
    log.info("Database initialization complete.")


def record_sale(
    product_name: str, 
    quantity: int
) -> Tuple[bool, Dict[str, Any] | str]:
    """
    Record a sale transaction and update inventory.
    
    Args:
        product_name: Name of the product being sold
        quantity: Number of units to sell
        
    Returns:
        Tuple of (success: bool, result: dict|str)
        On success, result contains sale details.
        On failure, result contains error message.
    """
    log.info(f"Recording sale: {quantity}x {product_name}")
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Find product (case-insensitive partial match)
        cursor.execute(
            "SELECT id, name, quantity, price FROM inventory WHERE LOWER(name) LIKE LOWER(?)",
            (f"%{product_name}%",)
        )
        product = cursor.fetchone()
        
        if not product:
            log.warning(f"Product not found: {product_name}")
            return False, "Product not found in inventory."
        
        product_id, actual_name, available_qty, price = product
        
        if available_qty < quantity:
            log.warning(f"Insufficient stock for {actual_name}: {available_qty} < {quantity}")
            return False, f"Insufficient stock. Only {available_qty} units available."
        
        # Update inventory
        new_quantity = available_qty - quantity
        cursor.execute(
            "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_quantity, product_id)
        )
        
        # Record sale
        total_price = price * quantity
        cursor.execute(
            "INSERT INTO sales (product_id, quantity, total_price) VALUES (?, ?, ?)",
            (product_id, quantity, total_price)
        )
        
        log.info(f"Sale recorded: {quantity}x {actual_name} = N{total_price:,.2f}")
        
        return True, {
            "product": actual_name,
            "quantity": quantity,
            "unit_price": price,
            "total_price": total_price,
        }


def get_inventory() -> List[Tuple[str, int, float]]:
    """
    Retrieve current inventory levels.
    
    Returns:
        List of tuples containing (name, quantity, price) for each product.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, quantity, price FROM inventory ORDER BY name")
        items = cursor.fetchall()
    
    log.debug(f"Retrieved {len(items)} inventory items")
    return [(row[0], row[1], row[2]) for row in items]


def get_sales_summary() -> float:
    """
    Calculate total revenue from all sales.
    
    Returns:
        Total revenue amount.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COALESCE(SUM(total_price), 0) FROM sales")
        total = cursor.fetchone()[0]
    
    log.debug(f"Total sales revenue: N{total:,.2f}")
    return float(total)


def get_business_profile(user_phone: str) -> Optional[Tuple[str, str, str, str]]:
    """
    Retrieve business profile for a user.
    
    Args:
        user_phone: WhatsApp phone number of the user
        
    Returns:
        Tuple of (company_name, industry, location, goal) or None if not found.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT company_name, industry, location, primary_goal 
               FROM business_profile WHERE user_phone = ?""",
            (user_phone,)
        )
        profile = cursor.fetchone()
    
    if profile:
        log.debug(f"Retrieved profile for {user_phone}: {profile[0]}")
        return (profile[0], profile[1], profile[2], profile[3])
    
    log.debug(f"No profile found for {user_phone}")
    return None


def save_business_profile(
    user_phone: str,
    company_name: str,
    industry: str,
    location: str,
    goal: str
) -> None:
    """
    Create or update a business profile.
    
    Args:
        user_phone: WhatsApp phone number of the user
        company_name: Name of the business
        industry: Industry sector
        location: Business location
        goal: Primary business goal/pain point
    """
    log.info(f"Saving business profile for {user_phone}: {company_name}")
    
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            '''INSERT OR REPLACE INTO business_profile 
               (user_phone, company_name, industry, location, primary_goal)
               VALUES (?, ?, ?, ?, ?)''',
            (user_phone, company_name, industry, location, goal)
        )


def save_chat_message(user_phone: str, role: str, content: str) -> None:
    """
    Save a chat message to history.
    
    Args:
        user_phone: WhatsApp phone number of the user
        role: Message role ('user', 'assistant', or 'system')
        content: Message content
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO chat_history (user_phone, role, content) VALUES (?, ?, ?)",
            (user_phone, role, content)
        )
    
    log.debug(f"Saved {role} message for {user_phone}")


def get_chat_history(
    user_phone: str, 
    limit: int = 10
) -> List[Tuple[str, str]]:
    """
    Retrieve recent chat history for a user.
    
    Args:
        user_phone: WhatsApp phone number of the user
        limit: Maximum number of messages to retrieve
        
    Returns:
        List of (role, content) tuples in chronological order.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """SELECT role, content FROM chat_history 
               WHERE user_phone = ? 
               ORDER BY timestamp DESC LIMIT ?""",
            (user_phone, limit)
        )
        history = cursor.fetchall()
    
    # Return in chronological order (oldest first)
    result = [(row[0], row[1]) for row in reversed(history)]
    log.debug(f"Retrieved {len(result)} messages for {user_phone}")
    return result


if __name__ == "__main__":
    # Initialize database when run directly
    init_db()
    print("Database initialized successfully.")
