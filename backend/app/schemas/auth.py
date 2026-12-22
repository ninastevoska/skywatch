"""Request and response schemas for user authentication."""

from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    SecretStr,
    StringConstraints,
)


Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
    ),
]


class UserRegister(BaseModel):
    first_name: Name
    last_name: Name
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=15, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)