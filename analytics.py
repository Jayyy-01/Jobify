
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

# -------------------------------------------------
# PAGE CONFIGURATION
# -------------------------------------------------
st.set_page_config(
    page_title="JobTrigger Hiring Analytics",
    page_icon="📊",
    layout="wide"
)

# -------------------------------------------------
# DATABASE CONNECTION
# -------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "db.sqlite3"


def get_connection():
    return sqlite3.connect(DB_PATH)


def load_data():
    conn = get_connection()

    try:
        jobs = pd.read_sql_query("""
            SELECT
                id,
                job_title,
                company_name,
                job_location,
                job_status,
                employement_type,
                application_deadline
            FROM jobapp_job
        """, conn)

        customers = pd.read_sql_query("""
            SELECT id, username, email
            FROM jobapp_customer
            WHERE LOWER(username) != 'admin'
        """, conn)

        applications = pd.read_sql_query("""
            SELECT
                a.id,
                a.customer_id,
                a.job_id,
                a.applied_at,
                a.status,
                c.username AS candidate_name,
                c.email AS candidate_email,
                j.job_title,
                j.company_name
            FROM jobapp_jobapplication a
            JOIN jobapp_customer c ON a.customer_id = c.id
            JOIN jobapp_job j ON a.job_id = j.id
            ORDER BY a.applied_at DESC
        """, conn)

        return jobs, customers, applications

    finally:
        conn.close()


# -------------------------------------------------
# LOAD DATABASE DATA
# -------------------------------------------------
st.title("📊 JobTrigger Hiring Analytics")
st.write("Hiring overview and candidate application insights.")

if not DB_PATH.exists():
    st.error("Database file db.sqlite3 was not found.")
    st.stop()

try:
    jobs, customers, applications = load_data()
except Exception as error:
    st.error(f"Unable to load database data: {error}")
    st.info("Check that your Django database tables and column names match the queries.")
    st.stop()


# -------------------------------------------------
# KEY METRICS
# -------------------------------------------------
total_jobs = len(jobs)
total_candidates = len(customers)
total_applications = len(applications)

if "job_status" in jobs.columns:
    active_jobs = (
        jobs["job_status"].astype(str).str.upper() == "ACTIVE"
    ).sum()
else:
    active_jobs = 0

st.subheader("Hiring Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Jobs", total_jobs)
col2.metric("Active Jobs", int(active_jobs))
col3.metric("Total Candidates", total_candidates)
col4.metric("Total Applications", total_applications)

st.divider()


# -------------------------------------------------
# APPLICATION STATUS
# -------------------------------------------------
st.subheader("Application Status")

if not applications.empty:
    status_counts = (
        applications["status"]
        .fillna("Unknown")
        .value_counts()
    )

    left, right = st.columns(2)

    with left:
        st.write("Applications by Status")
        st.bar_chart(status_counts)

    with right:
        st.write("Status Distribution")
        st.dataframe(
            status_counts.rename_axis("Status").reset_index(name="Applications"),
            use_container_width=True,
            hide_index=True
        )
else:
    st.info("No candidate applications have been submitted yet.")

st.divider()


# -------------------------------------------------
# JOB-WISE APPLICATION STATISTICS
# -------------------------------------------------
st.subheader("Applications by Job")

if not applications.empty:
    job_counts = (
        applications.groupby(
            ["job_title", "company_name"]
        )
        .size()
        .reset_index(name="Total Applications")
        .sort_values("Total Applications", ascending=False)
    )

    st.bar_chart(
        job_counts.set_index("job_title")["Total Applications"]
    )

    st.dataframe(
        job_counts,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Job-wise application statistics will appear here.")


st.divider()


# -------------------------------------------------
# JOB LIST
# -------------------------------------------------
st.subheader("Posted Jobs")

if not jobs.empty:
    st.dataframe(
        jobs,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No jobs have been posted.")


st.divider()


# -------------------------------------------------
# CANDIDATE APPLICATION DETAILS
# -------------------------------------------------
st.subheader("Candidate Applications")

if not applications.empty:
    st.dataframe(
        applications[
            [
                "candidate_name",
                "candidate_email",
                "job_title",
                "company_name",
                "applied_at",
                "status"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No candidate application records are available.")


# -------------------------------------------------
# REFRESH
# -------------------------------------------------
if st.button("Refresh Analytics"):
    st.rerun()

st.caption("JobTrigger | Hiring Analytics Dashboard")
