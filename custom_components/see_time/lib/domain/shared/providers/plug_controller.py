from abc import ABC, abstractmethod


class PlugController(ABC):
    """Port: log in to a plug and set its state, or just verify credentials."""

    @abstractmethod
    def set_state(self, *, device_id: int, on: bool) -> None:
        """Switch the plug on or off. Raises a SeeTime*Exception if the plug does not accept the command."""
        ...

    @abstractmethod
    def verify_credentials(self, *, device_id: int) -> None:
        """Log in and disconnect, without touching the state. Raises on rejection."""
        ...
