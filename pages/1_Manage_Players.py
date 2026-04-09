import streamlit as st
import psycopg2
import pandas as pd
import re

st.set_page_config(page_title="Manage Players", layout="wide")
st.title("Manage Players")

def get_connection():
    return psycopg2.connect(st.secrets["DB_URL"])

def load_players(search_text=""):
    conn = get_connection()
    try:
        if search_text.strip():
            query = """
                SELECT id, first_name, last_name, email, phone, skill_level, created_at
                FROM itm_players
                WHERE first_name ILIKE %s
                   OR last_name ILIKE %s
                   OR email ILIKE %s
                ORDER BY last_name, first_name;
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
                SELECT id, first_name, last_name, email, phone, skill_level, created_at
                FROM itm_players
                ORDER BY last_name, first_name;
            """
            df = pd.read_sql(query, conn)
        return df
    finally:
        conn.close()

def valid_email(email):
    return re.match(r"^[^@]+@[^@]+\.[^@]+$", email) is not None

def add_player(first_name, last_name, email, phone, skill_level):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO itm_players (first_name, last_name, email, phone, skill_level)
            VALUES (%s, %s, %s, %s, %s);
            """,
            (
                first_name.strip(),
                last_name.strip(),
                email.strip(),
                phone.strip(),
                skill_level.strip()
            )
        )
        conn.commit()
        cur.close()
        return True, "Player added successfully!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "That email already exists. Please use a different email."
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def update_player(player_id, first_name, last_name, email, phone, skill_level):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE itm_players
            SET first_name = %s,
                last_name = %s,
                email = %s,
                phone = %s,
                skill_level = %s
            WHERE id = %s;
            """,
            (
                first_name.strip(),
                last_name.strip(),
                email.strip(),
                phone.strip(),
                skill_level.strip(),
                player_id
            )
        )
        conn.commit()
        cur.close()
        return True, "Player updated successfully!"
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        return False, "That email already exists. Please use a different email."
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

def delete_player(player_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM itm_players WHERE id = %s;", (player_id,))
        conn.commit()
        cur.close()
        return True, "Player deleted successfully!"
    except psycopg2.Error as e:
        conn.rollback()
        return False, f"Database error: {e}"
    finally:
        conn.close()

# Session state for edit/delete actions
if "editing_player_id" not in st.session_state:
    st.session_state.editing_player_id = None

if "deleting_player_id" not in st.session_state:
    st.session_state.deleting_player_id = None

# -----------------------------
# Add Player Form
# -----------------------------
st.subheader("Add New Player")

with st.form("add_player_form"):
    first_name = st.text_input("First Name *")
    last_name = st.text_input("Last Name *")
    email = st.text_input("Email *")
    phone = st.text_input("Phone")
    skill_level = st.text_input("Skill Level *")
    submitted = st.form_submit_button("Add Player")

    if submitted:
        errors = []

        if not first_name.strip():
            errors.append("First name is required.")
        if not last_name.strip():
            errors.append("Last name is required.")
        if not email.strip():
            errors.append("Email is required.")
        elif not valid_email(email.strip()):
            errors.append("Enter a valid email address.")
        if not skill_level.strip():
            errors.append("Skill level is required.")

        if errors:
            for error in errors:
                st.error(error)
        else:
            success, message = add_player(first_name, last_name, email, phone, skill_level)
            if success:
                st.success(message)
            else:
                st.error(message)

st.markdown("---")

# -----------------------------
# Search Players
# -----------------------------
st.subheader("Current Players")
search = st.text_input("Search by first name, last name, or email")

try:
    df = load_players(search)

    if df.empty:
        st.info("No players found.")
    else:
        for _, row in df.iterrows():
            player_id = int(row["id"])

            with st.container():
                col1, col2, col3 = st.columns([6, 1, 1])

                with col1:
                    st.markdown(
                        f"""
                        **{row['first_name']} {row['last_name']}**  
                        Email: {row['email']}  
                        Phone: {row['phone'] if row['phone'] else 'N/A'}  
                        Skill Level: {row['skill_level']}
                        """
                    )

                with col2:
                    if st.button("Edit", key=f"edit_{player_id}"):
                        st.session_state.editing_player_id = player_id
                        st.session_state.deleting_player_id = None

                with col3:
                    if st.button("Delete", key=f"delete_{player_id}"):
                        st.session_state.deleting_player_id = player_id
                        st.session_state.editing_player_id = None

                # Edit form
                if st.session_state.editing_player_id == player_id:
                    st.markdown("##### Edit Player")

                    with st.form(f"edit_player_form_{player_id}"):
                        edit_first_name = st.text_input("First Name *", value=row["first_name"])
                        edit_last_name = st.text_input("Last Name *", value=row["last_name"])
                        edit_email = st.text_input("Email *", value=row["email"])
                        edit_phone = st.text_input(
                            "Phone",
                            value="" if pd.isna(row["phone"]) else str(row["phone"])
                        )
                        edit_skill_level = st.text_input("Skill Level *", value=row["skill_level"])

                        save_col, cancel_col = st.columns(2)
                        save_changes = save_col.form_submit_button("Save Changes")
                        cancel_edit = cancel_col.form_submit_button("Cancel")

                        if save_changes:
                            errors = []

                            if not edit_first_name.strip():
                                errors.append("First name is required.")
                            if not edit_last_name.strip():
                                errors.append("Last name is required.")
                            if not edit_email.strip():
                                errors.append("Email is required.")
                            elif not valid_email(edit_email.strip()):
                                errors.append("Enter a valid email address.")
                            if not edit_skill_level.strip():
                                errors.append("Skill level is required.")

                            if errors:
                                for error in errors:
                                    st.error(error)
                            else:
                                success, message = update_player(
                                    player_id,
                                    edit_first_name,
                                    edit_last_name,
                                    edit_email,
                                    edit_phone,
                                    edit_skill_level
                                )
                                if success:
                                    st.session_state.editing_player_id = None
                                    st.success(message)
                                    st.rerun()
                                else:
                                    st.error(message)

                        if cancel_edit:
                            st.session_state.editing_player_id = None
                            st.rerun()

                # Delete confirmation
                if st.session_state.deleting_player_id == player_id:
                    st.warning(
                        f"Are you sure you want to delete {row['first_name']} {row['last_name']}?"
                    )

                    confirm_col, cancel_col = st.columns(2)

                    if confirm_col.button("Yes, Delete", key=f"confirm_delete_{player_id}"):
                        success, message = delete_player(player_id)
                        if success:
                            st.session_state.deleting_player_id = None
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

                    if cancel_col.button("Cancel", key=f"cancel_delete_{player_id}"):
                        st.session_state.deleting_player_id = None
                        st.rerun()

                st.markdown("---")

except Exception as e:
    st.error(f"Error loading players: {e}")