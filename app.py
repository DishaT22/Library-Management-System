import streamlit as st
import requests
import pandas as pd
from datetime import date, datetime

API = "http://127.0.0.1:8000"
st.set_page_config(page_title="Library Pro", layout="wide")

if 'auth' not in st.session_state:
    st.session_state.auth = {'in': False, 'role': None, 'user': None}

def highlight_overdue(row):
    due = datetime.strptime(row['Due Date'], '%Y-%m-%d').date()
    return ['background-color: #ffcccc' if due < date.today() else '' for _ in row]

if not st.session_state.auth['in']:
    st.title("🏛️ Universal Library Management")
    st.subheader("Login")
    role_choice = st.radio("Login as", ["User", "Admin"], index=0)
    u = st.text_input("Username")
    p = st.text_input("Password", type="password")
    if role_choice == "Admin":
        st.info("Enter an administrator username/password. Student accounts will be rejected.")
    if st.button("Login"):
        if not u or not p:
            st.error("Please enter both username and password")
        else:
            resp = requests.post(f"{API}/login", json={"username": u, "password": p})
            if resp.status_code == 200:
                info = resp.json()
                actual_role = 'Admin' if info['role'] == 'admin' else 'User'
                if role_choice != actual_role:
                    st.error(f"Credentials do not match {role_choice} role.")
                else:
                    st.session_state.auth = {'in': True, 'role': actual_role, 'user': info['username']}
                    st.rerun()
            else:
                st.error(resp.json().get('detail', 'Login failed'))
    # registration only when logging in as user
    if role_choice == "User":
        st.markdown("---")
        st.subheader("Create an account")
        newu = st.text_input("New username", key="reg_user")
        newp = st.text_input("New password", type="password", key="reg_pass")
        newexp = st.date_input("Expiry (yyyy-mm-dd)", value=date.today()+pd.Timedelta(days=365), key="reg_exp")
        if st.button("Register"):
            if not newu or not newp:
                st.error("Username and password required")
            else:
                r = requests.post(f"{API}/add-member", json={"username":newu, "password":newp, "expiry":newexp.isoformat()})
                if r.status_code == 200:
                    st.success("Account created! Please log in.")
                else:
                    try:
                        msg = r.json().get('detail', r.text)
                    except Exception:
                        msg = r.text
                    st.error(msg)
else:
    role = st.session_state.auth['role']
    st.sidebar.title(f"Logged in as {role}")
    
    if role == "Admin":
        menu = st.sidebar.selectbox("Menu", ["Master List (Books)", "Master List (Movies)", "Available Items", "Active Issues", "Overdue Returns", "Issue Requests", "Reports", "Membership", "Logout"])
        
        if "Master List" in menu:
            itype = "Book" if "Books" in menu else "Movie"
            st.header(f"Master List: {itype}s")
            with st.expander("Add Entry"):
                t = st.text_input("Title")
                c = st.text_input("Author/Director")
                cat = st.text_input("Category")
                if st.button("Add to Database"):
                    requests.post(f"{API}/add-item", json={"title":t,"creator":c,"type":itype,"category":cat})
            data = requests.get(f"{API}/items", params={"item_type":itype}).json()
            st.table(pd.DataFrame(data))
            with st.expander("Remove Entry"):
                rem = st.number_input("ID to delete", step=1)
                if st.button("Delete Item"):
                    requests.delete(f"{API}/item/{rem}")
                    st.success("Item removed")
                    st.rerun()

        elif menu == "Available Items":
            st.header("📦 Available Items")
            data = requests.get(f"{API}/items", params={"status":"Available"}).json()
            st.table(pd.DataFrame(data))

        elif menu == "Active Issues":
            st.header("📌 Active Issues (Red = Overdue)")
            issues = requests.get(f"{API}/active-issues").json()
            if issues:
                df = pd.DataFrame(issues, columns=["Trans ID", "Student", "Title", "Issued", "Due Date", "ItemID"])
                st.table(df.style.apply(highlight_overdue, axis=1))

        elif menu == "Overdue Returns":
            st.header("⚠️ Overdue Items")
            issues = requests.get(f"{API}/overdue").json()
            if issues:
                df = pd.DataFrame(issues, columns=["Trans ID", "Student", "Title", "Issued", "Due Date", "ItemID"])
                st.table(df)

        elif menu == "Issue Requests":
            reqs = requests.get(f"{API}/requests").json()
            for r in reqs:
                st.write(f"**{r[1]}** requested **{r[2]}**")
                if st.button(f"Approve {r[0]}"):
                    requests.post(f"{API}/approve-request/{r[0]}")
                    st.rerun()

        elif menu == "Reports":
            st.header("📊 Reports & Summary")
            rep = requests.get(f"{API}/reports").json()
            st.write(f"Total Items: {rep['total_items']}")
            st.write(f"Available: {rep['available']}")
            st.write(f"Issued: {rep['issued']}")
            st.write(f"Overdue: {rep['overdue']}")
            st.write(f"Members: {rep['members']}")

        elif menu == "Membership":
            st.header("👥 Member Management")
            members = requests.get(f"{API}/members").json()
            if members:
                df = pd.DataFrame(members)
                st.table(df)
                selected = st.selectbox("Choose member", [m['username'] for m in members])
                action = st.selectbox("Action", ["Extend", "Delete"])
                if action == "Extend":
                    days = st.number_input("Extra days", min_value=1)
                    if st.button("Apply Extension"):
                        requests.post(f"{API}/extend-membership", params={"username":selected, "extra_days":days})
                        st.success("Membership extended")
                        st.rerun()
                else:
                    if st.button("Delete Member"):
                        requests.delete(f"{API}/member/{selected}")
                        st.success("Member deleted")
                        st.rerun()
            else:
                st.write("No members registered yet.")
            with st.expander("Add New Member"):
                un = st.text_input("Username", key="newuser")
                pw = st.text_input("Password", type="password", key="newpw")
                exp = st.date_input("Expiry", value=date.today() + pd.Timedelta(days=365), key="newexp")
                if st.button("Create Member"):
                    requests.post(f"{API}/add-member", json={"username":un, "password":pw, "expiry":exp.isoformat()})
                    st.success("Member created")
                    st.rerun()

    else: # USER PORTAL
        menu = st.sidebar.selectbox("Menu", ["Search & Request", "Available Items", "My Fines", "Logout"])
        if menu == "Search & Request":
            st.header("🔍 Search Library")
            search = st.text_input("Enter Title")
            params = {}
            if search:
                params['q'] = search
            items = requests.get(f"{API}/items", params=params).json()
            df = pd.DataFrame(items)
            st.table(df)
            target = st.number_input("Enter ID to Request", step=1)
            if st.button("Request Item"):
                requests.post(f"{API}/request-issue", params={"username":st.session_state.auth['user'], "item_id":target})
                st.success("Request submitted to Admin.")
        elif menu == "Available Items":
            st.header("📦 Items Currently Available to Borrow")
            data = requests.get(f"{API}/items", params={"status":"Available"}).json()
            st.table(pd.DataFrame(data))
        elif menu == "My Fines":
            st.header("📄 My Transactions & Fines")
            tx = requests.get(f"{API}/transactions/{st.session_state.auth['user']}").json()
            if tx:
                df = pd.DataFrame(tx)
                st.table(df)
                ret_item = st.number_input("Item ID to return", step=1)
                if st.button("Return Item"):
                    resp = requests.post(f"{API}/return-item", params={"username":st.session_state.auth['user'], "item_id":ret_item})
                    if resp.ok:
                        st.success(f"Returned. Fine: {resp.json().get('fine')}")
                        st.rerun()
                    else:
                        st.error(resp.text)
                pay_id = st.number_input("Transaction ID to pay fine", step=1, key="payid")
                if st.button("Pay Fine"):
                    resp = requests.post(f"{API}/pay-fine", params={"trans_id":pay_id})
                    if resp.ok:
                        st.success("Fine paid")
                        st.rerun()
                    else:
                        st.error(resp.text)
            else:
                st.write("No transactions found.")

    if st.sidebar.button("Logout"):
        st.session_state.auth = {'in': False}; st.rerun()