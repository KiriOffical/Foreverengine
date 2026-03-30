"""
Kiri Personality Plugin - Security Module

Network blocking and security hardening utilities.
"""

from .network_blocker import NetworkBlocker, NetworkSecurityError, block_network_calls

__all__ = [
    'NetworkBlocker',
    'NetworkSecurityError',
    'block_network_calls'
]
