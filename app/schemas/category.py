from pydantic import BaseModel, ConfigDict, Field

from app.models import CategoryType


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    type: CategoryType


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: CategoryType
