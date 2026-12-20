"""Модуль заявок. Работает только с таблицей exchange_requests.
К профилям и навыкам обращается через их сервисы (интеграции И-2, И-3, И-4)."""
from .errors import ServiceError

# Допустимые переходы статусов (таблица 6 отчёта)
TRANSITIONS = {"new": {"accepted", "rejected", "cancelled"}, "accepted": {"completed"}}
ACTIVE = ("new", "accepted")


class RequestService:
    def __init__(self, storage, profiles, skills):
        self.db = storage
        self.profiles = profiles
        self.skills = skills

    def _get(self, request_id):
        row = self.db.query_one("SELECT * FROM exchange_requests WHERE request_id = ?", (request_id,))
        if row is None:
            raise ServiceError("INVALID_DATA", f"Заявка {request_id} не найдена")
        return row

    def _check_transition(self, request, new_status):
        if new_status not in TRANSITIONS.get(request["status"], set()):
            raise ServiceError("INVALID_STATUS",
                               f"Переход {request['status']} -> {new_status} не разрешён")

    def create_request(self, initiator_id, partner_id, offered_skill_id, wanted_skill_id, message=""):
        if initiator_id == partner_id:
            raise ServiceError("INVALID_DATA", "Нельзя создать заявку самому себе")
        self.profiles.ensure_active(initiator_id)                  # И-2
        self.profiles.ensure_active(partner_id)                    # И-2
        if not self.skills.has_skill(initiator_id, offered_skill_id, "offer"):   # И-3
            raise ServiceError("SKILL_NOT_FOUND",
                               f"У студента {initiator_id} нет навыка {offered_skill_id} с типом offer")
        if not self.skills.has_skill(partner_id, wanted_skill_id, "offer"):      # И-3
            raise ServiceError("SKILL_NOT_FOUND",
                               f"У студента {partner_id} нет навыка {wanted_skill_id} с типом offer")
        duplicate = self.db.query_one(
            """SELECT 1 FROM exchange_requests
               WHERE initiator_id = ? AND partner_id = ? AND offered_skill_id = ?
                 AND wanted_skill_id = ? AND status IN ('new', 'accepted')""",
            (initiator_id, partner_id, offered_skill_id, wanted_skill_id))
        if duplicate:
            raise ServiceError("DUPLICATE_REQUEST", "Активная заявка с такими данными уже существует")
        with self.db.transaction():
            cur = self.db.execute(
                """INSERT INTO exchange_requests
                   (initiator_id, partner_id, offered_skill_id, wanted_skill_id, message)
                   VALUES (?, ?, ?, ?, ?)""",
                (initiator_id, partner_id, offered_skill_id, wanted_skill_id, message))
        return self._get(cur.lastrowid)

    def _set_status(self, request_id, new_status):
        with self.db.transaction():
            self.db.execute("UPDATE exchange_requests SET status = ? WHERE request_id = ?",
                            (new_status, request_id))
        return self._get(request_id)

    def accept(self, request_id, profile_id):
        req = self._get(request_id)
        if profile_id != req["partner_id"]:
            raise ServiceError("INVALID_DATA", "Принять заявку может только партнёр")
        self._check_transition(req, "accepted")
        return self._set_status(request_id, "accepted")

    def reject(self, request_id, profile_id):
        req = self._get(request_id)
        if profile_id != req["partner_id"]:
            raise ServiceError("INVALID_DATA", "Отклонить заявку может только партнёр")
        self._check_transition(req, "rejected")
        return self._set_status(request_id, "rejected")

    def cancel(self, request_id, profile_id):
        req = self._get(request_id)
        if profile_id != req["initiator_id"]:
            raise ServiceError("INVALID_DATA", "Отменить заявку может только инициатор")
        self._check_transition(req, "cancelled")
        return self._set_status(request_id, "cancelled")

    def complete(self, request_id, profile_id):
        """Каждый участник подтверждает обмен; после второго подтверждения
        заявка завершается и счётчики обменов обновляются (И-4) в одной транзакции."""
        req = self._get(request_id)
        if req["status"] != "accepted":
            raise ServiceError("INVALID_STATUS", f"Подтвердить можно только принятую заявку, сейчас: {req['status']}")
        if profile_id == req["initiator_id"]:
            column = "initiator_confirmed"
        elif profile_id == req["partner_id"]:
            column = "partner_confirmed"
        else:
            raise ServiceError("INVALID_DATA", "Подтверждать обмен могут только его участники")
        with self.db.transaction():
            self.db.execute(f"UPDATE exchange_requests SET {column} = 1 WHERE request_id = ?", (request_id,))
            req = self._get(request_id)
            if req["initiator_confirmed"] and req["partner_confirmed"]:
                self.db.execute("UPDATE exchange_requests SET status = 'completed' WHERE request_id = ?",
                                (request_id,))
                self.profiles.increment_exchanges(req["initiator_id"])   # И-4
                self.profiles.increment_exchanges(req["partner_id"])     # И-4
        return self._get(request_id)

    def history(self, profile_id):
        self.profiles.get(profile_id)
        return self.db.query_all(
            """SELECT * FROM exchange_requests
               WHERE initiator_id = ? OR partner_id = ? ORDER BY request_id DESC""",
            (profile_id, profile_id))
