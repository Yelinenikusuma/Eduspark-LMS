from typing import Optional
from pydantic import BaseModel, Field, field_validator


class StudentRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=190)
    phone: str = Field(..., min_length=7, max_length=30)
    college_name: str = Field(..., min_length=2, max_length=250)
    qualification: str = Field(..., min_length=2, max_length=200)
    graduation_year: int = Field(..., ge=1990, le=2035)
    technical_background: Optional[str] = Field(None, max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def norm_email(cls, v: str) -> str:
        return v.strip().lower()


class TeacherRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=190)
    phone: str = Field(..., min_length=7, max_length=30)
    qualification: str = Field(..., min_length=2, max_length=200)
    years_of_experience: float = Field(..., ge=0, le=60)
    specialization: str = Field(..., min_length=2, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def norm_email(cls, v: str) -> str:
        return v.strip().lower()


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def norm_email(cls, v: str) -> str:
        return v.strip().lower()


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    avatar_url: Optional[str] = Field(None, max_length=500)
    # Student permitted fields only (cannot change batch, course, or status)
    college_name: Optional[str] = Field(None, max_length=250)
    qualification: Optional[str] = Field(None, max_length=200)
    city: Optional[str] = Field(None, max_length=120)
    technical_background: Optional[str] = Field(None, max_length=255)
    bio: Optional[str] = None
    github_url: Optional[str] = Field(None, max_length=300)
    linkedin_url: Optional[str] = Field(None, max_length=300)
    # Teacher permitted fields
    specialization: Optional[str] = Field(None, max_length=200)
    years_of_experience: Optional[float] = Field(None, ge=0, le=60)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)
