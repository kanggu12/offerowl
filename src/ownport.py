"""One server to a port, on every system Offerowl runs on.

Python's HTTP server turns on SO_REUSEADDR. On Linux and macOS that only lets a new server take a port its last run left
waiting; on Windows it lets a second server bind a port another one is listening on, and the two then share that port's
requests (measured with Python 3.14 on Windows: a second http.server binds the port of a running one). So on Windows the
port is taken with SO_EXCLUSIVEADDRUSE instead, and a second start is refused there as it is everywhere else. The panel,
the API served alone, the interview kit's view and the agent's stand-in all bind through this class.
"""
from __future__ import annotations

import http.server  # the threaded server the rest of Offerowl serves with
import socket  # the socket option
import sys  # which system this is


class Server(http.server.ThreadingHTTPServer):
    """A threaded HTTP server that holds its port alone. Built like http.server.ThreadingHTTPServer; refuses, with the system's
    "address in use" error, a port another server already listens on."""

    daemon_threads = True  # a stuck request never holds the exit

    if sys.platform == "win32":  # where SO_REUSEADDR would share a port that is in use
        allow_reuse_address = False  # never set it

        def server_bind(self):
            """Bind with the port held alone (a second server's bind fails with WinError 10048)."""
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)  # no other socket may bind it while this one lives
            super().server_bind()  # then as usual


def port_words(port: int, exc: OSError) -> str:
    """Why a port could not be bound, in words for the command line: taken by another program (or a panel already running),
    or kept by the system (a port Windows reserves answers WinError 10013)."""
    import errno  # the codes, each system's own
    taken = exc.errno in (errno.EADDRINUSE, 10048)  # Linux and macOS, and Windows' own number
    if taken:
        return f"port {port} is in use: another program, or an Offerowl panel already running, holds it"
    return f"port {port} cannot be used on this PC ({exc.strerror or exc})"
