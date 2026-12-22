from abc import ABC, abstractmethod
from copy import deepcopy
from typing import Any, Generic, Self, TypeVar

from custom_components.see_time_light_plug.lib.domain.shared.custom_model import CustomModel

T = TypeVar("T", bound=CustomModel)


class GenericBuilder(ABC, Generic[T]):
    """Generic, immutable builder for a domain model. Tests use it to create data."""

    DEFAULT_VALUES: T

    def __init__(self, props: dict | None = None) -> None:
        self.props = deepcopy({**self.DEFAULT_VALUES.model_dump(exclude_unset=True), **(props or {})})

    def _get_value(self, key: str) -> Any:
        """Get the value of a key in the props."""
        return deepcopy(self.props.get(key))

    def _set_values(self, props: dict) -> Self:
        """Return a copy with the given props set."""
        copy = deepcopy(self)
        for key, value in props.items():
            copy.props[key] = value
        return copy

    def _set_value(self, key: str, value: Any) -> Self:
        """Return a copy with one prop set."""
        return self._set_values({key: value})

    @abstractmethod
    def build(self) -> T:
        """Build the model."""
        ...
