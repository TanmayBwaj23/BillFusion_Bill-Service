"""
Employee billing schemas for request/response models
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal


# ========== Employee Dashboard Schemas ==========

class EmployeeDashboardResponse(BaseModel):
    """Complete employee dashboard data"""
    employee_id: str
    personal_info: Dict[str, Any]
    incentive_summary: Dict[str, Any]
    recent_trips: List[Dict[str, Any]]
    monthly_stats: Dict[str, Any]
    delays_overtime: Dict[str, Any]
    chart_data: Dict[str, Any]


# ========== Trip Schemas ==========

class EmployeeTripResponse(BaseModel):
    """Employee trip detail"""
    id: str
    date: str
    time: str
    type: str
    vendor: Dict[str, Any]
    route: Dict[str, Any]
    timing: Dict[str, Any]
    work_details: Dict[str, Any]
    incentives: Dict[str, Any]
    notes: Optional[str] = None
    status: str


class EmployeeTripsResponse(BaseModel):
    """Employee trips search response"""
    employee_id: str
    filters_applied: Dict[str, Any]
    total_count: int
    trips: List[Dict[str, Any]]
    summary: Dict[str, Any]


# ========== Report Schemas ==========

class MonthlyReportResponse(BaseModel):
    """Monthly incentive statement"""
    employee_id: str
    month: str
    employee: Dict[str, Any]
    summary: Dict[str, Any]
    breakdown: Dict[str, Any]
    calculations: Dict[str, Any]
    work_summary: Dict[str, Any]
    trip_summary: Dict[str, Any]


class IncentiveHistoryResponse(BaseModel):
    """Historical incentive data"""
    employee_id: str
    period_months: int
    history: List[Dict[str, Any]]


# ========== Export Schemas ==========

class EmployeeExportRequest(BaseModel):
    """Export request"""
    report_type: str = Field(..., description="monthly_statement | trip_history | incentive_history")
    month: Optional[str] = None
    format: str = Field(..., description="pdf | excel | csv")


class EmployeeExportResponse(BaseModel):
    """Export response"""
    report_id: str
    download_url: str
    expires_at: str
