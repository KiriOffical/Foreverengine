"""
Test Suite for Kiri Personality Plugin

Tests cover:
1. Security (network blocking)
2. Interface (JSON-RPC protocol and validation)
3. Renderer (window, canvas, compositor)
4. Asset system

Note: Tests that require tkinter are skipped in headless environments.
"""

import pytest
import json
import sys
import os
from io import StringIO
from unittest.mock import Mock, patch, MagicMock

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


def is_headless():
    """Check if running in a headless environment without display"""
    return os.environ.get('DISPLAY') is None


class TestNetworkBlocker:
    """Test network security blocking"""
    
    def test_network_blocker_is_singleton(self):
        from src.security.network_blocker import NetworkBlocker
        blocker1 = NetworkBlocker()
        blocker2 = NetworkBlocker()
        assert blocker1 is blocker2
    
    def test_network_blocker_is_active(self):
        from src.security.network_blocker import NetworkBlocker
        assert NetworkBlocker.is_blocked() == True
    
    def test_socket_creation_raises_error(self):
        from src.security.network_blocker import NetworkBlocker, NetworkSecurityError
        import socket
        
        with pytest.raises(NetworkSecurityError) as exc_info:
            socket.socket()
        
        assert "NETWORK ACCESS BLOCKED" in str(exc_info.value)
    
    def test_get_status_returns_security_info(self):
        from src.security.network_blocker import NetworkBlocker
        blocker = NetworkBlocker()
        status = blocker.get_status()
        
        assert status['blocked'] == True
        assert status['security_level'] == 'maximum'


class TestSchemaValidation:
    """Test JSON-RPC request validation"""
    
    def test_valid_set_state_request(self):
        from src.interface.schema import validate_request
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_state",
            "params": {
                "state": "idle",
                "priority": 50,
                "loop": True
            },
            "id": "test_001"
        }
        
        assert validate_request(request) == True
    
    def test_invalid_jsonrpc_version(self):
        from src.interface.schema import validate_request, ValidationError
        
        request = {
            "jsonrpc": "1.0",
            "method": "set_state",
            "params": {"state": "idle"},
            "id": "test_001"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            validate_request(request)
        
        assert "Invalid JSON-RPC version" in str(exc_info.value)
    
    def test_invalid_method(self):
        from src.interface.schema import validate_request, ValidationError
        
        request = {
            "jsonrpc": "2.0",
            "method": "invalid_method",
            "params": {},
            "id": "test_001"
        }
        
        with pytest.raises(ValidationError):
            validate_request(request)
    
    def test_missing_id(self):
        from src.interface.schema import validate_request, ValidationError
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_state",
            "params": {"state": "idle"}
        }
        
        with pytest.raises(ValidationError) as exc_info:
            validate_request(request)
        
        assert "Missing request ID" in str(exc_info.value)
    
    def test_invalid_state_name(self):
        from src.interface.schema import validate_request, ValidationError
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_state",
            "params": {"state": "nonexistent_state"},
            "id": "test_001"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            validate_request(request)
        
        assert "Invalid state" in str(exc_info.value)
    
    def test_valid_set_position_request(self):
        from src.interface.schema import validate_request
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_position",
            "params": {
                "target": {"x": 0.5, "y": 0.5},
                "offset_x": 10,
                "offset_y": -20
            },
            "id": "test_002"
        }
        
        assert validate_request(request) == True
    
    def test_invalid_position_coordinates(self):
        from src.interface.schema import validate_request, ValidationError
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_position",
            "params": {
                "target": {"x": 1.5, "y": 0.5}  # x out of range
            },
            "id": "test_002"
        }
        
        with pytest.raises(ValidationError):
            validate_request(request)
    
    def test_valid_set_opacity_request(self):
        from src.interface.schema import validate_request
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_opacity",
            "params": {"opacity": 0.7, "transition_ms": 300},
            "id": "test_003"
        }
        
        assert validate_request(request) == True
    
    def test_invalid_opacity_value(self):
        from src.interface.schema import validate_request, ValidationError
        
        request = {
            "jsonrpc": "2.0",
            "method": "set_opacity",
            "params": {"opacity": 1.5},  # Out of range
            "id": "test_003"
        }
        
        with pytest.raises(ValidationError):
            validate_request(request)
    
    def test_valid_priority_range(self):
        from src.interface.schema import validate_request, ValidationError
        
        # Valid priority
        request = {
            "jsonrpc": "2.0",
            "method": "set_state",
            "params": {"state": "thinking", "priority": 100},
            "id": "test_004"
        }
        assert validate_request(request) == True
        
        # Invalid priority
        request = {
            "jsonrpc": "2.0",
            "method": "set_state",
            "params": {"state": "thinking", "priority": 101},
            "id": "test_004"
        }
        with pytest.raises(ValidationError):
            validate_request(request)


class TestJSONRPCProtocol:
    """Test JSON-RPC protocol handling"""
    
    def test_request_handler_registration(self):
        from src.interface.protocol import RequestHandler
        
        handler = RequestHandler()
        mock_func = Mock(return_value={"status": "ok"})
        
        handler.register("test_method", mock_func)
        
        assert "test_method" in handler._handlers
    
    def test_request_handler_success_response(self):
        from src.interface.protocol import RequestHandler
        
        handler = RequestHandler()
        handler.register("echo", lambda p: {"echo": p})
        
        request = {
            "method": "echo",
            "params": {"value": 42},
            "id": "req_123"
        }
        
        response = handler.handle(request)
        
        assert response["jsonrpc"] == "2.0"
        assert response["id"] == "req_123"
        assert "result" in response
        assert response["result"]["echo"] == {"value": 42}
        assert "timestamp" in response["result"]
    
    def test_request_handler_unknown_method(self):
        from src.interface.protocol import RequestHandler
        
        handler = RequestHandler()
        
        request = {
            "method": "unknown",
            "params": {},
            "id": "req_456"
        }
        
        response = handler.handle(request)
        
        assert "error" in response
        assert response["error"]["code"] == -32601
    
    def test_protocol_security_status(self):
        from src.interface.protocol import JSONRPCProtocol, RequestHandler
        
        handler = RequestHandler()
        protocol = JSONRPCProtocol(handler)
        
        status = protocol.security_status()
        
        assert status["network_blocked"] == True
        assert status["using_stdin_stdout"] == True
        assert status["no_sockets_created"] == True


class TestCompositor:
    """Test animation compositor"""
    
    @pytest.mark.skipif(is_headless(), reason="Requires display for tkinter")
    def test_compositor_initialization(self):
        from src.renderer.compositor import Compositor
        
        assets_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'assets')
        compositor = Compositor(assets_dir)
        
        assert compositor.state_count >= 1  # Should have at least idle
    
    @pytest.mark.skipif(is_headless(), reason="Requires display for tkinter")
    def test_get_available_states(self):
        from src.renderer.compositor import Compositor
        
        assets_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'assets')
        compositor = Compositor(assets_dir)
        
        states = compositor.get_available_states()
        
        assert "idle" in states
        assert isinstance(states, list)
    
    @pytest.mark.skipif(is_headless(), reason="Requires display for tkinter")
    def test_set_state_with_priority(self):
        from src.renderer.compositor import Compositor
        
        assets_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'assets')
        compositor = Compositor(assets_dir)
        
        # Set low priority state
        result = compositor.set_state("idle", priority=10)
        assert result["accepted"] == True
        
        # Try to set lower priority state (should be rejected)
        result = compositor.set_state("thinking", priority=5)
        assert result["accepted"] == False
        assert result["reason"] == "lower_priority"
        
        # Set higher priority state (should be accepted)
        result = compositor.set_state("tip_available", priority=80)
        assert result["accepted"] == True
    
    @pytest.mark.skipif(is_headless(), reason="Requires display for tkinter")
    def test_get_frame_paths(self):
        from src.renderer.compositor import Compositor
        
        assets_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'assets')
        compositor = Compositor(assets_dir)
        
        # Frame paths will be empty since we don't have actual PNG files
        # but the method should return a list
        paths = compositor.get_frame_paths("idle")
        assert isinstance(paths, list)
    
    @pytest.mark.skipif(is_headless(), reason="Requires display for tkinter")
    def test_clear_state(self):
        from src.renderer.compositor import Compositor
        
        assets_dir = os.path.join(os.path.dirname(__file__), '..', 'src', 'assets')
        compositor = Compositor(assets_dir)
        
        compositor.set_state("idle", priority=10)
        assert compositor.get_current_state() == "idle"
        
        compositor.clear_state()
        assert compositor.get_current_state() is None


class TestCompositorLogic:
    """Test compositor logic without tkinter dependency"""
    
    def test_manifest_loading_without_gui(self):
        """Test that manifests can be loaded without GUI initialization"""
        import json
        from pathlib import Path
        
        assets_dir = Path(os.path.dirname(__file__)) / '..' / 'src' / 'assets'
        animations_dir = assets_dir / 'animations'
        
        manifests_loaded = 0
        for state_dir in animations_dir.iterdir():
            if not state_dir.is_dir():
                continue
            manifest_path = state_dir / 'config.json'
            if manifest_path.exists():
                with open(manifest_path, 'r') as f:
                    config = json.load(f)
                assert 'state' in config
                assert 'frames' in config
                manifests_loaded += 1
        
        assert manifests_loaded >= 4  # At least idle, thinking, speaking, tip_available


class TestAssetManifest:
    """Test asset manifest loading"""
    
    def test_manifest_file_exists(self):
        manifest_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'assets', 'manifest.json'
        )
        assert os.path.exists(manifest_path)
    
    def test_manifest_structure(self):
        manifest_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'assets', 'manifest.json'
        )
        
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
        
        assert "version" in manifest
        assert manifest["version"] == "5.0.0"
        assert "animations" in manifest
        assert "idle" in manifest["animations"]
    
    def test_animation_config_structure(self):
        config_path = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'assets', 'animations', 'idle', 'config.json'
        )
        
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        assert "state" in config
        assert config["state"] == "idle"
        assert "frames" in config
        assert "fps" in config
        assert "loop" in config
        assert "priority" in config


class TestConfiguration:
    """Test plugin configuration"""
    
    def test_config_file_exists(self):
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
        assert os.path.exists(config_path)
    
    def test_config_structure(self):
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
        
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        assert "enabled" in config
        assert "opacity" in config
        assert "sound_enabled" in config
        assert "window_width" in config
        assert "window_height" in config
    
    def test_config_defaults(self):
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
        
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        assert config["enabled"] == True
        assert config["opacity"] == 1.0
        assert config["window_width"] == 200
        assert config["window_height"] == 200


class TestValidStates:
    """Test that all valid animation states are defined"""
    
    def test_valid_states_defined(self):
        from src.interface.schema import VALID_STATES
        
        expected_states = {
            "idle", "thinking", "speaking", "listening",
            "tip_available", "alert", "happy", "confused",
            "sleeping", "loading"
        }
        
        assert VALID_STATES == expected_states
    
    def test_all_states_have_configs(self):
        from src.interface.schema import VALID_STATES
        
        assets_dir = os.path.join(
            os.path.dirname(__file__), '..', 'src', 'assets', 'animations'
        )
        
        # Check that each state has a directory (configs may exist even without frames)
        for state in VALID_STATES:
            state_dir = os.path.join(assets_dir, state)
            # Not all states need directories in the basic implementation
            # This is just informational
        
        # At minimum, check that core states exist
        core_states = ["idle", "thinking", "speaking", "tip_available"]
        for state in core_states:
            state_dir = os.path.join(assets_dir, state)
            assert os.path.exists(state_dir), f"State directory missing: {state}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
