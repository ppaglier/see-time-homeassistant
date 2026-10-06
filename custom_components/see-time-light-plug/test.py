import socket
import sys

from parsing import SmartPlugFrame

# Configuration du socket UDP
HOST = "0.0.0.0"  # Écoute sur toutes les interfaces réseau
PORT = 20003  # Port standard utilisé pour le broadcast des prises


def listen_smart_plug() -> None:
    print(f"Écoute des trames UDP sur le port {PORT}...")

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        # Permet de réutiliser le port si nécessaire
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))

        while True:
            try:
                data, addr = s.recvfrom(1024)  # Buffer de réception de 1024 octets

                # Tentative de parsing avec votre modèle Pydantic
                parsed_frame = SmartPlugFrame.from_raw_data(data)

                print(f"\n--- Trame reçue de {addr[0]}:{addr[1]} ---")
                print(parsed_frame.model_dump_json(indent=2, exclude={"unknown_blocks"}))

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
