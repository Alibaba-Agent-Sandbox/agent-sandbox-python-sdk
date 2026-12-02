"""The release branch selects one control backend for the installed distribution."""

from importlib.metadata import version

__version__ = version("agent-sandbox-python-sdk")
TARGET_API = False
