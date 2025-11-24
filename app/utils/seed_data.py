"""
Seed Data Script
Populates the database with comprehensive mock data for all billing models
"""
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import AsyncSessionLocal, engine, Base
from app.models.billing_models import (
    BillingModel, BillingModelType, PackageConfig, TripConfig, HybridConfig,
    IncentiveRule, SurgeRule, Penalty, BillingCap, BillingSuggestion,
    BillingSuggestionStatus, PayoutHistory, PayoutStatus
)


async def create_tables():
    """Create all database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Database tables created/verified")


async def seed_package_model(db: AsyncSession, vendor_id: int = 1):
    """Seed Package billing model with complete configuration"""
    print(f"\n📦 Creating Package Billing Model for Vendor {vendor_id}...")
    
    # Create billing model
    billing_model = BillingModel(
        vendor_id=vendor_id,
        model_type=BillingModelType.PACKAGE,
        contract_id=f"PKG-{vendor_id:04d}-2024",
        effective_date=datetime(2024, 1, 1),
        expiry_date=datetime(2025, 12, 31),
        renewal_terms="Auto-renew with 30 days notice. Rate adjustment max 10% per year.",
        is_active=True,
        is_default=True,
        created_by=1
    )
    db.add(billing_model)
    await db.flush()
    
    # Create package config
    package_config = PackageConfig(
        billing_model_id=billing_model.id,
        monthly_fixed=Decimal("300000.00"),
        included_trips=40,
        included_km=800,
        overage_per_trip=Decimal("150.00"),
        overage_per_km=Decimal("12.00"),
        peak_hour_multiplier=Decimal("1.2"),
        weekend_multiplier=Decimal("1.5"),
        night_shift_bonus=Decimal("500.00"),
        holiday_multiplier=Decimal("2.0")
    )
    db.add(package_config)
    
    # Create incentive rules
    incentive_rules = [
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Extra Hours Bonus",
            rule_type="extra_hours",
            parameters={"threshold": 10, "rate": 75.00, "description": "₹75 per extra hour beyond 200 hours"},
            description="Bonus for working extra hours beyond monthly threshold",
            is_active=True
        ),
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Performance Bonus",
            rule_type="performance",
            parameters={"target": 95, "amount": 5000.00, "metric": "on_time_percentage"},
            description="₹5000 bonus for maintaining 95%+ on-time delivery",
            is_active=True
        ),
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Extra KM Incentive",
            rule_type="extra_km",
            parameters={"threshold": 100, "rate": 5.00, "description": "₹5 per km beyond included"},
            description="Additional compensation for extra distance",
            is_active=True
        )
    ]
    db.add_all(incentive_rules)
    
    # Create surge rules
    surge_rules = [
        SurgeRule(
            billing_model_id=billing_model.id,
            rule_name="Peak Hour Surge",
            rule_type="time_based",
            multiplier=Decimal("1.5"),
            conditions={"days": [1, 2, 3, 4, 5], "hours": [8, 9, 10, 17, 18, 19]},
            priority=1,
            is_active=True
        ),
        SurgeRule(
            billing_model_id=billing_model.id,
            rule_name="Weekend Surge",
            rule_type="time_based",
            multiplier=Decimal("1.3"),
            conditions={"days": [6, 7], "hours": "all"},
            priority=2,
            is_active=True
        ),
        SurgeRule(
            billing_model_id=billing_model.id,
            rule_name="High Demand Surge",
            rule_type="demand_based",
            multiplier=Decimal("1.8"),
            conditions={"demand_threshold": 0.85, "area": "all"},
            priority=3,
            is_active=True
        )
    ]
    db.add_all(surge_rules)
    
    # Create penalties
    penalties = [
        Penalty(
            billing_model_id=billing_model.id,
            penalty_type="late_pickup",
            penalty_name="Late Pickup Penalty",
            amount=Decimal("200.00"),
            threshold=15,
            threshold_unit="minutes",
            description="₹200 penalty for pickups delayed by more than 15 minutes",
            is_active=True
        ),
        Penalty(
            billing_model_id=billing_model.id,
            penalty_type="cancellation",
            penalty_name="Late Cancellation Fee",
            amount=Decimal("500.00"),
            threshold=2,
            threshold_unit="hours",
            description="₹500 fee for cancellations within 2 hours of scheduled time",
            is_active=True
        ),
        Penalty(
            billing_model_id=billing_model.id,
            penalty_type="no_show",
            penalty_name="No Show Penalty",
            amount=Decimal("1000.00"),
            threshold=0,
            threshold_unit="count",
            description="₹1000 penalty for no-show incidents",
            is_active=True
        )
    ]
    db.add_all(penalties)
    
    # Create billing caps
    billing_cap = BillingCap(
        billing_model_id=billing_model.id,
        max_trips_per_day=15,
        max_km_per_trip=100,
        max_hours_per_trip=8,
        vehicle_capacity_limit=4
    )
    db.add(billing_cap)
    
    await db.commit()
    print(f"✓ Package Model created (ID: {billing_model.id})")
    return billing_model.id


async def seed_trip_model(db: AsyncSession, vendor_id: int = 2):
    """Seed Trip billing model with complete configuration"""
    print(f"\n🚗 Creating Trip Billing Model for Vendor {vendor_id}...")
    
    # Create billing model
    billing_model = BillingModel(
        vendor_id=vendor_id,
        model_type=BillingModelType.TRIP,
        contract_id=f"TRP-{vendor_id:04d}-2024",
        effective_date=datetime(2024, 2, 1),
        expiry_date=datetime(2025, 12, 31),
        renewal_terms="Quarterly review with rate adjustments based on fuel prices.",
        is_active=True,
        is_default=True,
        created_by=1
    )
    db.add(billing_model)
    await db.flush()
    
    # Create trip config
    trip_config = TripConfig(
        billing_model_id=billing_model.id,
        per_trip=Decimal("50.00"),
        per_km=Decimal("8.50"),
        per_hour=Decimal("75.00"),
        minimum_fare=Decimal("100.00"),
        peak_hour_multiplier=Decimal("1.3"),
        weekend_multiplier=Decimal("1.4"),
        waiting_charges=Decimal("5.00"),
        cancellation_fee=Decimal("300.00")
    )
    db.add(trip_config)
    
    # Create incentive rules for trip model
    incentive_rules = [
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Night Trip Bonus",
            rule_type="night_trips",
            parameters={"hours": [22, 23, 0, 1, 2, 3, 4, 5], "bonus_per_trip": 150.00},
            description="₹150 bonus per trip during night hours (10 PM - 6 AM)",
            is_active=True
        ),
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Loyalty Bonus",
            rule_type="loyalty",
            parameters={"min_trips_per_month": 100, "bonus": 3000.00},
            description="₹3000 monthly bonus for completing 100+ trips",
            is_active=True
        )
    ]
    db.add_all(incentive_rules)
    
    # Create penalties
    penalties = [
        Penalty(
            billing_model_id=billing_model.id,
            penalty_type="late_pickup",
            penalty_name="Delayed Pickup",
            amount=Decimal("150.00"),
            threshold=10,
            threshold_unit="minutes",
            description="₹150 penalty per delayed pickup",
            is_active=True
        )
    ]
    db.add_all(penalties)
    
    # Create billing caps
    billing_cap = BillingCap(
        billing_model_id=billing_model.id,
        max_trips_per_day=20,
        max_km_per_trip=80,
        max_hours_per_trip=6,
        vehicle_capacity_limit=6
    )
    db.add(billing_cap)
    
    await db.commit()
    print(f"✓ Trip Model created (ID: {billing_model.id})")
    return billing_model.id


async def seed_hybrid_model(db: AsyncSession, vendor_id: int = 3):
    """Seed Hybrid billing model with complete configuration"""
    print(f"\n🔀 Creating Hybrid Billing Model for Vendor {vendor_id}...")
    
    # Create billing model
    billing_model = BillingModel(
        vendor_id=vendor_id,
        model_type=BillingModelType.HYBRID,
        contract_id=f"HYB-{vendor_id:04d}-2024",
        effective_date=datetime(2024, 3, 1),
        expiry_date=datetime(2025, 12, 31),
        renewal_terms="Flexible hybrid model with quarterly optimization reviews.",
        is_active=True,
        is_default=True,
        created_by=1
    )
    db.add(billing_model)
    await db.flush()
    
    # Create hybrid config
    hybrid_config = HybridConfig(
        billing_model_id=billing_model.id,
        base_package=Decimal("200000.00"),
        included_trips=30,
        additional_per_trip=Decimal("120.00"),
        switch_threshold=30,
        hybrid_discount=Decimal("0.15"),
        bulk_trip_discount=Decimal("0.10"),
        per_km=Decimal("6.00")
    )
    db.add(hybrid_config)
    
    # Create incentive rules
    incentive_rules = [
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Volume Discount",
            rule_type="volume",
            parameters={"tier_1": {"min": 50, "discount": 0.05}, "tier_2": {"min": 80, "discount": 0.10}},
            description="Volume-based discount: 5% for 50+ trips, 10% for 80+ trips",
            is_active=True
        ),
        IncentiveRule(
            billing_model_id=billing_model.id,
            rule_name="Consistency Bonus",
            rule_type="consistency",
            parameters={"min_days_active": 25, "bonus": 2500.00},
            description="₹2500 bonus for operating 25+ days per month",
            is_active=True
        )
    ]
    db.add_all(incentive_rules)
    
    # Create surge rules
    surge_rules = [
        SurgeRule(
            billing_model_id=billing_model.id,
            rule_name="Holiday Premium",
            rule_type="holiday",
            multiplier=Decimal("2.0"),
            conditions={"holidays": ["2024-01-26", "2024-08-15", "2024-10-02", "2024-12-25"]},
            priority=1,
            is_active=True
        )
    ]
    db.add_all(surge_rules)
    
    # Create penalties
    penalties = [
        Penalty(
            billing_model_id=billing_model.id,
            penalty_type="cancellation",
            penalty_name="Customer Cancellation",
            amount=Decimal("400.00"),
            threshold=1,
            threshold_unit="hours",
            description="₹400 fee for cancellations within 1 hour",
            is_active=True
        )
    ]
    db.add_all(penalties)
    
    # Create billing caps
    billing_cap = BillingCap(
        billing_model_id=billing_model.id,
        max_trips_per_day=18,
        max_km_per_trip=90,
        max_hours_per_trip=7,
        vehicle_capacity_limit=5
    )
    db.add(billing_cap)
    
    await db.commit()
    print(f"✓ Hybrid Model created (ID: {billing_model.id})")
    return billing_model.id


async def seed_billing_suggestions(db: AsyncSession, billing_model_ids: list):
    """Seed billing suggestions for all vendors"""
    print(f"\n💡 Creating Billing Suggestions...")
    
    suggestions = [
        BillingSuggestion(
            billing_model_id=billing_model_ids[0],
            vendor_id=1,
            suggestion_type="rate_adjustment",
            category="rates",
            title="Increase Overage Per KM Rate",
            current_value="₹12.00/km",
            suggested_value="₹15.00/km",
            reason="Fuel costs have increased by 20% in the last quarter",
            business_justification="Current overage rate doesn't cover increased fuel costs. This adjustment maintains profitability while remaining competitive.",
            expected_impact="Increase monthly revenue by ₹8,000 - ₹12,000",
            status=BillingSuggestionStatus.PENDING
        ),
        BillingSuggestion(
            billing_model_id=billing_model_ids[0],
            vendor_id=1,
            suggestion_type="limit_adjustment",
            category="limits",
            title="Increase Included KM in Package",
            current_value="800 km",
            suggested_value="1000 km",
            reason="Average monthly usage is 950 km, causing frequent overages",
            business_justification="Better aligns package with actual usage patterns, improving customer satisfaction.",
            expected_impact="Reduce overage charges, improve retention",
            status=BillingSuggestionStatus.APPROVED,
            reviewed_by=1,
            reviewed_at=datetime.utcnow() - timedelta(days=5)
        ),
        BillingSuggestion(
            billing_model_id=billing_model_ids[1],
            vendor_id=2,
            suggestion_type="rate_adjustment",
            category="rates",
            title="Reduce Waiting Charges",
            current_value="₹5.00/min",
            suggested_value="₹3.00/min",
            reason="Customer complaints about high waiting charges",
            business_justification="Competitive analysis shows our waiting charges are 40% higher than market average.",
            expected_impact="Improved customer satisfaction, competitive positioning",
            status=BillingSuggestionStatus.REJECTED,
            reviewed_by=1,
            reviewed_at=datetime.utcnow() - timedelta(days=10),
            rejection_reason="Waiting charges compensate for driver idle time. Current rate is justified by operational costs."
        ),
        BillingSuggestion(
            billing_model_id=billing_model_ids[2],
            vendor_id=3,
            suggestion_type="incentive_addition",
            category="incentives",
            title="Add Weekend Warrior Bonus",
            current_value="No weekend incentive",
            suggested_value="₹200 per weekend trip",
            reason="Difficulty finding drivers on weekends",
            business_justification="Weekend operations are understaffed. This incentive will improve weekend availability.",
            expected_impact="Increase weekend driver availability by 30%",
            status=BillingSuggestionStatus.UNDER_REVIEW,
            reviewed_by=1,
            reviewed_at=datetime.utcnow() - timedelta(days=2)
        )
    ]
    
    db.add_all(suggestions)
    await db.commit()
    print(f"✓ Created {len(suggestions)} billing suggestions")


async def seed_payout_history(db: AsyncSession, billing_model_ids: list):
    """Seed payout history for the last 6 months"""
    print(f"\n💰 Creating Payout History...")
    
    payouts = []
    
    # Generate payouts for last 6 months for each vendor
    for idx, billing_model_id in enumerate(billing_model_ids):
        vendor_id = idx + 1
        
        for month_offset in range(6, 0, -1):
            billing_date = datetime.utcnow() - timedelta(days=month_offset * 30)
            billing_month = billing_date.strftime("%Y-%m")
            
            # Start and end dates
            billing_start = billing_date.replace(day=1)
            if billing_start.month == 12:
                billing_end = billing_start.replace(year=billing_start.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                billing_end = billing_start.replace(month=billing_start.month + 1, day=1) - timedelta(days=1)
            
            # Calculate amounts based on billing model type
            if idx == 0:  # Package model
                base_amount = Decimal("300000.00")
                incentives = Decimal("45500.00") + Decimal(month_offset * 100)
                extra_charges = Decimal("20250.00") + Decimal(month_offset * 50)
                trips_count = 127 + month_offset * 2
                total_km = 1850 + month_offset * 10
                total_hours = Decimal("190.5") + Decimal(month_offset)
            elif idx == 1:  # Trip model
                base_amount = Decimal("180000.00")
                incentives = Decimal("32000.00") + Decimal(month_offset * 80)
                extra_charges = Decimal("15000.00") + Decimal(month_offset * 40)
                trips_count = 145 + month_offset * 3
                total_km = 2100 + month_offset * 15
                total_hours = Decimal("210.0") + Decimal(month_offset)
            else:  # Hybrid model
                base_amount = Decimal("200000.00")
                incentives = Decimal("38000.00") + Decimal(month_offset * 90)
                extra_charges = Decimal("18500.00") + Decimal(month_offset * 45)
                trips_count = 135 + month_offset * 2
                total_km = 1950 + month_offset * 12
                total_hours = Decimal("200.0") + Decimal(month_offset)
            
            penalties = Decimal("500.00") if month_offset % 2 == 0 else Decimal("0.00")
            total_payout = base_amount + incentives + extra_charges - penalties
            
            # Determine status
            if month_offset >= 2:
                payout_status = PayoutStatus.PAID
                paid_date = billing_end + timedelta(days=7)
                payment_reference = f"PAY-{vendor_id:03d}-{billing_month.replace('-', '')}"
            elif month_offset == 1:
                payout_status = PayoutStatus.PROCESSING
                paid_date = None
                payment_reference = None
            else:
                payout_status = PayoutStatus.PENDING
                paid_date = None
                payment_reference = None
            
            payout = PayoutHistory(
                billing_model_id=billing_model_id,
                vendor_id=vendor_id,
                billing_month=billing_month,
                billing_start_date=billing_start,
                billing_end_date=billing_end,
                total_payout=total_payout,
                base_amount=base_amount,
                incentives=incentives,
                extra_charges=extra_charges,
                penalties_deducted=penalties,
                trips_count=trips_count,
                total_km=total_km,
                total_hours=total_hours,
                breakdown={
                    "base_calculation": {
                        "monthly_fixed": str(base_amount),
                        "trips": trips_count,
                        "km": total_km
                    },
                    "incentives_breakdown": {
                        "performance": str(incentives * Decimal("0.4")),
                        "extra_hours": str(incentives * Decimal("0.3")),
                        "night_trips": str(incentives * Decimal("0.3"))
                    },
                    "extra_charges_breakdown": {
                        "overage_trips": str(extra_charges * Decimal("0.6")),
                        "waiting_charges": str(extra_charges * Decimal("0.4"))
                    }
                },
                payout_status=payout_status,
                payment_method="bank_transfer" if payout_status == PayoutStatus.PAID else None,
                payment_reference=payment_reference,
                paid_date=paid_date
            )
            payouts.append(payout)
    
    db.add_all(payouts)
    await db.commit()
    print(f"✓ Created {len(payouts)} payout history records")


async def seed_all_data():
    """Seed all mock data"""
    print("🌱 Starting Database Seeding Process...\n")
    print("=" * 60)
    
    # Create tables
    await create_tables()
    
    # Create session
    async with AsyncSessionLocal() as db:
        # Seed billing models
        package_model_id = await seed_package_model(db, vendor_id=1)
        trip_model_id = await seed_trip_model(db, vendor_id=2)
        hybrid_model_id = await seed_hybrid_model(db, vendor_id=3)
        
        billing_model_ids = [package_model_id, trip_model_id, hybrid_model_id]
        
        # Seed billing suggestions
        await seed_billing_suggestions(db, billing_model_ids)
        
        # Seed payout history
        await seed_payout_history(db, billing_model_ids)
    
    print("\n" + "=" * 60)
    print("✅ Database seeding completed successfully!")
    print(f"\nCreated:")
    print(f"  • 3 Billing Models (Package, Trip, Hybrid)")
    print(f"  • 3 Package/Trip/Hybrid Configurations")
    print(f"  • 8 Incentive Rules")
    print(f"  • 5 Surge Rules")
    print(f"  • 6 Penalty Rules")
    print(f"  • 3 Billing Caps")
    print(f"  • 4 Billing Suggestions")
    print(f"  • 18 Payout History Records (6 months × 3 vendors)")
    print("\n🎉 Ready to test API endpoints!")


if __name__ == "__main__":
    asyncio.run(seed_all_data())
