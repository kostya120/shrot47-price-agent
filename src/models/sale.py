"""Sale model."""

from sqlalchemy import String, Integer, DateTime, ForeignKey, Date
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, date
from ..core.database import Base


class Sale(Base):
    """Confirmed historical sales from «Шрот 47»."""

    __tablename__ = "sales"

    sale_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(Integer, ForeignKey("requests.request_id"), nullable=True)
    request_part_id: Mapped[int] = mapped_column(Integer, ForeignKey("request_parts.request_part_id"), nullable=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.customer_id"), nullable=True)
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True, index=True)
    part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True, index=True)
    final_price_kzt: Mapped[int] = mapped_column(Integer, nullable=False)
    sale_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payment_method: Mapped[str] = mapped_column(String(20), nullable=True)  # CASH, CARD, TRANSFER
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Sale {self.sale_id}>"
