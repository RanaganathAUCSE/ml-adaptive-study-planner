import streamlit as st
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
import sqlite3

# =====================================================
# DATABASE
# =====================================================

conn = sqlite3.connect("student_data.db", check_same_thread=False)
cursor = conn.cursor()

# USERS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
username TEXT PRIMARY KEY,
password TEXT
)
""")

# PERFORMANCE TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS performance(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT,
quant REAL,
dilr REAL,
varc REAL,
hours REAL,
score REAL,
percentile REAL
)
""")

conn.commit()

# =====================================================
# LOGIN SYSTEM
# =====================================================

st.title("🎓 ML Adaptive Study Planner")

menu = ["Login","Register"]
choice = st.sidebar.selectbox("Menu",menu)

if "user" not in st.session_state:
    st.session_state.user = None

# ---------- REGISTER ----------
if choice=="Register":

    st.subheader("Create Account")

    new_user = st.text_input("Username")
    new_pass = st.text_input("Password",type="password")

    if st.button("Register"):
        cursor.execute(
            "INSERT OR IGNORE INTO users VALUES (?,?)",
            (new_user,new_pass)
        )
        conn.commit()
        st.success("Account Created ✅")

# ---------- LOGIN ----------
elif choice=="Login":

    st.subheader("Login")

    user = st.text_input("Username")
    password = st.text_input("Password",type="password")

    if st.button("Login"):
        result = cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (user,password)
        ).fetchone()

        if result:
            st.session_state.user=user
            st.success("Login Successful ✅")
        else:
            st.error("Wrong Credentials")

# STOP if not logged in
if st.session_state.user is None:
    st.stop()

st.success(f"Welcome {st.session_state.user}")

# =====================================================
# TRAIN ML MODEL
# =====================================================

np.random.seed(42)

data = pd.DataFrame({
    "Quant_Acc": np.random.randint(30,95,500),
    "DILR_Acc": np.random.randint(30,95,500),
    "VARC_Acc": np.random.randint(30,95,500),
    "Hours_Studied": np.random.randint(1,6,500),
    "Previous_Score": np.random.randint(40,120,500)
})

data["Next_Score"]=(
0.3*data["Quant_Acc"]+
0.3*data["DILR_Acc"]+
0.3*data["VARC_Acc"]+
5*data["Hours_Studied"]+
np.random.normal(0,5,500)
)

model=LinearRegression()
model.fit(
data[["Quant_Acc","DILR_Acc","VARC_Acc",
"Hours_Studied","Previous_Score"]],
data["Next_Score"]
)

# =====================================================
# RANK SIMULATION
# =====================================================

rank_data=pd.DataFrame({
"Quant":np.clip(np.random.normal(55,20,10000),0,100),
"DILR":np.clip(np.random.normal(50,22,10000),0,100),
"VARC":np.clip(np.random.normal(58,18,10000),0,100)
})

rank_data["Score"]=(
rank_data["Quant"]+
rank_data["DILR"]+
rank_data["VARC"]
)/3

# =====================================================
# USER INPUT
# =====================================================

st.header("Enter Mock Performance")

quant=st.slider("Quant Accuracy",0,100,50)
dilr=st.slider("DILR Accuracy",0,100,50)
varc=st.slider("VARC Accuracy",0,100,50)
hours=st.slider("Daily Study Hours",1,8,3)

# =====================================================
# ANALYZE
# =====================================================

if st.button("Analyze Performance"):

    user_score=(quant+dilr+varc)/3

    students_below=np.sum(
        rank_data["Score"]<=user_score
    )

    percentile=(students_below/len(rank_data))*100

    st.subheader("🏆 Estimated Percentile")
    st.success(round(percentile,2))

    rank=int((100-percentile)/100*200000)

    st.subheader("🎯 Expected Rank")
    st.success(f"AIR {rank}")

    user_data=pd.DataFrame({
    "Quant_Acc":[quant],
    "DILR_Acc":[dilr],
    "VARC_Acc":[varc],
    "Hours_Studied":[hours],
    "Previous_Score":[user_score]
    })

    predicted_score=model.predict(user_data)[0]

    st.subheader("📈 Predicted Next Score")
    st.success(round(predicted_score,2))

    # SAVE USER DATA ✅
    cursor.execute("""
    INSERT INTO performance
    (username,quant,dilr,varc,hours,score,percentile)
    VALUES (?,?,?,?,?,?,?)
    """,
    (
    st.session_state.user,
    quant,dilr,varc,hours,
    float(predicted_score),
    float(percentile)
    ))

    conn.commit()

# =====================================================
# PERFORMANCE GRAPH (PER USER ✅)
# =====================================================

st.subheader("📊 Performance Progress")

history=pd.read_sql_query(
f"""
SELECT score FROM performance
WHERE username='{st.session_state.user}'
""",
conn
)

if len(history)>0:
    history["Attempt"]=range(1,len(history)+1)
    history=history.set_index("Attempt")
    st.line_chart(history)
else:
    st.write("No attempts yet.")