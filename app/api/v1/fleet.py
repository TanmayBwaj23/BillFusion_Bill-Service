"""
Fleet API Router (Stub Implementation)
Temporary mock endpoints until Fleet service is implemented
"""
from fastapi import APIRouter, Depends
from typing import List, Dict, Any

router = APIRouter()


@router.get("/vendor/{vendor_id}/vehicles")
async def get_vendor_vehicles(vendor_id: int) -> List[Dict[str, Any]]:
    """
    Get vendor's vehicle fleet with current status
    
    STUB IMPLEMENTATION - Returns mock data
    TODO: Integrate with Fleet Management service when available
    """
    return [
        {
            "id": "VH001",
            "type": "Sedan",
            "capacity": 4,
            "driver": "Ramesh Kumar",
            "status": "Active",
            "todayTrips": 8,
            "utilization": 89,
            "rating": 4.7
        },
        {
            "id": "VH002",
            "type": "SUV",
            "capacity": 7,
            "driver": "Suresh Patel",
            "status": "Active",
            "todayTrips": 6,
            "utilization": 75,
            "rating": 4.5
        },
        {
            "id": "VH003",
            "type": "Sedan",
            "capacity": 4,
            "driver": "Manoj Singh",
            "status": "Maintenance",
            "todayTrips": 0,
            "utilization": 0,
            "rating": 4.6
        }
    ]


@router.get("/vendor/{vendor_id}/drivers")
async def get_vendor_drivers(vendor_id: int) -> List[Dict[str, Any]]:
    """
    Get vendor's drivers with today's performance
    
    STUB IMPLEMENTATION - Returns mock data
    TODO: Integrate with Fleet Management service when available
    """
    return [
        {
            "id": "DR001",
            "name": "Ramesh Kumar",
            "vehicle": "VH001",
            "todayTrips": 8,
            "rating": 4.7,
            "earnings": 2250,
            "status": "Active"
        },
        {
            "id": "DR002",
            "name": "Suresh Patel",
            "vehicle": "VH002",
            "todayTrips": 6,
            "rating": 4.5,
            "earnings": 1890,
            "status": "Active"
        }
    ]
