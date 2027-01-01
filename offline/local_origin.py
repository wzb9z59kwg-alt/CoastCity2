"""Stable loopback origins for installed offline Wurst City.

Browser storage is scoped to the complete origin, including its TCP port.
Keep the first successfully bound port in the existing application save folder.
Do not silently migrate to a different port if a remembered one is occupied.
"""
from pathlib import Path
import os
import socket
import tempfile
import time

ORIGIN_FILE = "origin-port-v1.txt"


class OfflineOriginError(RuntimeError):
    """The installed game's original local storage origin cannot be used."""


def _read_port(marker: Path) -> int:
    try:
        # Keep the marker tiny; never accept arbitrary URL/host data.
        with marker.open("rb") as f:
            raw = f.read(16)
        raw = raw.strip()
        if not raw.isdigit() or len(raw) > 5:
            raise ValueError("invalid marker")
        port = int(raw)
        if not 1024 <= port <= 65535:
            raise ValueError("invalid port")
        return port
    except (OSError, ValueError):
        raise OfflineOriginError(
            "Der gespeicherte lokale Spielport ist unlesbar. Die Spielstände "
            "wurden nicht geändert. Bitte sichere den Anwendungsdatenordner "
            "und repariere die Portdatei, statt sie zu löschen."
        ) from None


def _publish_port(marker: Path, port: int) -> bool:
    # Atomic, no-overwrite publication. Even an interrupted first start can
    # never replace a previously chosen origin. The temporary file is local
    # to the same volume; NTFS and normal Unix app-data filesystems support it.
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=marker.parent, prefix=".origin-port-",
                                         delete=False) as f:
            temp = Path(f.name)
            f.write(f"{port}\n".encode("ascii"))
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temp, marker)
            return True
        except FileExistsError:
            return False
    except OSError as exc:
        raise OfflineOriginError(
            "Der lokale Spielport konnte nicht dauerhaft gespeichert werden. "
            "Bitte prüfe den freien Speicherplatz und Schreibzugriff "
            "im Anwendungsdatenordner. Es wurde kein neuer Spielstand begonnen."
        ) from exc
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def bind_offline_server(server_type, handler, data: Path, stable: bool = False,
                        retry_seconds: float = 6.0):
    """Return a locally bound HTTPServer; caller owns its context.

    The legacy direct Python entry still uses an ephemeral port by default.
    The Electron launcher enables stable storage explicitly.
    """
    if not stable:
        return server_type(("127.0.0.1", 0), handler)

    class ExclusiveLoopbackServer(server_type):
        # Windows SO_REUSEADDR may allow two servers to bind the same address.
        # Exclusivity prevents accidental attachment to an unrelated service.
        allow_reuse_address = not hasattr(socket, "SO_EXCLUSIVEADDRUSE")

        def server_bind(self):
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            super().server_bind()

    marker = Path(data) / ORIGIN_FILE
    if not marker.exists():
        server = ExclusiveLoopbackServer(("127.0.0.1", 0), handler)
        try:
            port = int(server.server_address[1])
            if not 1024 <= port <= 65535:
                raise OfflineOriginError("Kein gültiger lokaler Spielport verfügbar.")
            if _publish_port(marker, port):
                return server
        except BaseException:
            server.server_close()
            raise
        # Another process won the first-start marker race. Never overwrite it.
        server.server_close()

    port = _read_port(marker)
    deadline = time.monotonic() + max(0.0, retry_seconds)
    while True:
        try:
            return ExclusiveLoopbackServer(("127.0.0.1", port), handler)
        except OSError as exc:
            if time.monotonic() >= deadline:
                raise OfflineOriginError(
                    f"Der gespeicherte Spielport {port} ist belegt oder nicht verfügbar. "
                    "Schließe eine eventuell noch laufende Wurst-City-Instanz "
                    "oder starte den Rechner neu und versuche es erneut. "
                    "Der Spielstand bleibt unverändert."
                ) from exc
            time.sleep(min(0.2, max(0.0, deadline - time.monotonic())))
