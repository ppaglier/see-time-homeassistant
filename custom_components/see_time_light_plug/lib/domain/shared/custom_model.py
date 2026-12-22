from pydantic import BaseModel, ConfigDict


class CustomModel(BaseModel):
    """BaseModel with the shared configuration of every domain model."""

    model_config = ConfigDict(
        arbitrary_types_allowed=True,
        from_attributes=True,
        str_strip_whitespace=True,
    )
