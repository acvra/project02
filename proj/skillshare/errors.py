"""Единый тип ошибки: код из таблицы 7 отчёта + понятное сообщение."""


class ServiceError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message
