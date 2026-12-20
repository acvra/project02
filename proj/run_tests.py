"""Запуск тестов без pytest: python run_tests.py
(с pytest достаточно команды: pytest)"""
import inspect, sys, tempfile, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "tests"))
import test_integration as t
from helpers import make_db

failed = 0
tests = [(n, f) for n, f in inspect.getmembers(t, inspect.isfunction) if n.startswith("test_")]
for name, func in tests:
    with tempfile.TemporaryDirectory() as tmp:
        db = make_db(Path(tmp) / "skillshare_test.db")
        try:
            func(db)
            print("OK  ", name)
        except Exception:
            failed += 1
            print("FAIL", name)
            traceback.print_exc()
        finally:
            db.close()
print(f"\nВсего: {len(tests)}, провалено: {failed}")
sys.exit(1 if failed else 0)
