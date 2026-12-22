from custom_components.see_time_light_plug.lib.domain.shared.custom_model import CustomModel


class VerifyCredentialsCommand(CustomModel):
    """Command to check control credentials against a plug, without changing its state."""

    device_id: int
