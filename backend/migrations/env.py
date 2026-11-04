from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import Settings


def migration_url() -> str:
    url = Settings().migration_database_url
    if not url:
        raise RuntimeError("Configure MIGRATION_DATABASE_URL before running migrations.")
    return url


if context.is_offline_mode():
    context.configure(url=migration_url(), literal_binds=True, transactional_ddl=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(migration_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, transactional_ddl=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
