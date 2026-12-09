# Sandbox extension

A live-source extension for Plotune, contract version 2, written with
plotune-sdk 1.0.  It generates configurable random signals and offers the same
settings form as the sandbox of SDK 0.1.21.

## Run

```bash
pip install "plotune-sdk>=1.0,<2"
python3 src/main.py
```

The extension prints its connection address once:

```text
ws://127.0.0.1:43120/plotune/v2#token=<token>
```

Paste it into Plotune Desk or Bridge Web when you add the source.  Desk can
start the extension from `plugin.json` instead:

```json
{
  "contract": 2,
  "id": "plotune-sandbox",
  "name": "Sandbox",
  "version": "1.0.0",
  "author": "Plotune",
  "run": ["python3", "main.py"],
  "port": 43120,
  "features": ["signals", "settings"],
  "fileFormats": []
}
```

## Signals

The settings form creates signals with a stable key (`<prefix>_001`, ...).  The
signal tree group is `sandbox`; the values are numbers.  Supported shapes:
random walk, sinusoidal, sawtooth, square, triangular, exponential,
logarithmic, gaussian, poisson, Markov and chaotic.  Noise: gaussian, uniform,
exponential, poisson, rayleigh and salt-and-pepper.  The Advanced tab has a
custom `t` function, data quality, missing-data probability and anomaly rates.

The **Clear** button removes every signal.  Settings are saved in the user's
data folder after an apply.

The extension also logs Route events (`@runtime.on_event`) with their name, time
and signal values.  Its manifest announces `sinks` and `events`.

## Conformance

```bash
pip install "plotune-sdk>=1.0,<2"
plotune-conformance --command "python3 src/main.py" --full
```

## Build

`build-linux.sh` and `build-windows.bat` build a PyInstaller onedir package and
patch `run` in the copied `plugin.json`.

## License

Apache 2.0.
