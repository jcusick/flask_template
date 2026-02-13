import sqlite3

class SQLWrapper:
    """
    Uses Python's built-in sqlite3.
    """

    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    def execute(self, query: str, *params):
        """
        Execute a SQL query with optional parameters.
        Returns a list of dicts for SELECT queries,
        and the affected row count for others.
        """
        cursor = self.conn.cursor()
        cursor.execute(query, params)

        # Handle SELECT vs non-SELECT automatically
        if query.strip().upper().startswith("SELECT"):
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        else:
            self.conn.commit()
            return cursor.rowcount

    def close(self):
        """Close the database connection."""
        self.conn.close()
