# main.py
from datetime import datetime
from time import time
from plotune_sdk.utils import AVAILABLE_PORT

from plotune_sdk.runtime import PlotuneRuntime
from plotune_sdk.forms import FormLayout
from random_signal import RandomSignal
import json
import asyncio

CONFIG_PATH = "plugin.json"

SIGNALS = {}               # name -> RandomSignal
META_FETCHED = False       # first fetch-meta happened (names were handed)
REGISTERED = set()         # names already sent via add_variable (avoid duplicates)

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
    config=config
)

CLIENT = runtime.core_client

def to_bool(v, default=False):
    if isinstance(v, bool):
        return v
    if v is None:
        return default
    if isinstance(v, (int, float)):
        return bool(v)
    s = str(v).strip().lower()
    return s in ("1", "true", "yes", "on")

@runtime.server.on_event("/fetch-meta")
async def my_variables(data: dict):
    """
    Behaviour:
    - First fetch (META_FETCHED == False): return headers=list(SIGNALS.keys())
      and set META_FETCHED = True (names handed off).
    - Subsequent fetch (META_FETCHED == True): attempt to register signals via
      CLIENT.add_variable for any not yet REGISTERED, then return empty headers [].
    """
    global META_FETCHED, REGISTERED

    # First time call: hand over existing names (core likely not ready for add_variable)
    if not META_FETCHED:
        META_FETCHED = True
        headers = list(SIGNALS.keys())
        print("[fetch-meta] first call, returning headers:", headers)
        return {"headers": headers}

    # Subsequent calls: core indicates it is ready; register variables via add_variable
    print("[fetch-meta] subsequent call - attempting to register variables via add_variable")
    for name in list(SIGNALS.keys()):
        if name in REGISTERED:
            continue
        try:
            await CLIENT.add_variable(variable_name=name, variable_desc="Random Signal Generated")
            REGISTERED.add(name)
            print(f"[fetch-meta] registered variable: {name}")
        except Exception as e:
            # don't crash — log and continue; core might be temporarily unreachable
            print(f"[fetch-meta] failed to register {name}: {e}")

    return {"headers": []}


@runtime.server.on_event("/form")
async def generate_the_form(data: dict):
    form = FormLayout()

    # Tab 1: Settings
    form.add_tab("Settings") \
        .add_text("prefix", "Variable Prefix", default="RandomVar", required=True) \
        .add_number("num_signals", "Number of Signals", default=4, required=True) \
        .add_number("min_val", "Minimum Value", default=0, required=True) \
        .add_number("max_val", "Maximum Value", default=100, required=True) \
        .add_number("seed", "Random Seed", default=42, required=True) \
        .add_checkbox("include_noise", "Include Noise", default=True) \
        .add_number("noise_level", "Noise Level (Std Dev)", default=5, required=True)

    # Tab 2: Custom
    form.add_tab("Custom") \
        .add_file("file", "Optional file", required=False)

    # Group: Custom Group
    form.add_group("Custom Group") \
        .add_checkbox("enable", "Enable", default=True, required=False) \
        .add_button("forward", "Visit", action={
            "method": "POST",
            "url": "http://example.com/api/upload",
            "payload_fields": ["upload_file"]
        })

    # Debug print schema
    try:
        import json as _j
        print("[generate_the_form] schema:", _j.dumps(form.to_schema(), indent=2))
    except Exception:
        pass

    return form.to_schema()


@runtime.server.on_event("/form", method="POST")
async def get_answer(form_input: dict):
    """
    Create RandomSignal instances and, if core is already ready to accept add_variable
    (i.e., META_FETCHED True and/or REGISTERED logic), attempt to call add_variable here as well.
    """
    global META_FETCHED, REGISTERED
    print("Form submitted:", form_input)
    prefix = form_input.get("prefix", "RandomVar")
    num_signals = int(form_input.get("num_signals", 4))
    min_val = float(form_input.get("min_val", 0))
    max_val = float(form_input.get("max_val", 100))
    seed = int(form_input.get("seed", 42))
    include_noise = to_bool(form_input.get("include_noise", True))
    noise_level = float(form_input.get("noise_level", 5))

    created = []
    for i in range(num_signals):
        _signal = RandomSignal(
            min_val=min_val,
            max_val=max_val,
            seed=seed + i,  # different seeds per signal is nicer
            include_noise=include_noise,
            noise_level=noise_level
        )
        _signal.name = f"{prefix}_{_signal.name[:6]}"
        SIGNALS[_signal.name] = _signal
        created.append(_signal.name)

        # If core already indicated readiness (META_FETCHED True), try to register immediately.
        # Avoid duplicate registrations via REGISTERED set.
        if META_FETCHED and _signal.name not in REGISTERED:
            try:
                await CLIENT.add_variable(variable_name=_signal.name, variable_desc="Random Signal Generated")
                REGISTERED.add(_signal.name)
                print(f"[get_answer] immediately registered variable: {_signal.name}")
            except Exception as e:
                print(f"[get_answer] failed immediate add_variable for {_signal.name}: {e}")

    print("[get_answer] created signals:", created)
    return {"status": "success", "message": "Form saved!", "created": created}


@runtime.server.on_ws()
async def stream(signal_name, websocket, _):
    """
    WebSocket stream handler: supports both sync-iterator RandomSignal and async-iterator RandomSignal.
    Sends values in a loop with 0.03s sleep between sends.
    """
    print(signal_name, "requested")
    signal = SIGNALS.get(signal_name)
    if not signal:
        print(f"[stream] no such signal: {signal_name}, closing websocket")
        await websocket.close()
        return

    try:
        # If RandomSignal supports async iteration, use that.
        if hasattr(signal, "__aiter__"):
            print(f"[stream] using async iterator for {signal_name}")
            async for value in signal:
                await websocket.send_json({
                    "timestamp": time(),
                    "value": value,
                    "desc": f"{signal_name}"
                })
                await asyncio.sleep(0.03)
        else:
            # fallback to sync iterator via next()
            print(f"[stream] using sync iterator for {signal_name}")
            it = iter(signal)
            while True:
                value = next(it)       # RandomSignal yields quickly; this won't block long
                await websocket.send_json({
                    "timestamp": time(),
                    "value": value,
                    "desc": f"{signal_name}"
                })
                await asyncio.sleep(0.03)

    except Exception as e:
        print(f"[stream] websocket loop ended for {signal_name}: {e}")
        try:
            await websocket.close()
        except Exception:
            pass


if __name__ == "__main__":
    runtime.start()
