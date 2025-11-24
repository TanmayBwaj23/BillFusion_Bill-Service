"""
Trip Model Calculator Service
Handles all trip-based billing calculations with surge pricing support
"""
from decimal import Decimal
from typing import Dict, Any
from app.schemas.trip_schema import TripCalculationRequest, TripCalculationResponse, TripConfigBase


class TripCalculator:
    """Calculator for trip billing model"""
    
    def __init__(self, config: TripConfigBase):
        """
        Initialize calculator with trip configuration
        
        Args:
            config: Trip configuration
        """
        self.config = config
    
    def calculate(self, request: TripCalculationRequest) -> TripCalculationResponse:
        """
        Calculate trip-based billing cost
        
        Args:
            request: Calculation request with trip data
            
        Returns:
            TripCalculationResponse with detailed breakdown
        """
        # Use request config if provided, otherwise use instance config
        config = request.trip_config if request.trip_config else self.config
        
        # Base calculations
        base_trip_cost = Decimal(request.trips) * config.per_trip
        base_km_cost = Decimal(request.total_distance) * config.per_km
        hour_cost = request.total_hours * config.per_hour if config.per_hour > 0 else Decimal("0.0")
        
        # Calculate multiplier adjustments
        peak_hour_adjustment = self._calculate_peak_hour_adjustment(
            request.peak_hours_trips,
            config.per_trip,
            config.peak_hour_multiplier
        )
        
        weekend_adjustment = self._calculate_weekend_adjustment(
            request.weekend_trips,
            config.per_trip,
            config.weekend_multiplier
        )
        
        # Additional charges
        waiting_charges = Decimal(request.waiting_minutes) * config.waiting_charges
        cancellation_charges = Decimal(request.cancelled_trips) * config.cancellation_fee
        
        # Apply minimum fare
        minimum_fare_applied = 0
        base_before_minimum = base_trip_cost + base_km_cost
        
        if config.minimum_fare > 0 and request.trips > 0:
            avg_per_trip = base_before_minimum / Decimal(request.trips)
            if avg_per_trip < config.minimum_fare:
                # Some trips need minimum fare adjustment
                trips_needing_minimum = request.trips
                base_trip_cost = Decimal(trips_needing_minimum) * config.minimum_fare
                minimum_fare_applied = trips_needing_minimum
        
        # Total cost
        total_cost = (
            base_trip_cost +
            base_km_cost +
            hour_cost +
            peak_hour_adjustment +
            weekend_adjustment +
            waiting_charges +
            cancellation_charges
        )
        
        # Detailed breakdown
        breakdown = {
            "base_rates": {
                "per_trip": float(config.per_trip),
                "per_km": float(config.per_km),
                "per_hour": float(config.per_hour),
                "minimum_fare": float(config.minimum_fare)
            },
            "base_charges": {
                "trips": request.trips,
                "trip_cost": float(base_trip_cost),
                "km": request.total_distance,
                "km_cost": float(base_km_cost),
                "hours": float(request.total_hours),
                "hour_cost": float(hour_cost)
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
                }
            },
            "additional_charges": {
                "waiting": {
                    "minutes": request.waiting_minutes,
                    "rate_per_minute": float(config.waiting_charges),
                    "total": float(waiting_charges)
                },
                "cancellations": {
                    "count": request.cancelled_trips,
                    "fee_per_cancellation": float(config.cancellation_fee),
                    "total": float(cancellation_charges)
                }
            },
            "minimum_fare": {
                "applied": minimum_fare_applied > 0,
                "trips_affected": minimum_fare_applied
            }
        }
        
        # Calculate average
        average_per_trip = total_cost / Decimal(request.trips) if request.trips > 0 else Decimal("0.0")
        
        return TripCalculationResponse(
            total_cost=total_cost,
            base_trip_cost=base_trip_cost,
            base_km_cost=base_km_cost,
            hour_cost=hour_cost,
            peak_hour_adjustment=peak_hour_adjustment,
            weekend_adjustment=weekend_adjustment,
            waiting_charges=waiting_charges,
            cancellation_charges=cancellation_charges,
            minimum_fare_applied=minimum_fare_applied,
            breakdown=breakdown,
            total_trips=request.trips,
            total_km=request.total_distance,
            total_hours=request.total_hours,
            average_per_trip=average_per_trip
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
    
    def calculate_single_trip_cost(
        self,
        distance_km: int,
        duration_hours: Decimal = Decimal("0.0"),
        is_peak_hour: bool = False,
        is_weekend: bool = False,
        waiting_minutes: int = 0
    ) -> Dict[str, Any]:
        """
        Calculate cost for a single trip
        
        Args:
            distance_km: Trip distance in km
            duration_hours: Trip duration in hours
            is_peak_hour: Whether trip is during peak hours
            is_weekend: Whether trip is on weekend
            waiting_minutes: Waiting time in minutes
            
        Returns:
            Dictionary with trip cost details
        """
        base_cost = self.config.per_trip + (Decimal(distance_km) * self.config.per_km)
        
        if self.config.per_hour > 0:
            base_cost += duration_hours * self.config.per_hour
        
        # Apply multipliers
        if is_peak_hour and self.config.peak_hour_multiplier > 1:
            base_cost *= self.config.peak_hour_multiplier
        
        if is_weekend and self.config.weekend_multiplier > 1:
            base_cost *= self.config.weekend_multiplier
        
        # Add waiting charges
        waiting_cost = Decimal(waiting_minutes) * self.config.waiting_charges
        
        total = base_cost + waiting_cost
        
        # Apply minimum fare
        if self.config.minimum_fare > 0 and total < self.config.minimum_fare:
            total = self.config.minimum_fare
        
        return {
            "base_cost": float(base_cost),
            "waiting_cost": float(waiting_cost),
            "total_cost": float(total),
            "minimum_fare_applied": total == self.config.minimum_fare,
            "breakdown": {
                "trip_charge": float(self.config.per_trip),
                "distance_charge": float(Decimal(distance_km) * self.config.per_km),
                "hour_charge": float(duration_hours * self.config.per_hour),
                "multipliers_applied": {
                    "peak_hour": is_peak_hour,
                    "weekend": is_weekend
                }
            }
        }
