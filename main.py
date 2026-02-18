from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from database import get_connection, initialize_database
from datetime import datetime, date, timedelta

app = FastAPI()
initialize_database()

class Item(BaseModel):
    title: str; creator: str; type: str; category: str
class Member(BaseModel):
    username: str; password: str; expiry: str

@app.get("/items")
def get_items(item_type: str = None, q: str = None, status: str = None):
    conn = get_connection(); c = conn.cursor()
    query = "SELECT * FROM inventory"
    params = []
    clauses = []
    if item_type:
        clauses.append("type=?"); params.append(item_type)
    if q:
        clauses.append("title LIKE ?"); params.append(f"%{q}%")
    if status:
        clauses.append("status=?"); params.append(status)
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    c.execute(query, tuple(params))
    res = c.fetchall()
    conn.close()
    return [{"id":r[0],"title":r[1],"creator":r[2],"type":r[3],"category":r[4],"status":r[5]} for r in res]

@app.post("/add-item")
def add_item(i: Item):
    conn = get_connection(); c = conn.cursor()
    c.execute("INSERT INTO inventory (title, creator, type, category) VALUES (?,?,?,?)", (i.title, i.creator, i.type, i.category))
    conn.commit(); conn.close()
    return {"status": "success"}

@app.post("/request-issue")
def request_issue(username: str, item_id: int):
    conn = get_connection(); c = conn.cursor()
    # verify user exists, active and not expired
    c.execute("SELECT status, expiry FROM users WHERE username=?", (username,))
    user = c.fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="User not found")
    if user[0] != 'Active':
        conn.close()
        raise HTTPException(status_code=403, detail="User inactive")
    if user[1]:
        try:
            if date.fromisoformat(user[1]) < date.today():
                conn.close()
                raise HTTPException(status_code=403, detail="Membership expired")
        except Exception:
            pass
    # check item availability
    c.execute("SELECT status FROM inventory WHERE id=?", (item_id,))
    itm = c.fetchone()
    if not itm:
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")
    if itm[0] != 'Available':
        conn.close()
        raise HTTPException(status_code=400, detail="Item not available")
    c.execute("INSERT INTO requests (username, item_id) VALUES (?, ?)", (username, item_id))
    conn.commit(); conn.close()
    return {"status": "Request sent"}

@app.get("/requests")
def get_requests():
    conn = get_connection(); c = conn.cursor()
    c.execute("SELECT r.id, r.username, i.title, r.item_id FROM requests r JOIN inventory i ON r.item_id = i.id WHERE r.status='Pending'")
    res = c.fetchall(); conn.close()
    return res

@app.post("/approve-request/{req_id}")
def approve(req_id: int):
    conn = get_connection(); c = conn.cursor()
    c.execute("SELECT username, item_id FROM requests WHERE id=?", (req_id,))
    req = c.fetchone()
    if req:
        due = (date.today() + timedelta(days=7)).isoformat()
        c.execute("INSERT INTO transactions (username, item_id, issue_date, due_date) VALUES (?,?,?,?)", 
                  (req[0], req[1], date.today().isoformat(), due))
        c.execute("UPDATE inventory SET status='Issued' WHERE id=?", (req[1],))
        c.execute("UPDATE requests SET status='Approved' WHERE id=?", (req_id,))
    conn.commit(); conn.close()
    return {"status": "Approved"}

@app.get("/active-issues")
def active_issues():
    conn = get_connection(); c = conn.cursor()
    c.execute('''SELECT t.id, t.username, i.title, t.issue_date, t.due_date, i.id 
                 FROM transactions t JOIN inventory i ON t.item_id = i.id WHERE t.return_date IS NULL''')
    res = c.fetchall(); conn.close()
    return res

@app.get("/overdue")
def overdue_items():
    conn = get_connection(); c = conn.cursor()
    today = date.today().isoformat()
    c.execute('''SELECT t.id, t.username, i.title, t.issue_date, t.due_date, i.id
                 FROM transactions t JOIN inventory i ON t.item_id=i.id
                 WHERE t.return_date IS NULL AND t.due_date < ?''', (today,))
    res = c.fetchall(); conn.close()
    return res

@app.get("/reports")
def get_reports():
    conn = get_connection(); c = conn.cursor()
    # total counts
    c.execute("SELECT COUNT(*) FROM inventory")
    total_items = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM inventory WHERE status='Available'")
    available = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM inventory WHERE status='Issued'")
    issued = c.fetchone()[0]
    # overdue count
    today = date.today().isoformat()
    c.execute("SELECT COUNT(*) FROM transactions WHERE return_date IS NULL AND due_date < ?", (today,))
    overdue = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users WHERE role!='admin'")
    members = c.fetchone()[0]
    conn.close()
    return {"total_items": total_items, "available": available, "issued": issued, "overdue": overdue, "members": members}

@app.post("/add-member")
def add_member(m: Member):
    # validate expiry format
    if m.expiry:
        try:
            date.fromisoformat(m.expiry)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid expiry date format")
    conn = get_connection(); c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password, role, expiry) VALUES (?,?,'Student',?)", (m.username, m.password, m.expiry))
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        import sqlite3
        if isinstance(e, sqlite3.IntegrityError):
            raise HTTPException(status_code=409, detail="Username already exists")
        raise HTTPException(status_code=400, detail="Unable to add member")
    conn.close()
    return {"status": "Member Added"}

# authentication endpoint
class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/login")
def login(data: LoginRequest):
    conn = get_connection(); c = conn.cursor()
    c.execute("SELECT password, role, status, expiry FROM users WHERE username=?", (data.username,))
    user = c.fetchone()
    conn.close()
    if not user or user[0] != data.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if user[2] != 'Active':
        raise HTTPException(status_code=403, detail="User inactive")
    if user[3]:
        try:
            exp = date.fromisoformat(user[3])
            if exp < date.today():
                raise HTTPException(status_code=403, detail="Membership expired")
        except Exception:
            pass
    return {"username": data.username, "role": user[1]}

# Member and inventory management routes
@app.get("/members")
def get_members():
    conn = get_connection(); c = conn.cursor()
    c.execute("SELECT username, role, status, expiry FROM users WHERE role!='admin'")
    res = c.fetchall(); conn.close()
    return [{"username":r[0],"role":r[1],"status":r[2],"expiry":r[3]} for r in res]

@app.post("/extend-membership")
def extend_membership(username: str, extra_days: int):
    conn = get_connection(); c = conn.cursor()
    c.execute("SELECT expiry FROM users WHERE username=?", (username,))
    row = c.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    old = date.fromisoformat(row[0]) if row[0] else date.today()
    new = old + timedelta(days=extra_days)
    c.execute("UPDATE users SET expiry=? WHERE username=?", (new.isoformat(), username))
    conn.commit(); conn.close()
    return {"status":"extended","new_expiry":new.isoformat()}

@app.delete("/member/{username}")
def delete_member(username: str):
    conn = get_connection(); c = conn.cursor()
    c.execute("DELETE FROM users WHERE username=? AND role!='admin'", (username,))
    conn.commit(); conn.close()
    return {"status":"deleted"}

@app.delete("/item/{item_id}")
def delete_item(item_id: int):
    conn = get_connection(); c = conn.cursor()
    c.execute("DELETE FROM inventory WHERE id=?", (item_id,))
    conn.commit(); conn.close()
    return {"status":"deleted"}

@app.post("/return-item")
def return_item(username: str, item_id: int):
    conn = get_connection(); c = conn.cursor()
    c.execute("""SELECT id, due_date FROM transactions 
                 WHERE username=? AND item_id=? AND return_date IS NULL""", (username, item_id))
    tx = c.fetchone()
    if not tx:
        conn.close()
        raise HTTPException(status_code=404, detail="Active transaction not found")
    tx_id, due = tx
    due_date = date.fromisoformat(due)
    today = date.today()
    fine = 0
    if today > due_date:
        days = (today - due_date).days
        fine = days * 1
    c.execute("UPDATE transactions SET return_date=?, fine_paid=? WHERE id=?", (today.isoformat(), fine, tx_id))
    c.execute("UPDATE inventory SET status='Available' WHERE id=?", (item_id,))
    conn.commit(); conn.close()
    return {"status":"returned","fine":fine}

@app.get("/transactions/{username}")
def user_transactions(username: str):
    conn = get_connection(); c = conn.cursor()
    c.execute("""SELECT t.id,i.title,t.issue_date,t.due_date,t.return_date,t.fine_paid 
                 FROM transactions t JOIN inventory i ON t.item_id=i.id 
                 WHERE t.username=?""", (username,))
    rows = c.fetchall(); conn.close()
    return [{"trans_id":r[0],"title":r[1],"issue_date":r[2],"due_date":r[3],"return_date":r[4],"fine":r[5]} for r in rows]

@app.post("/pay-fine")
def pay_fine(trans_id: int):
    conn = get_connection(); c = conn.cursor()
    c.execute("UPDATE transactions SET fine_paid=0 WHERE id=?", (trans_id,))
    conn.commit(); conn.close()
    return {"status":"paid"}
