"""
Driver Models - Database models for vendor drivers
"""
from sqlalchemy import Column, Integer, String, Numeric, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Driver(Base):
    """
    Driver model - represents a driver working for a vendor
    """
    __tablename__ = "drivers"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, nullable=False, index=True)  # FK to users table
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=True)  # Current assigned vehicle
    
    # Driver details
    name = Column(String(100), nullable=False)
    phone = Column(String(15), nullable=False)
    license_number = Column(String(50), unique=True)
    
    # Status
    status = Column(String(20), default='active', index=True)  # active, inactive, on_leave
    
    # Performance metrics
    rating = Column(Numeric(3, 2), default=0.0)  # Average rating
    total_trips = Column(Integer, default=0)
    total_earnings = Column(Numeric(12, 2), default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    vehicle = relationship("Vehicle", foreign_keys=[vehicle_id])
    trips = relationship("VendorTrip", back_populates="driver")
    
    __table_args__ = (
        Index('idx_driver_vendor_status', 'vendor_id', 'status'),
    )
