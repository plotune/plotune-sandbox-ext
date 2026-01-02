# random_signal.py
import asyncio
import random
import numpy as np
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from collections import deque
import uuid


class SignalType(Enum):
    RANDOM_WALK = "random_walk"
    SINUSOIDAL = "sinusoidal"
    SAWTOOTH = "sawtooth"
    SQUARE = "square"
    TRIANGULAR = "triangular"
    EXPONENTIAL = "exponential"
    LOGARITHMIC = "logarithmic"
    GAUSSIAN = "gaussian"
    POISSON = "poisson"
    MARKOV = "markov"
    CHAOTIC = "chaotic"


class NoiseType(Enum):
    GAUSSIAN = "gaussian"
    UNIFORM = "uniform"
    EXPONENTIAL = "exponential"
    POISSON = "poisson"
    RAYLEIGH = "rayleigh"
    SALT_PEPPER = "salt_pepper"


@dataclass
class SignalConfig:
    signal_type: SignalType = SignalType.RANDOM_WALK
    min_val: float = 0.0
    max_val: float = 100.0
    frequency: float = 1.0
    amplitude: float = 50.0
    offset: float = 50.0
    phase: float = 0.0
    drift_rate: float = 0.0
    noise_type: NoiseType = NoiseType.GAUSSIAN
    noise_level: float = 5.0
    seed: Optional[int] = None
    anomaly_probability: float = 0.001
    anomaly_multiplier: float = 3.0
    spike_probability: float = 0.0005
    spike_duration: int = 3
    spike_multiplier: float = 5.0
    data_quality: float = 1.0
    missing_data_prob: float = 0.0
    markov_states: List[float] = field(default_factory=lambda: [0, 25, 50, 75, 100])
    transition_matrix: List[List[float]] = field(default_factory=list)
    chaotic_param: float = 3.7
    custom_function: Optional[str] = None


class AdvancedSignalGenerator:
    def __init__(self, config: SignalConfig, name: Optional[str] = None):
        self.config = config
        self.name = name or f"signal_{uuid.uuid4().hex[:8]}"
        self.timestamp = datetime.now()
        self.history = deque(maxlen=1000)
        self.value = self._initialize_value()
        self.markov_state = 0
        self.chaotic_value = random.random()

        if config.seed is not None:
            random.seed(config.seed)
            np.random.seed(config.seed)

        if not config.transition_matrix and config.signal_type == SignalType.MARKOV:
            self._initialize_markov_matrix()

    def _initialize_value(self) -> float:
        if self.config.signal_type == SignalType.MARKOV:
            return random.choice(self.config.markov_states)
        return random.uniform(self.config.min_val, self.config.max_val)

    def _initialize_markov_matrix(self):
        n = len(self.config.markov_states)
        self.config.transition_matrix = []
        for i in range(n):
            row = np.random.dirichlet(np.ones(n))
            self.config.transition_matrix.append(row.tolist())

    def _add_noise(self, value: float) -> float:
        noise = 0.0
        if self.config.noise_type == NoiseType.GAUSSIAN:
            noise = np.random.normal(0, self.config.noise_level)
        elif self.config.noise_type == NoiseType.UNIFORM:
            noise = np.random.uniform(-self.config.noise_level, self.config.noise_level)
        elif self.config.noise_type == NoiseType.EXPONENTIAL:
            noise = np.random.exponential(self.config.noise_level) * random.choice(
                [-1, 1]
            )
        elif self.config.noise_type == NoiseType.POISSON:
            noise = np.random.poisson(self.config.noise_level)
        elif self.config.noise_type == NoiseType.RAYLEIGH:
            noise = np.random.rayleigh(self.config.noise_level)
        elif self.config.noise_type == NoiseType.SALT_PEPPER:
            if random.random() < 0.001:
                noise = self.config.noise_level * random.choice([-1, 1]) * 10

        return value + noise

    def _add_anomaly(self, value: float) -> float:
        if random.random() < self.config.anomaly_probability:
            anomaly = (
                random.choice([-1, 1])
                * self.config.anomaly_multiplier
                * self.config.noise_level
            )
            return value + anomaly
        return value

    def _add_spike(self, value: float, spike_counter: int) -> tuple:
        if spike_counter > 0:
            return value * self.config.spike_multiplier, spike_counter - 1
        elif random.random() < self.config.spike_probability:
            return value * self.config.spike_multiplier, self.config.spike_duration

        return value, 0

    def _handle_missing_data(self, value: float) -> Optional[float]:
        if random.random() < self.config.missing_data_prob:
            return None
        return value

    def _update_markov_state(self):
        current_state = self.markov_state
        probabilities = self.config.transition_matrix[current_state]
        next_state = random.choices(
            range(len(self.config.markov_states)), weights=probabilities
        )[0]
        self.markov_state = next_state
        return self.config.markov_states[next_state]

    def _update_chaotic_value(self):
        self.chaotic_value = (
            self.config.chaotic_param * self.chaotic_value * (1 - self.chaotic_value)
        )
        return (
            self.chaotic_value * (self.config.max_val - self.config.min_val)
            + self.config.min_val
        )

    def generate_value(self, t: Optional[float] = None) -> Optional[float]:
        if t is None:
            t = datetime.now().timestamp()

        base_value = self.value

        if self.config.signal_type == SignalType.RANDOM_WALK:
            step = random.uniform(-1, 1) * self.config.noise_level
            base_value += step

        elif self.config.signal_type == SignalType.SINUSOIDAL:
            base_value = self.config.offset + self.config.amplitude * np.sin(
                2 * np.pi * self.config.frequency * t + self.config.phase
            )

        elif self.config.signal_type == SignalType.SAWTOOTH:
            period = 1.0 / self.config.frequency
            phase = (t % period) / period
            base_value = self.config.offset + self.config.amplitude * (2 * phase - 1)

        elif self.config.signal_type == SignalType.SQUARE:
            period = 1.0 / self.config.frequency
            phase = (t % period) / period
            base_value = self.config.offset + (
                self.config.amplitude if phase < 0.5 else -self.config.amplitude
            )

        elif self.config.signal_type == SignalType.TRIANGULAR:
            period = 1.0 / self.config.frequency
            phase = (t % period) / period
            if phase < 0.5:
                base_value = self.config.offset + self.config.amplitude * (
                    4 * phase - 1
                )
            else:
                base_value = self.config.offset + self.config.amplitude * (
                    3 - 4 * phase
                )

        elif self.config.signal_type == SignalType.EXPONENTIAL:
            base_value = self.config.offset + self.config.amplitude * np.exp(
                -self.config.frequency * (t % 10)
            )

        elif self.config.signal_type == SignalType.LOGARITHMIC:
            base_value = self.config.offset + self.config.amplitude * np.log1p(t % 10)

        elif self.config.signal_type == SignalType.GAUSSIAN:
            base_value = np.random.normal(
                (self.config.min_val + self.config.max_val) / 2,
                (self.config.max_val - self.config.min_val) / 6,
            )

        elif self.config.signal_type == SignalType.POISSON:
            base_value = np.random.poisson(
                (self.config.min_val + self.config.max_val) / 2
            )

        elif self.config.signal_type == SignalType.MARKOV:
            base_value = self._update_markov_state()

        elif self.config.signal_type == SignalType.CHAOTIC:
            base_value = self._update_chaotic_value()

        elif self.config.custom_function:
            try:
                safe_dict = {
                    "t": t,
                    "sin": np.sin,
                    "cos": np.cos,
                    "exp": np.exp,
                    "log": np.log,
                    "random": random.random,
                    "np": np,
                }
                base_value = eval(
                    self.config.custom_function, {"__builtins__": {}}, safe_dict
                )
            except BaseException:
                base_value = self.value

        base_value += self.config.drift_rate * t / 3600
        base_value = max(self.config.min_val, min(self.config.max_val, base_value))

        noisy_value = self._add_noise(base_value)
        anomalous_value = self._add_anomaly(noisy_value)

        if not hasattr(self, "spike_counter"):
            self.spike_counter = 0
        spiked_value, self.spike_counter = self._add_spike(
            anomalous_value, self.spike_counter
        )
        final_value = self._handle_missing_data(spiked_value)

        self.value = final_value if final_value is not None else base_value
        self.history.append(
            {
                "timestamp": datetime.now(),
                "value": final_value,
                "base_value": base_value,
                "has_anomaly": anomalous_value != noisy_value,
                "has_spike": spiked_value != anomalous_value,
                "is_missing": final_value is None,
            }
        )

        return final_value

    async def async_generator(self, interval: float = 0.03):
        """Async generator"""
        while True:
            value = self.generate_value(datetime.now().timestamp())
            if value is not None:
                yield value
            await asyncio.sleep(interval)

    def get_statistics(self) -> Dict[str, Any]:
        """İstatistikleri hesapla"""
        if not self.history:
            return {}

        values = [h["value"] for h in self.history if h["value"] is not None]
        if not values:
            return {}

        return {
            "mean": np.mean(values),
            "std": np.std(values),
            "min": np.min(values),
            "max": np.max(values),
            "median": np.median(values),
            "anomaly_count": sum(
                1 for h in self.history if h.get("has_anomaly", False)
            ),
            "spike_count": sum(1 for h in self.history if h.get("has_spike", False)),
            "missing_count": sum(1 for h in self.history if h.get("is_missing", False)),
            "data_quality": len(values) / len(self.history) if self.history else 0,
        }
