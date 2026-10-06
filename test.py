import socket
import sys

from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame

# Configuration du socket UDP
HOST = "0.0.0.0"  # Écoute sur toutes les interfaces réseau
PORT = 20003  # Port standard utilisé pour le broadcast des prises


def compare_hex_frames(hex1: str, hex2: str) -> None:
    """Compare deux trames hexadécimales octet par octet et affiche chaque différence."""
    # Nettoyage et conversion en octets
    b1 = bytes.fromhex(hex1.replace(" ", ""))
    b2 = bytes.fromhex(hex2.replace(" ", ""))

    print("=== RAPPORT DE COMPARAISON DE TRAMES (OCTET PAR OCTET) ===")

    # 1. Comparaison des tailles
    print(f"Taille trame 1 : {len(b1)} octets")
    print(f"Taille trame 2 : {len(b2)} octets")
    if len(b1) != len(b2):
        print("⚠️ Attention : Les deux trames n'ont pas la même longueur !\n")
    else:
        print("Les deux trames ont la même longueur.\n")

    min_len = min(len(b1), len(b2))
    diff_count = 0

    print(f"{'Pos (Index)':<12} | {'Trame 1':<8} | {'Trame 2':<8} | {'Décimal (T1 -> T2)'}")
    print("-" * 55)

    # 2. Analyse strictement octet par octet
    for i in range(min_len):
        if b1[i] != b2[i]:
            diff_count += 1
            v1 = b1[i]
            v2 = b2[i]
            print(f"[{i:^10}]   | {v1:02X}       | {v2:02X}       | {v1} -> {v2}")

    print("-" * 55)
    print(f"Nombre total d'octets modifiés : {diff_count}")


def format_hex_dump(hex_str: str, bytes_per_line: int = 16) -> None:
    """Affiche un dump formaté d'une trame hexadécimale avec Hex, ASCII et Valeurs Décimales (LE)."""
    data = bytes.fromhex(hex_str.replace(" ", ""))

    header = f"{'Offset':<12} | {'Hexadecimal (16 octets)':<48} | {'ASCII':<18} | {'Décimal (UInt16 LE par paires)'}"
    print(header)
    print("-" * len(header))

    for i in range(0, len(data), bytes_per_line):
        chunk = data[i : i + bytes_per_line]
        offset_str = f"0x{i:04X} ({i:03d})"

        # Représentation Hexadécimale
        hex_parts = [f"{b:02X}" for b in chunk]
        hex_str_formatted = " ".join(hex_parts)
        hex_str_padded = f"{hex_str_formatted:<47}"

        # Représentation ASCII
        ascii_str = "".join([chr(b) if 32 <= b < 127 else "." for b in chunk])
        ascii_padded = f"{ascii_str:<16}"

        # Interprétation décimale (Little-Endian sur 2 octets)
        dec_pairs = []
        for j in range(0, len(chunk) - 1, 2):
            val = int.from_bytes(chunk[j : j + 2], byteorder="little")
            dec_pairs.append(f"[{i + j}]:{val}")
        dec_str = ", ".join(dec_pairs) if dec_pairs else "-"

        print(f"{offset_str:<12} | {hex_str_padded} | {ascii_padded} | {dec_str}")


def decode_smart_power(frame_data: bytes) -> float:
    """
    Décode la puissance en gérant potentiellement l'octet d'échelle (142)
    et les octets de mesure (143-144).
    """
    if len(frame_data) < 146:
        raise ValueError("Trame trop courte.")

    scale_byte = frame_data[142]
    raw_power = int.from_bytes(frame_data[143:145], byteorder="little")

    # Si l'octet 142 change en cas de forte charge, on peut ajuster ici :
    # Par exemple, si scale_byte indique un facteur particulier :
    multiplier = 1.0
    if scale_byte != 0:
        # Logique potentielle de l'octet d'échelle à affiner lors de vos tests
        pass

    power_watts = (raw_power * multiplier) / 1000.0
    return power_watts


def listen_smart_plug() -> None:
    print(f"Écoute des trames UDP sur le port {PORT}...")

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        # Permet de réutiliser le port si nécessaire
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))

        previous_hex: str | None = None  # Pour stocker la trame précédente et éviter les doublons
        while True:
            try:
                data, addr = s.recvfrom(1024)  # Buffer de réception de 1024 octets

                # Tentative de parsing avec votre modèle Pydantic
                parsed_frame = SmartPlugFrame.from_raw_data(data)

                print(f"\n--- Trame reçue de {addr[0]}:{addr[1]} ---")
                # print(parsed_frame.model_dump_json(indent=2, exclude={"unknown_blocks"}))
                # print(parsed_frame.model_dump_json(indent=2, include={"unknown_blocks"}))

                # Create a single hex string from all unknown blocks for comparison
                all_hex = ""
                all_hex_bytes = b""
                for block in parsed_frame.unknown_blocks:
                    # Fill gaps with 0
                    all_hex_bytes = bytes.fromhex(all_hex)
                    if block.start > len(all_hex_bytes):
                        gap_size = block.start - len(all_hex_bytes)
                        all_hex += "00" * gap_size
                    all_hex += block.hex_data

                if previous_hex:
                    compare_hex_frames(previous_hex, all_hex)
                previous_hex = all_hex

                format_hex_dump(all_hex)

            except KeyboardInterrupt:
                print("\n[*] Arrêt du script.")
                sys.exit(0)
            except ValueError as e:
                # Ignore ou log les trames trop courtes / invalides
                print(f"Trame ignorée de {addr[0]} : {e}")  # pyright: ignore[reportPossiblyUnboundVariable]
            except Exception as e:
                print(f"Erreur de traitement : {e}")

            # sys.exit(0)


if __name__ == "__main__":
    listen_smart_plug()
