from database.database import get_connection

def get_or_create_user(name="Usuario"):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT id FROM users WHERE name = ?", (name,))
    user = cursor.fetchone()

    if user:
        user_id = user[0]
    else:
        cursor.execute("INSERT INTO users (name) VALUES (?)", (name,))
        user_id = cursor.lastrowid

    connection.commit()
    connection.close()
    return user_id

def save_message(user_id, role, message):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO conversations (user_id, role, message) VALUES (?, ?, ?)",
        (user_id, role, message),
    )
    connection.commit()
    connection.close()

def get_history(user_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT role, message FROM conversations WHERE user_id = ? ORDER BY id ASC",
        (user_id,),
    )
    rows = cursor.fetchall()
    connection.close()

    return [{"role": role, "content": message} for role, message in rows]

def add_medication(name, dose, schedule_time):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "INSERT INTO medications (name, dose, schedule_time, last_notified_date) VALUES (?, ?, ?, '')",
        (name.strip(), dose.strip(), schedule_time.strip()),
    )
    med_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return {
        "id": med_id,
        "name": name.strip(),
        "dose": dose.strip(),
        "schedule_time": schedule_time.strip(),
    }

def get_medications():
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT id, name, dose, schedule_time FROM medications ORDER BY schedule_time ASC"
    )
    rows = cursor.fetchall()
    connection.close()
    return [
        {"id": r[0], "name": r[1], "dose": r[2], "schedule_time": r[3]}
        for r in rows
    ]

def delete_medication(med_id):
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM medications WHERE id = ?", (med_id,))
    connection.commit()
    connection.close()

def check_due_medications(current_date, current_hhmm):
    """Devuelve los medicamentos programados para HH:MM que aún no se han notificado hoy."""
    connection = get_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, name, dose, schedule_time
        FROM medications
        WHERE schedule_time = ? AND last_notified_date != ?
    """, (current_hhmm, current_date))
    rows = cursor.fetchall()

    due = []
    for row in rows:
        cursor.execute(
            "UPDATE medications SET last_notified_date = ? WHERE id = ?",
            (current_date, row[0]),
        )
        due.append({
            "id": row[0],
            "name": row[1],
            "dose": row[2],
            "schedule_time": row[3],
        })

    connection.commit()
    connection.close()
    return due