"""Use the shared test helpers on the parent tools package's search path."""

from pkgutil import extend_path

__path__ = extend_path(__path__, __name__)
