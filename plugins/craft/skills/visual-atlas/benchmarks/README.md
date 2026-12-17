# Visual Atlas regression checks

Use the environment documented in [engine.md](../references/engine.md). Run from the skill root with a fresh output directory.

```sh
python3 benchmarks/compare.py .results/check
python3 benchmarks/compare.py .results/ab --baseline "$OLD" --timing --pixels
python3 benchmarks/build_time.py "$OLD" .results/build
```

OLD points to a compatible installation. The fixtures are six synthetic examples. The suite checks three themes plus the standalone template interfaces against golden.json. Review SVG and HTML differences before updating the baseline. Font versions, browser builds and layout dependencies may affect reproducibility.

Timing reports median and P95 milliseconds for startup, compilation, one edited diagram and full cache hits. The build benchmark includes Chromium. Pixel comparisons cover desktop and mobile in light and dark mode.

The optional usage.py command requires the Codex CLI and explicit --live. It sends the selected skill instructions and fixture content to the configured model, consuming quota for twelve calls. Only use it with approved materials in a private output directory. Offline checks never run it.
