# 🚨 StakeBrain Real Data Activation Guide

## ⚠️ **CURRENT STATUS: DEMO DATA ONLY**

**Your StakeBrain system is currently running on 100% synthetic/demo data:**

- ❌ **Fake fixtures** (e.g., "Manchester United vs Chelsea")
- ❌ **Random odds** from "Demo Bookmaker" 
- ❌ **Synthetic predictions** from "Demo Model"
- ❌ **Simulated bets** with random outcomes
- ❌ **Mock social signals**

**⚠️ DO NOT use this for actual betting decisions until real data is activated!**

---

## 🎯 **How to Activate Real Data**

### Step 1: Configure API Keys

Edit `config/config.yaml` and replace placeholder values:

```yaml
apis:
  # Twitter/X API (for social signals)
  twitter:
    bearer_token: "YOUR_ACTUAL_TWITTER_BEARER_TOKEN"
  
  # Reddit API (for social signals)  
  reddit:
    client_id: "YOUR_REDDIT_CLIENT_ID"
    client_secret: "YOUR_REDDIT_CLIENT_SECRET"
  
  # Betfair API (for real odds)
  betfair:
    app_key: "YOUR_BETFAIR_APP_KEY"
    username: "YOUR_BETFAIR_USERNAME"
    password: "YOUR_BETFAIR_PASSWORD"
```

### Step 2: Get API Access

**Twitter/X API:**
- Apply at: https://developer.twitter.com/
- Cost: $100/month for Basic tier
- Provides: Real-time social signals

**Reddit API:**
- Apply at: https://www.reddit.com/prefs/apps
- Cost: Free for basic usage
- Provides: Subreddit monitoring

**Betfair API:**
- Apply at: https://developer.betfair.com/
- Cost: Free but requires betting account
- Provides: Real market odds and liquidity

### Step 3: Switch to Production Database

```bash
# Update config to use production database
python -c "
from config.settings import update_config
update_config('config/config.yaml', {
    'database': {'path': 'data/stakebrain_production.db'}
})
print('✅ Switched to production database')
"
```

### Step 4: Start Real Data Collection

```bash
# Create and run real data collection
python collect_real_data.py
```

---

## 🔄 **Real Data Sources Available**

### 1. **Odds Scraping** 
- **Source**: OddsPortal.com (free)
- **Status**: ✅ Built and ready
- **Data**: Live odds from 100+ bookmakers
- **Note**: May need VPN for some regions

### 2. **Social Media Monitoring**
- **Sources**: Twitter/X, Reddit
- **Status**: ✅ Built, needs API keys
- **Data**: Injury news, lineup changes, sentiment

### 3. **Betfair Exchange**
- **Source**: Betfair API
- **Status**: ✅ Built, needs API access
- **Data**: Real market odds, liquidity, lay prices

### 4. **Historical Data**
- **Sources**: Multiple free APIs
- **Status**: ✅ Framework ready
- **Data**: Past results, team stats, player data

---

## 🧠 **Model Training with Real Data**

**Current Models (Ready for Real Data):**

1. **Soccer Dixon-Coles Model**
   - Needs: Historical match results, team ratings
   - Training: 2+ seasons of data recommended

2. **Tennis Elo Model** 
   - Needs: Historical match results, surface data
   - Training: 1+ year of data recommended

3. **Greyhound Bradley-Terry Model**
   - Needs: Race results, dog performance data
   - Training: 6+ months of data recommended

**Training Process:**
```bash
# Once real data is collected
python train_models.py --sport soccer --historical-months 24
python train_models.py --sport tennis --historical-months 12
python train_models.py --sport greyhound --historical-months 6
```

---

## 🚨 **Important Warnings**

### ⚠️ **Legal Compliance**
- **Check local laws** before using for actual betting
- **Gambling regulations** vary by jurisdiction
- **Age restrictions** apply (18+ in most regions)

### ⚠️ **Financial Risk**
- **Start with paper trading** to validate models
- **Use small stakes** initially (1-2% of bankroll)
- **Never bet more than you can afford to lose**

### ⚠️ **Data Quality**
- **Verify data sources** before trusting predictions
- **Monitor for stale data** or API outages
- **Cross-reference** multiple data sources

### ⚠️ **Model Validation**
- **Backtest thoroughly** before live trading
- **Monitor performance** continuously
- **Retrain models** regularly with new data

---

## 📊 **Free Data Sources (No API Keys Required)**

If you want to start without paid APIs:

### 1. **Web Scraping Sources**
```python
# Free odds sources
- OddsPortal.com (built-in scraper)
- Flashscore.com (needs custom scraper)
- ESPN.com (sports data)
- BBC Sport (match results)
```

### 2. **Public APIs**
```python
# Free sports APIs
- Football-Data.org (soccer)
- OpenLigaDB (German leagues)
- TheSportsDB (general sports)
- API-Football (freemium)
```

### 3. **Social Media (Free Tier)**
```python
# Limited free access
- Twitter API v2 (500K tweets/month free)
- Reddit API (60 requests/minute free)
- News APIs (limited free tier)
```

---

## 🛠️ **Quick Start with Free Data**

1. **Use OddsPortal scraper** (no API key needed):
```bash
python scrapers/test_odds_scraper.py
```

2. **Collect historical data** from free sources:
```bash
python collect_historical_data.py --source football-data
```

3. **Train models** on historical data:
```bash
python train_models.py --use-historical-only
```

4. **Switch dashboard** to real database:
```bash
# Update dashboard to use real data
python update_dashboard_data_source.py
```

---

## 🎯 **Recommended Activation Order**

### Phase 1: Free Data (Start Here)
1. ✅ Use OddsPortal scraper for current odds
2. ✅ Collect historical data from free APIs
3. ✅ Train models on historical data
4. ✅ Validate with paper trading

### Phase 2: Social Intelligence
1. 🔑 Get Twitter/Reddit API access
2. 📱 Activate social monitoring
3. 🧠 Integrate social signals into models

### Phase 3: Premium Data
1. 💰 Get Betfair API access
2. 📊 Access real-time market data
3. 🚀 Full automated trading capability

---

## 📞 **Support & Next Steps**

**Ready to activate real data?**

1. **Start with free sources** to validate the system
2. **Configure API keys** as you get access
3. **Monitor performance** carefully
4. **Scale up gradually** as confidence grows

**Need help?**
- Check logs in `logs/stakebrain.log`
- Run diagnostic scripts in `tests/`
- Review model performance in dashboard

**Remember: This is a sophisticated system, but it's only as good as the data you feed it!** 🎯
