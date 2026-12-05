import sqlite3,pytest
from backend.core.portfolio_retrieval import Index

def test_atomic_rollback(tmp_path):
    db=Index(tmp_path/'atomic.db')
    try:
        db.put_document('a','doc',['original loan'])
        db.db.execute("CREATE TRIGGER reject_bad BEFORE INSERT ON passages WHEN NEW.text='bad' BEGIN SELECT RAISE(ABORT,'test failure'); END")
        with pytest.raises(sqlite3.IntegrityError): db.put_document('a','doc',['new loan','bad'])
        assert [h[3] for h in db.search('a','loan')]==['original loan']
        assert not db.search('b','loan')
    finally: db.close()
