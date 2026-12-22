from custom_components.see_time_light_plug.lib.domain.shared.custom_model import CustomModel


class SetPlugStateCommand(CustomModel):
    """Command to switch a plug on or off."""

    device_id: int
    on: bool
