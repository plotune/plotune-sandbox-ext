# Plotune Sandbox DataOps Random Stream Extension

![Plotune Extension](https://img.shields.io/badge/Plotune-Extension-blue)
![Python](https://img.shields.io/badge/Python-3.8+-green)

An advanced random data stream generator extension for Plotune, designed specifically for DataOps testing and development. This extension provides a comprehensive toolkit for generating realistic data streams with multiple signal types, noise patterns, and anomaly injection capabilities.

## ✨ Features

### 📊 Signal Types (11 Different Types)
- **Random Walk** - Random walk with drift
- **Sinusoidal** - Sine wave generator
- **Sawtooth** - Sawtooth wave pattern
- **Square** - Square wave generator
- **Triangular** - Triangle wave pattern
- **Exponential** - Exponential function
- **Logarithmic** - Logarithmic function
- **Gaussian** - Normal distribution
- **Poisson** - Poisson distribution
- **Markov Chain** - Markov chain with configurable states
- **Chaotic** - Chaotic systems (Logistic map)

### 🔊 Noise Types (6 Different Patterns)
- **Gaussian** - Gaussian (normal) noise
- **Uniform** - Uniform distribution noise
- **Exponential** - Exponential noise
- **Poisson** - Poisson noise
- **Rayleigh** - Rayleigh noise
- **Salt & Pepper** - Impulse noise simulation

### ⚡ Data Quality Features
- **Anomaly Injection** - Controlled anomaly injection with configurable probability
- **Spike Detection** - Spike generation with adjustable duration and magnitude
- **Missing Data** - Simulated missing data points with probability control
- **Data Quality Metrics** - Configurable data quality levels (0-1 scale)
- **Custom Functions** - Support for custom Python mathematical functions

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- Plotune Core running (usually on http://127.0.0.1:8000)
- Plotune SDK installed

### Installation Steps

1. **Clone or download the extension files:**
```bash
git clone <repository-url>
cd plotune-advanced-dataops-stream
```

2. **Install required dependencies:**
```bash
pip install numpy plotune-sdk
```

3. **Configure the extension (plugin.json):**
```json
{
    "name": "Advanced DataOps Random Stream",
    "id": "advanced_dataops_random_stream",
    "version": "2.0.0",
    "description": "Advanced random data stream generator for DataOps testing",
    "mode": "online",
    "author": "DataOps Team",
    "cmd": ["python", "main.py"],
    "enabled": true
}
```

4. **Install the extension in Plotune:**
   - Open Plotune UI
   - Go to Extensions → Add Extension
   - Select the plugin.json file
   - Enable the extension

## 📖 Usage

### Basic Workflow

1. **Configure Signals:**
   - Click on the extension to open the configuration form
   - Configure signal parameters in 4 tabs:
     - **Basic Configuration**: Signal prefix, count, range, seed
     - **Signal Type**: Choose from 11 signal types with frequency/amplitude
     - **Noise & Anomalies**: Select noise type and anomaly parameters
     - **Advanced**: Custom functions and data quality settings

2. **Generate Signals:**
   - Submit the form to create new signals
   - New signals are added to existing ones (no data loss)
   - Each signal gets a unique name

3. **Monitor Streams:**
   - Signals appear in Plotune's variable list
   - Connect to signals via WebSocket for real-time data
   - Visualize in Plotune dashboards

### Example Configurations

#### 1. **Random Walk with Gaussian Noise**
```json
{
  "prefix": "RW_Signal",
  "num_signals": 4,
  "min_val": 0,
  "max_val": 100,
  "signal_type": "random_walk",
  "noise_type": "gaussian",
  "noise_level": 5.0
}
```

#### 2. **Sinusoidal with Anomalies**
```json
{
  "prefix": "Sine_Signal",
  "num_signals": 2,
  "signal_type": "sinusoidal",
  "frequency": 2.0,
  "amplitude": 30,
  "anomaly_prob": 0.01,
  "anomaly_mult": 5.0
}
```

#### 3. **Custom Function Example**
```json
{
  "custom_function": "sin(t) * amplitude + cos(t*0.5) * offset",
  "amplitude": 40,
  "offset": 50,
  "noise_level": 2.0
}
```

## 🔧 Technical Details

### Architecture
- **Modular Design**: Separate signal generator module for clean architecture
- **Async First**: Built with async/await for high-performance streaming
- **Memory Efficient**: Limited history storage (1000 samples per signal)
- **Thread-Safe**: Proper handling of WebSocket connections

### Signal Parameters

#### Basic Parameters
- **min_val/max_val**: Value range for the signal
- **frequency**: Oscillation frequency in Hz
- **amplitude**: Wave amplitude
- **offset**: Signal offset from zero
- **drift_rate**: Linear drift over time

#### Noise Parameters
- **noise_type**: Type of noise to apply
- **noise_level**: Standard deviation or magnitude of noise

#### Anomaly Parameters
- **anomaly_probability**: Probability of anomalies (0-1)
- **anomaly_multiplier**: Magnitude multiplier for anomalies
- **spike_probability**: Probability of spikes
- **spike_duration**: Duration of spikes in samples
- **missing_data_prob**: Probability of missing data points

## 🧪 Use Cases

### 1. **Data Pipeline Testing**
- Test ETL pipelines with realistic data patterns
- Simulate edge cases and error conditions
- Validate data quality monitoring systems

### 2. **Machine Learning Development**
- Generate training data with known anomalies
- Test anomaly detection algorithms
- Simulate concept drift scenarios

### 3. **System Monitoring**
- Create realistic metrics for monitoring dashboards
- Test alerting systems with controlled anomalies
- Simulate system failures and recovery

### 4. **IoT Development**
- Simulate sensor data with various patterns
- Test time-series database performance
- Validate real-time processing systems

## 🔄 Integration with Plotune

### WebSocket Data Format
```json
{
  "timestamp": 1678901234.567,
  "value": 42.5,
  "signal_name": "Signal_001",
  "signal_type": "sinusoidal"
}
```

### Plotune Core Integration
- Signals automatically appear in Plotune variable list
- Real-time visualization in Plotune dashboards
- Historical data retention in Plotune database
- Alerting integration through Plotune rules engine

## 🛠️ Development
### Extending the Extension

#### Adding New Signal Types
1. Add new enum value to `SignalType` enum
2. Implement generation logic in `AdvancedSignalGenerator.generate_value()`
3. Update form options in `generate_the_form()`

#### Adding New Noise Types
1. Add new enum value to `NoiseType` enum
2. Implement noise logic in `AdvancedSignalGenerator._add_noise()`
3. Update form options in `generate_the_form()`

### Testing
```bash
# Run the extension locally for testing
python main.py

# Test with curl
curl http://localhost:<port>/fetch-meta
```

## ⚠️ Limitations

1. **Memory Usage**: Each signal stores up to 1000 historical values
2. **Performance**: Heavy configurations (50+ signals) may impact performance
3. **WebSocket Limits**: Many concurrent WebSocket connections may require tuning
4. **Custom Functions**: Limited to safe Python math operations for security

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

### Code Style
- Follow PEP 8 guidelines
- Use type hints for function signatures
- Add docstrings for public functions
- Keep async operations non-blocking

## 🆘 Support

For issues and questions:
1. Check the [Plotune documentation](https://plotune.net/docs)
2. Open an issue in the GitHub repository
3. Contact the development team

## 🙏 Acknowledgments

- Plotune SDK team for the excellent extension framework
- DataOps community for feedback and suggestions
- Open-source contributors for inspiration

---

**Happy Data Streaming!** 🚀

*Built with ❤️ for the DataOps community*
