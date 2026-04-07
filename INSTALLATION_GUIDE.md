# StakeBrain Installation Guide

## 🚀 Quick Start

StakeBrain uses a staged dependency management system for optimal performance and resource usage. Choose the installation method that best fits your needs.

## 📋 Prerequisites

- **Python 3.8+** (Python 3.10+ recommended)
- **pip** (latest version)
- **Git** (for development installation)
- **4GB+ RAM** (8GB+ recommended for full features)
- **Internet connection** (for data collection)

## 🎯 Installation Methods

### Method 1: Automatic Dependency Check & Install (Recommended)

```bash
# Clone the repository
git clone https://github.com/stakebrain/stakebrain.git
cd stakebrain

# Check dependencies and get installation recommendations
python check_dependencies.py

# Install missing dependencies interactively
python main.py --install-deps
```

### Method 2: Staged Installation (Resource Efficient)

#### Core System Only (Minimal)
```bash
pip install -r requirements-core.txt
```
**Use case**: Basic betting analysis, data storage, simple predictions
**Memory usage**: ~200MB
**Features**: Core engine, database, basic models

#### Add Dashboard
```bash
pip install -r requirements-core.txt -r requirements-dashboard.txt
```
**Use case**: Web interface for monitoring and analysis
**Memory usage**: ~400MB
**Features**: Core + Streamlit dashboard, visualizations, PDF export

#### Add Data Collection
```bash
pip install -r requirements-core.txt -r requirements-scraping.txt
```
**Use case**: Automated data collection from web sources
**Memory usage**: ~300MB
**Features**: Core + web scraping, social media APIs

#### Add NLP Features
```bash
pip install -r requirements-core.txt -r requirements-nlp.txt
```
**Use case**: Social media sentiment analysis
**Memory usage**: ~600MB (after downloading language models)
**Features**: Core + text processing, sentiment analysis

#### Full Installation
```bash
pip install -r requirements.txt
# OR
pip install -r requirements-core.txt -r requirements-dashboard.txt -r requirements-scraping.txt -r requirements-nlp.txt -r requirements-optional.txt
```
**Use case**: All features enabled
**Memory usage**: ~800MB+
**Features**: Everything included

### Method 3: Package Installation (Future)

```bash
# Core installation
pip install stakebrain

# With dashboard
pip install stakebrain[dashboard]

# With data collection
pip install stakebrain[scraping]

# With NLP features
pip install stakebrain[nlp]

# Full installation
pip install stakebrain[full]

# Development installation
pip install stakebrain[dev]
```

## 🔧 Configuration

### 1. Initial Setup
```bash
# Copy configuration template
cp config/config.yaml.template config/config.yaml

# Edit configuration
nano config/config.yaml  # or your preferred editor
```

### 2. Database Initialization
```bash
# Initialize database with default schema
python -c "from data.database import StakeBrainDB; db = StakeBrainDB(); print('Database initialized')"
```

### 3. API Keys (Optional)
Edit `config/config.yaml` to add API keys for:
- **Football-Data.org** (free soccer data)
- **The Odds API** (betting odds)
- **Twitter API** (social sentiment)
- **Reddit API** (social monitoring)

## 🚀 Running StakeBrain

### Basic Usage
```bash
# Check system status
python main.py --check-deps

# Run with minimal resources
python main.py --minimal

# Run dashboard
python main.py --mode dashboard

# Run data collection
python main.py --mode collect

# Run live betting analysis
python main.py --mode live --dry-run
```

### Advanced Usage
```bash
# Verbose initialization (see what's loading)
python main.py --verbose

# Sport-specific analysis
python main.py --sport soccer
python main.py --sport tennis

# Backtesting
python main.py --mode backtest --sport soccer
```

## 🔍 Troubleshooting

### Common Issues

#### 1. Import Errors
```bash
# Check which dependencies are missing
python check_dependencies.py

# Install missing packages
python main.py --install-deps
```

#### 2. Memory Issues
```bash
# Use minimal mode
python main.py --minimal

# Or install only core dependencies
pip install -r requirements-core.txt
```

#### 3. Slow Startup
```bash
# Use staged initialization
python main.py --verbose  # See what's taking time

# Consider minimal installation
pip uninstall stakebrain
pip install -r requirements-core.txt
```

#### 4. Dashboard Won't Load
```bash
# Install dashboard dependencies
pip install -r requirements-dashboard.txt

# Run dashboard directly
streamlit run dashboard/main.py
```

### Dependency Conflicts

If you encounter dependency conflicts:

```bash
# Create fresh virtual environment
python -m venv stakebrain_env
source stakebrain_env/bin/activate  # Linux/Mac
# OR
stakebrain_env\Scripts\activate  # Windows

# Install in clean environment
pip install -r requirements-core.txt
```

## 📊 Performance Optimization

### Memory Usage by Component

| Component | Memory Usage | Load Time | Required For |
|-----------|-------------|-----------|--------------|
| Core System | ~100MB | 1-2s | Basic functionality |
| Pandas/NumPy | ~80MB | 2-3s | Data processing |
| Streamlit | ~120MB | 3-4s | Web dashboard |
| Selenium | ~60MB | 2-3s | Web scraping |
| Spacy | ~200MB | 5-10s | NLP features |
| XGBoost | ~40MB | 1-2s | Advanced ML |

### Optimization Tips

1. **Use lazy loading**: Components load only when needed
2. **Choose appropriate mode**: Don't load dashboard for CLI usage
3. **Monitor memory**: Use `--verbose` to see initialization details
4. **Staged installation**: Install only needed features

## 🔄 Updates

### Updating Dependencies
```bash
# Check for updates
pip list --outdated

# Update core dependencies
pip install -r requirements-core.txt --upgrade

# Update all dependencies
pip install -r requirements.txt --upgrade
```

### Updating StakeBrain
```bash
# Pull latest changes
git pull origin main

# Check for new dependencies
python check_dependencies.py

# Install any new requirements
python main.py --install-deps
```

## 🆘 Getting Help

1. **Check logs**: `logs/stakebrain.log`
2. **Run diagnostics**: `python check_dependencies.py`
3. **Verbose mode**: `python main.py --verbose`
4. **GitHub Issues**: Report bugs and request features
5. **Documentation**: Read the full documentation

## 📈 Next Steps

After installation:

1. **Configure APIs** for real data collection
2. **Run tests** to verify installation: `python test_foundation.py`
3. **Start dashboard** to explore features: `python main.py --mode dashboard`
4. **Read documentation** for advanced usage
5. **Join community** for support and updates
