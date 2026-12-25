# Linux amd64. A prepared desktop image may be supplied for offline builds.
ARG BV_DESKTOP_BASE=python:3.13-slim-trixie
FROM ${BV_DESKTOP_BASE} AS desktop
RUN if ! command -v x11vnc >/dev/null; then \
    apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl xvfb x11vnc fluxbox novnc websockify supervisor socat \
    autocutsel fonts-noto-core fonts-noto-cjk libnss3 libnspr4 libatk1.0-0t64 \
    libatk-bridge2.0-0t64 libxcomposite1 libxkbcommon0 libasound2t64 libatspi2.0-0t64 \
    libxdamage1 libxrandr2 libgbm1 libpangocairo-1.0-0 libcups2t64 libdrm2 libdbus-1-3 \
    && rm -rf /var/lib/apt/lists/*; fi
RUN ln -sf /usr/share/novnc/vnc.html /usr/share/novnc/index.html
FROM desktop AS stable
ARG BV_CHROME_ARCHIVE=https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.112/linux64/chrome-linux64.zip
ADD ${BV_CHROME_ARCHIVE} /tmp/chrome.zip
RUN echo "6b10f4a9d82f26bff4c2ad4884f3ff955245de7cd8c9ec0745eee485fdd2f4eb  /tmp/chrome.zip" | sha256sum -c - \
 && python3 -m zipfile -e /tmp/chrome.zip /opt \
 && chmod 755 /opt/chrome-linux64/chrome /opt/chrome-linux64/chrome_crashpad_handler /opt/chrome-linux64/chrome_sandbox

FROM desktop
COPY --from=stable /opt/chrome-linux64 /opt/chrome-linux64
RUN ln -sfn /opt/chrome-linux64/chrome /usr/local/bin/chrome \
 && /usr/local/bin/chrome --version | grep -F '159.0.8154.112'
COPY supervisord.conf /etc/supervisor/conf.d/browser-verify.conf
COPY entrypoint.sh /entrypoint.sh
COPY apps /root/.fluxbox/apps
RUN chmod 755 /entrypoint.sh && test -x /usr/local/bin/chrome
EXPOSE 6080 9222
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 CMD curl -fsS http://127.0.0.1:9222/json/version >/dev/null && curl -fsS http://127.0.0.1:6080/vnc.html >/dev/null || exit 1
ENTRYPOINT ["/entrypoint.sh"]
