"""Модуль навыков. Работает только с таблицами skills и student_skills.
К профилям обращается через ProfileService (интеграция И-1)."""
import sqlite3
from .errors import ServiceError

KINDS = ("offer", "want")


class SkillService:
    def __init__(self, storage, profiles):
        self.db = storage
        self.profiles = profiles

    def add_to_dictionary(self, name, category=""):
        if not name:
            raise ServiceError("INVALID_DATA", "Нужно название навыка")
        try:
            with self.db.transaction():
                cur = self.db.execute("INSERT INTO skills (name, category) VALUES (?, ?)", (name, category))
        except sqlite3.IntegrityError:
            raise ServiceError("INVALID_DATA", f"Навык «{name}» уже есть в справочнике")
        return {"skill_id": cur.lastrowid, "name": name, "category": category}

    def add_skill(self, profile_id, skill_id, kind, level=1):
        self.profiles.ensure_active(profile_id)                    # И-1
        if kind not in KINDS:
            raise ServiceError("INVALID_DATA", "kind должен быть offer или want")
        if self.db.query_one("SELECT 1 FROM skills WHERE skill_id = ?", (skill_id,)) is None:
            raise ServiceError("SKILL_NOT_FOUND", f"Навыка {skill_id} нет в справочнике")
        try:
            with self.db.transaction():
                cur = self.db.execute(
                    "INSERT INTO student_skills (profile_id, skill_id, kind, level) VALUES (?, ?, ?, ?)",
                    (profile_id, skill_id, kind, level))
        except sqlite3.IntegrityError:
            raise ServiceError("INVALID_DATA", "Такой навык у студента уже добавлен или уровень вне 1..3")
        return {"id": cur.lastrowid, "profile_id": profile_id, "skill_id": skill_id, "kind": kind, "level": level}

    def remove_skill(self, record_id):
        with self.db.transaction():
            cur = self.db.execute("DELETE FROM student_skills WHERE id = ?", (record_id,))
        if cur.rowcount == 0:
            raise ServiceError("SKILL_NOT_FOUND", f"Запись {record_id} не найдена")
        return {"deleted": record_id}

    def has_skill(self, profile_id, skill_id, kind="offer"):
        """Интеграционная операция И-3."""
        row = self.db.query_one(
            "SELECT 1 FROM student_skills WHERE profile_id = ? AND skill_id = ? AND kind = ?",
            (profile_id, skill_id, kind))
        return row is not None

    def find_by_skill(self, skill_id):
        return self.db.query_all(
            """SELECT p.profile_id, p.full_name, p."group", ss.level
               FROM student_skills ss JOIN profiles p ON p.profile_id = ss.profile_id
               WHERE ss.skill_id = ? AND ss.kind = 'offer' AND p.is_blocked = 0
               ORDER BY ss.level DESC""", (skill_id,))

    def get_offers(self, profile_id):
        return self.db.query_all(
            "SELECT skill_id, level FROM student_skills WHERE profile_id = ? AND kind = 'offer'",
            (profile_id,))
