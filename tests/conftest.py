import os
import sys
import types

os.environ.setdefault(
    "JWT_SECRET_KEY", "test-secret-key-at-least-32-characters")
from unittest.mock import MagicMock

# Docling and ChromaDB are heavy and only needed for real extraction /
# storage; stub them when absent so unit tests (which mock the
# collections) can run in a light environment.
try:
    import docling  # noqa: F401
except ImportError:
    docling = types.ModuleType("docling")
    converter_module = types.ModuleType("docling.document_converter")

    class _StubConverter:
        def convert(self, file_path):  # pragma: no cover
            raise RuntimeError("Docling stub: not available in tests")

    converter_module.DocumentConverter = _StubConverter
    docling.document_converter = converter_module
    sys.modules["docling"] = docling
    sys.modules["docling.document_converter"] = converter_module

try:
    import chromadb  # noqa: F401
except ImportError:
    chromadb = types.ModuleType("chromadb")

    class _StubClient:
        def __init__(self, path=None):
            self._collections = {}

        def get_or_create_collection(self, name):
            return self._collections.setdefault(name, MagicMock())

    chromadb.PersistentClient = _StubClient
    sys.modules["chromadb"] = chromadb


try:
    import mcp  # noqa: F401
except ImportError:
    mcp = types.ModuleType("mcp")

    class _StubClient:
        def __init__(self, *a, **k):
            pass

    mcp.Client = _StubClient
    server_module = types.ModuleType("mcp.server")

    class _StubMCPServer:
        def __init__(self, *a, **k):
            pass

        def tool(self):
            def decorator(fn):
                return fn
            return decorator

        def run(self, *a, **k):  # pragma: no cover
            raise RuntimeError("MCP stub")

    server_module.MCPServer = _StubMCPServer
    mcp.server = server_module
    sys.modules["mcp"] = mcp
    sys.modules["mcp.server"] = server_module
