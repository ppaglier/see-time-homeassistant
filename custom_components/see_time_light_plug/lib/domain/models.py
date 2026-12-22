from binascii import crc_hqx
from datetime import UTC, datetime
from ipaddress import IPv4Address
from typing import Any

from pydantic import BaseModel

MAGIC_NUMBER = b"\xfe\xf0"
CRC_SIZE = 4
CRC_SEED = 0x1021

# Configuration centralisée des champs connus de la trame
FRAME_SCHEMA: dict[str, dict[str, Any]] = {
    "magic_number": {"start": 0, "size": 2},  # 0 -> 1
    "data_length": {"start": 2, "size": 2},  # 2 -> 3
    "uptime_ticks": {"start": 12, "size": 2},  # 12 -> 13
    "device_id": {"start": 18, "size": 4},  # 18 -> 21
    "timestamp": {"start": 24, "size": 4},  # 24 -> 27
    "device_name": {"start": 42, "size": 32},  # 42 -> 73
    "sharing_disabled": {"start": 76, "size": 1},  # 76 -> 76
    "ip_address": {"start": 77, "size": 4},  # 77 -> 80
    "mac_address": {"start": 81, "size": 6},  # 81 -> 86
    "hostname": {"start": 96, "size": 15},  # 96 -> 110
    "is_on": {"start": 135, "size": 1},  # 135 -> 135
    "power": {"start": 143, "size": 3},  # 143 -> 145
    "checksum": {"start": -4, "size": 4},  # data_length -> data_length-4 (les 4 derniers octets)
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

    magic_number: str
    data_length: int
    uptime_ticks: int
    device_id: int
    timestamp: datetime
    device_name: str
    hostname: str
    sharing_disabled: bool
    ip_address: IPv4Address
    mac_address: str
    is_on: bool
    power: float
    checksum: str

    unknown_blocks: list[UnknownField] = []

    @classmethod
    def from_raw_data(cls, data: bytes) -> "SmartPlugFrame":
        MIN_LENGTH = 155
        if len(data) < MIN_LENGTH:
            raise ValueError(f"Trame trop courte : {len(data)} octets reçus (minimum {MIN_LENGTH} attendus).")
        if not data.startswith(MAGIC_NUMBER):
            raise ValueError(f"Trame inconnue : elle ne commence pas par {MAGIC_NUMBER.hex().upper()}.")

        # Seule la première moitié du checksum est vérifiable : un CRC-16 du reste de la trame.
        # La seconde moitié dépend d'une clé inconnue.
        expected_crc = crc_hqx(data[:-CRC_SIZE], CRC_SEED).to_bytes(2, byteorder="little")
        if data[-CRC_SIZE:-2] != expected_crc:
            raise ValueError("Trame corrompue : CRC incorrect.")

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

        # --- Magic Number ---
        cfg = FRAME_SCHEMA["magic_number"]
        skip_to(cfg["start"])
        magic_number = consume(cfg["size"]).hex().upper()

        # --- Data Length ---
        cfg = FRAME_SCHEMA["data_length"]
        skip_to(cfg["start"], "magic_number")
        data_length = int.from_bytes(consume(cfg["size"]), byteorder="little")

        if data_length != len(data):
            raise ValueError(f"Longueur de trame incohérente : {data_length} attendu, {len(data)} reçu.")

        # --- Uptime Ticks ---
        cfg = FRAME_SCHEMA["uptime_ticks"]
        skip_to(cfg["start"], "data_length")
        uptime_ticks = int.from_bytes(consume(cfg["size"]), byteorder="little")

        # --- Device ID ---
        # Big-endian: the control frames (TCP port 10000) carry this field in the same byte order.
        cfg = FRAME_SCHEMA["device_id"]
        skip_to(cfg["start"], "uptime_ticks")
        device_id = int.from_bytes(consume(cfg["size"]), byteorder="big")

        # --- Timestamp ---
        cfg = FRAME_SCHEMA["timestamp"]
        skip_to(cfg["start"], "device_id")
        timestamp = datetime.fromtimestamp(int.from_bytes(consume(cfg["size"]), byteorder="little"), tz=UTC)

        # --- Device Name ---
        cfg = FRAME_SCHEMA["device_name"]
        skip_to(cfg["start"], "timestamp")
        device_name = consume(cfg["size"]).rstrip(b"\x00").decode("utf-8", errors="ignore")

        # --- Sharing Enabled ---
        cfg = FRAME_SCHEMA["sharing_disabled"]
        skip_to(cfg["start"], "device_name")
        sharing_disabled = bool(int.from_bytes(consume(cfg["size"]), byteorder="little"))

        # --- IP Address ---
        cfg = FRAME_SCHEMA["ip_address"]
        skip_to(cfg["start"], "sharing_disabled")
        ip_address = IPv4Address(consume(cfg["size"]))

        # --- MAC Address ---
        cfg = FRAME_SCHEMA["mac_address"]
        skip_to(cfg["start"], "ip_address")
        mac_bytes = consume(cfg["size"])
        raw_mac = mac_bytes.hex().upper()
        mac_address = ":".join(raw_mac[i : i + 2] for i in range(0, 12, 2)) if len(raw_mac) == 12 else raw_mac

        # --- Hostname ---
        cfg = FRAME_SCHEMA["hostname"]
        skip_to(cfg["start"], "mac_address")
        hostname = consume(cfg["size"]).rstrip(b"\x00").decode("utf-8", errors="ignore")

        # --- Is On (État allumé/éteint) ---
        cfg = FRAME_SCHEMA["is_on"]
        skip_to(cfg["start"], "hostname")
        is_on = bool(int.from_bytes(consume(cfg["size"]), byteorder="little"))

        # --- Power (Puissance instantanée en Watts) ---
        cfg = FRAME_SCHEMA["power"]
        skip_to(cfg["start"], "is_on")
        raw_power = int.from_bytes(consume(cfg["size"]), byteorder="little")
        power = raw_power / 1000.0  # Conversion de mW à W

        # --- Checksum final ---
        cfg = FRAME_SCHEMA["checksum"]
        skip_to(cfg["start"], "power")
        checksum = consume(cfg["size"]).hex().upper()

        return cls(
            raw_data=data.hex().upper(),
            magic_number=magic_number,
            data_length=data_length,
            uptime_ticks=uptime_ticks,
            device_id=device_id,
            timestamp=timestamp,
            device_name=device_name,
            hostname=hostname,
            sharing_disabled=sharing_disabled,
            ip_address=ip_address,
            mac_address=mac_address,
            is_on=is_on,
            power=power,
            checksum=checksum,
            unknown_blocks=unknown_blocks,
        )
