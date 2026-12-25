# Browser checks and backend correlation

## Record and replay

```sh
./bv session create review
./bv session open review "$URL"
./bv session snapshot review
# Choose a safe element from the current snapshot. IDs change after interactions.
./bv session click review e1
./bv session screenshot review '.private'
./bv session network review
./bv session console review
./bv session save review inspect-table 'table tbody tr'
./bv session verify review inspect-table
./bv session close review
./bv test inspect-table
./bv history inspect-table
```

Use session list to find active names. Sessions expire after 30 idle minutes. The fill action reads one line from stdin. Do not provide secrets on the command line. Recording rejects fills, query strings and fragments. Review generated selectors before replay. Session verification copies cookies and local storage in memory for a same-origin case. Standalone tests start with a clean context.

HTTP methods other than GET, HEAD and OPTIONS are blocked by default. WebSockets and service workers are disabled. These checks cannot establish safety for a mutating GET or every redirect. Only with authorization, temporarily permit an exact HTTPS login POST URL with `./bv session allow-login review "$LOGIN_ENDPOINT"`, authenticate normally, then `./bv session lock review`. Never bypass MFA. Mark flows requiring blocked traffic as incomplete.

## Assert the data

Read [the example](../cases/demo.json). Pass just its steps array as a JSON file to `./bv run "$URL" --ready '#count' --steps steps.json --save counts`. The api assertion compares the latest matching same-origin fetch/XHR path and dotted JSON field with the element text. Wait for business readiness first. Confirm filters, pagination, time window and request order when the same path appears repeatedly. Other steps support visible, click, text and fill. Never put credentials in case files.

Each result directory includes index.html, screen.png, result.json, optional step images and trace.json (Chrome Trace Event network spans). Default viewport is 1920×1080 at scale 2. Use `--size 2560x1440` for 5K output, `--scale 1` for CSS pixels, `--dark` for dark mode or `--matrix` for widths 390, 768, 1440 and 1920. Layout warnings fail with `--strict`. Apply matching masks to dynamic regions. The diff threshold is a percentage, default zero. A pixel changes if any channel differs by more than 12. Compare runs with identical theme, viewport, engine and fixture.

## Match frontend and backend

- With permission add `--trace-ids` to retain validated response values for x-request-id, x-correlation-id and traceparent. This is opt-in. Never publish the raw report without review. Screenshots, selectors and URL paths can contain private data even with header and query filtering.
- Convert result.json started/ended from Unix seconds to UTC. Check the actual environment and log stream. Search authorized gateway and application logs by request ID or the trace ID within traceparent. Widen the window for skew. Without IDs match method, path, status and time, and explicitly flag ambiguity.
- A proxy error may occur before application logs exist. Follow the request through each layer. Separate TTFB, transfer, rendering and business readiness. Request routing disables HTTP caching. LCP, CLS and long tasks cover only the observation window. Missing metrics remain null.

## CI

Set the suite field in trusted case JSON files under cases or BV_STATE/cases. Use `./bv test --suite smoke` or run assets/scripts/ci.py smoke with the installed virtual environment. The latter defaults to local Chromium and emits ci-*/junit.xml under BV_OUT. Exit 0 means pass, 1 means failed checks and 2 means a runner error. Restrict access and retention of all reports.
