import mysql.connector
from db_config import DB_CONFIG

ALLOWED_PREFIX = "select"

def execute_sql(sql_query):
    # Safety check
    if not sql_query.strip().lower().startswith(ALLOWED_PREFIX):
        return "❌ Only SELECT queries are allowed."

    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        cursor.execute(sql_query)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]

        cursor.close()
        conn.close()

        if not rows:
            return "✅ Query executed successfully. No rows returned."

        # Format output
        result = "\t".join(columns) + "\n"
        result += "-" * 80 + "\n"

        for row in rows:
            result += "\t".join(str(item) for item in row) + "\n"

        return result

    except Exception as e:
        return f"❌ Database Error: {e}"
