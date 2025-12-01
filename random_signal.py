# random_signal.py
from uuid import uuid4

class RandomSignal:
    def __init__(self, min_val: float, max_val: float, seed: int, include_noise: bool, noise_level: float):
        self.name = uuid4().hex
        self.min_val = min_val
        self.max_val = max_val
        self.seed = seed
        self.include_noise = include_noise
        self.noise_level = noise_level

    # synchronous iterator (keeps backward compatibility)
    def __iter__(self):
        import random
        import numpy as np

        random.seed(self.seed)
        while True:
            base_value = random.uniform(self.min_val, self.max_val)
            if self.include_noise:
                noise = np.random.normal(0, self.noise_level)
                yield base_value + noise
            else:
                yield base_value

    # asynchronous iterator (for async for usage)
    async def __aiter__(self):
        import random
        import numpy as np
        import asyncio

        random.seed(self.seed)
        while True:
            base_value = random.uniform(self.min_val, self.max_val)
            if self.include_noise:
                noise = np.random.normal(0, self.noise_level)
                val = base_value + noise
            else:
                val = base_value
            # allow event loop to run other tasks
            await asyncio.sleep(0)
            yield val
