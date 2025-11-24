"""
Vehicle Models - Database models for vendor vehicles
"""
from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Vehicle(Base):
    """
    Vehicle model - represents a vehicle in vendor's fleet
    """
    __tablename__ = "vehicles"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, nullable=False, index=True)  # FK to users table in auth service
    
    # Vehicle details
    vehicle_number = Column(String(20), unique=True, nullable=False, index=True)
    vehicle_type = Column(String(50), nullable=False)  # Sedan, SUV, etc.
    capacity = Column(Integer, default=4)
    
    # Status
    status = Column(String(20), default='active', index=True)  # active, maintenance, inactive
    
    # Performance metrics
    rating = Column(Numeric(3, 2), default=0.0)  # Average rating
    total_trips = Column(Integer, default=0)
    total_km = Column(Numeric(10, 2), default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    trips = relationship("VendorTrip", back_populates="vehicle")
    
    __table_args__ = (
        Index('idx_vehicle_vendor_status', 'vendor_id', 'status'),
    )
