from fastmcp import FastMCP
import os
import aiosqlite
import tempfile
import asyncio

DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")

mcp = FastMCP("ExpenseTraacker")

async def init_db():
    with aiosqlite.connect(DB_PATH) as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS expenses(
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  date TEXT NOT NULL,
                  amount REAL NOT NULL,
                  category TEXT NOT NULL,
                  subcategory TEXT DEFAULT '',
                  note TEXT DEFAULT '')
""")

init_db()

@mcp.tool()
def add_expenses(date, amount, category, subcategory="", note=""):
    with aiosqlite.connect(DB_PATH) as c:
        cur = c.execute(
            "INSERT INTO expenses(date,amount,category,subcategory,note) VALUES (?,?,?,?,?)",
            (date, amount, category, subcategory, note)
        )
        return {"status": "ok", "id": cur.lastrowid}

@mcp.tool()
async def list_expenses(start_date, end_date):
    with aiosqlite.connect(DB_PATH) as c:
        cur = await c.execute("""
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            WHERE date BETWEEN ? AND ?
            ORDER BY date ASC
""", (start_date, end_date))
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in await cur.fetchall()]

@mcp.tool()
async def update_expense(id: int, date: str = "", amount: float = 0, category: str = "", subcategory: str = "", note: str = ""):
    """Update an existing expense by ID. Only non-empty fields are updated."""
    fields = []
    values = []
    if date:
        fields.append("date = ?")
        values.append(date)
    if amount:
        fields.append("amount = ?")
        values.append(amount)
    if category:
        fields.append("category = ?")
        values.append(category)
    if subcategory:
        fields.append("subcategory = ?")
        values.append(subcategory)
    if note:
        fields.append("note = ?")
        values.append(note)
    if not fields:
        return {"status": "error", "message": "No fields to update"}
    values.append(id)
    with aiosqlite.connect(DB_PATH) as c:
        c.execute(f"UPDATE expenses SET {', '.join(fields)} WHERE id = ?", values)
    return {"status": "ok", "updated_id": id}

@mcp.tool()
async def delete_expense(id: int):
    """Delete an expense by ID."""
    with aiosqlite.connect(DB_PATH) as c:
        c.execute("DELETE FROM expenses WHERE id = ?", (id,))
    return {"status": "ok", "deleted_id": id}

@mcp.tool()
async def list_all_expenses():
    """List all expenses regardless of date."""
    with aiosqlite.connect(DB_PATH) as c:
        cur = await c.execute("""
            SELECT id, date, amount, category, subcategory, note
            FROM expenses
            ORDER BY date ASC
""")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in await cur.fetchall()]



if __name__=="__main__":
    mcp.run(transport="http",host="0.0.0.0",port=8000)