#!/usr/bin/env python3
"""The certificates an https connection of Offerowl's is checked against.

Python looks for them where the Python it was built with keeps them. The desktop app carries its own Python, and on another
Mac, or on another Linux than the one it was built on, that place does not exist: no certificate was trusted, so every
https address failed, a posting's link and a model server on the web alike. Windows keeps them in the system, where Python
reads them.
"""
import functools  # a Mac's list is asked for once
import os  # is a folder of certificates empty
import ssl  # the check itself
import subprocess  # a Mac's own list
import sys  # which system this is

# The file each system keeps its trusted certificates in
BUNDLES = ("/etc/ssl/cert.pem",  # macOS, Alpine
           "/etc/ssl/certs/ca-certificates.crt",  # Debian, Ubuntu, Arch
           "/etc/pki/tls/certs/ca-bundle.crt",  # Fedora, RHEL
           "/etc/ssl/ca-bundle.pem")  # openSUSE

APPLE = "/System/Library/Keychains/SystemRootCertificates.keychain"  # what Safari trusts


@functools.lru_cache(maxsize=1)
def apple_roots() -> str:
    """Every authority macOS itself trusts, as PEM text; empty away from a Mac. Its /etc/ssl/cert.pem is a shorter list (123
    of 154 on macOS 15): a page whose authority is missing there opens in Safari and could not be read here."""
    if sys.platform != "darwin":
        return ""
    try:
        return subprocess.run(["/usr/bin/security", "find-certificate", "-a", "-p", APPLE], capture_output=True, text=True, timeout=20).stdout  # a tenth of a second
    except (OSError, subprocess.SubprocessError):  # the file below is still read
        return ""


def context() -> ssl.SSLContext:
    """Python's usual checks (the certificate and the name on it), with the system's own certificates where Python finds none."""
    ctx = ssl.create_default_context()  # reads Python's own place, or what SSL_CERT_FILE and SSL_CERT_DIR name
    place = ssl.get_default_verify_paths()  # that place: a file, and a folder that is read as it is needed; None for what does not exist
    if ctx.cert_store_stats()["x509_ca"] or place.cafile or (place.capath and os.listdir(place.capath)):  # some are there
        return ctx
    for f in BUNDLES:  # the system's own
        if os.path.isfile(f):
            ctx.load_verify_locations(cafile=f)
            break
    more = apple_roots()
    if more:  # the rest of a Mac's own
        try:
            ctx.load_verify_locations(cadata=more)
        except ssl.SSLError:  # not a list of certificates after all: the file's stand
            pass
    return ctx
