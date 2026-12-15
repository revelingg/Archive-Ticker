from alembic import context
from app.core.database import engine
from app.models.tables import metadata


def migrate(connection):
    context.configure(
        connection=connection,
        url="postgresql+psycopg://",
        target_metadata=metadata,
        literal_binds=connection is None,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    migrate(None)
elif "connection" in context.config.attributes:
    migrate(context.config.attributes["connection"])
else:
    with engine().connect() as connection:
        migrate(connection)
