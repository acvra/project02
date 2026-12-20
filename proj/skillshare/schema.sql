-- Схема базы данных skillshare.db (SQLite).
-- Каждый модуль работает только со своими таблицами.

-- Модуль профилей
CREATE TABLE IF NOT EXISTS profiles (
    profile_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name       TEXT    NOT NULL,
    "group"         TEXT    NOT NULL,
    about           TEXT    NOT NULL DEFAULT '',
    contacts        TEXT    NOT NULL DEFAULT '',
    exchanges_count INTEGER NOT NULL DEFAULT 0,
    is_blocked      INTEGER NOT NULL DEFAULT 0
);

-- Модуль навыков: справочник навыков
CREATE TABLE IF NOT EXISTS skills (
    skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT ''
);

-- Модуль навыков: связь «студент - навык»
CREATE TABLE IF NOT EXISTS student_skills (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL REFERENCES profiles(profile_id),
    skill_id   INTEGER NOT NULL REFERENCES skills(skill_id),
    kind       TEXT    NOT NULL CHECK (kind IN ('offer', 'want')),
    level      INTEGER NOT NULL DEFAULT 1 CHECK (level BETWEEN 1 AND 3),
    UNIQUE (profile_id, skill_id, kind)
);

-- Модуль заявок
CREATE TABLE IF NOT EXISTS exchange_requests (
    request_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    initiator_id        INTEGER NOT NULL REFERENCES profiles(profile_id),
    partner_id          INTEGER NOT NULL REFERENCES profiles(profile_id),
    offered_skill_id    INTEGER NOT NULL REFERENCES skills(skill_id),
    wanted_skill_id     INTEGER NOT NULL REFERENCES skills(skill_id),
    status              TEXT NOT NULL DEFAULT 'new'
        CHECK (status IN ('new', 'accepted', 'rejected', 'cancelled', 'completed')),
    initiator_confirmed INTEGER NOT NULL DEFAULT 0,
    partner_confirmed   INTEGER NOT NULL DEFAULT 0,
    message             TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
