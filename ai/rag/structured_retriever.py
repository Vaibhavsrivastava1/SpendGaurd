
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models.policy_chunk import PolicyChunk


def get_per_diem(grade: str, city_tier: str) -> dict | None:
    db = SessionLocal()

    try:
        statement = select(PolicyChunk).where(
            PolicyChunk.metadata_json["document"].astext
            == "per_diem_table.csv",
            PolicyChunk.metadata_json["grade"].astext == grade,
            PolicyChunk.metadata_json["city_tier"].astext == city_tier,
        )

        record = db.execute(statement).scalar_one_or_none()

        if record is None:
            return None

        return {
            "grade": record.metadata_json["grade"],
            "city_tier": record.metadata_json["city_tier"],
            "meal_limit_inr": float(
                record.metadata_json["meal_limit_inr"]
            ),
            "hotel_limit_inr": float(
                record.metadata_json["hotel_limit_inr"]
            ),
            "source": record.metadata_json["document"],
            "record_id": record.metadata_json["record_id"],
        }

    finally:
        db.close()

def get_approval_authority(amount_inr: float) -> dict | None:
    if amount_inr < 0:
        raise ValueError("Expense amount cannot be negative")

    db = SessionLocal()

    try:
        statement = select(PolicyChunk).where(
            PolicyChunk.metadata_json["document"].astext
            == "approval_matrix.csv",
            PolicyChunk.metadata_json["minimum_amount_inr"].astext.cast(
                __import__("sqlalchemy").Float
            ) <= amount_inr,
            PolicyChunk.metadata_json["maximum_amount_inr"].astext.cast(
                __import__("sqlalchemy").Float
            ) >= amount_inr,
        )

        record = db.execute(statement).scalar_one_or_none()

        if record is None:
            return None

        metadata = record.metadata_json

        return {
            "minimum_amount_inr": float(metadata["minimum_amount_inr"]),
            "maximum_amount_inr": float(metadata["maximum_amount_inr"]),
            "approver_role": metadata["approver_role"],
            "approval_authority": metadata["approval_authority"],
            "additional_requirement": metadata["additional_requirement"],
            "source": metadata["document"],
            "record_id": metadata["record_id"],
        }

    finally:
        db.close()



if __name__ == "__main__":
    print("Per diem:")
    print(get_per_diem("G3", "TIER_2"))

    print("\nApproval authority:")
    print(get_approval_authority(30000))
