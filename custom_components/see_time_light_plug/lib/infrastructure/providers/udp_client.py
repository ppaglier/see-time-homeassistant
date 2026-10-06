import logging
import socket
from typing import Callable


class UdpClient:
    """Client UDP pur et synchrone, totalement indépendant de Home Assistant."""

    def __init__(self, *, logger: logging.Logger, host: str, port: int) -> None:
        self._logger = logger
        self._host = host
        self._port = port
        self._is_running = False

    def receive_packet(self, timeout: float = 5.0) -> bytes:
        """Écoute synchrone d'une seule trame (pour la validation du Config Flow)."""
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", self._port))
            s.settimeout(timeout)

            while True:
                data, addr = s.recvfrom(1024)

                if self._host and addr[0] != self._host:
                    self._logger.debug("Paquet ignoré depuis une autre IP : %s", addr[0])
                    continue

                self._logger.debug("Paquet validé depuis %s:%d (%d octets)", addr[0], addr[1], len(data))
                return data

    def wait_forever(self, callback: Callable[[bytes, tuple[str, int]], None]) -> None:
        """Boucle d'écoute synchrone continue (à exécuter dans un thread séparé)."""
        self._is_running = True

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", self._port))
            self._logger.info("Écouteur UDP continu démarré sur le port %d", self._port)

            while self._is_running:
                try:
                    s.settimeout(1.0)  # Permet de vérifier self._is_running régulièrement
                    data, addr = s.recvfrom(1024)

                    if self._host and addr[0] != self._host:
                        continue

                    callback(data, addr)
                except socket.timeout:
                    continue
                except Exception as err:
                    if self._is_running:
                        self._logger.error("Erreur dans la boucle de réception UDP : %s", err)

    def close(self) -> None:
        """Arrête la boucle d'écoute synchrone."""
        self._is_running = False
        self._logger.info("Arrêt du client UDP demandé.")
