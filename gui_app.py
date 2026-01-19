import re
import threading
import requests
import tkinter as tk
from tkinter import messagebox
import tkinter.ttk as ttk

from db_manager import get_connection, list_databases, load_schema
from agent_state import state

# ---------------- SECURITY ----------------
FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|truncate|alter|create)\b",
    re.IGNORECASE
)

# ---------------- ROOT ----------------
root = tk.Tk()
root.title("Prompt App")
root.geometry("800x650")

# ---------------- DB SELECTION FRAME ----------------
db_frame = tk.Frame(root)
db_frame.pack(pady=10)

tk.Label(db_frame, text="Select Database", font=("Arial", 12)).pack()

db_var = tk.StringVar()
db_dropdown = ttk.Combobox(
    db_frame,
    textvariable=db_var,
    state="readonly",
    width=50
)
db_dropdown.pack(pady=5)

# ---------------- PROMPT FRAME (HIDDEN INITIALLY) ----------------
prompt_frame = tk.Frame(root)

prompt_entry = None
sql_output = None
result_output = None

# ---------------- LOAD DATABASES ----------------
def load_databases():
    try:
        state.connection = get_connection(
            user="promptapp",
            password="prompt123"
        )
        dbs = list_databases(state.connection)
        db_dropdown["values"] = dbs
    except Exception as e:
        messagebox.showerror("Error", str(e))

# ---------------- CONNECT DATABASE ----------------
def connect_database():
    selected_db = db_var.get()

    if not selected_db:
        messagebox.showwarning("Warning", "Please select a database")
        return

    try:
        if state.connection:
            state.connection.close()

        state.connection = get_connection(
            user="promptapp",
            password="prompt123",
            database=selected_db
        )

        state.database = selected_db
        state.schema = load_schema(state.connection)

        messagebox.showinfo("Success", f"Connected to database: {selected_db}")

        db_frame.pack_forget()
        show_prompt_ui()

    except Exception as e:
        messagebox.showerror("Connection Failed", str(e))

tk.Button(
    db_frame,
    text="Connect Database",
    command=connect_database
).pack(pady=5)

# ---------------- SHOW PROMPT UI ----------------
# ---------------- SHOW PROMPT UI ----------------
def show_prompt_ui():
    global prompt_entry, sql_output, result_output

    # If UI already exists, just show it
    if prompt_entry is not None:
        prompt_frame.pack(pady=10)
        return

    prompt_frame.pack(pady=10)

    # 🔴 Change Database button (TOP RIGHT)
    tk.Button(
        prompt_frame,
        text="Change Database",
        command=change_database,
        fg="white",
        bg="#c0392b"
    ).pack(anchor="ne", padx=5, pady=5)

    # Prompt input
    tk.Label(prompt_frame, text="Enter Prompt", font=("Arial", 12)).pack()
    prompt_entry = tk.Text(prompt_frame, height=4, width=90)
    prompt_entry.pack()

    tk.Button(
        prompt_frame,
        text="Submit",
        command=start_submit
    ).pack(pady=5)

    # SQL output
    tk.Label(prompt_frame, text="Generated SQL").pack()
    sql_output = tk.Text(prompt_frame, height=6, width=90)
    sql_output.pack()

    # Result output
    tk.Label(prompt_frame, text="Query Result").pack()
    result_output = tk.Text(prompt_frame, height=12, width=90)
    result_output.pack()

def change_database():
    # Close existing connection
    try:
        if state.connection:
            state.connection.close()
    except:
        pass

    # Reset agent state
    state.database = None
    state.schema = None
    state.connection = None

    # Clear prompt UI fields
    if prompt_entry:
        prompt_entry.delete("1.0", tk.END)
    if sql_output:
        sql_output.delete("1.0", tk.END)
    if result_output:
        result_output.delete("1.0", tk.END)

    # Hide prompt UI
    prompt_frame.pack_forget()

    # Show DB selection again
    db_var.set("")
    db_frame.pack(pady=10)

    messagebox.showinfo("Database", "You can now select a new database")

# ---------------- AI → SQL ----------------
def prompt_to_sql(prompt):
    system_prompt = f"""
You are a MySQL SQL generator.

Rules:
- Output ONLY ONE SELECT query
- No explanation
- No markdown
- No comments
- End query with semicolon
- Use ONLY the schema below

SCHEMA:
{state.schema}

QUESTION:
{prompt}

SQL:
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "deepseek-coder:6.7b",
            "prompt": system_prompt,
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()
    raw = response.json()["response"]

    match = re.search(r"(SELECT\s+.*?;)", raw, re.IGNORECASE | re.DOTALL)
    if not match:
        raise Exception("No valid SELECT SQL generated")

    sql = match.group(1).strip()

    if FORBIDDEN_SQL.search(sql):
        raise Exception("Blocked dangerous SQL")

    return sql

# ---------------- EXECUTE SQL ----------------
def execute_sql(sql):
    cursor = state.connection.cursor()
    cursor.execute(sql)
    return cursor.fetchall()

# ---------------- THREAD SAFE SUBMIT ----------------
def start_submit():
    threading.Thread(target=submit_worker, daemon=True).start()

def submit_worker():
    prompt = prompt_entry.get("1.0", tk.END).strip()

    if not prompt:
        return

    try:
        sql = prompt_to_sql(prompt)
        rows = execute_sql(sql)
        root.after(0, update_ui_success, sql, rows)
    except Exception as e:
        root.after(0, update_ui_error, str(e))

def update_ui_success(sql, rows):
    sql_output.delete("1.0", tk.END)
    result_output.delete("1.0", tk.END)

    sql_output.insert(tk.END, sql + "\n")

    if not rows:
        result_output.insert(tk.END, "No rows returned\n")
    else:
        for row in rows:
            result_output.insert(tk.END, str(row) + "\n")

def update_ui_error(msg):
    result_output.delete("1.0", tk.END)
    result_output.insert(tk.END, msg)

# ---------------- INIT ----------------
load_databases()
root.mainloop()


