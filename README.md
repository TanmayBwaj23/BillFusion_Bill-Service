# BillFusion Billing Service

A comprehensive billing model service for the BillFusion Unified Billing & Reporting Platform. Supports three distinct billing models: **Package**, **Trip**, and **Hybrid** with advanced features including surge pricing, incentive rules, penalties, and vendor suggestion management.

## 🚀 Features

### Billing Models
- **Package Model**: Fixed monthly cost with included trips/km and overage rates
- **Trip Model**: Pay-per-use model with per-trip, per-km, and per-hour rates
- **Hybrid Model**: Combination of base package with additional trip charges

### Advanced Capabilities
- ✅ **Surge Pricing**: Time-based and demand-based dynamic pricing
- ✅ **Incentive Rules**: Performance bonuses, extra hours, loyalty rewards
- ✅ **Penalty Management**: Late pickup, cancellations, no-show penalties
- ✅ **Billing Suggestions**: Vendor-initiated billing change requests
- ✅ **Payout Management**: Automated payout calculation and history tracking
- ✅ **Cost Simulation**: Calculate costs without affecting actual billing
- ✅ **Client Visibility**: Read-only billing transparency for clients

## 📁 Project Structure

```
billing-service/
├── app/
│   ├── api/
│   │   └── v1/              # API endpoints
│   ├── core/
│   │   ├── config.py        # Configuration management
│   │   └── database.py      # Database setup
│   ├── models/
│   │   └── billing_models.py # Database models
│   ├── schemas/
│   │   ├── package_schema.py
│   │   ├── trip_schema.py
│   │   ├── hybrid_schema.py
│   │   └── billing_schema.py
│   ├── services/
│   │   ├── package_calculator.py
│   │   ├── trip_calculator.py
│   │   └── hybrid_calculator.py
│   └── main.py             # FastAPI application
├── tests/                  # Test suite
├── alembic/               # Database migrations
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 🛠️ Technology Stack

- **Framework**: FastAPI 0.115+
- **Database**: PostgreSQL 15+ (async with asyncpg)
- **Cache**: Redis 7+
- **ORM**: SQLAlchemy 2.0 (async)
- **Validation**: Pydantic 2.0+
- **Containerization**: Docker & Docker Compose

## 📋 Prerequisites

- Docker and Docker Compose
- Python 3.11+ (for local development)
- PostgreSQL 15+ (if running locally)
- Redis 7+ (if running locally)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd d:/Projects/BillPlatform/billing-service
cp .env.example .env
# Edit .env with your configuration
```

### 2. Start with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

### 3. Access Services

- **Billing Service API**: http://localhost:8001
- **API Documentation**: http://localhost:8001/docs
- **Health Check**: http://localhost:8001/health
- **Database**: localhost:5433
- **Redis**: localhost:6380

## 📊 Database Models

### Core Models

1. **BillingModel** - Main billing configuration linking vendor to their model
2. **PackageConfig** - Package model specific configuration
3. **TripConfig** - Trip model specific configuration
4. **HybridConfig** - Hybrid model specific configuration

### Supporting Models

5. **IncentiveRule** - Bonus and incentive rules (JSON-based)
6. **SurgeRule** - Dynamic surge pricing rules
7. **Penalty** - Penalty structure for violations
8. **BillingCap** - Operational limits and caps
9. **BillingSuggestion** - Vendor suggestion workflow
10. **PayoutHistory** - Historical payout records

## 🔧 Development

### Local Development (without Docker)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql+asyncpg://postgres:postgres123@localhost:5433/billfusion_billing"
export REDIS_URL="redis://localhost:6380/1"
export SECRET_KEY="your-secret-key"

# Run migrations
alembic upgrade head

# Run application
uvicorn app.main:app --reload --port 8001
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

## 📡 API Endpoints

### Package Model
- `POST /api/v1/billing/package` - Create package configuration
- `GET /api/v1/billing/package/{id}` - Get package details
- `PUT /api/v1/billing/package/{id}` - Update package
- `POST /api/v1/billing/package/calculate` - Calculate package cost

### Trip Model
- `POST /api/v1/billing/trip` - Create trip configuration
- `GET /api/v1/billing/trip/{id}` - Get trip details
- `PUT /api/v1/billing/trip/{id}` - Update trip
- `POST /api/v1/billing/trip/calculate` - Calculate trip cost

### Hybrid Model
- `POST /api/v1/billing/hybrid` - Create hybrid configuration
- `GET /api/v1/billing/hybrid/{id}` - Get hybrid details
- `PUT /api/v1/billing/hybrid/{id}` - Update hybrid
- `POST /api/v1/billing/hybrid/calculate` - Calculate hybrid cost

### Billing Management
- `GET /api/v1/billing/models` - List all billing models
- `GET /api/v1/billing/vendor/{vendor_id}` - Get vendor config
- `POST /api/v1/billing/suggestions` - Submit suggestion
- `GET /api/v1/billing/suggestions/{vendor_id}` - Get suggestions
- `PUT /api/v1/billing/suggestions/{id}/approve` - Approve suggestion
- `PUT /api/v1/billing/suggestions/{id}/reject` - Reject suggestion

### Payouts
- `GET /api/v1/payout/current/{vendor_id}` - Get current month payout
- `GET /api/v1/payout/history/{vendor_id}` - Get payout history
- `POST /api/v1/payout/calculate` - Calculate payout
- `GET /api/v1/payout/statement/{payout_id}` - Generate statement
- `POST /api/v1/payout/export` - Export payout data

## 🧮 Calculator Services

### Package Calculator

```python
from app.services.package_calculator import PackageCalculator
from app.schemas.package_schema import PackageConfigCreate, PackageCalculationRequest

# Create config
config = PackageConfigCreate(
    monthly_fixed=300000,
    included_trips=40,
    included_km=800,
    overage_per_trip=150,
    overage_per_km=12,
    peak_hour_multiplier=1.2,
    weekend_multiplier=1.5
)

# Initialize calculator
calculator = PackageCalculator(config)

# Calculate cost
request = PackageCalculationRequest(
    trips=45,
    distance=900,
    peak_hours_trips=10,
    weekend_trips=5
)

result = calculator.calculate(request)
print(f"Total Cost: {result.total_cost}")
```

### Trip Calculator

```python
from app.services.trip_calculator import TripCalculator

# Calculate single trip
cost_details = calculator.calculate_single_trip_cost(
    distance_km=25,
    duration_hours=1.5,
    is_peak_hour=True,
    waiting_minutes=10
)
```

### Hybrid Calculator

```python
from app.services.hybrid_calculator import HybridCalculator

# Compare with package model
comparison = calculator.compare_with_package_model(
    trips=50,
    distance=1000,
    package_monthly_cost=350000
)
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_package_calculator.py

# Run with verbose output
pytest -v
```

## 🔒 Security

- JWT token authentication (integrated with auth-service)
- Role-based access control (RBAC)
- Input validation with Pydantic
- SQL injection protection via SQLAlchemy
- Rate limiting (planned)
- Audit logging (planned)

## 📈 Future Enhancements

- [ ] Complete API endpoint implementation
- [ ] Add rate limiting middleware
- [ ] Implement caching layer
- [ ] Add Prometheus metrics
- [ ] Create Grafana dashboards
- [ ] Implement notification service integration
- [ ] Add webhook support for events
- [ ] Create bulk operations API
- [ ] Add data export functionality (PDF/Excel)
- [ ] Implement audit logging

## 🤝 Integration

### With Auth Service
Billing service integrates with auth-service for:
- User authentication
- Role validation
- Vendor ID resolution

### With Frontend
Frontend consumes billing service APIs for:
- Billing configuration display
- Cost calculation and simulation
- Suggestion submission and tracking
- Payout visibility

## 📝 License

This project is part of the BillFusion platform.

## 📧 Support

For issues or questions:
- Create an issue in the repository
- Contact: support@billfusion.com
