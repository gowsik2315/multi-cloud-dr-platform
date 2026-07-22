from sqlalchemy import Column, Integer, String, Boolean
from app.db.session import Base


class Policy(Base):
    __tablename__ = "policies"

    id = Column(Integer, primary_key=True, index=True)
    application_name = Column(String(100), nullable=False)
    primary_region = Column(String(50), nullable=False)
    secondary_region = Column(String(50), nullable=False)
    rpo_minutes = Column(Integer, nullable=False)
    rto_minutes = Column(Integer, nullable=False)
    failure_threshold = Column(Integer, nullable=False)
    evaluation_window_minutes = Column(Integer, nullable=False)
    active = Column(Boolean, default=True, nullable=False)