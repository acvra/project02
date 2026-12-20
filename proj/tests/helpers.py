"""Подготовка тестовой базы (данные из пункта 4.2.2 отчёта)."""
from skillshare import api


def make_db(path):
    api.configure(str(path))
    db = api._services["storage"]
    with db.transaction():
        db.execute('INSERT INTO profiles (profile_id, full_name, "group") VALUES (12, "Иванов Иван", "1041/9")')
        db.execute('INSERT INTO profiles (profile_id, full_name, "group") VALUES (15, "Петров Пётр", "1041/9")')
        db.execute('INSERT INTO skills (skill_id, name) VALUES (3, "Python")')
        db.execute('INSERT INTO skills (skill_id, name) VALUES (5, "Figma")')
        db.execute('INSERT INTO skills (skill_id, name) VALUES (7, "Английский язык")')
        db.execute("INSERT INTO student_skills (profile_id, skill_id, kind, level) VALUES (12, 3, 'offer', 2)")
        db.execute("INSERT INTO student_skills (profile_id, skill_id, kind, level) VALUES (15, 7, 'offer', 2)")
    return db


def insert_request(db, status="new", request_id=41):
    """Предусловие тестов 4 и 5: готовая заявка 41 от студента 12 к студенту 15."""
    with db.transaction():
        db.execute(
            """INSERT INTO exchange_requests
               (request_id, initiator_id, partner_id, offered_skill_id, wanted_skill_id, status)
               VALUES (?, 12, 15, 3, 7, ?)""", (request_id, status))


def count_requests(db):
    return db.query_one("SELECT COUNT(*) AS n FROM exchange_requests")["n"]
