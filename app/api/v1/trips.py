"""
Trips API Router (Stub Implementation)
Temporary mock endpoints until Trip service is implemented
"""
from fastapi import APIRouter, Depends
from typing import List, Dict, Any

router = APIRouter()


@router.get("/vendor/{vendor_id}/recent")
async def get_recent_trips(
    vendor_id: int,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    Get vendor's recent trips
    
    STUB IMPLEMENTATION - Returns mock data
    TODO: Integrate with Trip Management service when available
    """
    return [
        {
            "id": "T001",
            "date": "2024-11-21",
            "time": "09:15 AM",
            "client": "TechCorp",
            "employee": "John Doe",
            "route": "Electronic City → Koramangala",
            "distance": 15.2,
            "duration": 45,
            "amount": 285,
            "status": "completed",
            "vehicle": "VH001",
            "driver": "Ramesh Kumar"
        },
        {
            "id": "T002",
            "date": "2024-11-21",
            "time": "10:30 AM",
            "client": "StartupHub",
            "employee": "Jane Smith",
            "route": "Whitefield → Brigade Road",
            "distance": 22.8,
            "duration": 65,
            "amount": 420,
            "status": "completed",
            "vehicle": "VH002",
            "driver": "Suresh Patel"
        },
        {
            "id": "T003",
            "date": "2024-11-21",
            "time": "02:15 PM",
            "client": "FinanceInc",
            "employee": "Mike Johnson",
            "route": "Indiranagar → Airport",
            "distance": 28.5,
            "duration": 0,
            "amount": 0,
            "status": "pending",
            "vehicle": "VH001",
            "driver": "Ramesh Kumar"
        }
    ]
