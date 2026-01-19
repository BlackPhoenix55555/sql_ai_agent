import re
import requests
import tkinter as tk
from tkinter import messagebox
import mysql.connector

# ---------------- DB CONFIG ----------------
DB_CONFIG = {
    "host": "localhost",
    "user": "promptapp",          # change if different
    "password": "prompt123",      # change if different
    "database": "agentic_db",    # change to your DB
    "unix_socket": "/var/run/mysqld/mysqld.sock"
}

# ---------------- AI → SQL (Mock for now) ----------------
def prompt_to_sql(prompt):
    schema = """
Database: agentic_db
Table: students
Columns:
- id (INT)
- name (VARCHAR)
- age (INT)
- gender (VARCHAR)
"""

    system_prompt = f"""
You are a MySQL SQL generator.

STRICT RULES:
- Output ONLY ONE MySQL SELECT query
- Do NOT explain
- Do NOT add comments
- Do NOT add markdown
- Do NOT add examples
- Use ONLY the schema below
- End the query with a semicolon

SCHEMA:
{schema}

QUESTION:
{prompt}

SQL:
"""

    payload = {
        "model": "deepseek-coder:6.7b",
        "prompt": system_prompt,
        "stream": False
    }

    response = requests.post(
        "http://localhost:11434/api/generate",
        json=payload,
        timeout=90
    )
    response.raise_for_status()

    raw = response.json()["response"]

    # 🔒 Extract ONLY the SQL
    match = re.search(r"(SELECT\s+.*?;)", raw, re.IGNORECASE | re.DOTALL)
    if not match:
        raise ValueError("❌ No valid SQL generated")

    return match.group(1).strip()
# ---------------- Execute SQL ----------------
def execute_sql(sql):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(sql)

        rows = cursor.fetchall()
        conn.close()

        return rows

    except Exception as e:
        return f"ERROR: {e}"

# ---------------- Submit Button ----------------
def on_submit():
    prompt = prompt_entry.get("1.0", tk.END).strip()

    sql_output.delete("1.0", tk.END)
    result_output.delete("1.0", tk.END)

    sql = prompt_to_sql(prompt)
    sql_output.insert(tk.END, sql)

    if not sql.lower().startswith("select"):
        result_output.insert(tk.END, "No executable SQL")
        return

    result = execute_sql(sql)

    if isinstance(result, str):
        result_output.insert(tk.END, result)
    else:
        for row in result:
            result_output.insert(tk.END, str(row) + "\n")

# ---------------- GUI ----------------
root = tk.Tk()
root.title("Prompt App")

tk.Label(root, text="Enter Prompt").pack()
prompt_entry = tk.Text(root, height=4, width=60)
prompt_entry.pack()

tk.Button(root, text="Submit", command=on_submit).pack(pady=5)

tk.Label(root, text="Generated SQL").pack()
sql_output = tk.Text(root, height=5, width=60)
sql_output.pack()

tk.Label(root, text="Query Result").pack()
result_output = tk.Text(root, height=8, width=60)
result_output.pack()

root.mainloop()

