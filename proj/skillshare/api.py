"""Единая точка входа call(): принимает запрос-словарь (JSON), возвращает ответ-словарь (JSON).
Формат — как в разделе 3.2 отчёта."""
from .errors import ServiceError
from .storage import SqliteStorage
from .profiles import ProfileService
from .skills import SkillService
from .requests_service import RequestService

_services = {}


def configure(db_path="skillshare.db"):
    """Создаёт слой хранения и три модуля. Вызывается один раз при запуске."""
    old = _services.get("storage")
    if old:
        old.close()
    storage = SqliteStorage(db_path)
    storage.init_schema()
    profiles = ProfileService(storage)
    skills = SkillService(storage, profiles)
    requests_ = RequestService(storage, profiles, skills)
    _services.update(storage=storage, profiles=profiles, skills=skills, requests=requests_)


def _require(params, *names):
    missing = [n for n in names if n not in params]
    if missing:
        raise ServiceError("INVALID_DATA", "Не хватает параметров: " + ", ".join(missing))
    return [params[n] for n in names]


def _handlers():
    p, s, r = _services["profiles"], _services["skills"], _services["requests"]
    return {
        "profiles.register": lambda a: p.register(*_require(a, "full_name", "group"),
                                                  a.get("about", ""), a.get("contacts", "")),
        "profiles.get": lambda a: p.get(*_require(a, "profile_id")),
        "profiles.update": lambda a: p.update(a["profile_id"], **{k: v for k, v in a.items() if k != "profile_id"}),
        "profiles.block": lambda a: p.block(*_require(a, "profile_id")),
        "profiles.increment_exchanges": lambda a: {"exchanges_count": p.increment_exchanges(*_require(a, "profile_id"))},
        "skills.add_to_dictionary": lambda a: s.add_to_dictionary(*_require(a, "name"), a.get("category", "")),
        "skills.add_skill": lambda a: s.add_skill(*_require(a, "profile_id", "skill_id", "kind"), a.get("level", 1)),
        "skills.remove_skill": lambda a: s.remove_skill(*_require(a, "id")),
        "skills.has_skill": lambda a: {"has_skill": s.has_skill(*_require(a, "profile_id", "skill_id"), a.get("kind", "offer"))},
        "skills.find_by_skill": lambda a: s.find_by_skill(*_require(a, "skill_id")),
        "requests.create": lambda a: r.create_request(
            *_require(a, "initiator_id", "partner_id", "offered_skill_id", "wanted_skill_id"), a.get("message", "")),
        "requests.accept": lambda a: r.accept(*_require(a, "request_id", "profile_id")),
        "requests.reject": lambda a: r.reject(*_require(a, "request_id", "profile_id")),
        "requests.cancel": lambda a: r.cancel(*_require(a, "request_id", "profile_id")),
        "requests.complete": lambda a: r.complete(*_require(a, "request_id", "profile_id")),
        "requests.history": lambda a: r.history(*_require(a, "profile_id")),
    }


def call(request):
    """Любой ответ содержит status; при ошибке - ещё code и message."""
    try:
        if not isinstance(request, dict) or "operation" not in request:
            raise ServiceError("INVALID_DATA", "Запрос должен содержать поле operation")
        handler = _handlers().get(request["operation"])
        if handler is None:
            raise ServiceError("INVALID_DATA", f"Неизвестная операция {request['operation']}")
        params = request.get("params", {})
        if not isinstance(params, dict):
            raise ServiceError("INVALID_DATA", "params должен быть объектом")
        return {"status": "ok", "data": handler(params)}
    except ServiceError as err:
        return {"status": "error", "code": err.code, "message": err.message}
