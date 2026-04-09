import streamlit as st
import psycopg2
import pandas as pd

st.set_page_config(page_title="Intramural Team Manager", layout="wide")
st.title("Intramural Team Manager")
st.subheader("Dashboard")

def get_connection():
    return psycopg2.connect(st.secrets["DB_URL"])

def get_count(query):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(query)
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count

try:
    total_players = get_count("SELECT COUNT(*) FROM itm_players;")
    total_teams = get_count("SELECT COUNT(*) FROM itm_teams;")
    total_roster_assignments = get_count("SELECT COUNT(*) FROM itm_team_players;")
    total_games = get_count("SELECT COUNT(*) FROM itm_games;")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Players", total_players)
    col2.metric("Total Teams", total_teams)
    col3.metric("Roster Assignments", total_roster_assignments)
    col4.metric("Total Games", total_games)

    st.markdown("---")
    st.subheader("Recent Games")

    conn = get_connection()
    query = """
        SELECT
            t.team_name,
            g.opponent_name,
            g.game_date,
            g.result
        FROM itm_games g
        JOIN itm_teams t ON g.team_id = t.id
        ORDER BY g.game_date DESC
        LIMIT 5;
    """
    df = pd.read_sql(query, conn)
    conn.close()

    if df.empty:
        st.info("No games found yet.")
    else:
        st.dataframe(df, use_container_width=True)

except Exception as e:
    st.error(f"Error loading dashboard: {e}")