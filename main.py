# main.py
from datetime import datetime, timedelta
from time import time
import asyncio
import json
from typing import Dict, List, Optional, Any
from dataclasses import asdict
import pandas as pd
import uuid
from collections import defaultdict

from plotune_sdk.utils import AVAILABLE_PORT
from plotune_sdk.runtime import PlotuneRuntime
from plotune_sdk.forms import FormLayout
from random_signal import AdvancedSignalGenerator, SignalConfig, SignalType, NoiseType

CONFIG_PATH = "plugin.json"

# Global state
SIGNALS: Dict[str, AdvancedSignalGenerator] = {}  # Tüm sinyaller
SIGNAL_CONFIGS: Dict[str, SignalConfig] = {}      # Sinyal konfigürasyonları
SIGNAL_SESSIONS: Dict[str, str] = {}             # signal_name -> session_id
SESSIONS: Dict[str, List[str]] = defaultdict(list)  # session_id -> [signal_names]
ACTIVE_WEBSOCKETS: Dict[str, List[Any]] = {}      # Aktif websocket bağlantıları
STATS_INTERVAL = 60

def get_config():
    with open(CONFIG_PATH, "r") as f:
        config = json.load(f)
    config["connection"]["port"] = AVAILABLE_PORT
    config["last_updated"] = datetime.utcnow().strftime("%Y-%m-%d")
    config["advanced_features"] = {
        "real_time_stats": True,
        "data_export": True,
        "alerting": True,
        "batch_processing": True,
        "custom_functions": True
    }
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

def generate_unique_signal_name(base_name: str) -> str:
    """Benzersiz sinyal ismi oluştur"""
    if base_name not in SIGNALS:
        return base_name
    
    # İsim zaten varsa, benzersiz yap
    counter = 1
    while True:
        new_name = f"{base_name}_{counter}"
        if new_name not in SIGNALS:
            return new_name
        counter += 1

async def stats_monitor():
    """Periodik istatistik toplama"""
    while True:
        await asyncio.sleep(STATS_INTERVAL)
        for signal_name, signal in SIGNALS.items():
            stats = signal.get_statistics()
            if stats and len(signal.history) > 0:
                try:
                    await CLIENT.toast(
                        title=f"Stats: {signal_name}",
                        message=f"Mean: {stats['mean']:.2f}, Std: {stats['std']:.2f}",
                        duration=2000
                    )
                except Exception as e:
                    print(f"Failed to send stats: {e}")

# Event handlers
@runtime.server.on_event("/fetch-meta")
async def my_variables(data: dict):
    """
    Core'un fetch-meta çağrısı:
    - Tüm aktif sinyal isimlerini döndür
    - Core bu isimleri alıp kendi add_variable'ını çağıracak
    """
    print(f"[fetch-meta] called at {datetime.now().isoformat()}")
    
    # Tüm aktif sinyallerin isimlerini döndür
    headers = list(SIGNALS.keys())
    print(f"[fetch-meta] Returning {len(headers)} signal(s): {headers[:5]}{'...' if len(headers) > 5 else ''}")
    
    return {"headers": headers}

@runtime.server.on_event("/form")
async def generate_the_form(data: dict):
    """Form şemasını oluştur - Core GET çağırır"""
    form = FormLayout()
    
    # Mevcut sinyal sayısını göster
    current_count = len(SIGNALS)
    
    # Tab 1: Basic Configuration
    form.add_tab("Basic Configuration") \
        .add_text("prefix", "Signal Prefix", 
                 default=f"Signal_{uuid.uuid4().hex[:4]}", 
                 required=True) \
        .add_number("num_signals", "Number of Signals", 
                   default=4, min_val=1, max_val=50, required=True) \
        .add_number("min_val", "Minimum Value", default=0, required=True) \
        .add_number("max_val", "Maximum Value", default=100, required=True) \
        .add_number("seed", "Random Seed", 
                   default=int(time()) % 10000, required=False)
    
    # Tab 2: Signal Type
    form.add_tab("Signal Type") \
        .add_combobox("signal_type", "Signal Type", 
                     options=[t.value for t in SignalType],
                     default=SignalType.RANDOM_WALK.value,
                     required=True) \
        .add_number("frequency", "Frequency (Hz)", 
                   default=1.0, min_val=0.01, max_val=100, required=False) \
        .add_number("amplitude", "Amplitude", 
                   default=50.0, min_val=0, max_val=1000, required=False) \
        .add_number("offset", "Offset", 
                   default=50.0, min_val=-1000, max_val=1000, required=False) \
        .add_number("drift_rate", "Drift Rate", 
                   default=0.0, min_val=-10, max_val=10, required=False)
    
    # Tab 3: Noise Configuration
    form.add_tab("Noise & Anomalies") \
        .add_combobox("noise_type", "Noise Type",
                     options=[t.value for t in NoiseType],
                     default=NoiseType.GAUSSIAN.value,
                     required=True) \
        .add_number("noise_level", "Noise Level", 
                   default=5.0, min_val=0, max_val=100, required=False) \
        .add_number("anomaly_prob", "Anomaly Probability", 
                   default=0.001, min_val=0, max_val=1, required=False) \
        .add_number("anomaly_mult", "Anomaly Multiplier", 
                   default=3.0, min_val=1, max_val=20, required=False) \
        .add_number("spike_prob", "Spike Probability", 
                   default=0.0005, min_val=0, max_val=1, required=False)
    
    # Tab 4: Advanced
    form.add_tab("Advanced") \
        .add_text("custom_function", "Custom Function", 
                 default="sin(t) * amplitude + offset", required=False) \
        .add_number("data_quality", "Data Quality (0-1)", 
                   default=1.0, min_val=0, max_val=1, required=False) \
        .add_number("missing_prob", "Missing Data Probability", 
                   default=0.0, min_val=0, max_val=0.5, required=False) \
        .add_checkbox("enable_stats", "Enable Statistics", default=True)
    
    # Tab 5: Management
    form.add_tab("Management") \
        .add_button("export_all", "Export All Signals", action={
            "method": "POST",
            "url": "/export/all",
            "payload_fields": []
        }) \
        .add_button("clear_selected", "Clear Selected Session", action={
            "method": "POST",
            "url": "/clear/session",
            "payload_fields": ["session_id"]
        })
    
    return form.to_schema()

@runtime.server.on_event("/form", method="POST")
async def handle_form_submission(form_input: dict):
    """
    Form gönderildiğinde:
    1. Benzersiz bir session ID oluştur
    2. Yeni sinyaller oluştur
    3. Sadece sinyalleri kaydet, add_variable çağırma!
    """
    print(f"[form POST] Form submitted at {datetime.now().isoformat()}")
    
    # Benzersiz session ID oluştur
    session_id = f"session_{uuid.uuid4().hex[:8]}"
    
    prefix = form_input.get("prefix", f"Signal_{uuid.uuid4().hex[:4]}")
    num_signals = int(form_input.get("num_signals", 4))
    min_val = float(form_input.get("min_val", 0))
    max_val = float(form_input.get("max_val", 100))
    seed_input = form_input.get("seed")
    
    # Signal type
    signal_type_str = form_input.get("signal_type", SignalType.RANDOM_WALK.value)
    signal_type = SignalType(signal_type_str)
    
    # Noise type
    noise_type_str = form_input.get("noise_type", NoiseType.GAUSSIAN.value)
    noise_type = NoiseType(noise_type_str)
    
    # Sinyal konfigürasyonu oluştur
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
        custom_function=form_input.get("custom_function")
    )
    
    created = []
    for i in range(num_signals):
        # Benzersiz sinyal ismi oluştur
        base_name = f"{prefix}_{i+1:03d}"
        signal_name = generate_unique_signal_name(base_name)
        
        # Sinyal oluştur
        signal = AdvancedSignalGenerator(config, name=signal_name)
        
        # Global state'e ekle
        SIGNALS[signal_name] = signal
        SIGNAL_CONFIGS[signal_name] = config
        SIGNAL_SESSIONS[signal_name] = session_id
        SESSIONS[session_id].append(signal_name)
        
        created.append(signal_name)
        print(f"[form POST] Created signal: {signal_name}")
    
    # İstatistik monitorünü başlat (eğer başlamadıysa)
    if not any(task.get_name() == "stats_monitor" for task in asyncio.all_tasks()):
        asyncio.create_task(stats_monitor(), name="stats_monitor")
    
    return {
        "status": "success",
        "message": f"Created {len(created)} new signal(s)",
        "session_id": session_id,
        "created": created,
        "total_signals": len(SIGNALS),
        "note": "Core will call /fetch-meta to get signal names and register them itself"
    }

@runtime.server.on_event("/export/all", method="POST")
async def export_all_signals(data: dict):
    """Tüm sinyalleri export et"""
    export_format = data.get("format", "json")
    limit = int(data.get("limit", 1000))
    
    all_data = {}
    for name, signal in SIGNALS.items():
        history = list(signal.history)[-limit:]
        all_data[name] = [
            {
                "timestamp": h['timestamp'].isoformat(),
                "value": h['value'],
                "has_anomaly": h.get('has_anomaly', False),
                "has_spike": h.get('has_spike', False),
                "is_missing": h.get('is_missing', False)
            }
            for h in history
        ]
    
    if export_format == "csv":
        rows = []
        for signal_name, data_list in all_data.items():
            for item in data_list:
                rows.append({
                    "signal": signal_name,
                    "timestamp": item['timestamp'],
                    "value": item['value'],
                    "anomaly": item['has_anomaly'],
                    "spike": item['has_spike'],
                    "missing": item['is_missing'],
                    "session": SIGNAL_SESSIONS.get(signal_name, "unknown")
                })
        
        df = pd.DataFrame(rows)
        csv_data = df.to_csv(index=False)
        return {
            "status": "success",
            "format": "csv",
            "data": csv_data,
            "filename": f"all_signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        }
    else:
        return {
            "status": "success",
            "format": "json",
            "data": all_data,
            "filename": f"all_signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        }

@runtime.server.on_event("/clear/session", method="POST")
async def clear_session(data: dict):
    """Belirli bir session'a ait sinyalleri temizle"""
    session_id = data.get("session_id")
    
    if not session_id:
        return {"error": "session_id required"}
    
    if session_id not in SESSIONS:
        return {"error": "Session not found"}
    
    signal_names = SESSIONS[session_id].copy()
    cleared = []
    
    for signal_name in signal_names:
        if signal_name in SIGNALS:
            # WebSocket bağlantılarını kapat
            if signal_name in ACTIVE_WEBSOCKETS:
                for ws in ACTIVE_WEBSOCKETS[signal_name]:
                    try:
                        await ws.close()
                    except:
                        pass
                del ACTIVE_WEBSOCKETS[signal_name]
            
            # Sinyali temizle
            del SIGNALS[signal_name]
            if signal_name in SIGNAL_CONFIGS:
                del SIGNAL_CONFIGS[signal_name]
            if signal_name in SIGNAL_SESSIONS:
                del SIGNAL_SESSIONS[signal_name]
            
            cleared.append(signal_name)
    
    # Session'ı temizle
    del SESSIONS[session_id]
    
    # Toast gönder
    try:
        await CLIENT.toast(
            title="Session Cleared",
            message=f"Cleared {len(cleared)} signal(s) from session {session_id[:8]}",
            duration=3000
        )
    except:
        pass
    
    return {
        "status": "success",
        "message": f"Cleared {len(cleared)} signal(s) from session {session_id}",
        "cleared": cleared,
        "remaining_signals": len(SIGNALS)
    }

@runtime.server.on_event("/signals/list")
async def list_signals(data: dict):
    """Tüm sinyalleri ve session bilgilerini listele"""
    signals_info = []
    
    for name, signal in SIGNALS.items():
        stats = signal.get_statistics()
        session_id = SIGNAL_SESSIONS.get(name, "unknown")
        
        signals_info.append({
            "name": name,
            "session": session_id,
            "type": signal.config.signal_type.value,
            "config": {
                "min": signal.config.min_val,
                "max": signal.config.max_val,
                "noise_type": signal.config.noise_type.value,
                "frequency": signal.config.frequency
            },
            "stats": stats,
            "active_websockets": len(ACTIVE_WEBSOCKETS.get(name, [])),
            "history_count": len(signal.history)
        })
    
    # Session bilgilerini topla
    session_info = {}
    for session_id, signal_names in SESSIONS.items():
        session_info[session_id] = {
            "signal_count": len(signal_names),
            "signals": signal_names[:5],  # İlk 5 sinyal
            "created": "unknown"
        }
    
    return {
        "total_signals": len(SIGNALS),
        "total_sessions": len(SESSIONS),
        "sessions": session_info,
        "signals": signals_info
    }

@runtime.server.on_event("/signal/{signal_name}/info")
async def get_signal_info(signal_name: str, data: dict):
    """Belirli bir sinyalin detaylı bilgilerini getir"""
    if signal_name not in SIGNALS:
        return {"error": "Signal not found"}
    
    signal = SIGNALS[signal_name]
    stats = signal.get_statistics()
    config = SIGNAL_CONFIGS.get(signal_name)
    
    return {
        "name": signal_name,
        "session": SIGNAL_SESSIONS.get(signal_name, "unknown"),
        "config": asdict(config) if config else None,
        "stats": stats,
        "active_websocket_count": len(ACTIVE_WEBSOCKETS.get(signal_name, [])),
        "history_size": len(signal.history),
        "current_value": signal.value,
        "timestamp": datetime.now().isoformat()
    }

@runtime.server.on_ws()
async def stream(signal_name, websocket, _):
    """WebSocket stream handler - Core sinyali isimle çağırır"""
    print(f"[WebSocket] Requested for signal: {signal_name}")
    
    if signal_name not in SIGNALS:
        print(f"[WebSocket] Signal '{signal_name}' not found, closing connection")
        await websocket.close()
        return
    
    # WebSocket'i aktif listeye ekle
    if signal_name not in ACTIVE_WEBSOCKETS:
        ACTIVE_WEBSOCKETS[signal_name] = []
    ACTIVE_WEBSOCKETS[signal_name].append(websocket)
    
    signal = SIGNALS[signal_name]
    stats_counter = 0
    
    print(f"[WebSocket] Starting stream for {signal_name}, active connections: {len(ACTIVE_WEBSOCKETS[signal_name])}")
    
    try:
        async for value in signal.async_generator(interval=0.03):
            if value is not None:
                # Her 100 veride bir istatistik gönder
                stats = None
                stats_counter += 1
                if stats_counter % 100 == 0:
                    stats = signal.get_statistics()
                    stats_counter = 0
                
                await websocket.send_json({
                    "timestamp": time(),
                    "value": value,
                    "signal_name": signal_name,
                    "signal_type": signal.config.signal_type.value,
                    "session": SIGNAL_SESSIONS.get(signal_name, "unknown"),
                    "stats": stats
                })
            
            await asyncio.sleep(0)  # Diğer task'lere fırsat ver
            
    except asyncio.CancelledError:
        print(f"[WebSocket] Stream cancelled for {signal_name}")
    except Exception as e:
        print(f"[WebSocket] Error for {signal_name}: {str(e)}")
    finally:
        # WebSocket'i listeden çıkar
        if signal_name in ACTIVE_WEBSOCKETS and websocket in ACTIVE_WEBSOCKETS[signal_name]:
            ACTIVE_WEBSOCKETS[signal_name].remove(websocket)
            print(f"[WebSocket] Connection closed for {signal_name}, remaining: {len(ACTIVE_WEBSOCKETS[signal_name])}")
        
        if signal_name in ACTIVE_WEBSOCKETS and len(ACTIVE_WEBSOCKETS[signal_name]) == 0:
            del ACTIVE_WEBSOCKETS[signal_name]
        
        try:
            await websocket.close()
        except:
            pass

# Tray actions - Sadece monitoring için
@runtime.tray("Signal Status")
async def show_signal_status():
    """Tray menüsünden sinyal durumunu göster"""
    try:
        await CLIENT.toast(
            title="Data Stream Status",
            message=f"Active: {len(SIGNALS)} signals, {len(ACTIVE_WEBSOCKETS)} streaming",
            duration=3000
        )
    except Exception as e:
        print(f"Toast failed: {e}")

@runtime.tray("Recent Activity")
async def show_recent_activity():
    """Son aktiviteyi göster"""
    if not SIGNALS:
        try:
            await CLIENT.toast(
                title="No Signals",
                message="No signals created yet",
                duration=2000
            )
        except:
            pass
        return
    
    # Son 5 sinyali göster
    recent_signals = list(SIGNALS.keys())[-5:]
    message = "\n".join(recent_signals)
    
    try:
        await CLIENT.toast(
            title=f"Recent Signals ({len(SIGNALS)} total)",
            message=message,
            duration=4000
        )
    except:
        pass

if __name__ == "__main__":
    print("=" * 60)
    print("ADVANCED DATAOPS RANDOM DATA STREAM EXTENSION")
    print("=" * 60)
    print(f"✓ Extension ID: {config['id']}")
    print(f"✓ Signal Types: {len(SignalType)} available")
    print(f"✓ Noise Types: {len(NoiseType)} available")
    print("=" * 60)
    print("READY - Waiting for Core requests...")
    print("Expected flow:")
    print("1. Core GET /form → returns form schema")
    print("2. Core POST /form → creates signals")
    print("3. Core GET /fetch-meta → returns signal names")
    print("4. Core registers signals internally")
    print("5. Core connects via WebSocket to stream data")
    print("=" * 60)
    
    runtime.start()