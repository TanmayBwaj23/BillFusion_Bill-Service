"""
Vendor Schemas - Pydantic models for vendor API responses
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from decimal import Decimal


class TodayTripsStats(BaseModel):
    """Today's trip statistics"""
    completed: int
    pending: int
    cancelled: int
    total: int


class PayoutSummary(BaseModel):
    """Payout summary"""
    totalPayout: Decimal
    baseAmount: Decimal
    incentives: Decimal
    extraCharges: Decimal


class VehicleResponse(BaseModel):
    """Vehicle response"""
    id: str
    vehicle_number: str = Field(alias="vehicleNumber")
    vehicle_type: str = Field(alias="type")
    capacity: int = 4
    status: str
    rating: Decimal
    total_trips: int = Field(0, alias="todayTrips")
    
    class Config:
        populate_by_name = True
        from_attributes = True


class DriverResponse(BaseModel):
    """Driver response"""
    id: int
    name: str
    phone: str
    vehicle_id: Optional[int] = Field(None, alias="vehicleId")
    status: str
    rating: Decimal
    total_trips: int = Field(alias="todayTrips")
    total_earnings: Decimal = Field(alias="earnings")
    
    class Config:
        populate_by_name = True
        from_attributes = True


class VendorTripResponse(BaseModel):
    """Vendor trip response"""
    id: int
    trip_date: datetime = Field(alias="date")
    trip_time: Optional[str] = Field(None, alias="time")
    client_id: int
    employee_id: Optional[int]
    pickup_location: str = Field(alias="pickup")
    dropoff_location: str = Field(alias="dropoff")
    distance: Decimal
    duration: int
    calculated_amount: Decimal = Field(alias="amount")
    status: str
    dispute_status: Optional[str] = Field(None, alias="disputeStatus")
    driver_id: int
    vehicle_id: int
    
    class Config:
        populate_by_name = True
        from_attributes = True


class VendorDashboardResponse(BaseModel):
    """Complete vendor dashboard response"""
    todayTrips: TodayTripsStats
    payoutSummary: PayoutSummary
    vehicles: List[VehicleResponse]
    drivers: List[DriverResponse]
    recentTrips: List[VendorTripResponse]


# Report Schemas

class ReportSummary(BaseModel):
    month: str
    totalTrips: int
    completedTrips: int
    disputedTrips: int
    cancelledTrips: int
    totalEarnings: Decimal
    avgRating: float
    utilizationRate: float
    onTimePerformance: float

class TripReportItem(BaseModel):
    date: str
    totalTrips: int
    completedTrips: int
    cancelledTrips: int
    averageDistance: float
    totalEarnings: Decimal
    disputes: int
    vehicles: List[str]

class EarningsReportItem(BaseModel):
    month: str
    baseEarnings: Decimal
    extraKmEarnings: Decimal
    extraHourEarnings: Decimal
    incentiveEarnings: Decimal
    totalEarnings: Decimal
    trips: int
    avgEarningsPerTrip: Decimal

class PerformanceReportItem(BaseModel):
    driver: str
    vehicle: str
    trips: int
    completedTrips: int
    rating: float
    onTime: float
    earnings: Decimal
    disputes: int

class VehicleUtilizationItem(BaseModel):
    vehicle: str
    type: str
    totalHours: int
    activeHours: int
    utilization: float
    trips: int
    earnings: Decimal
    maintenanceHours: int

class VendorReportsResponse(BaseModel):
    summary: ReportSummary
    tripReports: List[TripReportItem]
    earningsReports: List[EarningsReportItem]
    performanceReports: List[PerformanceReportItem]
    vehicleUtilization: List[VehicleUtilizationItem]
