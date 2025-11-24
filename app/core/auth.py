"""
JWT Authentication Middleware for Billing Service
Verifies tokens from Auth Service and extracts user information
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from typing import Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db
from app.models.client_models import ClientEmployee

# JWT Configuration - must match token creation settings
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = settings.ALGORITHM

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, any]:
    """
    Verify JWT token and extract user information
    
    Returns:
        dict: {
            "user_id": str,
            "email": str,
            "role": str,  # client, vendor, employee, admin
            "employee_id": str | None  # Only for employees
        }
    
    Raises:
        HTTPException: If token is invalid or expired
    """
    token = credentials.credentials
    
    try:
        # Decode JWT token (no audience check since our tokens don't include it)
        payload = jwt.decode(
            token, 
            SECRET_KEY, 
            algorithms=[ALGORITHM]
        )
        
        # Extract user information
        user_id: str = payload.get("user_id")
        if not user_id:
            user_id = payload.get("sub")
        email: str = payload.get("email")
        role: str = payload.get("role", "").lower()
        
        # Get employee_id from token metadata
        # Auth service should include this for employee users
        employee_id: Optional[str] = payload.get("employee_id")
        
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return {
            "user_id": user_id,
            "email": email,
            "role": role,
            "employee_id": employee_id,
        }
    
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_employee(
    current_user: Dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> str:
    """
    Get current employee ID, ensuring user is an employee
    
    Returns:
        str: Employee ID (e.g., "EMP001")
    
    Raises:
        HTTPException: If user is not an employee or employee_id is missing
    """
    # Case-insensitive role check (database has EMPLOYEE, token may have employee)
    if current_user["role"].lower() != "employee":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Employee role required. Current role: {current_user['role']}"
        )
    
    # Try to get from token first
    employee_id = current_user.get("employee_id")
    
    # If not in token, look up in database by email
    if not employee_id:
        email = current_user.get("email")
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not found in token"
            )
            
        result = await db.execute(
            select(ClientEmployee).where(ClientEmployee.email == email)
        )
        employee = result.scalar_one_or_none()
        
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Employee profile not found for email {email}"
            )
            
        employee_id = employee.employee_id
    
    return employee_id


async def get_current_client(
    current_user: Dict = Depends(get_current_user)
) -> str:
    """
    Get current client user ID, ensuring user is a client
    
    Returns:
        str: User ID
    
    Raises:
        HTTPException: If user is not a client
    """
    # Case-insensitive role check
    if current_user["role"].lower() != "client":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Client role required. Current role: {current_user['role']}"
        )
    
    return current_user["user_id"]


async def get_current_vendor(
    current_user: Dict = Depends(get_current_user)
) -> str:
    """
    Get current vendor user ID, ensuring user is a vendor
    
    Returns:
        str: User ID
    
    Raises:
        HTTPException: If user is not a vendor
    """
    # Case-insensitive role check
    if current_user["role"].lower() != "vendor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Vendor role required. Current role: {current_user['role']}"
        )
    
    return current_user["user_id"]


async def require_role(
    required_roles: list[str],
    current_user: Dict = Depends(get_current_user)
) -> Dict:
    """
    Require user to have one of the specified roles
    
    Args:
        required_roles: List of allowed roles
    
    Returns:
        dict: Current user information
    
    Raises:
        HTTPException: If user doesn't have required role
    """
    # Case-insensitive role check
    normalized_required_roles = [role.lower() for role in required_roles]
    current_role = current_user["role"].lower()
    
    if current_role not in normalized_required_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required roles: {', '.join(required_roles)}. Current role: {current_user['role']}"
        )
    
    return current_user
