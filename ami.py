import time
import socket
import logging

from asterisk.ami import AMIClient, SimpleAction
from config import AMI_HOST, AMI_PORT, AMI_USER, AMI_SECRET

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_DELAY = 1  # segundos
SOCKET_TIMEOUT = 5  # segundos


def _ami_raw_command(command: str) -> list:
    """Ejecuta un comando AMI via socket directo y retorna las lineas Output."""
    return _ami_raw_commands([command])


def _ami_raw_commands(commands: list) -> list:
    """Ejecuta multiples comandos AMI en una sola conexion socket.
    Retorna las lineas Output del ultimo comando."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(SOCKET_TIMEOUT)
    try:
        sock.connect((AMI_HOST, AMI_PORT))
        # Leer banner
        sock.recv(1024)

        # Login
        login = (
            f"Action: Login\r\n"
            f"Username: {AMI_USER}\r\n"
            f"Secret: {AMI_SECRET}\r\n"
            f"\r\n"
        )
        sock.sendall(login.encode())
        time.sleep(0.3)
        login_resp = sock.recv(4096).decode(errors="ignore")
        if "Authentication failed" in login_resp:
            raise ConnectionError("AMI autenticacion fallida")

        # Enviar todos los comandos
        all_cmds = ""
        for command in commands:
            all_cmds += (
                f"Action: Command\r\n"
                f"Command: {command}\r\n"
                f"\r\n"
            )
        # Agregar logoff al final
        all_cmds += "Action: Logoff\r\n\r\n"
        sock.sendall(all_cmds.encode())

        # Leer toda la respuesta
        data = b""
        while True:
            try:
                chunk = sock.recv(8192)
                if not chunk:
                    break
                data += chunk
                if b"Thanks for all the fish" in data:
                    break
            except socket.timeout:
                break

        # Parsear lineas Output
        lines = []
        for line in data.decode(errors="ignore").split("\r\n"):
            if line.startswith("Output: "):
                lines.append(line[8:])  # Quitar "Output: "

        return lines
    finally:
        sock.close()


def _ami_dbput_batch(entries: list) -> None:
    """Ejecuta multiples DBPut en una sola conexion.
    entries: lista de tuplas (family, key, val)"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(SOCKET_TIMEOUT)
    try:
        sock.connect((AMI_HOST, AMI_PORT))
        sock.recv(1024)

        login = f"Action: Login\r\nUsername: {AMI_USER}\r\nSecret: {AMI_SECRET}\r\n\r\n"
        sock.sendall(login.encode())
        time.sleep(0.3)
        resp = sock.recv(4096).decode(errors="ignore")
        if "Authentication failed" in resp:
            raise ConnectionError("AMI autenticacion fallida")

        # Enviar todos los DBPut
        payload = ""
        for family, key, val in entries:
            payload += (
                f"Action: DBPut\r\n"
                f"Family: {family}\r\n"
                f"Key: {key}\r\n"
                f"Val: {val}\r\n"
                f"\r\n"
            )
        payload += "Action: Logoff\r\n\r\n"
        sock.sendall(payload.encode())

        # Leer hasta logoff
        data = b""
        while True:
            try:
                chunk = sock.recv(8192)
                if not chunk:
                    break
                data += chunk
                if b"Thanks for all the fish" in data:
                    break
            except socket.timeout:
                break
    finally:
        sock.close()


def _ami_dbdeltree_batch(families: list) -> None:
    """Ejecuta multiples DBDelTree en una sola conexion."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(SOCKET_TIMEOUT)
    try:
        sock.connect((AMI_HOST, AMI_PORT))
        sock.recv(1024)

        login = f"Action: Login\r\nUsername: {AMI_USER}\r\nSecret: {AMI_SECRET}\r\n\r\n"
        sock.sendall(login.encode())
        time.sleep(0.3)
        resp = sock.recv(4096).decode(errors="ignore")
        if "Authentication failed" in resp:
            raise ConnectionError("AMI autenticacion fallida")

        payload = ""
        for family in families:
            payload += f"Action: DBDelTree\r\nFamily: {family}\r\n\r\n"
        payload += "Action: Logoff\r\n\r\n"
        sock.sendall(payload.encode())

        data = b""
        while True:
            try:
                chunk = sock.recv(8192)
                if not chunk:
                    break
                data += chunk
                if b"Thanks for all the fish" in data:
                    break
            except socket.timeout:
                break
    finally:
        sock.close()


def _ami_dbdel(family: str, key: str) -> None:
    """Ejecuta un DBDel individual."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(SOCKET_TIMEOUT)
    try:
        sock.connect((AMI_HOST, AMI_PORT))
        sock.recv(1024)

        payload = (
            f"Action: Login\r\nUsername: {AMI_USER}\r\nSecret: {AMI_SECRET}\r\n\r\n"
        )
        sock.sendall(payload.encode())
        time.sleep(0.3)
        resp = sock.recv(4096).decode(errors="ignore")
        if "Authentication failed" in resp:
            raise ConnectionError("AMI autenticacion fallida")

        payload = (
            f"Action: DBDel\r\n"
            f"Family: {family}\r\n"
            f"Key: {key}\r\n"
            f"\r\n"
            f"Action: Logoff\r\n\r\n"
        )
        sock.sendall(payload.encode())

        data = b""
        while True:
            try:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                data += chunk
                if b"Thanks for all the fish" in data:
                    break
            except socket.timeout:
                break
    finally:
        sock.close()


def _get_client():
    """Crea y autentica un cliente AMI con reintentos."""
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            client = AMIClient(address=AMI_HOST, port=AMI_PORT)
            client.login(username=AMI_USER, secret=AMI_SECRET)
            return client
        except Exception as e:
            logger.warning("AMI conexion intento %d/%d fallo: %s", attempt, MAX_RETRIES, e)
            if attempt == MAX_RETRIES:
                raise ConnectionError(f"No se pudo conectar a AMI despues de {MAX_RETRIES} intentos: {e}")
            time.sleep(RETRY_DELAY)


def _send_with_retry(func):
    """Decorador que reintenta la operacion AMI si falla por Broken pipe."""
    def wrapper(*args, **kwargs):
        last_error = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                return func(*args, **kwargs)
            except (BrokenPipeError, ConnectionError, OSError) as e:
                last_error = e
                logger.warning("AMI operacion intento %d/%d fallo: %s", attempt, MAX_RETRIES, e)
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY)
        raise ConnectionError(f"Operacion AMI fallo despues de {MAX_RETRIES} intentos: {last_error}")
    return wrapper


@_send_with_retry
def create_extension(ext: str, password: str) -> bool:
    """Crea una extension PJSIP compatible con FreePBX via AMI (usando DBPut nativo)."""
    # Pares (Family, Key, Val) para crear la extension
    db_entries = [
        # AMPUSER
        (f"AMPUSER/{ext}", "cidname", ext),
        (f"AMPUSER/{ext}", "cidnum", ext),
        (f"AMPUSER/{ext}", "password", password),
        (f"AMPUSER/{ext}", "ringtimer", "0"),
        (f"AMPUSER/{ext}", "cfringtimer", "0"),
        (f"AMPUSER/{ext}", "concurrency_limit", "3"),
        (f"AMPUSER/{ext}", "answermode", "disabled"),
        (f"AMPUSER/{ext}", "cwtone", "disabled"),
        (f"AMPUSER/{ext}", "voicemail", "novm"),
        (f"AMPUSER/{ext}", "device", ext),
        (f"AMPUSER/{ext}", "noanswer", ""),
        (f"AMPUSER/{ext}", "outboundcid", ""),
        (f"AMPUSER/{ext}/recording/in", "external", "dontcare"),
        (f"AMPUSER/{ext}/recording/in", "internal", "dontcare"),
        (f"AMPUSER/{ext}/recording/out", "external", "dontcare"),
        (f"AMPUSER/{ext}/recording/out", "internal", "dontcare"),
        (f"AMPUSER/{ext}/recording", "ondemand", "disabled"),
        (f"AMPUSER/{ext}/recording", "priority", "10"),
        # DEVICE
        (f"DEVICE/{ext}", "default_user", ext),
        (f"DEVICE/{ext}", "dial", f"PJSIP/{ext}"),
        (f"DEVICE/{ext}", "tech", "pjsip"),
        (f"DEVICE/{ext}", "type", "fixed"),
        (f"DEVICE/{ext}", "user", ext),
        # CW
        ("CW", ext, "ENABLED"),
    ]
    _ami_dbput_batch(db_entries)
    # Recargar
    _ami_raw_command("pjsip reload")
    _ami_raw_command("dialplan reload")
    return True


@_send_with_retry
def delete_extension(ext: str) -> bool:
    """Elimina una extension PJSIP de FreePBX via AMI (usando DBDelTree nativo)."""
    families = [f"AMPUSER/{ext}", f"DEVICE/{ext}", f"CustomDevstate/FOLLOWME{ext}"]
    _ami_dbdeltree_batch(families)
    # CW usa DBDel (key individual)
    _ami_dbdel("CW", ext)
    # Recargar
    _ami_raw_command("pjsip reload")
    _ami_raw_command("dialplan reload")
    return True


@_send_with_retry
def list_extensions() -> list:
    """Lista las extensiones PJSIP registradas en FreePBX (AstDB familia AMPUSER)."""
    lines = _ami_raw_command("database show AMPUSER")

    extensions = set()
    for line in lines:
        line = line.strip()
        # Formato: /AMPUSER/100/cidname                : 100
        if "/cidname" in line:
            parts = line.split("/")
            if len(parts) >= 3:
                ext = parts[2]
                if ext.isdigit():
                    extensions.add(ext)

    return sorted(extensions)


@_send_with_retry
def get_active_channels() -> list:
    """Obtiene los canales activos via AMI."""
    lines = _ami_raw_command("core show channels concise")
    return [line for line in lines if line.strip()]


@_send_with_retry
def get_sip_peers() -> list:
    """Obtiene los peers PJSIP registrados."""
    lines = _ami_raw_command("pjsip show endpoints")
    return [line for line in lines if line.strip()]
