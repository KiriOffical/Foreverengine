# Kiri Personality Plugin v5.0.0

Optional Base Plugin (Standalone Module) for Kiri Core.

## License

AGPL-3.0 (Compatible with Kiri Core)

## Overview

The Personality Plugin provides animated avatar rendering for Kiri. It receives state events from Kiri Core via JSON-RPC over STDIN/STDOUT and renders 2D animations in a lightweight borderless window.

## Core Constraints

1. **Local-First**: Zero network calls. All outbound traffic is blocked at the code level.
2. **Isolation**: No access to user files, emails, or core databases. Receives only state events.
3. **Lightweight**: Target <50MB RAM, <2% CPU idle.
4. **Privacy**: No camera, microphone, or screen recording access.
5. **Instruction-Based**: Uses ~100 predefined animation states (no generative AI).

## Directory Structure

```
kiri-personality-plugin/
├── config.json              # Plugin configuration
├── src/
│   ├── main.py              # Main entry point
│   ├── interface/           # JSON-RPC protocol layer
│   │   ├── protocol.py      # Protocol implementation
│   │   └── schema.py        # Request validation
│   ├── renderer/            # Rendering engine
│   │   ├── window.py        # Borderless window management
│   │   ├── canvas.py        # Animation canvas
│   │   └── compositor.py    # State management
│   ├── assets/              # Animation assets
│   │   ├── manifest.json    # Asset manifest
│   │   └── animations/      # Animation frames by state
│   ├── security/            # Security hardening
│   │   └── network_blocker.py
│   └── utils/               # Utilities
└── tests/                   # Test suite
```

## Interface

### Communication Protocol

JSON-RPC 2.0 over STDIN/STDOUT.

### Example: Set State

**Input (from Core):**
```json
{"jsonrpc":"2.0","method":"set_state","params":{"state":"tip_available","priority":80,"loop":true},"id":"req_001"}
```

**Output (to Core):**
```json
{"jsonrpc":"2.0","id":"req_001","result":{"status":"rendered","state":"tip_available","frame_id":"tip_available_frame_001","timestamp":"2024-01-15T10:30:00Z"}}
```

### Available Methods

| Method | Description |
|--------|-------------|
| `set_state` | Set animation state (idle, thinking, speaking, tip_available, etc.) |
| `set_position` | Move avatar to screen coordinates |
| `set_opacity` | Adjust window transparency |
| `play_sound` | Play sound effect |
| `stop_animation` | Stop current animation |
| `shutdown` | Graceful shutdown |

## Configuration

Edit `config.json`:

```json
{
  "enabled": true,
  "opacity": 1.0,
  "sound_enabled": true,
  "window_width": 200,
  "window_height": 200,
  "log_level": "INFO"
}
```

## Running

```bash
# Install dependencies
pip install -r requirements.txt

# Run the plugin
python src/main.py config.json
```

## Security

Network access is blocked at module import time. The `NetworkBlocker` class monkey-patches socket creation to prevent any network connections.

```python
from src.security.network_blocker import NetworkBlocker
assert NetworkBlocker.is_blocked()  # Always True
```

## Adding New Animations

1. Create a directory in `src/assets/animations/<state_name>/`
2. Add frame images (PNG format): `frame_001.png`, `frame_002.png`, etc.
3. Create `config.json`:

```json
{
  "state": "new_state",
  "frames": ["frame_001.png", "frame_002.png"],
  "fps": 12,
  "loop": true,
  "priority": 50
}
```

## Testing

```bash
# Run tests
pytest tests/

# Test network blocking
python -c "from src.security.network_blocker import NetworkBlocker; print(NetworkBlocker.is_blocked())"
```

## Integration with Kiri Core

The plugin is designed to receive events from Kiri Core:

```python
# Core sends state changes via STDIN
core_process.stdin.write(b'{"jsonrpc":"2.0","method":"set_state","params":{"state":"thinking"},"id":"1"}\n')
```

## Performance Targets

- **RAM**: <50MB idle
- **CPU**: <2% idle
- **Frame Rate**: Up to 60fps during animation
- **Startup Time**: <500ms
