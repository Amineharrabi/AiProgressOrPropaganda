from src.database.connection import DatabaseManager
db = DatabaseManager()
print(db.execute_query("SHOW TABLES"))
print(db.execute_query("SELECT COUNT(*) AS n FROM fact_hype_signals"))
print(db.execute_query("SELECT COUNT(*) AS n FROM fact_indices"))