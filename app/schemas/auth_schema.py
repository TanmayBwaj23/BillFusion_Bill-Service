"""
Authentication schemas for request/response validation
"""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime


class SignupRequest(BaseModel):
    """User signup request schema"""
    name: str = Field(..., min_length=2, max_length=200, description="Full name")
    email: EmailStr = Field(..., description="Email address")
    phone: str = Field(..., min_length=10, max_length=20, description="Phone number")
    password: str = Field(..., min_length=6, max_length=72, description="Password (6-72 characters, bcrypt limit)")
    
    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip()
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        # Remove spaces and common separators
        cleaned = v.replace(' ', '').replace('-', '').replace('(', '').replace(')', '')
        if not cleaned.isdigit() and not (cleaned.startswith('+') and cleaned[1:].isdigit()):
            raise ValueError('Phone number must contain only digits (and optional + prefix)')
        return v


class LoginRequest(BaseModel):
    """User login request schema"""
    identifier: str = Field(..., description="Email or name")
    password: str = Field(..., min_length=6, max_length=72, description="Password")


class UserResponse(BaseModel):
    """User response schema (without sensitive data)"""
    id: int
    name: str
    email: str
    phone_number: str
    role: str
    is_active: bool
    created_at: datetime
    
    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    """Authentication response schema"""
    user: UserResponse
    access_token: str
    token_type: str = "bearer"
    expires_in: Optional[int] = None  # Token expiry in seconds


class TokenData(BaseModel):
    """Token payload data"""
    user_id: Optional[int] = None
    role: Optional[str] = None
