from pydantic import BaseModel, ConfigDict, Field


class ResourceCreate(BaseModel):
    """Request payload for creating a bookable resource."""

    name: str = Field(min_length=1)


class ResourceResponse(BaseModel):
    """Response representation of a Resource."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool


class BookingCreate(BaseModel):
    """Request payload for booking a resource slot."""

    resource_id: int = Field(gt=0)
    user_id: str = Field(min_length=1)
    start_ts: int = Field(ge=0)
    end_ts: int = Field(gt=0)


class BookingResponse(BaseModel):
    """Response representation of a Booking."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    resource_id: int
    user_id: str
    start_ts: int
    end_ts: int
    status: str
    created_at: int
