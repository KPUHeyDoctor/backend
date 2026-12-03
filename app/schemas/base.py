"""Base Pydantic schema classes enforcing Python `snake_case` internals with camelCase JSON aliases."""

from pydantic import BaseModel, ConfigDict

from app.core.utils import snake_to_camel


class CamelSchema(BaseModel):
    """Base DTO using `snake_case` Python attributes while serializing/parsing `camelCase` JSON."""

    model_config = ConfigDict(
        alias_generator=snake_to_camel,
        populate_by_name=True,
        from_attributes=True,
    )
