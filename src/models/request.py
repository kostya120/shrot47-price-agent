"""Request and request_part models."""

from sqlalchemy import String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Request(Base):
    """Customer requests for part search/evaluation."""

    __tablename__ = "requests"

    request_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.customer_id"), nullable=True)
    conversation_id: Mapped[str] = mapped_column(String(100), ForeignKey("conversations.conversation_id"), nullable=True)
    call_id: Mapped[str] = mapped_column(String(100), ForeignKey("calls.call_id"), nullable=True)
    request_type: Mapped[str] = mapped_column(String(30), nullable=False)  # SEARCH, EVALUATE, BUY
    status: Mapped[str] = mapped_column(String(30), default="UNKNOWN")  # SOLD, RESERVED, AVAILABLE, NOT_AVAILABLE, PRICE_ONLY, CUSTOMER_DECLINED, NO_REPLY, UNKNOWN
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Request {self.request_id}>"


class RequestPart(Base):
    """Individual parts within a request."""

    __tablename__ = "request_parts"

    request_part_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(Integer, ForeignKey("requests.request_id"), nullable=False)
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True)
    part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    condition: Mapped[str] = mapped_column(String(20), default="UNKNOWN")  # GOOD, DEFECT, EXCELLENT, UNKNOWN
    completeness: Mapped[str] = mapped_column(String(20), default="UNKNOWN")  # BARE, COMPLETE, STANDARD, UNKNOWN
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<RequestPart {self.request_part_id}>"
