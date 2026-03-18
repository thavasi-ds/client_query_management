import streamlit as st
import mysql.connector
import pandas as pd
import hashlib
import matplotlib.pyplot as plt

# ==============================
# DATABASE CONNECTION
# ==============================
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="*****",
        database="client_query_db"
    )

# ==============================
# PASSWORD HASH
# ==============================
def make_hash(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ==============================
# CREATE USERS TABLE
# ==============================
def create_users_table():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username VARCHAR(255) PRIMARY KEY,
            hashed_password TEXT,
            role VARCHAR(50)
        )
    """)
    conn.commit()
    conn.close()

# ==============================
# CREATE QUERIES TABLE (YOUR DB)
# ==============================
def create_queries_table():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queries (
            id INT AUTO_INCREMENT PRIMARY KEY,
            client_email VARCHAR(255),
            client_mobile VARCHAR(20),
            query_heading VARCHAR(255),
            query_description TEXT,
            status VARCHAR(20),
            date_raised DATETIME DEFAULT CURRENT_TIMESTAMP,
            date_closed DATETIME
        )
    """)
    conn.commit()
    conn.close()

# ==============================
# ADD USER
# ==============================
def add_user(username, password, role):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (username, hashed_password, role) VALUES (%s, %s, %s)",
        (username, make_hash(password), role)
    )
    conn.commit()
    conn.close()

# ==============================
# LOGIN
# ==============================
def login_user(username, password, role):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM users WHERE username=%s AND hashed_password=%s AND role=%s",
        (username, make_hash(password), role)
    )
    data = cursor.fetchone()
    conn.close()
    return data

# ==============================
# INSERT QUERY (MATCHED)
# ==============================
def insert_query(email, mobile, heading, description):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO queries
        (client_email, client_mobile, query_heading, query_description, status)
        VALUES (%s, %s, %s, %s, %s)
    """, (email, mobile, heading, description, "Open"))
    conn.commit()
    conn.close()

# ==============================
# FETCH QUERIES
# ==============================
def get_all_queries():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM queries", conn)
    conn.close()
    return df

# ==============================
# CLOSE QUERY
# ==============================
def close_query(query_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE queries
        SET status=%s, date_closed=NOW()
        WHERE id=%s
    """, ("Closed", query_id))
    conn.commit()
    conn.close()

# ==============================
# INITIAL SETUP
# ==============================
create_users_table()
create_queries_table()

# ==============================
# STREAMLIT UI
# ==============================
st.set_page_config(page_title="Client Query System", layout="wide")
st.title("📞 Client Query Management System")

menu = ["Home", "Login", "Register"]
choice = st.sidebar.selectbox("Menu", menu)

# ==============================
# REGISTER
# ==============================
if choice == "Register":
    st.subheader("Create Account")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    role = st.selectbox("Role", ["Client", "Support"])

    if st.button("Register"):
        if username and password:
            try:
                add_user(username, password, role)
                st.success("Account created successfully!")
            except:
                st.warning("Username already exists!")
        else:
            st.error("Fill all fields")

# ==============================
# LOGIN
# ==============================
elif choice == "Login":
    st.subheader("Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    role = st.selectbox("Role", ["Client", "Support"])

    if st.button("Login"):
        user = login_user(username, password, role)
        if user:
            st.session_state["logged_in"] = True
            st.session_state["role"] = role
            st.success("Login successful!")
            st.rerun()
        else:
            st.error("Invalid credentials")

# ==============================
# DASHBOARD
# ==============================
if "logged_in" in st.session_state:

    role = st.session_state["role"]

    # CLIENT VIEW
    if role == "Client":
        st.header("📝 Submit Query")

        email = st.text_input("Email")
        mobile = st.text_input("Mobile")
        heading = st.text_input("Heading")
        description = st.text_area("Description")

        if st.button("Submit"):
            if email and mobile and heading and description:
                insert_query(email, mobile, heading, description)
                st.success("Query submitted successfully!")
            else:
                st.error("Fill all fields")

    # SUPPORT VIEW
    else:
        st.header("📊 Support Dashboard")

        df = get_all_queries()

        if not df.empty:
            st.dataframe(df)

            open_queries = df[df["status"] == "Open"]

            if not open_queries.empty:
                query_id = st.selectbox("Select Query ID to Close", open_queries["id"])

                if st.button("Close Query"):
                    close_query(query_id)
                    st.success("Query closed successfully!")
                    st.rerun()

            # 📊 Charts
            st.subheader("Statistics")

            status_counts = df["status"].value_counts()
            st.bar_chart(status_counts)

            df["date_raised"] = pd.to_datetime(df["date_raised"])
            daily_trend = df.groupby(df["date_raised"].dt.date).size()
            st.line_chart(daily_trend)

            # Pie chart
            fig, ax = plt.subplots()
            ax.pie(status_counts, labels=status_counts.index, autopct="%1.1f%%")
            st.pyplot(fig)

        else:
            st.info("No queries found")

# ==============================
# HOME
# ==============================
elif choice == "Home":
    st.write("Welcome! Use Login or Register from sidebar.")