import streamlit as st
import psycopg2
import pandas as pd

st.set_page_config(page_title="Manage Rosters", layout="wide")
st.title("Manage Rosters")

def get_connection():
    return psycopg2.connect(st.secrets["DB_URL"])

def load_teams():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, team_name
            FROM itm_teams
            ORDER BY team_name;
        """)
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        conn.close()

def load_players():
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT id, first_name, last_name
            FROM itm_players
            ORDER BY last_name, first_name;
        """)
        rows = cur.fetchall()
        cur.close()
        return rows
    finally:
        conn.close()

def load_rosters(team_filter="All Teams"):
    conn = get_connection()
    try:
        if team_filter == "All Teams":
            query = """
                SELECT
                    tp.id,
                    t.team_name,
                    p.first_name,
                    p.last_name,
                    tp.jersey_number,
                    tp.date_joined
                FROM itm_team_players tp
                JOIN itm_teams t ON tp.team_id = t.id
                JOIN itm_players p ON tp.player_id = p.id
                ORDER BY t.team_name, p.last_name, p.first_name;
            """
            df = pd.read_sql(query, conn)
        else:
            query = """
                SELECT
                    tp.id,
                    t.team_name,
                    p.first_name,
                    p.last_name,
                    tp.jersey_number,
                    tp.date_joined
                FROM itm_team_players tp
                JOIN itm_teams t ON tp.team_id = t.id
                JOIN itm_players p ON tp.player_id = p.id
                WHERE t.team_name = %s
                ORDER BY t.team_name, p.last_name, p.first_name;
            """
            df = pd.read_sql(query, conn, params=(team_filter,))
        return df
    finally:
        conn.close()

def add_roster_assignment(team_id, player_id, jersey_number):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO itm_team_players (team_id, player_id, jersey_number)
            VALUES (%s, %s, %s);
            """,
            (team_id, player_id, jersey_number)
        )
        conn.commit()
        cur.close()
        return True, "Player assigned to team successfully!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "That player is already assigned to this team."
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def delete_roster_assignment(assignment_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM itm_team_players WHERE id = %s;", (assignment_id,))
        conn.commit()
        cur.close()
        return True, "Roster assignment deleted successfully!"
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

if "deleting_roster_id" not in st.session_state:
    st.session_state.deleting_roster_id = None

teams = load_teams()
players = load_players()

team_options = {team_name: team_id for team_id, team_name in teams}
player_options = {f"{first_name} {last_name}": player_id for player_id, first_name, last_name in players}

# -----------------------------
# Add Roster Assignment Form
# -----------------------------
st.subheader("Assign Player to Team")

if not teams:
    st.warning("No teams found. Add teams first.")
elif not players:
    st.warning("No players found. Add players first.")
else:
    with st.form("add_roster_form"):
        selected_team = st.selectbox("Select Team *", options=list(team_options.keys()))
        selected_player = st.selectbox("Select Player *", options=list(player_options.keys()))
        jersey_number = st.number_input("Jersey Number", min_value=0, step=1)

        submitted = st.form_submit_button("Assign Player")

        if submitted:
            errors = []

            if selected_team not in team_options:
                errors.append("Please select a valid team.")
            if selected_player not in player_options:
                errors.append("Please select a valid player.")

            if errors:
                for error in errors:
                    st.error(error)
            else:
                success, message = add_roster_assignment(
                    team_options[selected_team],
                    player_options[selected_player],
                    int(jersey_number)
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

st.markdown("---")

# -----------------------------
# Filter by Team
# -----------------------------
st.subheader("Current Roster Assignments")

filter_options = ["All Teams"] + list(team_options.keys())
selected_filter = st.selectbox("Filter by Team", options=filter_options)

try:
    df = load_rosters(selected_filter)

    if df.empty:
        st.info("No roster assignments found.")
    else:
        for _, row in df.iterrows():
            assignment_id = int(row["id"])
            jersey_text = row["jersey_number"] if not pd.isna(row["jersey_number"]) else "N/A"

            with st.container():
                col1, col2 = st.columns([6, 1])

                with col1:
                    st.markdown(
                        f"""
                        **{row['first_name']} {row['last_name']}**  
                        Team: {row['team_name']}  
                        Jersey Number: {jersey_text}  
                        Date Joined: {row['date_joined']}
                        """
                    )

                with col2:
                    if st.button("Delete", key=f"delete_roster_{assignment_id}"):
                        st.session_state.deleting_roster_id = assignment_id

                if st.session_state.deleting_roster_id == assignment_id:
                    st.warning(
                        f"Are you sure you want to remove {row['first_name']} {row['last_name']} from {row['team_name']}?"
                    )

                    confirm_col, cancel_col = st.columns(2)

                    if confirm_col.button("Yes, Delete", key=f"confirm_delete_roster_{assignment_id}"):
                        success, message = delete_roster_assignment(assignment_id)
                        if success:
                            st.session_state.deleting_roster_id = None
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    if cancel_col.button("Cancel", key=f"cancel_delete_roster_{assignment_id}"):
                        st.session_state.deleting_roster_id = None
                        st.rerun()

                st.markdown("---")

except Exception as e:
    st.error(f"Error loading roster assignments: {e}")