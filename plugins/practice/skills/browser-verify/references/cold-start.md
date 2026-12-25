# Install and upgrade

Run from the skill directory on Linux or macOS with Python 3.10+ and venv. On minimal Linux hosts install the system libraries required by Playwright Chromium first. Run the installer again after updating the skill. It creates a private virtual environment, installs dependencies, downloads the local Chromium headless shell and runs a browser check.

```sh
./install.sh
./bv test demo
./bv --help
```

Override BV_VENV, BV_STATE or BV_OUT to isolate dependencies, named sessions and reports. Use absolute private paths. Defaults are ~/.local/share/browser-verify/venv, ~/.local/share/browser-verify and ~/browser-verify-output/v2. Keep the state path short enough for Unix sockets.

## Optional visible desktop

Use Docker Compose v2 with Linux amd64 containers. Start from the same directory.

```sh
./desktop.sh start
./bv --engine cdp doctor
./bv --engine cdp test demo
./desktop.sh status
./desktop.sh stop
```

Open [noVNC](http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale) while a named CDP session is active. The 2560×1440 desktop uses Chrome for Testing 159.0.8154.112. The local engine uses the version paired with Playwright. Set BV_VNC_PORT and BV_CDP_PORT to change host ports and set CDP to the matching endpoint. The default desktop profile persists in a Compose volume. Automated contexts are isolated and start signed out.

Run `./desktop.sh upgrade` to rebuild and replace the desktop after an update. End active sessions first. The Dockerfile pins the download and verifies SHA-256. For offline builds export a compatible prebuilt desktop via the BV_DESKTOP_BASE build argument and an official archive in assets via BV_CHROME_ARCHIVE=chrome-linux64.zip. Keep the archive out of Git.

The first start writes a random VNC password to assets/.secrets/vnc_password (owner-only). Enter it in noVNC using a private credential channel. Keep it out of logs and version control. VNC authentication alone does not secure CDP. The container runs Chrome with its sandbox disabled. Use a disposable isolated host for trusted targets. Do not expose the desktop or unauthenticated debugging ports beyond loopback, mount credentials or use a personal browser profile. The container can reach services available to its network. A Docker URL using localhost refers to the container.

## Existing remote browser

Forward a trusted host's loopback CDP and optional noVNC ports through an authorized connection, for example:

```sh
ssh -N -L 127.0.0.1:9222:127.0.0.1:9222 -L 127.0.0.1:6080:127.0.0.1:6080 "$BROWSER_HOST"
```

In a second terminal set `export CDP=http://127.0.0.1:9222`. This selects CDP by default. Use `BV_ENGINE=cdp ./install.sh` to skip the local browser download. Explicit `--engine auto` allows fallback to local Chromium. Check the engine in every report.

## Migration

Older Compose deployments may publish raw VNC and bind all interfaces. Stop the old service before switching. Preserve its profile separately. The new project uses a named volume and loopback ports. Legacy scripts under assets/scripts use the same Python dependencies. capture_har.py writes sanitized timing JSON, not a full HAR. gc.py lists sessions and no longer clears global tabs.
