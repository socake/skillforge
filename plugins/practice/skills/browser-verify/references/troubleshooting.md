# Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing browser | Run ./install.sh with the same BV_VENV and browser cache, then ./bv --engine local doctor. Check OS dependencies and proxy access. |
| CDP timeout | Confirm the forwarded port, CDP URL and NO_PROXY for localhost. Check ./desktop.sh status and the desktop health check. A version endpoint alone does not prove a usable browser. |
| Empty noVNC screen | Keep a named CDP session open. Local headless pages do not appear on the desktop. Confirm the port and WebSocket connection. |
| Missing authentication | Check identity and redirects in the same isolated context. Follow the authorized login procedure in the workflow. |
| API mismatch | Wait for loaded data and verify the response path, units, pagination and active filters. |
| Layout warning | Inspect the screenshot for animations, intentional clipping and scroll containers. Repeat with stable data and matching fonts. |
| Session failed | Use a short private BV_STATE path and a unique name. Do not close another user's tabs. |
| Backend logs missing | Verify the target environment, time zone, trace field and gateway handling before assigning a cause. |

For an isolated regression check run assets/scripts/selftest.py using the installed Python interpreter. It starts a temporary loopback HTTP server and checks both passing and deliberately failing cases.
