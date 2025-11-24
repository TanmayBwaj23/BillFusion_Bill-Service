"""
Client billing schemas for request/response models
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal


# ========== Client Schemas ==========

class ClientBase(BaseModel):
    """Base client schema"""
    name: str = Field(..., max_length=200)
    organization_code: str = Field(..., max_length=50)
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None


class ClientResponse(ClientBase):
    """Client response schema"""
    id: int
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Employee Schemas ==========

class EmployeeBase(BaseModel):
    """Base employee schema"""
    employee_id: str = Field(..., max_length=50)
    name: str = Field(..., max_length=200)
    email: Optional[str] = None
    department: Optional[str] = None


class EmployeeResponse(EmployeeBase):
    """Employee response schema"""
    id: int
    client_id: int
    is_active: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Trip Schemas ==========

class TripResponse(BaseModel):
    """Trip response schema"""
    trip_id: int
    date: str
    employee: Dict[str, Any]
    vendor: Dict[str, Any]
    route: Dict[str, Any]
    time: Dict[str, Any]
    cost: Dict[str, Any]
    trip_type: str
    billing_model: str
    incentive: Dict[str, Any]
    over_limit: Dict[str, Any]
    
    model_config = ConfigDict(from_attributes=True)


# ========== Dashboard Schemas ==========

class DashboardSummaryResponse(BaseModel):
    """Client dashboard summary"""
    client_id: int
    current_month: str
    summary: Dict[str, Any]
    trends: Dict[str, Any]


class CostTrendResponse(BaseModel):
    """Cost trend data"""
    client_id: int
    period_months: int
    data: List[Dict[str, Any]]


class VendorDistributionResponse(BaseModel):
    """Vendor usage and performance distribution"""
    vendor_usage: List[Dict[str, Any]]
    vendor_performance: List[Dict[str, Any]]
    trip_model_distribution: List[Dict[str, Any]]


# ========== Billing Report Schemas ==========

class MonthlyReportResponse(BaseModel):
    """Monthly billing report"""
    client_id: int
    billing_month: str
    summary: Dict[str, Any]
    breakdown: Dict[str, Any]
    comparison: Dict[str, Any]
    vendor_payments: List[Dict[str, Any]]
    efficiency_metrics: Dict[str, Any]


class EmployeeIncentiveResponse(BaseModel):
    """Employee incentive summary"""
    client_id: int
    billing_month: str
    total_incentives: Decimal
    employees: List[Dict[str, Any]]


# ========== Trip Monitoring Schemas ==========

class TripSearchResponse(BaseModel):
    """Trip search results"""
    client_id: int
    filters_applied: Dict[str, Any]
    total_count: int
    trips: List[TripResponse]


class TodaySummaryResponse(BaseModel):
    """Today's trip summary"""
    client_id: int
    date: str
    statistics: Dict[str, Any]
    comparison: Dict[str, Any]


# ========== Vendor Analytics Schemas ==========

class VendorListResponse(BaseModel):
    """Vendor list with contracts"""
    client_id: int
    vendors: List[Dict[str, Any]]


class VendorPerformanceResponse(BaseModel):
    """Vendor performance metrics"""
    client_id: int
    vendor_id: int
    vendor_name: str
    period_months: int
    metrics: Dict[str, Any]
    monthly_breakdown: List[Dict[str, Any]]
