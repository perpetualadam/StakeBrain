# 🤖 StakeBrain Automated Data Collection Guide

## 📋 **Overview**

The StakeBrain automated data collection system provides scheduled, hands-free data updates from GitHub repositories. This system ensures your database stays current with the latest soccer and tennis data without manual intervention.

---

## ⏰ **Collection Schedule**

### **Daily Schedule (UTC Times)**

| Time | Collection Type | Description |
|------|----------------|-------------|
| **06:00** | Full Collection | Complete data sync from all sources |
| **12:00** | Soccer Update | Midday soccer fixtures and results |
| **14:00** | Tennis Update | Daily tennis matches and rankings |
| **18:00** | Soccer Update | Evening soccer fixtures and results |

### **Data Sources Covered**
- ✅ **Soccer**: openfootball/football.json (5 major European leagues)
- ✅ **Tennis ATP**: JeffSackmann/tennis_atp (complete ATP tour data)
- ✅ **Tennis WTA**: JeffSackmann/tennis_wta (complete WTA tour data)

---

## 🚀 **Getting Started**

### **1. Install Required Dependencies**

```bash
pip install schedule
```

### **2. Start Automated Scheduler**

**Option A: Using Batch Script (Recommended)**
```bash
# Double-click or run from command line
scripts/start_scheduler.bat
```

**Option B: Direct Python Command**
```bash
python data/collectors/scheduler.py --mode schedule
```

### **3. Verify Scheduler is Running**

Check the log file for confirmation:
```
logs/collection_scheduler.log
```

You should see messages like:
```
2025-10-19 18:55:00 - scheduler - INFO - 🚀 Data Collection Scheduler initialized
2025-10-19 18:55:00 - scheduler - INFO - ⏰ Setting up collection schedules
2025-10-19 18:55:00 - scheduler - INFO - ✅ All schedules configured
2025-10-19 18:55:00 - scheduler - INFO - 🔄 Starting continuous scheduler
```

---

## 🔧 **Manual Collection**

### **Using Batch Script**
```bash
# Run the interactive script
scripts/manual_collection.bat

# Choose from:
# 1. Full collection (all sources)
# 2. Soccer only  
# 3. Tennis only
```

### **Using Command Line**

```bash
# Full collection
python data/collectors/scheduler.py --mode manual

# Soccer only
python data/collectors/scheduler.py --mode soccer

# Tennis only
python data/collectors/scheduler.py --mode tennis

# Specific collectors
python data/collectors/scheduler.py --mode manual --collectors soccer tennis_atp
```

---

## 📊 **Monitoring & Logs**

### **Log Files**
- **Main Log**: `logs/collection_scheduler.log`
- **Individual Collectors**: Check collector-specific logs in the main log file

### **Log Monitoring Commands**

**View Recent Activity:**
```bash
# Windows
type logs\collection_scheduler.log | findstr /C:"INFO"

# View last 50 lines
powershell "Get-Content logs\collection_scheduler.log -Tail 50"
```

### **Success Indicators**
Look for these messages in logs:
- ✅ `Daily collection completed successfully`
- ✅ `Soccer collection completed successfully`  
- ✅ `Tennis collection completed successfully`
- 📊 `Summary: {'total_records_inserted': X}`

### **Error Indicators**
Watch for these warning signs:
- ❌ `collection failed`
- 💥 `collection crashed`
- ⚠️ `UNIQUE constraint failed` (indicates duplicate data - usually safe)

---

## 🛠️ **Configuration**

### **Scheduler Configuration**

Edit `data/collectors/scheduler.py` to modify:

```python
# Collection times (24-hour UTC format)
schedule.every().day.at("06:00").do(self.run_daily_collection)  # Daily full
schedule.every().day.at("12:00").do(self.run_soccer_collection)  # Soccer midday
schedule.every().day.at("14:00").do(self.run_tennis_collection)  # Tennis daily
schedule.every().day.at("18:00").do(self.run_soccer_collection)  # Soccer evening
```

### **Database Configuration**

```python
# Default production database
db_path = "data/stakebrain_production.db"

# Custom database path
python data/collectors/scheduler.py --db-path "path/to/custom.db"
```

### **Rate Limiting**

Configured in `data/collectors/config.py`:
```python
# Delay between requests (seconds)
RATE_LIMIT_DELAY = 0.5  # Soccer (openfootball)
RATE_LIMIT_DELAY = 1.0  # Tennis (JeffSackmann)
```

---

## 🔄 **Running as Windows Service**

### **Option 1: Task Scheduler (Recommended)**

1. Open **Task Scheduler** (`taskschd.msc`)
2. Create Basic Task:
   - **Name**: StakeBrain Data Collector
   - **Trigger**: When computer starts
   - **Action**: Start a program
   - **Program**: `C:\path\to\python.exe`
   - **Arguments**: `C:\path\to\StakeBrain\data\collectors\scheduler.py --mode schedule`
   - **Start in**: `C:\path\to\StakeBrain`

### **Option 2: NSSM (Non-Sucking Service Manager)**

```bash
# Install NSSM
# Download from: https://nssm.cc/download

# Install service
nssm install StakeBrainCollector
nssm set StakeBrainCollector Application "C:\path\to\python.exe"
nssm set StakeBrainCollector AppParameters "C:\path\to\StakeBrain\data\collectors\scheduler.py --mode schedule"
nssm set StakeBrainCollector AppDirectory "C:\path\to\StakeBrain"

# Start service
nssm start StakeBrainCollector
```

---

## 🚨 **Troubleshooting**

### **Common Issues**

**1. Scheduler Not Starting**
```bash
# Check Python path
python --version

# Check dependencies
pip list | findstr schedule

# Run with verbose logging
python data/collectors/scheduler.py --mode manual
```

**2. Database Locked Errors**
- Ensure StakeBrain dashboard is not running during collection
- Check for other processes accessing the database
- Restart the scheduler

**3. Network/GitHub Access Issues**
- Check internet connection
- Verify GitHub repository URLs are accessible
- Check rate limiting delays in configuration

**4. Permission Errors**
- Ensure write access to `logs/` directory
- Verify database file permissions
- Run as administrator if needed

### **Emergency Manual Collection**

If automated collection fails:
```bash
# Quick manual collection
python data/collectors/main_collector.py --db-path data/stakebrain_production.db

# Check specific collector
python data/collectors/main_collector.py --collectors soccer --db-path data/stakebrain_production.db
```

---

## 📈 **Performance Monitoring**

### **Expected Collection Times**
- **Soccer**: ~2-3 minutes (5,000+ fixtures)
- **Tennis ATP**: ~3-5 minutes (65,000+ player records)
- **Tennis WTA**: ~3-5 minutes (similar volume)
- **Total Full Collection**: ~10-15 minutes

### **Database Growth**
- **Daily Growth**: 50-200 new fixtures
- **Weekly Growth**: 500-1,000 new fixtures
- **Monthly Growth**: 2,000-5,000 new fixtures

### **Resource Usage**
- **CPU**: Low (< 5% during collection)
- **Memory**: ~100-200 MB during collection
- **Network**: ~10-50 MB per collection
- **Disk**: Minimal (SQLite database growth)

---

## 🔐 **Security & Compliance**

### **Data Attribution**
All collected data includes proper attribution:
- **Soccer**: CC0-1.0 (Public Domain) - openfootball.github.io
- **Tennis**: CC BY-NC-SA 4.0 - Jeff Sackmann (tennis_atp/tennis_wta)

### **Rate Limiting Compliance**
- Respectful delays between requests
- No aggressive scraping
- Follows repository guidelines

### **Data Privacy**
- No personal data collected
- Only public sports data
- No user tracking or analytics

---

## 📞 **Support**

### **Log Analysis**
```bash
# Check for errors
findstr /C:"ERROR" logs\collection_scheduler.log

# Check collection statistics
findstr /C:"records_inserted" logs\collection_scheduler.log

# Monitor real-time
powershell "Get-Content logs\collection_scheduler.log -Wait"
```

### **Manual Intervention**
If issues persist:
1. Stop the scheduler (Ctrl+C)
2. Run manual collection to test
3. Check logs for specific errors
4. Restart scheduler after resolving issues

### **Backup Strategy**
- Database is automatically backed up by SQLite
- Consider periodic database exports
- Log files provide audit trail of all collections

---

## ✅ **Success Checklist**

- [ ] Scheduler starts without errors
- [ ] Log file shows scheduled collections
- [ ] Database receives new records daily
- [ ] No persistent error messages
- [ ] StakeBrain dashboard shows updated data
- [ ] Collection times are reasonable (< 15 minutes)

**🎉 Your StakeBrain system is now fully automated!**
