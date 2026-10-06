from datetime import datetime
from ipaddress import IPv4Address
from typing import Any

from pydantic import BaseModel

# Configuration centralisée des champs connus de la trame
FRAME_SCHEMA: dict[str, dict[str, Any]] = {
    "timestamp": {"start": 24, "size": 4},
    "device_name": {"start": 42, "size": 32},
    "ip_address": {"start": 77, "size": 4},
    "mac_address": {"start": 81, "size": 6},
    # Le hostname est géré dynamiquement par recherche de "STPlug_" mais configuré ici pour la forme
    "hostname": {"start_with": b"STPlug_", "size": 15},
    "is_on": {"start": 135, "size": 1},
    "checksum": {"start": -4, "size": 4},
}


class UnknownField(BaseModel):
    """Représente un bloc d'octets non identifié dans la trame."""

    start: int
    end: int
    size: int
    previous_field: str | None = None
    hex_data: str
    ascii_preview: str


class SmartPlugFrame(BaseModel):
    """Modèle de données pour représenter une trame de prise intelligente."""

    raw_data: str

    timestamp: datetime
    device_name: str
    hostname: str
    ip_address: IPv4Address
    mac_address: str
    is_on: bool
    checksum: str

    unknown_blocks: list[UnknownField] = []

    @classmethod
    def from_raw_data(cls, data: bytes) -> "SmartPlugFrame":
        MIN_LENGTH = 155
        if len(data) < MIN_LENGTH:
            raise ValueError(f"Trame trop courte : {len(data)} octets reçus (minimum {MIN_LENGTH} attendus).")

        # --- Initialisation du curseur et des blocs inconnus ---
        cursor = 0
        unknown_blocks: list[UnknownField] = []

        def consume(length: int) -> bytes:
            """Lit un bloc de taille fixe et avance automatiquement le curseur."""
            nonlocal cursor
            chunk = data[cursor : cursor + length]
            cursor += length
            return chunk

        def skip_to(target_idx: int, previous_field: str | None = None) -> None:
            """Saute jusqu'à l'index cible en enregistrant tout l'écart dans les blocs inconnus."""
            nonlocal cursor

            if target_idx < 0:
                target_idx = len(data) + target_idx  # Gestion des index négatifs pour le checksum

            if target_idx > cursor:
                raw_chunk = data[cursor:target_idx]
                unknown_blocks.append(
                    UnknownField(
                        start=cursor,
                        end=target_idx,
                        size=target_idx - cursor,
                        previous_field=previous_field,
                        hex_data=raw_chunk.hex().upper(),
                        ascii_preview="".join([chr(b) if 32 <= b < 127 else "." for b in raw_chunk]),
                    )
                )
                cursor = target_idx

        # --- Timestamp ---
        cfg = FRAME_SCHEMA["timestamp"]
        skip_to(cfg["start"])
        timestamp = datetime.fromtimestamp(int.from_bytes(consume(cfg["size"]), byteorder="little"))

        # --- Device Name ---
        cfg = FRAME_SCHEMA["device_name"]
        skip_to(cfg["start"], "timestamp")
        device_name = consume(cfg["size"]).rstrip(b"\x00").decode("utf-8", errors="ignore")

        # --- IP Address ---
        cfg = FRAME_SCHEMA["ip_address"]
        skip_to(cfg["start"], "device_name")
        ip_address = IPv4Address(consume(cfg["size"]))

        # --- MAC Address ---
        cfg = FRAME_SCHEMA["mac_address"]
        skip_to(cfg["start"], "ip_address")
        mac_bytes = consume(cfg["size"])
        raw_mac = mac_bytes.hex().upper()
        mac_address = ":".join(raw_mac[i : i + 2] for i in range(0, 12, 2)) if len(raw_mac) == 12 else raw_mac

        # --- Hostname (Recherche dynamique via marqueur) ---
        cfg = FRAME_SCHEMA["hostname"]
        host_idx = data.find(cfg["start_with"], cursor)
        if host_idx != -1:
            skip_to(host_idx, "mac_address")
        hostname = consume(cfg["size"]).rstrip(b"\x00").decode("utf-8", errors="ignore")

        # --- Is On (État allumé/éteint) ---
        cfg = FRAME_SCHEMA["is_on"]
        skip_to(cfg["start"], "hostname")
        is_on = bool(int.from_bytes(consume(cfg["size"]), byteorder="little"))

        # --- Checksum final ---
        cfg = FRAME_SCHEMA["checksum"]
        skip_to(cfg["start"], "is_on")
        checksum = consume(cfg["size"]).hex().upper()

        return cls(
            raw_data=data.hex().upper(),
            timestamp=timestamp,
            device_name=device_name,
            hostname=hostname,
            ip_address=ip_address,
            mac_address=mac_address,
            is_on=is_on,
            checksum=checksum,
            unknown_blocks=unknown_blocks,
        )


# --- Exemple d'utilisation ---
if __name__ == "__main__":
    raw_frame = "FEF09F0004000200000000005F13010000005A2420000000F20DC46A00000000000000000000F0FE0C00507269736520636F6E6E656374C3A90000000000000000000000000000000000010200C0A8014668C63A9883ED0000000000000003025354506C75675F3833454400000000000000000000000000000000000000000002040000150003010000000000000000000000000000000000000090E4E658"  # noqa: E501

    data = bytes.fromhex(raw_frame.replace(" ", ""))
    parsed_data = SmartPlugFrame.from_raw_data(data)
    print(parsed_data.model_dump_json(indent=2))
