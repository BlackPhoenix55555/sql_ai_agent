import mysql.connector

def get_connection(user, password, host="localhost", unix_socket="/var/run/mysqld/mysqld.sock", database=None):
    return mysql.connector.connect(
        user=user,
        password=password,
        host=host,
        unix_socket=unix_socket,
        database=database
    )

def list_databases(conn):
    cursor = conn.cursor()
    cursor.execute("SHOW DATABASES;")
    return [db[0] for db in cursor.fetchall()]
def load_schema(conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
        ORDER BY table_name;
    """)

    schema = {}
    for table, column, dtype in cursor.fetchall():
        schema.setdefault(table, []).append((column, dtype))

    return schema


