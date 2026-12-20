"""Простое консольное меню: python cli.py"""
from skillshare.api import configure, call


def ask_int(text):
    while True:
        try:
            return int(input(text))
        except ValueError:
            print("Нужно целое число")


def show(resp):
    if resp["status"] == "ok":
        print("OK:", resp["data"])
    else:
        print(f"Ошибка {resp['code']}: {resp['message']}")


def menu():
    configure("skillshare.db")
    actions = {
        "1": ("Зарегистрировать профиль", lambda: call({"operation": "profiles.register", "params": {
            "full_name": input("ФИО: "), "group": input("Группа: ")}})),
        "2": ("Добавить навык в справочник", lambda: call({"operation": "skills.add_to_dictionary", "params": {
            "name": input("Название: "), "category": input("Категория: ")}})),
        "3": ("Добавить навык студенту", lambda: call({"operation": "skills.add_skill", "params": {
            "profile_id": ask_int("ID студента: "), "skill_id": ask_int("ID навыка: "),
            "kind": input("Тип (offer - могу научить, want - хочу изучить): ")}})),
        "4": ("Найти студентов по навыку", lambda: call({"operation": "skills.find_by_skill", "params": {
            "skill_id": ask_int("ID навыка: ")}})),
        "5": ("Создать заявку на обмен", lambda: call({"operation": "requests.create", "params": {
            "initiator_id": ask_int("Ваш ID: "), "partner_id": ask_int("ID партнёра: "),
            "offered_skill_id": ask_int("ID вашего навыка: "), "wanted_skill_id": ask_int("ID желаемого навыка: ")}})),
        "6": ("Принять заявку", lambda: call({"operation": "requests.accept", "params": {
            "request_id": ask_int("ID заявки: "), "profile_id": ask_int("Ваш ID: ")}})),
        "7": ("Отклонить заявку", lambda: call({"operation": "requests.reject", "params": {
            "request_id": ask_int("ID заявки: "), "profile_id": ask_int("Ваш ID: ")}})),
        "8": ("Подтвердить завершение обмена", lambda: call({"operation": "requests.complete", "params": {
            "request_id": ask_int("ID заявки: "), "profile_id": ask_int("Ваш ID: ")}})),
        "9": ("История заявок студента", lambda: call({"operation": "requests.history", "params": {
            "profile_id": ask_int("ID студента: ")}})),
    }
    while True:
        print("\n=== Обмен навыками ===")
        for key, (title, _) in actions.items():
            print(f"{key}. {title}")
        print("0. Выход")
        choice = input("Выбор: ").strip()
        if choice == "0":
            break
        if choice in actions:
            show(actions[choice][1]())


if __name__ == "__main__":
    menu()
