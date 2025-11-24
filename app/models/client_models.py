"""
Client, Employee, Contract, and Trip models for client billing features
"""
from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, Numeric, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

from app.core.database import Base


class Client(Base):
    """Client organization model"""
    __tablename__ = "clients"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    organization_code = Column(String(50), unique=True, nullable=False, index=True)
    contact_email = Column(String(200))
    contact_phone = Column(String(20))
    address = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    vendor_contracts = relationship("ClientVendorContract", back_populates="client")
    employees = relationship("ClientEmployee", back_populates="client")
    trips = relationship("Trip", back_populates="client")


class ClientVendorContract(Base):
    """Client-Vendor contract relationship"""
    __tablename__ = "client_vendor_contracts"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    vendor_id = Column(Integer, nullable=False, index=True)  # Links to vendor in billing_models
    contract_start_date = Column(Date, nullable=False)
    contract_end_date = Column(Date)
    monthly_budget = Column(Numeric(12, 2))
    status = Column(String(20), default='active')  # active, suspended, terminated
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    client = relationship("Client", back_populates="vendor_contracts")


class ClientEmployee(Base):
    """Employee records for client organization"""
    __tablename__ = "client_employees"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    employee_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200))
    phone_number = Column(String(20))
    department = Column(String(100))
    shift_start_time = Column(String(10))  # HH:MM format
    shift_end_time = Column(String(10))    # HH:MM format
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    client = relationship("Client", back_populates="employees")
    trips = relationship("Trip", back_populates="employee")


class Trip(Base):
    """Trip records for client billing"""
    __tablename__ = "trips"
    
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False)
    vendor_id = Column(Integer, nullable=False, index=True)
    employee_id = Column(String(50), ForeignKey("client_employees.employee_id"), nullable=False)
    billing_model_id = Column(Integer)  # Links to billing_models table
    
    # Trip details
    trip_date = Column(Date, nullable=False, index=True)
    pickup_time = Column(String(10))  # HH:MM format
    drop_time = Column(String(10))
    pickup_location = Column(String(200))
    drop_location = Column(String(200))
    distance_km = Column(Numeric(10, 2))
    duration_minutes = Column(Integer)
    
    # Billing details
    base_cost = Column(Numeric(10, 2))
    extra_cost = Column(Numeric(10, 2), default=0)
    total_cost = Column(Numeric(10, 2))
    
    # Classification
    trip_type = Column(String(50))  # package_included, over_limit, incentive_applied
    billing_model_type = Column(String(20))  # Package, Trip, Hybrid
    
    # Incentives
    incentive_applied = Column(Boolean, default=False)
    incentive_amount = Column(Numeric(10, 2), default=0)
    incentive_reason = Column(String(200))
    
    # Over-limit tracking
    over_limit_km = Column(Numeric(10, 2), default=0)
    over_limit_hours = Column(Numeric(10, 2), default=0)
    
    # Work details (for employee tracking)
    shift_start_time = Column(String(10))  # HH:MM format
    shift_end_time = Column(String(10))
    actual_end_time = Column(String(10))
    extra_hours = Column(Numeric(5, 2), default=0)
    work_type = Column(String(100))  # Regular, Client Meeting, Project Deadline, etc.
    
    # Metadata
    status = Column(String(20), default='completed')  # completed, cancelled, pending
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    client = relationship("Client", back_populates="trips")
    employee = relationship("ClientEmployee", back_populates="trips")
