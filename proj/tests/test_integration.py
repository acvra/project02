"""Интеграционные тесты методом «чёрного ящика».
Тесты 1-5 соответствуют тестовым случаям 1-5 из таблиц 9-13 отчёта."""
from skillshare.api import call
from helpers import insert_request, count_requests

PARAMS = {"initiator_id": 12, "partner_id": 15, "offered_skill_id": 3, "wanted_skill_id": 7}


def create(**changes):
    return call({"operation": "requests.create", "params": {**PARAMS, **changes}})


# ---------- Тестовый случай 1
def test_tc1_create_request_ok(db):
    resp = create()
    assert resp["status"] == "ok"
    assert resp["data"]["status"] == "new"
    assert resp["data"]["request_id"] > 0
    assert resp["data"]["initiator_confirmed"] == 0 and resp["data"]["partner_confirmed"] == 0
    assert count_requests(db) == 1


# ---------- Тестовый случай 2
def test_tc2_create_request_partner_not_found(db):
    resp = create(partner_id=999)
    assert resp["status"] == "error"
    assert resp["code"] == "PROFILE_NOT_FOUND"
    assert count_requests(db) == 0


# ---------- Тестовый случай 3
def test_tc3_create_request_skill_not_found(db):
    resp = create(offered_skill_id=5)
    assert resp["status"] == "error"
    assert resp["code"] == "SKILL_NOT_FOUND"
    assert count_requests(db) == 0


# ---------- Тестовый случай 4
def test_tc4_accept_request(db):
    insert_request(db, "new")
    resp = call({"operation": "requests.accept", "params": {"request_id": 41, "profile_id": 15}})
    assert resp["status"] == "ok"
    assert resp["data"]["status"] == "accepted"
    again = call({"operation": "requests.accept", "params": {"request_id": 41, "profile_id": 15}})
    assert again["status"] == "error"
    assert again["code"] == "INVALID_STATUS"
    assert db.query_one("SELECT status FROM exchange_requests WHERE request_id = 41")["status"] == "accepted"


# ---------- Тестовый случай 5
def test_tc5_complete_exchange_updates_counters(db):
    insert_request(db, "accepted")
    first = call({"operation": "requests.complete", "params": {"request_id": 41, "profile_id": 12}})
    assert first["status"] == "ok" and first["data"]["status"] == "accepted"
    second = call({"operation": "requests.complete", "params": {"request_id": 41, "profile_id": 15}})
    assert second["data"]["status"] == "completed"
    for pid in (12, 15):
        profile = call({"operation": "profiles.get", "params": {"profile_id": pid}})
        assert profile["data"]["exchanges_count"] == 1


# ---------- Дополнительные проверки критериев К-1 ... К-7
def test_blocked_profile_cannot_get_request(db):
    call({"operation": "profiles.block", "params": {"profile_id": 15}})
    resp = create()
    assert resp["code"] == "PROFILE_BLOCKED"


def test_duplicate_request_rejected(db):
    assert create()["status"] == "ok"
    assert create()["code"] == "DUPLICATE_REQUEST"


def test_reject_and_cancel_flow(db):
    rid = create()["data"]["request_id"]
    resp = call({"operation": "requests.reject", "params": {"request_id": rid, "profile_id": 15}})
    assert resp["data"]["status"] == "rejected"
    bad = call({"operation": "requests.accept", "params": {"request_id": rid, "profile_id": 15}})
    assert bad["code"] == "INVALID_STATUS"                       # К-5


def test_only_partner_can_accept(db):
    insert_request(db, "new")
    resp = call({"operation": "requests.accept", "params": {"request_id": 41, "profile_id": 12}})
    assert resp["status"] == "error"


def test_every_response_has_status_and_error_has_code(db):      # К-4
    for req in ({"operation": "nope"}, {"x": 1}, {"operation": "profiles.get", "params": {}},
                {"operation": "profiles.get", "params": {"profile_id": 12}}):
        resp = call(req)
        assert resp["status"] in ("ok", "error")
        if resp["status"] == "error":
            assert "code" in resp and "message" in resp


def test_foreign_keys_are_consistent(db):                        # К-3
    create()
    assert db.query_all("PRAGMA foreign_key_check") == []


def test_failed_write_rolls_back(db):                            # К-7
    from skillshare import api
    insert_request(db, "accepted")
    call({"operation": "requests.complete", "params": {"request_id": 41, "profile_id": 12}})

    def broken(_):                                               # имитируем сбой при обновлении счётчика
        raise RuntimeError("сбой")
    api._services["profiles"].increment_exchanges = broken
    try:
        call({"operation": "requests.complete", "params": {"request_id": 41, "profile_id": 15}})
    except RuntimeError:
        pass
    row = db.query_one("SELECT status, partner_confirmed FROM exchange_requests WHERE request_id = 41")
    assert row == {"status": "accepted", "partner_confirmed": 0}  # транзакция откатилась целиком
