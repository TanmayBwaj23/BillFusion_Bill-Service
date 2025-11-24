"""
Package Model Calculator Service
Handles all package-based billing calculations
"""
from decimal import Decimal
from typing import Dict, Any
from app.schemas.package_schema import PackageCalculationRequest, PackageCalculationResponse, PackageConfigBase


class PackageCalculator:
    """Calculator for package billing model"""
    
    def __init__(self, config: PackageConfigBase):
        """
        Initialize calculator with package configuration
        
        Args:
            config: Package configuration
        """
        self.config = config
    
    def calculate(self, request: PackageCalculationRequest) -> PackageCalculationResponse:
        """
        Calculate package-based billing cost
        
        Args:
            request: Calculation request with trip data
            
        Returns:
            PackageCalculationResponse with detailed breakdown
        """
        # Use request config if provided, otherwise use instance config
        config = request.package_config if request.package_config else self.config
        
        # Base cost
        base_cost = config.monthly_fixed
        
        # Calculate overage
        overage_trips = max(0, request.trips - config.included_trips)
        overage_km = max(0, request.distance - config.included_km)
        
        # Overage costs
        overage_trips_cost = Decimal(overage_trips) * config.overage_per_trip
        overage_km_cost = Decimal(overage_km) * config.overage_per_km
        
        # Calculate multiplier adjustments
        peak_hour_adjustment = self._calculate_peak_hour_adjustment(
            request.peak_hours_trips,
            config.overage_per_trip,
            config.peak_hour_multiplier
        )
        
        weekend_adjustment = self._calculate_weekend_adjustment(
            request.weekend_trips,
            config.overage_per_trip,
            config.weekend_multiplier
        )
        
        # Night shift bonus (flat bonus per night trip)
        night_shift_bonus = Decimal(request.night_trips) * config.night_shift_bonus
        
        # Holiday adjustment
        holiday_adjustment = self._calculate_holiday_adjustment(
            request.holiday_trips,
            config.overage_per_trip,
            config.holiday_multiplier
        )
        
        # Total cost
        total_cost = (
            base_cost +
            overage_trips_cost +
            overage_km_cost +
            peak_hour_adjustment +
            weekend_adjustment +
            night_shift_bonus +
            holiday_adjustment
        )
        
        # Detailed breakdown
        breakdown = {
            "base_monthly_cost": float(base_cost),
            "included_in_package": {
                "trips": config.included_trips,
                "km": config.included_km
            },
            "actual_usage": {
                "trips": request.trips,
                "km": request.distance
            },
            "overage": {
                "trips": overage_trips,
                "trips_cost": float(overage_trips_cost),
                "km": overage_km,
                "km_cost": float(overage_km_cost)
            },
            "multipliers": {
                "peak_hour": {
                    "trips": request.peak_hours_trips,
                    "multiplier": float(config.peak_hour_multiplier),
                    "adjustment": float(peak_hour_adjustment)
                },
                "weekend": {
                    "trips": request.weekend_trips,
                    "multiplier": float(config.weekend_multiplier),
                    "adjustment": float(weekend_adjustment)
                },
                "holiday": {
                    "trips": request.holiday_trips,
                    "multiplier": float(config.holiday_multiplier),
                    "adjustment": float(holiday_adjustment)
                }
            },
            "bonuses": {
                "night_shift": {
                    "trips": request.night_trips,
                    "bonus_per_trip": float(config.night_shift_bonus),
                    "total": float(night_shift_bonus)
                }
            }
        }
        
        return PackageCalculationResponse(
            total_cost=total_cost,
            base_cost=base_cost,
            overage_trips_cost=overage_trips_cost,
            overage_km_cost=overage_km_cost,
            peak_hour_adjustment=peak_hour_adjustment,
            weekend_adjustment=weekend_adjustment,
            night_shift_bonus=night_shift_bonus,
            holiday_adjustment=holiday_adjustment,
            breakdown=breakdown,
            total_trips=request.trips,
            included_trips=config.included_trips,
            overage_trips=overage_trips,
            total_km=request.distance,
            included_km=config.included_km,
            overage_km=overage_km
        )
    
    def _calculate_peak_hour_adjustment(
        self,
        peak_trips: int,
        base_rate: Decimal,
        multiplier: Decimal
    ) -> Decimal:
        """Calculate peak hour price adjustment"""
        if peak_trips == 0 or multiplier <= 1:
            return Decimal("0.0")
        
        # Additional cost = trips * rate * (multiplier - 1)
        return Decimal(peak_trips) * base_rate * (multiplier - Decimal("1.0"))
    
    def _calculate_weekend_adjustment(
        self,
        weekend_trips: int,
        base_rate: Decimal,
        multiplier: Decimal
    ) -> Decimal:
        """Calculate weekend price adjustment"""
        if weekend_trips == 0 or multiplier <= 1:
            return Decimal("0.0")
        
        return Decimal(weekend_trips) * base_rate * (multiplier - Decimal("1.0"))
    
    def _calculate_holiday_adjustment(
        self,
        holiday_trips: int,
        base_rate: Decimal,
        multiplier: Decimal
    ) -> Decimal:
        """Calculate holiday price adjustment"""
        if holiday_trips == 0 or multiplier <= 1:
            return Decimal("0.0")
        
        return Decimal(holiday_trips) * base_rate * (multiplier - Decimal("1.0"))
    
    def estimate_monthly_cost(
        self,
        avg_trips: int,
        avg_distance: int,
        peak_percentage: float = 0.2,
        weekend_percentage: float = 0.15,
        night_percentage: float = 0.1,
        holiday_percentage: float = 0.05
    ) -> Dict[str, Any]:
        """
        Estimate monthly cost based on average usage patterns
        
        Args:
            avg_trips: Average monthly trips
            avg_distance: Average monthly distance
            peak_percentage: Percentage of trips during peak hours
            weekend_percentage: Percentage of weekend trips
            night_percentage: Percentage of night trips
            holiday_percentage: Percentage of holiday trips
            
        Returns:
            Dictionary with cost estimate and scenarios
        """
        # Calculate trip distributions
        peak_trips = int(avg_trips * peak_percentage)
        weekend_trips = int(avg_trips * weekend_percentage)
        night_trips = int(avg_trips * night_percentage)
        holiday_trips = int(avg_trips * holiday_percentage)
        
        # Create calculation request
        request = PackageCalculationRequest(
            trips=avg_trips,
            distance=avg_distance,
            peak_hours_trips=peak_trips,
            weekend_trips=weekend_trips,
            night_trips=night_trips,
            holiday_trips=holiday_trips,
            package_config=self.config if isinstance(self.config, PackageConfigBase) else None
        )
        
        # Calculate
        result = self.calculate(request)
        
        return {
            "estimated_monthly_cost": float(result.total_cost),
            "breakdown": result.breakdown,
            "usage_pattern": {
                "total_trips": avg_trips,
                "total_distance": avg_distance,
                "peak_hour_trips": peak_trips,
                "weekend_trips": weekend_trips,
                "night_trips": night_trips,
                "holiday_trips": holiday_trips
            },
            "cost_per_trip": float(result.total_cost / Decimal(avg_trips)) if avg_trips > 0 else 0,
            "cost_per_km": float(result.total_cost / Decimal(avg_distance)) if avg_distance > 0 else 0
        }
