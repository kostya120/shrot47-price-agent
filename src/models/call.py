"""Call and transcript models."""

from sqlalchemy import String, Integer, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from ..core.database import Base


class Call(Base):
    """Phone call metadata."""

    __tablename__ = "calls"

    call_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    customer_id: Mapped[int] = mapped_column(Integer, ForeignKey("customers.customer_id"), nullable=True, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # INBOUND, OUTBOUND
    duration_sec: Mapped[int] = mapped_column(Integer, nullable=True)
    audio_source: Mapped[str] = mapped_column(String(255), nullable=True)
    recording_status: Mapped[str] = mapped_column(String(20), default="NOT_RECORDED")  # RECORDED, FAILED, NOT_RECORDED
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Call {self.call_id}>"


class Transcript(Base):
    """Call transcriptions with speaker segmentation."""

    __tablename__ = "transcripts"

    transcript_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    call_id: Mapped[str] = mapped_column(String(100), ForeignKey("calls.call_id"), nullable=False, unique=True)
    raw_transcript: Mapped[str] = mapped_column(Text, nullable=False)  # NEVER DELETED
    segments_json: Mapped[str] = mapped_column(String, nullable=True)  # JSON array of segments
    transcription_method: Mapped[str] = mapped_column(String(20), nullable=False)  # MANUAL, WHISPER, GOOGLE, AZURE
    confidence_score: Mapped[float] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<Transcript {self.transcript_id}>"
