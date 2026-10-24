"""Listing and listing_snapshot models."""

from sqlalchemy import String, Integer, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Listing(Base):
    """Deduplicated external market listings."""

    __tablename__ = "listings"

    listing_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("sources.source_id"), nullable=False)
    platform_listing_id: Mapped[str] = mapped_column(String(100), nullable=True, index=True)
    url: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    seller_phone_hash: Mapped[str] = mapped_column(String(64), nullable=True, index=True)
    description_hash: Mapped[str] = mapped_column(String(64), nullable=True, index=True)
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.vehicle_id"), nullable=True)
    part_id: Mapped[int] = mapped_column(Integer, ForeignKey("parts.part_id"), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Listing {self.listing_id}>"


class ListingSnapshot(Base):
    """Historical price snapshots for each listing."""

    __tablename__ = "listing_snapshots"

    snapshot_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    listing_id: Mapped[int] = mapped_column(Integer, ForeignKey("listings.listing_id"), nullable=False, index=True)
    raw_price: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)
    price_kzt: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    seller_city: Mapped[str] = mapped_column(String(100), nullable=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<ListingSnapshot {self.snapshot_id}>"
