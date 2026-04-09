import streamlit as st
import psycopg2
import pandas as pd

st.set_page_config(page_title="Manage Teams", layout="wide")
st.title("Manage Teams")

def get_connection():
    return psycopg2.connect(st.secrets["DB_URL"])

def load_teams(search_text=""):
    conn = get_connection()
    try:
        if search_text.strip():
            query = """
                SELECT id, team_name, sport, captain_name, created_at
                FROM itm_teams
                WHERE team_name ILIKE %s
                   OR sport ILIKE %s
                   OR captain_name ILIKE %s
                ORDER BY team_name;
            """
            df = pd.read_sql(
                query,
                conn,
                params=(
                    f"%{search_text.strip()}%",
                    f"%{search_text.strip()}%",
                    f"%{search_text.strip()}%"
                )
            )
        else:
            query = """
                SELECT id, team_name, sport, captain_name, created_at
                FROM itm_teams
                ORDER BY team_name;
            """
            df = pd.read_sql(query, conn)
        return df
    finally:
        conn.close()

def add_team(team_name, sport, captain_name):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO itm_teams (team_name, sport, captain_name)
            VALUES (%s, %s, %s);
            """,
            (
                team_name.strip(),
                sport.strip(),
                captain_name.strip()
            )
        )
        conn.commit()
        cur.close()
        return True, "Team added successfully!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "That team name already exists. Please use a different team name."
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def update_team(team_id, team_name, sport, captain_name):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE itm_teams
            SET team_name = %s,
                sport = %s,
                captain_name = %s
            WHERE id = %s;
            """,
            (
                team_name.strip(),
                sport.strip(),
                captain_name.strip(),
                team_id
            )
        )
        conn.commit()
        cur.close()
        return True, "Team updated successfully!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "That team name already exists. Please use a different team name."
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def delete_team(team_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM itm_teams WHERE id = %s;", (team_id,))
        conn.commit()
        cur.close()
        return True, "Team deleted successfully!"
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

if "editing_team_id" not in st.session_state:
    st.session_state.editing_team_id = None

if "deleting_team_id" not in st.session_state:
    st.session_state.deleting_team_id = None

# -----------------------------
# Add Team Form
# -----------------------------
st.subheader("Add New Team")

with st.form("add_team_form"):
    team_name = st.text_input("Team Name *")
    sport = st.text_input("Sport *")
    captain_name = st.text_input("Captain Name *")

    submitted = st.form_submit_button("Add Team")

    if submitted:
        errors = []

        if not team_name.strip():
            errors.append("Team name is required.")
        if not sport.strip():
            errors.append("Sport is required.")
        if not captain_name.strip():
            errors.append("Captain name is required.")

        if errors:
            for error in errors:
                st.error(error)
        else:
            success, message = add_team(team_name, sport, captain_name)
            if success:
                st.success(message)
            else:
                st.error(message)

st.markdown("---")

# -----------------------------
# Search Teams
# -----------------------------
st.subheader("Current Teams")
search = st.text_input("Search by team name, sport, or captain name")

try:
    df = load_teams(search)

    if df.empty:
        st.info("No teams found.")
    else:
        for _, row in df.iterrows():
            team_id = int(row["id"])

            with st.container():
                col1, col2, col3 = st.columns([6, 1, 1])

                with col1:
                    st.markdown(
                        f"""
                        **{row['team_name']}**  
                        Sport: {row['sport']}  
                        Captain: {row['captain_name']}
                        """
                    )

                with col2:
                    if st.button("Edit", key=f"edit_team_{team_id}"):
                        st.session_state.editing_team_id = team_id
                        st.session_state.deleting_team_id = None

                with col3:
                    if st.button("Delete", key=f"delete_team_{team_id}"):
                        st.session_state.deleting_team_id = team_id
                        st.session_state.editing_team_id = None

                # Edit form
                if st.session_state.editing_team_id == team_id:
                    st.markdown("##### Edit Team")

                    with st.form(f"edit_team_form_{team_id}"):
                        edit_team_name = st.text_input("Team Name *", value=row["team_name"])
                        edit_sport = st.text_input("Sport *", value=row["sport"])
                        edit_captain_name = st.text_input("Captain Name *", value=row["captain_name"])

                        save_col, cancel_col = st.columns(2)
                        save_changes = save_col.form_submit_button("Save Changes")
                        cancel_edit = cancel_col.form_submit_button("Cancel")

                        if save_changes:
                            errors = []

                            if not edit_team_name.strip():
                                errors.append("Team name is required.")
                            if not edit_sport.strip():
                                errors.append("Sport is required.")
                            if not edit_captain_name.strip():
                                errors.append("Captain name is required.")

                            if errors:
                                for error in errors:
                                    st.error(error)
                            else:
                                success, message = update_team(
                                    team_id,
                                    edit_team_name,
                                    edit_sport,
                                    edit_captain_name
                                )
                                if success:
                                    st.session_state.editing_team_id = None
                                    st.success(message)
                                    st.rerun()
                                else:
                                    st.error(message)

                        if cancel_edit:
                            st.session_state.editing_team_id = None
                            st.rerun()

                # Delete confirmation
                if st.session_state.deleting_team_id == team_id:
                    st.warning(f"Are you sure you want to delete {row['team_name']}?")

                    confirm_col, cancel_col = st.columns(2)

                    if confirm_col.button("Yes, Delete", key=f"confirm_delete_team_{team_id}"):
                        success, message = delete_team(team_id)
                        if success:
                            st.session_state.deleting_team_id = None
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    if cancel_col.button("Cancel", key=f"cancel_delete_team_{team_id}"):
                        st.session_state.deleting_team_id = None
                        st.rerun()

                st.markdown("---")

except Exception as e:
    st.error(f"Error loading teams: {e}")