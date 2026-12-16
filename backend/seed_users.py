
from sqlalchemy import select

from database import SessionLocal
from models import User
from auth import hash_password


demo_users = [
    {
        "username": "user",
        "password": "user123",
        "role": "USER"
    },
    {
        "username": "approver",
        "password": "approver123",
        "role": "APPROVER"
    }
]

db = SessionLocal()

try:
    for item in demo_users:
        existing_user = db.scalar(
            select(User).where(User.username == item["username"])
        )

        if existing_user:
            print(f"{item['username']} already exists")
            continue

        user = User(
            username=item["username"],
            password_hash=hash_password(item["password"]),
            role=item["role"]
        )

        db.add(user)

    db.commit()
    print("Demo users seeded successfully")

except Exception:
    db.rollback()
    raise

finally:
    db.close()
