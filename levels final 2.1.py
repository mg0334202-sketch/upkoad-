import streamlit as st
import pandas as pd
import sqlite3
import hashlib
from datetime import datetime

# --- DATABASE SETUP ---
conn = sqlite3.connect('userdata.db', check_same_thread=False)
c = conn.cursor()
c.execute('CREATE TABLE IF NOT EXISTS userstable(username TEXT, password TEXT, currency TEXT)')
c.execute('CREATE TABLE IF NOT EXISTS expensestable(username TEXT, item TEXT, cost REAL, date TEXT)')
conn.commit()

# --- FUNCTIONS ---
def make_hashes(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def login_user(username, password):
    c.execute('SELECT * FROM userstable WHERE username =? AND password =?', (username, password))
    return c.fetchone()

def check_username_exists(username):
    c.execute('SELECT username FROM userstable WHERE username = ?', (username,))
    data = c.fetchone()
    return data # Returns None if username is free

# --- UI SETUP ---
st.set_page_config(page_title="Fast Expense Hero", page_icon="⚡")

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.currency = "$"

# --- MAIN APP ---
if not st.session_state.logged_in:
    st.title("⚡ Fast Global Tracker")
    choice = st.sidebar.selectbox("Login/Signup", ["Login", "SignUp"])

    if choice == "Login":
        user = st.sidebar.text_input("Username")
        passwd = st.sidebar.text_input("Password", type='password')
        if st.sidebar.button("Login"):
            result = login_user(user, make_hashes(passwd))
            if result:
                st.session_state.logged_in = True
                st.session_state.username = user
                st.session_state.currency = result[2] if result[2] else "$"
                st.rerun()
            else:
                st.error("Invalid Username/Password")
    else:
        # --- FIXED SIGNUP LOGIC ---
        new_user = st.sidebar.text_input("Choose Username")
        new_passwd = st.sidebar.text_input("Choose Password", type='password')
        if st.sidebar.button("Create Account"):
            if new_user == "":
                st.sidebar.error("Username cannot be empty!")
            else:
                # CHECK IF USER EXISTS
                if check_username_exists(new_user):
                    st.sidebar.error("❌ This username is already taken! Please try a different one.")
                else:
                    c.execute('INSERT INTO userstable(username, password, currency) VALUES (?,?,?)', 
                              (new_user, make_hashes(new_passwd), "$"))
                    conn.commit()
                    st.sidebar.success("✅ Account created! You can now Login.")

else:
    # --- LOGGED IN AREA ---
    st.sidebar.title(f"👤 {st.session_state.username}")
    
    currencies = ["$", "₹", "£", "€", "¥", "₱", "RM", "AED", "SAR"]
    selected_curr = st.sidebar.selectbox("Currency", currencies, 
                                         index=currencies.index(st.session_state.currency))
    
    if selected_curr != st.session_state.currency:
        c.execute('UPDATE userstable SET currency = ? WHERE username = ?', (selected_curr, st.session_state.username))
        conn.commit()
        st.session_state.currency = selected_curr
        st.rerun()

    st.title(f"Quick Log ({st.session_state.currency})")

    with st.form("expense_form", clear_on_submit=True):
        col1, col2 = st.columns([2, 1])
        with col1:
            item = st.text_input("Item Name")
        with col2:
            price = st.number_input("Cost", min_value=0.0, step=0.01)
        
        if st.form_submit_button("Save Expense (Enter)", use_container_width=True):
            if item and price > 0:
                today = datetime.now().strftime("%Y-%m-%d")
                c.execute('INSERT INTO expensestable(username, item, cost, date) VALUES (?,?,?,?)', 
                          (st.session_state.username, item, price, today))
                conn.commit()
                st.toast(f"✅ Saved {item}!")
            else:
                st.error("Please provide a name and price.")

    st.write("---")
    # Get user specific data
    c.execute('SELECT item, cost, date FROM expensestable WHERE username =? ORDER BY rowid DESC', (st.session_state.username,))
    data = c.fetchall()
    
    if data:
        df = pd.DataFrame(data, columns=["Item", "Cost", "Date"])
        st.metric("Total Spent", f"{st.session_state.currency} {df['Cost'].sum():,.2f}")
        st.dataframe(df, use_container_width=True)
        
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()
