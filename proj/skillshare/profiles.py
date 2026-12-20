"""Модуль профилей. Работает только с таблицей profiles."""
from .errors import ServiceError


class ProfileService:
    def __init__(self, storage):
        self.db = storage

    def register(self, full_name, group, about="", contacts=""):
        if not full_name or not group:
            raise ServiceError("INVALID_DATA", "Нужны full_name и group")
        with self.db.transaction():
            cur = self.db.execute(
                'INSERT INTO profiles (full_name, "group", about, contacts) VALUES (?, ?, ?, ?)',
                (full_name, group, about, contacts))
        return self.get(cur.lastrowid)

    def get(self, profile_id):
        row = self.db.query_one("SELECT * FROM profiles WHERE profile_id = ?", (profile_id,))
        if row is None:
            raise ServiceError("PROFILE_NOT_FOUND", f"Профиль {profile_id} не найден")
        row["is_blocked"] = bool(row["is_blocked"])
        return row

    def ensure_active(self, profile_id):
        """Интеграционная проверка И-1 / И-2: профиль есть и не заблокирован."""
        profile = self.get(profile_id)
        if profile["is_blocked"]:
            raise ServiceError("PROFILE_BLOCKED", f"Профиль {profile_id} заблокирован")
        return profile

    def update(self, profile_id, **fields):
        allowed = {"full_name", "group", "about", "contacts"}
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            raise ServiceError("INVALID_DATA", "Нет полей для обновления")
        self.get(profile_id)
        sets = ", ".join(f'"{k}" = ?' for k in fields)          # имена колонок из белого списка
        with self.db.transaction():
            self.db.execute(f"UPDATE profiles SET {sets} WHERE profile_id = ?",
                            (*fields.values(), profile_id))
        return self.get(profile_id)

    def block(self, profile_id):
        self.get(profile_id)
        with self.db.transaction():
            self.db.execute("UPDATE profiles SET is_blocked = 1 WHERE profile_id = ?", (profile_id,))
        return self.get(profile_id)

    def increment_exchanges(self, profile_id):
        """Интеграционная операция И-4: +1 к счётчику завершённых обменов."""
        self.get(profile_id)
        with self.db.transaction():
            self.db.execute(
                "UPDATE profiles SET exchanges_count = exchanges_count + 1 WHERE profile_id = ?",
                (profile_id,))
        return self.get(profile_id)["exchanges_count"]
