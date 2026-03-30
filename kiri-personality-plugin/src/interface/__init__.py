"""
Kiri Personality Plugin - Interface Protocol Module
JSON-RPC 2.0 communication layer for Core-to-Plugin events
"""

from .protocol import JSONRPCProtocol, RequestHandler
from .schema import validate_request, ValidationError

__all__ = [
    'JSONRPCProtocol',
    'RequestHandler', 
    'validate_request',
    'ValidationError'
]
