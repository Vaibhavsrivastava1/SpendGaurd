
from database import Base, engine

# Import every model so SQLAlchemy registers its table metadata.
from models import (
    Employee,
    Claim,
    ClaimLine,
    Flag,
    Resolution,
    User,
    AuditLog
)

print("Creating database tables...")

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
