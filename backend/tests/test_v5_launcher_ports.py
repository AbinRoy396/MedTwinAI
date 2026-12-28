import socket
import pytest
from scripts.v5_local_demo import ensure_loopback_ports


def test_port_conflict_and_retry_without_touching_listener():
    with socket.socket() as listener:
        if hasattr(socket,"SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        listener.bind(("127.0.0.1",0))
        listener.listen(1)
        port=listener.getsockname()[1]
        with pytest.raises(RuntimeError,match=f"port {port} unavailable"):
            ensure_loopback_ports([port])
        assert listener.getsockname()[1]==port
    ensure_loopback_ports([port])
