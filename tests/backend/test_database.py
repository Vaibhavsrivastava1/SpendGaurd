
from sqlalchemy import text


def test_database_connection(db_session):
    result = db_session.execute(text("SELECT 1")).scalar()
    assert result == 1

def test_all_model_tables_created(db_session):
    result = db_session.execute(
        text("""
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_type = 'BASE TABLE'
        """)
    ).scalar()

    assert result >= 10
