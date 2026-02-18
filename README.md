# Library Management System

This workspace is a simple library management system built with FastAPI (backend) and Streamlit (frontend UI).

## Features

### API (FastAPI)
- `GET /items` - list inventory; supports `item_type` and `q` (search query) parameters
- `POST /add-item` - add a new book/movie
- `DELETE /item/{item_id}` - remove an item
- `POST /request-issue` - student requests to borrow an item (checks membership and availability)
- `GET /requests` - pending issue requests
- `POST /approve-request/{req_id}` - admin approves request, creates transaction
- `GET /active-issues` - active issued items
- `POST /return-item` - student returns an item, calculates overdue fine
- `GET /transactions/{username}` - fetch a user's transactions and fines
- `POST /pay-fine` - clear the fine for a transaction
- `POST /add-member` - add a new student member
- `GET /members` - list non-admin users
- `POST /extend-membership` - extend expiry for a member
- `DELETE /member/{username}` - remove a member
- `POST /login` - authenticate credentials

### Frontend (Streamlit)
- Role-based homepage for Admin and Student
- Admin panel to manage inventory, handle requests, view active issues, and manage members
- Student portal to search catalog, submit requests, view/return issued items, and pay fines

## Getting Started

1. Install dependencies (FastAPI, Uvicorn, Streamlit, Requests, Pandas):
   ```powershell
   pip install fastapi uvicorn streamlit requests pandas
   ```

2. Start the backend server:
   ```powershell
   uvicorn main:app --reload
   ```

3. Run the frontend UI:
   ```powershell
   streamlit run app.py
   ```

4. Open your browser:
   - API docs: http://127.0.0.1:8000/docs
   - Streamlit UI: URL provided by Streamlit (usually http://localhost:8501)

5. Default admin credentials: `admin / admin123`

## Notes

- Membership expiry and item availability are enforced at request time.
- Overdue fine is calculated at return time (`$1` per overdue day).
- The system uses a local SQLite database (`library_ultimate.db`) created automatically.

---

Enhance further by adding authentication tokens, separating frontend/backend, or exporting reports.