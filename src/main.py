# main.py
from datetime import datetime
from time import time
import asyncio
import json
from typing import Dict, Any, List
import uuid

from plotune_sdk.utils import AVAILABLE_PORT
from plotune_sdk.runtime import PlotuneRuntime
from plotune_sdk.forms import FormLayout
from random_signal import AdvancedSignalGenerator, SignalConfig, SignalType, NoiseType

CONFIG_PATH = "plugin.json"

# Global state - sadece sinyaller
SIGNALS: Dict[str, AdvancedSignalGenerator] = {}
ACTIVE_WEBSOCKETS: Dict[str, List[Any]] = (
    {}
)  # signal_name -> [websocket1, websocket2, ...]


def get_config():
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
    config["connection"]["port"] = AVAILABLE_PORT
    config["last_updated"] = datetime.utcnow().strftime("%Y-%m-%d")
    return config


config = get_config()
runtime = PlotuneRuntime(
    ext_name=config["id"],
    core_url=f"http://{config['connection']['target']}:{config['connection']['target_port']}",
    config=config,
)


def generate_unique_signal_name(base_name: str) -> str:
    """Benzersiz sinyal ismi oluştur"""
    if base_name not in SIGNALS:
        return base_name

    counter = 1
    while True:
        new_name = f"{base_name}_{counter}"
        if new_name not in SIGNALS:
            return new_name
        counter += 1


# Event handlers

FETCH_MEMORY = []


@runtime.server.on_event("/fetch-meta")
async def my_variables(data: dict):
    """Sinyal isimlerini döndür"""
    global FETCH_MEMORY
    headers = []
    _headers = list(SIGNALS.keys())
    for sig in _headers:
        if sig not in FETCH_MEMORY:
            headers.append(sig)
    FETCH_MEMORY = FETCH_MEMORY + headers
    return {"headers": headers}


@runtime.server.on_event("/form")
async def generate_the_form(data: dict):
    """Form şemasını oluştur - Core GET çağırır"""
    form = FormLayout()

    # Mevcut sinyal sayısını göster
    current_count = len(SIGNALS)

    # Tab 1: Basic Configuration
    form.add_tab("Basic Configuration").add_text(
        "prefix",
        "Signal Prefix",
        default=f"Signal_{uuid.uuid4().hex[:4]}",
        required=True,
    ).add_number(
        "num_signals",
        "Number of Signals",
        default=4,
        min_val=1,
        max_val=50,
        required=True,
    ).add_number(
        "min_val", "Minimum Value", default=0, required=True
    ).add_number(
        "max_val", "Maximum Value", default=100, required=True
    ).add_number(
        "seed", "Random Seed", default=int(time()) % 10000, required=False
    )

    # Tab 2: Signal Type
    form.add_tab("Signal Type").add_combobox(
        "signal_type",
        "Signal Type",
        options=[t.value for t in SignalType],
        default=SignalType.RANDOM_WALK.value,
        required=True,
    ).add_number(
        "frequency",
        "Frequency (Hz)",
        default=1.0,
        min_val=0.01,
        max_val=100,
        required=False,
    ).add_number(
        "amplitude", "Amplitude", default=50.0, min_val=0, max_val=1000, required=False
    ).add_number(
        "offset", "Offset", default=50.0, min_val=-1000, max_val=1000, required=False
    ).add_number(
        "drift_rate", "Drift Rate", default=0.0, min_val=-10, max_val=10, required=False
    )

    # Tab 3: Noise Configuration
    form.add_tab("Noise & Anomalies").add_combobox(
        "noise_type",
        "Noise Type",
        options=[t.value for t in NoiseType],
        default=NoiseType.GAUSSIAN.value,
        required=True,
    ).add_number(
        "noise_level",
        "Noise Level",
        default=5.0,
        min_val=0,
        max_val=100,
        required=False,
    ).add_number(
        "anomaly_prob",
        "Anomaly Probability",
        default=0.001,
        min_val=0,
        max_val=1,
        required=False,
    ).add_number(
        "anomaly_mult",
        "Anomaly Multiplier",
        default=3.0,
        min_val=1,
        max_val=20,
        required=False,
    ).add_number(
        "spike_prob",
        "Spike Probability",
        default=0.0005,
        min_val=0,
        max_val=1,
        required=False,
    )

    # Tab 4: Advanced
    form.add_tab("Advanced").add_text(
        "custom_function",
        "Custom Function",
        default="sin(t) * amplitude + offset",
        required=False,
    ).add_number(
        "data_quality",
        "Data Quality (0-1)",
        default=1.0,
        min_val=0,
        max_val=1,
        required=False,
    ).add_number(
        "missing_prob",
        "Missing Data Probability",
        default=0.0,
        min_val=0,
        max_val=0.5,
        required=False,
    ).add_checkbox(
        "enable_stats", "Enable Statistics", default=True
    )

    # Tab 5: Management
    form.add_tab("Management").add_button(
        "export_all",
        "Export All Signals",
        action={"method": "POST", "url": "/export/all", "payload_fields": []},
    ).add_button(
        "clear_selected",
        "Clear Selected Session",
        action={
            "method": "POST",
            "url": "/clear/session",
            "payload_fields": ["session_id"],
        },
    )

    return form.to_schema()


@runtime.server.on_event("/form", method="POST")
async def handle_form_submission(form_input: dict):
    """Yeni sinyaller oluştur"""
    prefix = form_input.get("prefix", "Signal")
    num_signals = int(form_input.get("num_signals", 4))
    min_val = float(form_input.get("min_val", 0))
    max_val = float(form_input.get("max_val", 100))
    seed_input = form_input.get("seed")

    # Parse signal type
    signal_type_str = form_input.get("signal_type", SignalType.RANDOM_WALK.value)
    signal_type = SignalType(signal_type_str)

    # Parse noise type
    noise_type_str = form_input.get("noise_type", NoiseType.GAUSSIAN.value)
    noise_type = NoiseType(noise_type_str)

    # Create signal configuration
    config = SignalConfig(
        signal_type=signal_type,
        min_val=min_val,
        max_val=max_val,
        frequency=float(form_input.get("frequency", 1.0)),
        amplitude=float(form_input.get("amplitude", 50.0)),
        offset=float(form_input.get("offset", 50.0)),
        drift_rate=float(form_input.get("drift_rate", 0.0)),
        noise_type=noise_type,
        noise_level=float(form_input.get("noise_level", 5.0)),
        seed=int(seed_input) if seed_input else None,
        anomaly_probability=float(form_input.get("anomaly_prob", 0.001)),
        anomaly_multiplier=float(form_input.get("anomaly_mult", 3.0)),
        spike_probability=float(form_input.get("spike_prob", 0.0005)),
        missing_data_prob=float(form_input.get("missing_prob", 0.0)),
        data_quality=float(form_input.get("data_quality", 1.0)),
        custom_function=form_input.get("custom_function"),
    )

    created = []
    for i in range(num_signals):
        # Benzersiz sinyal ismi oluştur
        base_name = f"{prefix}_{i+1:03d}"
        signal_name = generate_unique_signal_name(base_name)

        # Sinyal oluştur
        signal = AdvancedSignalGenerator(config, name=signal_name)
        SIGNALS[signal_name] = signal
        created.append(signal_name)

    return {
        "status": "success",
        "message": f"Created {len(created)} new signal(s)",
        "created": created,
        "total_signals": len(SIGNALS),
    }


@runtime.server.on_ws()
async def stream(signal_name, websocket, _):
    """WebSocket stream handler"""
    if signal_name not in SIGNALS:
        await websocket.close()
        return

    # WebSocket'i aktif listeye ekle
    if signal_name not in ACTIVE_WEBSOCKETS:
        ACTIVE_WEBSOCKETS[signal_name] = []
    ACTIVE_WEBSOCKETS[signal_name].append(websocket)

    signal = SIGNALS[signal_name]

    try:
        async for value in signal.async_generator(interval=0.03):
            if value is not None:
                await websocket.send_json(
                    {
                        "timestamp": time(),
                        "value": value,
                        "signal_name": signal_name,
                        "signal_type": signal.config.signal_type.value,
                    }
                )
            await asyncio.sleep(0)

    except Exception:
        pass
    finally:
        # WebSocket'i listeden çıkar
        if (
            signal_name in ACTIVE_WEBSOCKETS
            and websocket in ACTIVE_WEBSOCKETS[signal_name]
        ):
            ACTIVE_WEBSOCKETS[signal_name].remove(websocket)
        await websocket.close()


if __name__ == "__main__":
    runtime.start()
