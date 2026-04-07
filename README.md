# StakeBrain 🧠⚽🎾🐕

**Pro Sports Betting Value Engine** - An automated Python system for discovering, evaluating, and tracking value bets across soccer, tennis, and greyhound racing.

## 🎯 Features

- **Multi-Sport Support**: Soccer, Tennis, Greyhound Racing
- **Real-time Data**: Live odds, match statistics, social media monitoring
- **Advanced Models**: Poisson, Elo, XGBoost, ensemble methods
- **Value Detection**: Edge calculation with Kelly criterion stake sizing
- **Social Intelligence**: Twitter/Telegram monitoring for injury/lineup news
- **Automated Pipeline**: Scheduled data collection and bet detection
- **Performance Tracking**: ROI, yield, Brier score, drawdown analysis
- **Interactive Dashboard**: Streamlit-based monitoring interface

## 🏗️ Architecture

```
StakeBrain/
├── data/                   # Data storage
│   ├── raw/               # Raw scraped data
│   ├── processed/         # Cleaned and processed data
│   └── historical/        # Historical datasets
├── models/                # Trained models by sport
│   ├── soccer/
│   ├── tennis/
│   └── greyhound/
├── features/              # Feature engineering modules
├── engine/                # Core betting logic
├── scrapers/              # Data collection modules
├── social_monitor/        # Social media monitoring
├── simulation/            # Backtesting engine
├── config/                # Configuration files
├── tests/                 # Unit tests
└── logs/                  # Application logs
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd StakeBrain

# Install dependencies
pip install -r requirements.txt

# Setup configuration
cp config/config.example.yaml config/config.yaml
# Edit config.yaml with your API keys and settings
```

### 2. Configuration

Edit `config/config.yaml` to add:
- API keys (Twitter, Betfair, etc.)
- Betting thresholds and parameters
- Model settings
- Database configuration

### 3. Usage

```bash
# Live betting mode
python main.py --mode live

# Backtesting
python main.py --mode backtest --sport soccer

# Launch dashboard
python main.py --mode dashboard

# Data collection only
python main.py --mode collect --dry-run
```

## 📊 Data Sources

### Odds & Market Data
- **OddsPortal** (scraped) - Historical and live odds
- **Betfair Exchange API** - Exchange odds and volume
- **FlashScore/SofaScore** (scraped) - Live match statistics
- **Football-Data.co.uk** - Historical soccer data
- **Tennis-Data.co.uk** - Historical tennis data

### Social Media Intelligence
- **Twitter/X API** - Player injuries, lineup leaks
- **Telegram Channels** - Betting groups, tipsters
- **Reddit API** - Match threads, news
- **Team Official Accounts** - Verified updates

## 🤖 Models

### Soccer
- **Poisson Model** with Dixon-Coles correction
- **xG-Enhanced Model** using expected goals
- **Elo Rating System** with home/away adjustments
- **Ensemble Methods** combining multiple approaches

### Tennis
- **Surface-Specific Elo** (Hard, Clay, Grass)
- **Fatigue Models** accounting for recent matches
- **Injury Risk Assessment** from social signals
- **Head-to-Head Analysis**

### Greyhound Racing
- **Bradley-Terry Model** for pairwise comparisons
- **Trap Bias Analysis**
- **Form and Speed Ratings**
- **Track Condition Adjustments**

## 📈 Performance Metrics

- **ROI** (Return on Investment)
- **Yield** (Profit per unit staked)
- **Brier Score** (Probability accuracy)
- **Kelly Performance** (Optimal stake sizing)
- **Hit Rate vs Expected**
- **Maximum Drawdown**
- **Sharpe Ratio**

## 🔧 Configuration

Key configuration sections:

```yaml
# Betting Parameters
betting:
  min_edge: 0.05          # Minimum edge required
  max_stake_pct: 0.02     # Maximum stake as % of bankroll
  kelly_fraction: 0.25    # Kelly criterion fraction

# Data Sources
apis:
  twitter:
    bearer_token: "your_token"
  betfair:
    app_key: "your_key"
    
# Models
models:
  soccer:
    poisson_weight: 0.4
    xg_weight: 0.3
    elo_weight: 0.3
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific sport tests
pytest tests/test_soccer.py
```

## 📱 Dashboard

The Streamlit dashboard provides:
- Live betting opportunities
- Performance analytics
- Model predictions
- Social signal monitoring
- Bet history and tracking

Access at: `http://localhost:8501`

## ⚠️ Disclaimer

This software is for educational and research purposes only. Sports betting involves risk and you should never bet more than you can afford to lose. Always comply with local laws and regulations.

## 📄 License

MIT License - see LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## 📞 Support

For questions or issues, please open a GitHub issue or contact the development team.
