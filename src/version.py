"""Offerowl's version, written once. The panel, the MCP server, the doctor and the desktop build read it here, as text;
tests/packaging keeps every copy a release changes (CONTRIBUTING.md, "Release a version") equal to it."""

__version__ = "0.16.7"  # the one place the version is written


def read_version() -> str:
    """The version this copy runs as: OFFEROWL_VERSION where the app image sets it (an image has no package metadata to
    read), else the one written above. The panel's API and the MCP server both ask here, so neither reads the other."""
    import os  # the image's setting
    return os.environ.get("OFFEROWL_VERSION") or __version__
