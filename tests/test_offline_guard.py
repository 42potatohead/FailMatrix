"""Verify the global zero-network pytest guard and offline CLI subprocess paths."""

import socket
import subprocess
import sys

import pytest


def test_dns_and_outbound_socket_calls_are_blocked() -> None:
    with pytest.raises(RuntimeError, match="Unexpected network access"):
        socket.getaddrinfo("example.com", 443)
    with pytest.raises(RuntimeError, match="Unexpected network access"):
        socket.gethostbyname("example.com")
    with pytest.raises(RuntimeError, match="Unexpected network access"):
        socket.gethostbyname_ex("example.com")
    with pytest.raises(RuntimeError, match="Unexpected network access"):
        socket.gethostbyaddr("93.184.216.34")
    with pytest.raises(RuntimeError, match="Unexpected network access"):
        socket.create_connection(("example.com", 443))

    sock = socket.socket()
    try:
        with pytest.raises(RuntimeError, match="Unexpected outbound socket connect"):
            sock.connect(("93.184.216.34", 443))
        with pytest.raises(RuntimeError, match="Unexpected outbound socket connect_ex"):
            sock.connect_ex(("93.184.216.34", 443))
    finally:
        sock.close()


def test_offline_history_subprocess_runs_with_network_blocked(tmp_path) -> None:
    db_path = tmp_path / "offline.sqlite3"
    script = (
        "import socket, sys\n"
        "def block(*a, **kw):\n"
        "    raise RuntimeError('network blocked')\n"
        "for n in ('getaddrinfo', 'gethostbyname', 'create_connection'):\n"
        "    setattr(socket, n, block)\n"
        "socket.socket.connect = block\n"
        "socket.socket.connect_ex = block\n"
        "from typer.testing import CliRunner\n"
        "from failmatrix.cli import app\n"
        "r = CliRunner()\n"
        "db = sys.argv[1]\n"
        "assert r.invoke(app, ['history', '--db', db, 'init']).exit_code == 0\n"
        "st = r.invoke(app, ['history', '--db', db, 'status'])\n"
        "assert st.exit_code == 0 and 'History schema' in st.stdout\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(db_path)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert db_path.is_file()
