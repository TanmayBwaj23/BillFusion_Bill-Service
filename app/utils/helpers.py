"""
Helper utilities for billing calculations
"""
from decimal import Decimal
from datetime import datetime
from typing import Dict, Any


def format_currency(amount: Decimal, currency: str = "INR") -> str:
    """
    Format amount as currency string
    
    Args:
        amount: Amount to format
        currency: Currency code (default: INR)
        
    Returns:
        Formatted currency string
    """
    if currency == "INR":
        return f"₹{amount:,.2f}"
    else:
        return f"{currency} {amount:,.2f}"


def calculate_percentage(part: Decimal, total: Decimal) -> Decimal:
    """
    Calculate percentage
    
    Args:
        part: Part value
        total: Total value
        
    Returns:
        Percentage (0-100)
    """
    if total == 0:
        return Decimal("0.0")
    return (part / total) * Decimal("100")


def is_peak_hour(hour: int) -> bool:
    """
    Check if given hour is peak hour
    
    Peak hours: 8-10 AM, 5-8 PM (Indian time)
    
    Args:
        hour: Hour (0-23)
        
    Returns:
        True if peak hour
    """
    return hour in [8, 9, 17, 18, 19]


def is_weekend(date: datetime) -> bool:
    """
    Check if given date is weekend
    
    Args:
        date: Date to check
        
    Returns:
        True if weekend (Saturday or Sunday)
    """
    return date.weekday() in [5, 6]  # 5=Saturday, 6=Sunday


def is_night_shift(hour: int) -> bool:
    """
    Check if given hour is night shift
    
    Night shift: 10 PM - 6 AM
    
    Args:
        hour: Hour (0-23)
        
    Returns:
        True if night shift
    """
    return hour >= 22 or hour < 6


def get_billing_month(date: datetime) -> str:
    """
    Get billing month string from date
    
    Args:
        date: Date
        
    Returns:
        Billing month in format YYYY-MM
    """
    return date.strftime("%Y-%m")


def validate_positive_decimal(value: Any, field_name: str = "Value") -> Decimal:
    """
    Validate and convert to positive decimal
    
    Args:
        value: Value to validate
        field_name: Field name for error message
        
    Returns:
        Validated Decimal value
        
    Raises:
        ValueError: If value is not positive
    """
    try:
        decimal_value = Decimal(str(value))
        if decimal_value < 0:
            raise ValueError(f"{field_name} must be non-negative")
        return decimal_value
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid {field_name}: {str(e)}")


def merge_breakdown_data(*breakdowns: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge multiple breakdown dictionaries
    
    Used for combining breakdown data from different calculations
    
    Args:
        *breakdowns: Variable number of breakdown dictionaries
        
    Returns:
        Merged breakdown dictionary
    """
    merged = {}
    for breakdown in breakdowns:
        merged.update(breakdown)
    return merged
