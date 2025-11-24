"""
Hybrid Model Calculator Service
Combines package and trip logic with intelligent switching
"""
from decimal import Decimal
from typing import Dict, Any
from app.schemas.hybrid_schema import HybridCalculationRequest, HybridCalculationResponse, HybridConfigBase


class HybridCalculator:
    """Calculator for hybrid billing model"""
    
    def __init__(self, config: HybridConfigBase):
        """
        Initialize calculator with hybrid configuration
        
        Args:
            config: Hybrid configuration
        """
        self.config = config
    
    def calculate(self, request: HybridCalculationRequest) -> HybridCalculationResponse:
        """
        Calculate hybrid billing cost
        
        Hybrid logic:
        1. Base package covers included trips
        2. Additional trips charged at per-trip rate
        3. Discounts applied on overage
        4. Optional per-km charges
        5. Bulk discounts for high volume
        
        Args:
            request: Calculation request with trip data
            
        Returns:
            HybridCalculationResponse with detailed breakdown
        """
        # Use request config if provided, otherwise use instance config
        config = request.hybrid_config if request.hybrid_config else self.config
        
        # Base package cost (always charged)
        base_package_cost = config.base_package
        
        # Calculate additional trips beyond included
        additional_trips = max(0, request.trips - config.included_trips)
        
        # Determine which model to use based on switch threshold
        if config.switch_threshold > 0 and request.trips >= config.switch_threshold:
            # Switch to pure trip-based model
            model_used = "trip"
            additional_trips_cost = self._calculate_trip_based_cost(
                request.trips,
                config.additional_per_trip
            )
        else:
            # Use hybrid model with base + additional
            model_used = "hybrid"
            additional_trips_cost = Decimal(additional_trips) * config.additional_per_trip
        
        # Apply hybrid discount on overage
        hybrid_discount_amount = Decimal("0.0")
        if config.hybrid_discount > 0 and additional_trips > 0:
            hybrid_discount_amount = additional_trips_cost * config.hybrid_discount
            additional_trips_cost -= hybrid_discount_amount
        
        # Apply bulk discount if applicable
        bulk_discount_amount = Decimal("0.0")
        if config.bulk_trip_discount > 0 and self._qualifies_for_bulk_discount(request.trips):
            total_before_bulk = base_package_cost + additional_trips_cost
            bulk_discount_amount = total_before_bulk * config.bulk_trip_discount
        
        # Calculate per-km charges if configured
        km_cost = Decimal("0.0")
        if config.per_km > 0 and request.distance > 0:
            km_cost = Decimal(request.distance) * config.per_km
        
        # Total cost
        total_cost = (
            base_package_cost +
            additional_trips_cost +
            km_cost -
            bulk_discount_amount
        )
        
        # Detailed breakdown
        breakdown = {
            "model_used": model_used,
            "base_package": {
                "cost": float(base_package_cost),
                "included_trips": config.included_trips
            },
            "additional_trips": {
                "count": additional_trips,
                "rate": float(config.additional_per_trip),
                "cost_before_discount": float(Decimal(additional_trips) * config.additional_per_trip),
                "hybrid_discount": float(hybrid_discount_amount),
                "cost_after_discount": float(additional_trips_cost)
            },
            "distance_charges": {
                "km": request.distance,
                "rate": float(config.per_km),
                "cost": float(km_cost)
            },
            "bulk_discount": {
                "applied": bulk_discount_amount > 0,
                "percentage": float(config.bulk_trip_discount * 100),
                "amount": float(bulk_discount_amount)
            },
            "switch_logic": {
                "threshold": config.switch_threshold,
                "threshold_reached": config.switch_threshold > 0 and request.trips >= config.switch_threshold
            }
        }
        
        return HybridCalculationResponse(
            total_cost=total_cost,
            base_package_cost=base_package_cost,
            additional_trips_cost=additional_trips_cost,
            km_cost=km_cost,
            hybrid_discount_applied=hybrid_discount_amount,
            bulk_discount_applied=bulk_discount_amount,
            breakdown=breakdown,
            total_trips=request.trips,
            included_trips=config.included_trips,
            additional_trips=additional_trips,
            model_used=model_used
        )
    
    def _calculate_trip_based_cost(
        self,
        total_trips: int,
        per_trip_rate: Decimal
    ) -> Decimal:
        """
        Calculate cost using pure trip-based model
        (Used when switch threshold is reached)
        """
        return Decimal(total_trips) * per_trip_rate
    
    def _qualifies_for_bulk_discount(self, trips: int) -> bool:
        """
        Determine if trip count qualifies for bulk discount
        
        Typically applies when trips significantly exceed included trips
        """
        if self.config.included_trips == 0:
            return trips >= 50  # Default threshold
        
        # Qualify if trips > 2x included trips
        return trips >= (self.config.included_trips * 2)
    
    def compare_with_package_model(
        self,
        trips: int,
        distance: int,
        package_monthly_cost: Decimal
    ) -> Dict[str, Any]:
        """
        Compare hybrid model cost with pure package model
        
        Args:
            trips: Number of trips
            distance: Total distance
            package_monthly_cost: Cost of equivalent package model
            
        Returns:
            Comparison analysis
        """
        request = HybridCalculationRequest(
            trips=trips,
            distance=distance,
            hybrid_config=self.config if isinstance(self.config, HybridConfigBase) else None
        )
        
        hybrid_result = self.calculate(request)
        
        savings = package_monthly_cost - hybrid_result.total_cost
        savings_percentage = (savings / package_monthly_cost * 100) if package_monthly_cost > 0 else Decimal("0.0")
        
        return {
            "hybrid_cost": float(hybrid_result.total_cost),
            "package_cost": float(package_monthly_cost),
            "savings": float(savings),
            "savings_percentage": float(savings_percentage),
            "recommendation": "hybrid" if savings < 0 else "package",
            "analysis": {
                "hybrid_breakdown": hybrid_result.breakdown,
                "trips": trips,
                "distance": distance
            }
        }
    
    def find_optimal_included_trips(
        self,
        avg_monthly_trips: int,
        trip_variance: int = 10
    ) -> Dict[str, Any]:
        """
        Find optimal number of included trips for hybrid model
        
        Args:
            avg_monthly_trips: Average monthly trips
            trip_variance: Expected variance in trip count
            
        Returns:
            Recommendation for included trips
        """
        # Test different included trip counts
        scenarios = []
        
        for included in range(
            max(10, avg_monthly_trips - trip_variance),
            avg_monthly_trips + trip_variance + 1,
            5
        ):
            # Simulate with average usage
            test_config = HybridConfigBase(
                base_package=self.config.base_package,
                included_trips=included,
                additional_per_trip=self.config.additional_per_trip,
                switch_threshold=self.config.switch_threshold,
                hybrid_discount=self.config.hybrid_discount,
                bulk_trip_discount=self.config.bulk_trip_discount,
                per_km=self.config.per_km
            )
            
            calc = HybridCalculator(test_config)
            result = calc.calculate(HybridCalculationRequest(
                trips=avg_monthly_trips,
                distance=0
            ))
            
            scenarios.append({
                "included_trips": included,
                "total_cost": float(result.total_cost),
                "overage_trips": max(0, avg_monthly_trips - included),
                "cost_per_trip": float(result.total_cost / Decimal(avg_monthly_trips))
            })
        
        # Find minimum cost scenario
        optimal = min(scenarios, key=lambda x: x["total_cost"])
        
        return {
            "optimal_included_trips": optimal["included_trips"],
            "optimal_cost": optimal["total_cost"],
            "all_scenarios": scenarios,
            "recommendation": f"Set included trips to {optimal['included_trips']} for optimal cost"
        }
