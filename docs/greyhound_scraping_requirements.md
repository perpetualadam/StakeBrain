# Greyhound Racing Data Collection Requirements

## Current Status: DISABLED ❌

The enhanced greyhound scraper has been **reverted and disabled** due to fundamental architectural issues that prevent proper data collection.

## Critical Issues Identified

### 1. **No Greyhound Discovery Mechanism** 🔍
- **Problem**: The scraper can only process greyhounds that already exist in the database
- **Example**: Works for "Ballymac Acres" (team_id 787) but cannot find new greyhounds
- **Impact**: Cannot build a comprehensive greyhound database from scratch

### 2. **Sport Categorization Confusion** ⚽🐕
- **Problem**: Database queries are pulling soccer teams instead of greyhounds
- **Example**: "1. FC Heidenheim 1846", "AC Milan" appearing in greyhound operations
- **Root Cause**: No proper sport field or categorization in teams table
- **Impact**: Data contamination and incorrect model training

### 3. **Limited Data Source Coverage** 📊
- **Problem**: Only scrapes greyhoundstats.co.uk for individual greyhound stats
- **Missing**: Race fixtures, upcoming races, comprehensive greyhound listings
- **Impact**: Cannot provide real-time betting opportunities

## What Was Reverted

### Enhanced Scraper Features Removed:
- ❌ Trap number extraction from images
- ❌ Enhanced going condition parsing (Normal, Fast, Slow)
- ❌ Distance performance calculations
- ❌ Going performance calculations
- ❌ All helper methods for data cleaning
- ❌ Automated daily data collection (disabled)

### Database Tables Kept:
- ✅ `greyhound_stats` - Main statistics table
- ✅ `greyhound_speed_ratings` - Speed ratings by distance
- ✅ `greyhound_recent_form` - Recent race results
- ✅ `greyhound_weight_data` - Weight information
- ✅ `greyhound_going_performance` - Track condition performance
- ✅ `greyhound_distance_performance` - Distance-specific performance
- ✅ `greyhound_data_quality` - Data quality tracking

## Requirements for Proper Implementation

### 1. **Greyhound Discovery System** 🔍
```python
# Required functionality:
def discover_greyhounds():
    """
    Discover all available greyhounds from racing websites.
    
    Sources to implement:
    - greyhoundstats.co.uk greyhound listings
    - Racing calendars and fixture lists
    - Track-specific greyhound databases
    
    Returns:
        List[Dict]: [{'name': str, 'track': str, 'trainer': str, ...}]
    """
```

### 2. **Database Schema Enhancement** 🗄️
```sql
-- Add sport categorization to teams table
ALTER TABLE teams ADD COLUMN sport VARCHAR(50);
ALTER TABLE teams ADD COLUMN category VARCHAR(50); -- 'soccer', 'tennis', 'greyhound_racing'
ALTER TABLE teams ADD COLUMN active BOOLEAN DEFAULT 1;

-- Create greyhound-specific metadata
CREATE TABLE greyhound_metadata (
    team_id INTEGER PRIMARY KEY,
    trainer VARCHAR(255),
    owner VARCHAR(255),
    age INTEGER,
    sex VARCHAR(10),
    color VARCHAR(50),
    sire VARCHAR(255),
    dam VARCHAR(255),
    FOREIGN KEY (team_id) REFERENCES teams(id)
);
```

### 3. **Multi-Source Data Collection** 📡
```python
# Required scrapers:
class GreyhoundFixtureScraper:
    """Scrape upcoming race fixtures and cards."""
    
class GreyhoundResultsScraper:
    """Scrape race results and historical data."""
    
class GreyhoundDiscoveryScraper:
    """Discover new greyhounds and maintain database."""
```

### 4. **Data Validation and Quality Control** ✅
```python
def validate_greyhound_data(data: Dict) -> bool:
    """
    Validate scraped greyhound data for quality and consistency.
    
    Checks:
    - Name format and uniqueness
    - Trainer/track associations
    - Race result consistency
    - Time/distance validations
    """
```

### 5. **Real-time Race Integration** ⏰
```python
def get_upcoming_races() -> List[Dict]:
    """
    Get upcoming greyhound races for betting opportunities.
    
    Required data:
    - Race times and tracks
    - Participating greyhounds
    - Current odds
    - Track conditions
    """
```

## Alternative Approaches

### Option 1: Focus on Soccer/Tennis Only 🎯
- **Pros**: Both sports have working data collection and models
- **Cons**: Misses greyhound racing betting opportunities
- **Recommendation**: Implement this first for stable production system

### Option 2: Partner with Greyhound Data Provider 🤝
- **Pros**: Professional data quality and coverage
- **Cons**: Costs money, against "free data sources" requirement
- **Examples**: Timeform, Racing Post APIs

### Option 3: Manual Greyhound Database Seeding 🌱
- **Pros**: Can start with known high-quality greyhounds
- **Cons**: Limited scalability, manual maintenance required
- **Process**: Manually add 50-100 top greyhounds to database

## Current Recommendation

**Disable greyhound racing** until proper discovery and categorization systems are implemented:

1. ✅ **Keep database tables** for future use
2. ✅ **Disable automated collection** to prevent data contamination
3. ✅ **Focus on soccer/tennis** which have working real data collection
4. 🔄 **Plan greyhound implementation** as Phase 2 project

## Files Modified in Reversion

- `scrapers/greyhound_stats_scraper.py` - Removed enhanced features
- `automation/scheduler.py` - Disabled automated collection
- `docs/greyhound_scraping_requirements.md` - This documentation

## Testing Status

- ❌ Enhanced scraper tests disabled
- ✅ Basic scraper functionality preserved
- ✅ Database schema intact
- ✅ Soccer/tennis data collection unaffected

---

**Last Updated**: 2025-10-15  
**Status**: Greyhound scraping disabled pending proper implementation  
**Next Steps**: Focus on soccer/tennis production system
