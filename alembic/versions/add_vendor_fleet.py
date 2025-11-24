"""Add vehicles, drivers, and trips tables

Revision ID: add_vendor_fleet
Revises: 
Create Date: 2024-11-23

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'add_vendor_fleet'
down_revision = None  # Update this to the latest revision
branch_labels = None
depends_on = None


def upgrade():
    # Create vehicles table
    op.create_table(
        'vehicles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('vendor_id', sa.Integer(), nullable=False),
        sa.Column('vehicle_number', sa.String(length=20), nullable=False),
        sa.Column('vehicle_type', sa.String(length=50), nullable=False),
        sa.Column('capacity', sa.Integer(), server_default='4'),
        sa.Column('status', sa.String(length=20), server_default='active'),
        sa.Column('rating', sa.Numeric(precision=3, scale=2), server_default='0.0'),
        sa.Column('total_trips', sa.Integer(), server_default='0'),
        sa.Column('total_km', sa.Numeric(precision=10, scale=2), server_default='0.0'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_vehicles_id', 'vehicles', ['id'])
    op.create_index('ix_vehicles_vendor_id', 'vehicles', ['vendor_id'])
    op.create_index('ix_vehicles_vehicle_number', 'vehicles', ['vehicle_number'], unique=True)
    op.create_index('ix_vehicles_status', 'vehicles', ['status'])
    op.create_index('idx_vendor_status', 'vehicles', ['vendor_id', 'status'])
    
    # Create drivers table
    op.create_table(
        'drivers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('vendor_id', sa.Integer(), nullable=False),
        sa.Column('vehicle_id', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('phone', sa.String(length=15), nullable=False),
        sa.Column('license_number', sa.String(length=50), nullable=True),
        sa.Column('status', sa.String(length=20), server_default='active'),
        sa.Column('rating', sa.Numeric(precision=3, scale=2), server_default='0.0'),
        sa.Column('total_trips', sa.Integer(), server_default='0'),
        sa.Column('total_earnings', sa.Numeric(precision=12, scale=2), server_default='0.0'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='SET NULL')
    )
    op.create_index('ix_drivers_id', 'drivers', ['id'])
    op.create_index('ix_drivers_vendor_id', 'drivers', ['vendor_id'])
    op.create_index('ix_drivers_license_number', 'drivers', ['license_number'], unique=True)
    op.create_index('ix_drivers_status', 'drivers', ['status'])
    op.create_index('idx_vendor_status', 'drivers', ['vendor_id', 'status'])
    
    # Create trips table
    op.create_table(
        'trips',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('billing_model_id', sa.Integer(), nullable=False),
        sa.Column('client_id', sa.Integer(), nullable=False),
        sa.Column('vendor_id', sa.Integer(), nullable=False),
        sa.Column('driver_id', sa.Integer(), nullable=False),
        sa.Column('vehicle_id', sa.Integer(), nullable=False),
        sa.Column('employee_id', sa.Integer(), nullable=True),
        sa.Column('pickup_location', sa.String(length=200), nullable=False),
        sa.Column('dropoff_location', sa.String(length=200), nullable=False),
        sa.Column('waypoints', sa.Text(), nullable=True),
        sa.Column('distance', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('duration', sa.Integer(), nullable=False),
        sa.Column('trip_date', sa.DateTime(), nullable=False),
        sa.Column('trip_time', sa.String(length=10), nullable=True),
        sa.Column('calculated_amount', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('base_amount', sa.Numeric(precision=12, scale=2), server_default='0.0'),
        sa.Column('extra_charges', sa.Numeric(precision=12, scale=2), server_default='0.0'),
        sa.Column('status', sa.String(length=20), server_default='pending'),
        sa.Column('dispute_status', sa.String(length=20), nullable=True),
        sa.Column('dispute_reason', sa.Text(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['billing_model_id'], ['billing_models.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['driver_id'], ['drivers.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='RESTRICT')
    )
    op.create_index('ix_trips_id', 'trips', ['id'])
    op.create_index('ix_trips_billing_model_id', 'trips', ['billing_model_id'])
    op.create_index('ix_trips_client_id', 'trips', ['client_id'])
    op.create_index('ix_trips_vendor_id', 'trips', ['vendor_id'])
    op.create_index('ix_trips_trip_date', 'trips', ['trip_date'])
    op.create_index('ix_trips_status', 'trips', ['status'])
    op.create_index('idx_vendor_date', 'trips', ['vendor_id', 'trip_date'])
    op.create_index('idx_client_date', 'trips', ['client_id', 'trip_date'])
    op.create_index('idx_status_date', 'trips', ['status', 'trip_date'])


def downgrade():
    op.drop_table('trips')
    op.drop_table('drivers')
    op.drop_table('vehicles')
