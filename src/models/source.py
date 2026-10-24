"""Source and search_query models."""

from sqlalchemy import String, Integer, DateTime, Float, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Source(Base):
    """Registry of data sources."""

    __tablename__ = "sources"

    source_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    base_url: Mapped[str] = mapped_column(String(255), nullable=True)
    search_method: Mapped[str] = mapped_column(String(30), nullable=False)  # SCRAPE, API, MANUAL_IMPORT
    rate_limit_per_hour: Mapped[int] = mapped_column(Integer, nullable=True)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.90)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")  # ACTIVE, DISABLED, RATE_LIMITED
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Source {self.source_name}>"


class SearchQuery(Base):
    """Search query log for external sources."""

    __tablename__ = "search_queries"

    query_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("sources.source_id"), nullable=False, index=True)
    query_text: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    results_count: Mapped[int] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # SUCCESS, TIMEOUT, ERROR, BLOCKED
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<SearchQuery {self.query_id}>"
