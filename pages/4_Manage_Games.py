import streamlit as st
import psycopg2
import pandas as pd
from datetime import date

st.set_page_config(page_title="Manage Games", layout="wide")
st.title("Manage Games")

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

def load_games(team_filter="All Teams"):
    conn = get_connection()
    try:
        if team_filter == "All Teams":
            query = """
                SELECT
                    g.id,
                    t.team_name,
                    g.team_id,
                    g.opponent_name,
                    g.game_date,
                    g.location,
                    g.result,
                    g.points_scored,
                    g.points_allowed,
                    g.created_at
                FROM itm_games g
                JOIN itm_teams t ON g.team_id = t.id
                ORDER BY g.game_date DESC, t.team_name;
            """
            df = pd.read_sql(query, conn)
        else:
            query = """
                SELECT
                    g.id,
                    t.team_name,
                    g.team_id,
                    g.opponent_name,
                    g.game_date,
                    g.location,
                    g.result,
                    g.points_scored,
                    g.points_allowed,
                    g.created_at
                FROM itm_games g
                JOIN itm_teams t ON g.team_id = t.id
                WHERE t.team_name = %s
                ORDER BY g.game_date DESC, t.team_name;
            """
            df = pd.read_sql(query, conn, params=(team_filter,))
        return df
    finally:
        conn.close()

def add_game(team_id, opponent_name, game_date, location, result, points_scored, points_allowed):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO itm_games
            (team_id, opponent_name, game_date, location, result, points_scored, points_allowed)
            VALUES (%s, %s, %s, %s, %s, %s, %s);
            """,
            (
                team_id,
                opponent_name.strip(),
                game_date,
                location.strip(),
                result,
                points_scored,
                points_allowed
            )
        )
        conn.commit()
        cur.close()
        return True, "Game added successfully!"
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def update_game(game_id, team_id, opponent_name, game_date, location, result, points_scored, points_allowed):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE itm_games
            SET team_id = %s,
                opponent_name = %s,
                game_date = %s,
                location = %s,
                result = %s,
                points_scored = %s,
                points_allowed = %s
            WHERE id = %s;
            """,
            (
                team_id,
                opponent_name.strip(),
                game_date,
                location.strip(),
                result,
                points_scored,
                points_allowed,
                game_id
            )
        )
        conn.commit()
        cur.close()
        return True, "Game updated successfully!"
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def delete_game(game_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM itm_games WHERE id = %s;", (game_id,))
        conn.commit()
        cur.close()
        return True, "Game deleted successfully!"
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

if "editing_game_id" not in st.session_state:
    st.session_state.editing_game_id = None

if "deleting_game_id" not in st.session_state:
    st.session_state.deleting_game_id = None

teams = load_teams()
team_options = {team_name: team_id for team_id, team_name in teams}
team_names = list(team_options.keys())

# -----------------------------
# Add Game Form
# -----------------------------
st.subheader("Add New Game")

if not teams:
    st.warning("No teams found. Add teams first.")
else:
    with st.form("add_game_form"):
        selected_team = st.selectbox("Select Team *", options=team_names)
        opponent_name = st.text_input("Opponent Name *")
        game_date_value = st.date_input("Game Date *", value=date.today())
        location = st.text_input("Location")
        result = st.selectbox("Result", ["Scheduled", "Win", "Loss", "Tie"])
        points_scored = st.number_input("Points Scored", min_value=0, step=1)
        points_allowed = st.number_input("Points Allowed", min_value=0, step=1)

        submitted = st.form_submit_button("Add Game")

        if submitted:
            errors = []

            if selected_team not in team_options:
                errors.append("Please select a valid team.")
            if not opponent_name.strip():
                errors.append("Opponent name is required.")

            if errors:
                for error in errors:
                    st.error(error)
            else:
                success, message = add_game(
                    team_options[selected_team],
                    opponent_name,
                    game_date_value,
                    location,
                    result,
                    int(points_scored),
                    int(points_allowed)
                )
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

st.markdown("---")

# -----------------------------
# Filter Games
# -----------------------------
st.subheader("Current Games")
filter_options = ["All Teams"] + team_names
selected_filter = st.selectbox("Filter by Team", options=filter_options)

try:
    df = load_games(selected_filter)

    if df.empty:
        st.info("No games found.")
    else:
        for _, row in df.iterrows():
            game_id = int(row["id"])

            with st.container():
                col1, col2, col3 = st.columns([6, 1, 1])

                with col1:
                    location_text = row["location"] if row["location"] else "N/A"
                    st.markdown(
                        f"""
                        **{row['team_name']} vs. {row['opponent_name']}**  
                        Date: {row['game_date']}  
                        Location: {location_text}  
                        Result: {row['result']}  
                        Score: {row['points_scored']} - {row['points_allowed']}
                        """
                    )

                with col2:
                    if st.button("Edit", key=f"edit_game_{game_id}"):
                        st.session_state.editing_game_id = game_id
                        st.session_state.deleting_game_id = None

                with col3:
                    if st.button("Delete", key=f"delete_game_{game_id}"):
                        st.session_state.deleting_game_id = game_id
                        st.session_state.editing_game_id = None

                # Edit form
                if st.session_state.editing_game_id == game_id:
                    st.markdown("##### Edit Game")

                    current_team_name = row["team_name"]
                    default_team_index = team_names.index(current_team_name) if current_team_name in team_names else 0

                    with st.form(f"edit_game_form_{game_id}"):
                        edit_team = st.selectbox("Select Team *", options=team_names, index=default_team_index)
                        edit_opponent_name = st.text_input("Opponent Name *", value=row["opponent_name"])
                        edit_game_date = st.date_input("Game Date *", value=row["game_date"])
                        edit_location = st.text_input(
                            "Location",
                            value="" if pd.isna(row["location"]) else str(row["location"])
                        )
                        edit_result = st.selectbox(
                            "Result",
                            options=["Scheduled", "Win", "Loss", "Tie"],
                            index=["Scheduled", "Win", "Loss", "Tie"].index(row["result"]) if row["result"] in ["Scheduled", "Win", "Loss", "Tie"] else 0
                        )
                        edit_points_scored = st.number_input(
                            "Points Scored",
                            min_value=0,
                            step=1,
                            value=int(row["points_scored"]) if not pd.isna(row["points_scored"]) else 0
                        )
                        edit_points_allowed = st.number_input(
                            "Points Allowed",
                            min_value=0,
                            step=1,
                            value=int(row["points_allowed"]) if not pd.isna(row["points_allowed"]) else 0
                        )

                        save_col, cancel_col = st.columns(2)
                        save_changes = save_col.form_submit_button("Save Changes")
                        cancel_edit = cancel_col.form_submit_button("Cancel")

                        if save_changes:
                            errors = []

                            if edit_team not in team_options:
                                errors.append("Please select a valid team.")
                            if not edit_opponent_name.strip():
                                errors.append("Opponent name is required.")

                            if errors:
                                for error in errors:
                                    st.error(error)
                            else:
                                success, message = update_game(
                                    game_id,
                                    team_options[edit_team],
                                    edit_opponent_name,
                                    edit_game_date,
                                    edit_location,
                                    edit_result,
                                    int(edit_points_scored),
                                    int(edit_points_allowed)
                                )
                                if success:
                                    st.session_state.editing_game_id = None
                                    st.success(message)
                                    st.rerun()
                                else:
                                    st.error(message)

                        if cancel_edit:
                            st.session_state.editing_game_id = None
                            st.rerun()

                # Delete confirmation
                if st.session_state.deleting_game_id == game_id:
                    st.warning(
                        f"Are you sure you want to delete the game {row['team_name']} vs. {row['opponent_name']}?"
                    )

                    confirm_col, cancel_col = st.columns(2)

                    if confirm_col.button("Yes, Delete", key=f"confirm_delete_game_{game_id}"):
                        success, message = delete_game(game_id)
                        if success:
                            st.session_state.deleting_game_id = None
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    if cancel_col.button("Cancel", key=f"cancel_delete_game_{game_id}"):
                        st.session_state.deleting_game_id = None
                        st.rerun()

                st.markdown("---")

except Exception as e:
    st.error(f"Error loading games: {e}")