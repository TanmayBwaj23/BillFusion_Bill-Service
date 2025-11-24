"""
Trip Models - Database models for trips with billing integration
"""
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class VendorTrip(Base):
    """
    VendorTrip model - represents a trip with billing calculation
    Integrates with BillingModel for amount calculation  
    """
    __tablename__ = "vendor_trips"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Core relationships
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), nullable=False, index=True)
    client_id = Column(Integer, nullable=False, index=True)  # FK to users (client)
    vendor_id = Column(Integer, nullable=False, index=True)  # FK to users (vendor)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=False)
    vehicle_id = Column(Integer, ForeignKey("vehicles.id"), nullable=False)
    employee_id = Column(Integer, nullable=True)  # FK to users (employee who took trip)
    
    # Trip details
    pickup_location = Column(String(200), nullable=False)
    dropoff_location = Column(String(200), nullable=False)
    waypoints = Column(Text)  # JSON string of waypoints
    
    # Trip metrics
    distance = Column(Numeric(10, 2), nullable=False)  # in KM
    duration = Column(Integer, nullable=False)  # in minutes
    trip_date = Column(DateTime, nullable=False, index=True)
    trip_time = Column(String(10))  # e.g., "09:15 AM"
    
    # Billing
    calculated_amount = Column(Numeric(12, 2), nullable=False)  # Calculated using billing model
    base_amount = Column(Numeric(12, 2), default=0.0)
    extra_charges = Column(Numeric(12, 2), default=0.0)
    
    # Status
    status = Column(String(20), default='pending', index=True)  # pending, completed, cancelled, disputed
    
    # Dispute tracking
    dispute_status = Column(String(20))  # null, disputed, resolved
    dispute_reason = Column(Text)
    
    # Completion tracking
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    billing_model = relationship("BillingModel")
    driver = relationship("Driver", back_populates="trips")
    vehicle = relationship("Vehicle", back_populates="trips")
    
    __table_args__ = (
        Index('idx_vendor_date', 'vendor_id', 'trip_date'),
        Index('idx_client_date', 'client_id', 'trip_date'),
        Index('idx_status_date', 'status', 'trip_date'),
    )
