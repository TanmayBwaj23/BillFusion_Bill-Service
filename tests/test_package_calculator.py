"""
Test Package Calculator
"""
import pytest
from decimal import Decimal

from app.services.package_calculator import PackageCalculator
from app.schemas.package_schema import PackageConfigCreate, PackageCalculationRequest


def test_package_calculator_basic():
    """Test basic package calculation without overages"""
    config = PackageConfigCreate(
        monthly_fixed=Decimal("300000"),
        included_trips=40,
        included_km=800,
        overage_per_trip=Decimal("150"),
        overage_per_km=Decimal("12"),
        peak_hour_multiplier=Decimal("1.2"),
        weekend_multiplier=Decimal("1.5"),
        night_shift_bonus=Decimal("50"),
        holiday_multiplier=Decimal("2.0")
    )
    
    calculator = PackageCalculator(config)
    
    # Test within limits (no overage)
    request = PackageCalculationRequest(
        trips=30,
        distance=600,
        peak_hours_trips=0,
        weekend_trips=0,
        night_trips=0,
        holiday_trips=0
    )
    
    result = calculator.calculate(request)
    
    assert result.total_cost == Decimal("300000")  # Only base cost
    assert result.overage_trips == 0
    assert result.overage_km == 0
    assert result.overage_trips_cost == Decimal("0")
    assert result.overage_km_cost == Decimal("0")


def test_package_calculator_with_overage():
    """Test package calculation with overages"""
    config = PackageConfigCreate(
        monthly_fixed=Decimal("300000"),
        included_trips=40,
        included_km=800,
        overage_per_trip=Decimal("150"),
        overage_per_km=Decimal("12"),
        peak_hour_multiplier=Decimal("1.0"),
        weekend_multiplier=Decimal("1.0"),
        night_shift_bonus=Decimal("0"),
        holiday_multiplier=Decimal("1.0")
    )
    
    calculator = PackageCalculator(config)
    
    # Test with overages
    request = PackageCalculationRequest(
        trips=45,  # 5 trips over
        distance=900,  # 100 km over
        peak_hours_trips=0,
        weekend_trips=0,
        night_trips=0,
        holiday_trips=0
    )
    
    result = calculator.calculate(request)
    
    expected_overage_trips = Decimal("5") * Decimal("150")  # 750
    expected_overage_km = Decimal("100") * Decimal("12")  # 1200
    expected_total = Decimal("300000") + expected_overage_trips + expected_overage_km  # 301950
    
    assert result.overage_trips == 5
    assert result.overage_km == 100
    assert result.overage_trips_cost == expected_overage_trips
    assert result.overage_km_cost == expected_overage_km
    assert result.total_cost == expected_total


def test_package_calculator_with_multipliers():
    """Test package calculation with peak hour and weekend multipliers"""
    config = PackageConfigCreate(
        monthly_fixed=Decimal("300000"),
        included_trips=40,
        included_km=800,
        overage_per_trip=Decimal("150"),
        overage_per_km=Decimal("12"),
        peak_hour_multiplier=Decimal("1.2"),
        weekend_multiplier=Decimal("1.5"),
        night_shift_bonus=Decimal("50"),
        holiday_multiplier=Decimal("1.0")
    )
    
    calculator = PackageCalculator(config)
    
    request = PackageCalculationRequest(
        trips=50,
        distance=900,
        peak_hours_trips=10,  # 10 trips during peak hours
        weekend_trips=5,  # 5 weekend trips
        night_trips=8,  # 8 night trips
        holiday_trips=0
    )
    
    result = calculator.calculate(request)
    
    # Verify multiplier adjustments are applied
    assert result.peak_hour_adjustment > 0
    assert result.weekend_adjustment > 0
    assert result.night_shift_bonus == Decimal("8") * Decimal("50")  # 400
    
    # Verify total includes all components
    assert result.total_cost > Decimal("300000")
    
    # Verify breakdown is complete
    assert "multipliers" in result.breakdown
    assert "bonuses" in result.breakdown


def test_package_calculator_zero_trips():
    """Test package calculation with zero trips"""
    config = PackageConfigCreate(
        monthly_fixed=Decimal("300000"),
        included_trips=40,
        included_km=800,
        overage_per_trip=Decimal("150"),
        overage_per_km=Decimal("12"),
        peak_hour_multiplier=Decimal("1.0"),
        weekend_multiplier=Decimal("1.0"),
        night_shift_bonus=Decimal("0"),
        holiday_multiplier=Decimal("1.0")
    )
    
    calculator = PackageCalculator(config)
    
    request = PackageCalculationRequest(
        trips=0,
        distance=0,
        peak_hours_trips=0,
        weekend_trips=0,
        night_trips=0,
        holiday_trips=0
    )
    
    result = calculator.calculate(request)
    
    # Should only charge base monthly cost
    assert result.total_cost == Decimal("300000")
    assert result.overage_trips == 0
    assert result.overage_km == 0
