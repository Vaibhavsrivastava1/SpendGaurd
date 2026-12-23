
from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from pgvector.sqlalchemy import Vector

from backend.database import Base


class PolicyChunk(Base):
    __tablename__ = "policy_chunks"

    id = Column(Integer, primary_key=True, index=True)

    chunk_id = Column(String(255), unique=True, nullable=False)

    content = Column(Text, nullable=False)

    embedding = Column(Vector(384), nullable=False)

    metadata_json = Column(JSONB, nullable=False, default=dict)
