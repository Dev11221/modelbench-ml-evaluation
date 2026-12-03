from datetime import datetime
from sqlalchemy import create_engine, event, ForeignKey, String, Integer, Float, Text, DateTime, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from app.core.config import settings
class Base(DeclarativeBase): pass
engine = create_engine(settings.database_uri, connect_args={"check_same_thread": False} if settings.database_uri.startswith("sqlite") else {})
if settings.database_uri.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def enable_fk(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
class Dataset(Base):
    __tablename__ = "datasets"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    filename: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(Text)
    rows_count: Mapped[int] = mapped_column(Integer)
    columns_count: Mapped[int] = mapped_column(Integer)
    column_metadata: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    experiments: Mapped[list["Experiment"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")
class Experiment(Base):
    __tablename__ = "experiments"
    id: Mapped[int] = mapped_column(primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    target_column: Mapped[str] = mapped_column(String(255))
    test_size: Mapped[float] = mapped_column(Float, default=.2)
    random_state: Mapped[int] = mapped_column(Integer, default=42)
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    dataset: Mapped[Dataset] = relationship(back_populates="experiments")
    runs: Mapped[list["ModelRun"]] = relationship(back_populates="experiment", cascade="all, delete-orphan")
class ModelRun(Base):
    __tablename__ = "model_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    experiment_id: Mapped[int] = mapped_column(ForeignKey("experiments.id", ondelete="CASCADE"), index=True)
    algorithm: Mapped[str] = mapped_column(String(50))
    metrics: Mapped[dict | None] = mapped_column(JSON)
    confusion_matrix: Mapped[list | None] = mapped_column(JSON)
    roc_data: Mapped[dict | None] = mapped_column(JSON)
    feature_importance: Mapped[list | None] = mapped_column(JSON)
    training_time: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    error_message: Mapped[str | None] = mapped_column(Text)
    experiment: Mapped[Experiment] = relationship(back_populates="runs")
