"""
Authentication endpoints for user signup and login
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.core.database import get_db
from app.models.user_models import User, UserRole
from app.schemas.auth_schema import SignupRequest, LoginRequest, AuthResponse, UserResponse
from app.utils.auth_utils import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

router = APIRouter()


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    signup_data: SignupRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user
    
    - Creates a new user account with default 'employee' role
    - Validates email uniqueness
    - Hashes password before storage
    - Returns JWT token for immediate login
    """
    # Check if email already exists
    result = await db.execute(
        select(User).where(User.email == signup_data.email)
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user with hashed password
    hashed_pwd = hash_password(signup_data.password)
    new_user = User(
        name=signup_data.name,
        email=signup_data.email,
        password=hashed_pwd,
        phone_number=signup_data.phone,
        role=UserRole.EMPLOYEE,  # Default role
        is_active=True
    )
    
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    
    # Generate access token
    access_token = create_access_token(
        data={"user_id": new_user.id, "role": new_user.role.value}
    )
    
    # Return user data and token
    return AuthResponse(
        user=UserResponse.model_validate(new_user),
        access_token=access_token,
        token_type="bearer",
        expires_in=1800  # 30 minutes in seconds
    )


@router.post("/login", response_model=AuthResponse)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user and return JWT token
    
    - Accepts email or name as identifier
    - Verifies password
    - Returns JWT token with user details
    """
    # Find user by email or name
    result = await db.execute(
        select(User).where(
            or_(
                User.email == login_data.identifier,
                User.name == login_data.identifier
            )
        )
    )
    user = result.scalar_one_or_none()
    
    # Validate user exists and password is correct
    if not user or not verify_password(login_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email/name or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive"
        )
    
    # Generate access token
    token_data = {"user_id": user.id, "role": user.role.value}
    
    # If user is an employee, fetch employee_id
    if user.role == UserRole.EMPLOYEE:
        # Import here to avoid circular imports if any
        from app.models.client_models import ClientEmployee
        
        emp_result = await db.execute(
            select(ClientEmployee).where(ClientEmployee.email == user.email)
        )
        employee = emp_result.scalar_one_or_none()
        if employee:
            token_data["employee_id"] = employee.employee_id
            
    access_token = create_access_token(data=token_data)
    
    # Return user data and token
    return AuthResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        token_type="bearer",
        expires_in=1800  # 30 minutes in seconds
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user's information
    
    - Requires valid JWT token
    - Returns user details without sensitive data
    """
    return UserResponse.model_validate(current_user)
