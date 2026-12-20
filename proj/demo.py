"""Демонстрация основного сценария (BPMN-модель из приложения 2): python demo.py"""
import json
import os
from skillshare.api import configure, call

DB = "demo.db"
if os.path.exists(DB):
    os.remove(DB)
configure(DB)


def show(title, request):
    resp = call(request)
    print(f"\n>>> {title}\n{json.dumps(resp, ensure_ascii=False, indent=2)}")
    return resp


a = show("Регистрация инициатора", {"operation": "profiles.register", "params": {"full_name": "Иванов Иван", "group": "1041/9"}})["data"]
b = show("Регистрация партнёра", {"operation": "profiles.register", "params": {"full_name": "Петров Пётр", "group": "1041/9"}})["data"]
py = show("Навык Python в справочник", {"operation": "skills.add_to_dictionary", "params": {"name": "Python", "category": "Программирование"}})["data"]
en = show("Навык Английский в справочник", {"operation": "skills.add_to_dictionary", "params": {"name": "Английский язык", "category": "Языки"}})["data"]
show("Иванов может научить Python", {"operation": "skills.add_skill", "params": {"profile_id": a["profile_id"], "skill_id": py["skill_id"], "kind": "offer", "level": 3}})
show("Петров может научить английскому", {"operation": "skills.add_skill", "params": {"profile_id": b["profile_id"], "skill_id": en["skill_id"], "kind": "offer", "level": 2}})
show("Поиск тех, кто учит английскому", {"operation": "skills.find_by_skill", "params": {"skill_id": en["skill_id"]}})
req = show("Заявка на обмен", {"operation": "requests.create", "params": {"initiator_id": a["profile_id"], "partner_id": b["profile_id"], "offered_skill_id": py["skill_id"], "wanted_skill_id": en["skill_id"], "message": "Давай обменяемся"}})["data"]
rid = req["request_id"]
show("Партнёр принимает", {"operation": "requests.accept", "params": {"request_id": rid, "profile_id": b["profile_id"]}})
show("Инициатор подтверждает обмен", {"operation": "requests.complete", "params": {"request_id": rid, "profile_id": a["profile_id"]}})
show("Партнёр подтверждает обмен", {"operation": "requests.complete", "params": {"request_id": rid, "profile_id": b["profile_id"]}})
show("Профиль инициатора после обмена", {"operation": "profiles.get", "params": {"profile_id": a["profile_id"]}})
show("Ошибка: повторное принятие", {"operation": "requests.accept", "params": {"request_id": rid, "profile_id": b["profile_id"]}})
