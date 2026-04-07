#!/usr/bin/env python3
"""
Automated greyhound data collection system.
Handles scheduled collection of greyhound statistics from greyhoundstats.co.uk.
"""

import sys
from pathlib import Path
import logging
import time
from datetime import datetime, timedelta
from typing import List, Tuple, Dict, Any
import traceback

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from data.greyhound_stats_dao import GreyhoundStatsDAO
from scrapers.greyhound_stats_scraper import GreyhoundStatsScraper
from config.settings import load_config

logger = logging.getLogger(__name__)

class GreyhoundDataCollector:
    """Automated greyhound data collection system."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the data collector."""
        self.config = config
        self.db = None
        self.dao = None
        self.scraper = None
        
        # Configuration
        self.max_age_hours = config.get('automation', {}).get('greyhound_data_update_interval', 86400) // 3600
        self.rate_limit_seconds = config.get('scraping', {}).get('request_delay', 3.0)
        self.max_retries = config.get('scraping', {}).get('max_retries', 3)
        self.batch_size = config.get('automation', {}).get('greyhound_batch_size', 10)
        
        logger.info(f"Greyhound data collector initialized")
        logger.info(f"  Max age: {self.max_age_hours} hours")
        logger.info(f"  Rate limit: {self.rate_limit_seconds} seconds")
        logger.info(f"  Max retries: {self.max_retries}")
        logger.info(f"  Batch size: {self.batch_size}")
    
    def initialize_components(self):
        """Initialize database and scraper components."""
        try:
            # Initialize database
            self.db = StakeBrainDB('data/stakebrain_production.db')
            self.dao = GreyhoundStatsDAO(self.db.connection)
            
            # Initialize scraper
            self.scraper = GreyhoundStatsScraper(self.config)
            
            logger.info("Data collector components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            return False
    
    def collect_all_greyhound_data(self) -> Dict[str, Any]:
        """
        Collect data for all greyhounds that need updates.
        
        Returns:
            Dictionary with collection statistics
        """
        start_time = datetime.now()
        stats = {
            'start_time': start_time,
            'teams_processed': 0,
            'successful_updates': 0,
            'failed_updates': 0,
            'skipped_updates': 0,
            'errors': [],
            'processing_time': 0
        }
        
        logger.info("Starting automated greyhound data collection")
        
        try:
            # Get teams that need updates
            teams_needing_update = self.dao.get_teams_needing_update(self.max_age_hours)
            
            if not teams_needing_update:
                logger.info("No greyhound teams need data updates")
                stats['processing_time'] = (datetime.now() - start_time).total_seconds()
                return stats
            
            logger.info(f"Found {len(teams_needing_update)} teams needing updates")
            
            # Process teams in batches
            for i in range(0, len(teams_needing_update), self.batch_size):
                batch = teams_needing_update[i:i + self.batch_size]
                batch_num = (i // self.batch_size) + 1
                total_batches = (len(teams_needing_update) + self.batch_size - 1) // self.batch_size
                
                logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch)} teams)")
                
                for team_id, team_name in batch:
                    result = self.update_single_greyhound(team_id, team_name)
                    
                    stats['teams_processed'] += 1
                    
                    if result['success']:
                        stats['successful_updates'] += 1
                        logger.info(f"✅ Updated {team_name} (ID: {team_id})")
                    elif result['skipped']:
                        stats['skipped_updates'] += 1
                        logger.info(f"⏭️ Skipped {team_name} (ID: {team_id}) - {result['reason']}")
                    else:
                        stats['failed_updates'] += 1
                        stats['errors'].append({
                            'team_id': team_id,
                            'team_name': team_name,
                            'error': result['error']
                        })
                        logger.warning(f"❌ Failed to update {team_name} (ID: {team_id}): {result['error']}")
                    
                    # Rate limiting between requests
                    if stats['teams_processed'] < len(teams_needing_update):
                        time.sleep(self.rate_limit_seconds)
                
                # Longer pause between batches
                if batch_num < total_batches:
                    logger.info(f"Batch {batch_num} complete, pausing before next batch...")
                    time.sleep(self.rate_limit_seconds * 2)
            
            stats['processing_time'] = (datetime.now() - start_time).total_seconds()
            
            # Log summary
            logger.info("Automated data collection completed")
            logger.info(f"  Teams processed: {stats['teams_processed']}")
            logger.info(f"  Successful updates: {stats['successful_updates']}")
            logger.info(f"  Failed updates: {stats['failed_updates']}")
            logger.info(f"  Skipped updates: {stats['skipped_updates']}")
            logger.info(f"  Processing time: {stats['processing_time']:.1f} seconds")
            
            return stats
            
        except Exception as e:
            logger.error(f"Error during automated data collection: {e}")
            stats['errors'].append({'general_error': str(e)})
            stats['processing_time'] = (datetime.now() - start_time).total_seconds()
            return stats
    
    def update_single_greyhound(self, team_id: int, team_name: str) -> Dict[str, Any]:
        """
        Update data for a single greyhound with retry logic.
        
        Args:
            team_id: Database ID of the greyhound team
            team_name: Name of the greyhound
            
        Returns:
            Dictionary with update result
        """
        result = {
            'success': False,
            'skipped': False,
            'error': None,
            'reason': None,
            'attempts': 0
        }
        
        try:
            # Check if data is actually stale
            if not self.dao.is_data_stale(team_id, self.max_age_hours):
                result['skipped'] = True
                result['reason'] = 'Data is fresh'
                return result
            
            # Attempt to scrape data with retries
            for attempt in range(1, self.max_retries + 1):
                result['attempts'] = attempt
                
                try:
                    logger.debug(f"Scraping attempt {attempt}/{self.max_retries} for {team_name}")
                    
                    # Scrape the data
                    stats = self.scraper.scrape_greyhound_stats(team_name)
                    
                    if not stats:
                        if attempt < self.max_retries:
                            logger.warning(f"Scraping failed for {team_name}, retrying in {self.rate_limit_seconds}s...")
                            time.sleep(self.rate_limit_seconds)
                            continue
                        else:
                            result['error'] = 'No data scraped after all retries'
                            return result
                    
                    # Store the data
                    if self.dao.store_greyhound_stats(team_id, stats):
                        result['success'] = True
                        return result
                    else:
                        if attempt < self.max_retries:
                            logger.warning(f"Database storage failed for {team_name}, retrying...")
                            time.sleep(self.rate_limit_seconds)
                            continue
                        else:
                            result['error'] = 'Database storage failed after all retries'
                            return result
                    
                except Exception as e:
                    if attempt < self.max_retries:
                        logger.warning(f"Error on attempt {attempt} for {team_name}: {e}")
                        time.sleep(self.rate_limit_seconds * attempt)  # Exponential backoff
                        continue
                    else:
                        result['error'] = f"All attempts failed: {str(e)}"
                        return result
            
        except Exception as e:
            result['error'] = f"Unexpected error: {str(e)}"
            logger.error(f"Unexpected error updating {team_name}: {e}")
        
        return result
    
    def cleanup(self):
        """Clean up resources."""
        try:
            if self.db:
                self.db.close()
                logger.info("Database connection closed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

def run_automated_collection():
    """Main function to run automated greyhound data collection."""
    print("🤖 Automated Greyhound Data Collection")
    print("=" * 60)
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/greyhound_data_collection.log'),
            logging.StreamHandler()
        ]
    )
    
    collector = None
    
    try:
        # Load configuration
        config = load_config()
        
        # Initialize collector
        collector = GreyhoundDataCollector(config)
        
        if not collector.initialize_components():
            print("❌ Failed to initialize data collector")
            return False
        
        # Run collection
        stats = collector.collect_all_greyhound_data()
        
        # Display results
        print(f"\n📊 COLLECTION RESULTS")
        print("=" * 30)
        print(f"   Teams processed: {stats['teams_processed']}")
        print(f"   Successful updates: {stats['successful_updates']}")
        print(f"   Failed updates: {stats['failed_updates']}")
        print(f"   Skipped updates: {stats['skipped_updates']}")
        print(f"   Processing time: {stats['processing_time']:.1f} seconds")
        
        if stats['errors']:
            print(f"\n❌ ERRORS ({len(stats['errors'])}):")
            for error in stats['errors'][:5]:  # Show first 5 errors
                if 'team_name' in error:
                    print(f"   • {error['team_name']}: {error['error']}")
                else:
                    print(f"   • General: {error.get('general_error', 'Unknown error')}")
        
        success_rate = (stats['successful_updates'] / max(stats['teams_processed'], 1)) * 100
        print(f"\n📈 Success rate: {success_rate:.1f}%")
        
        return stats['failed_updates'] == 0
        
    except Exception as e:
        print(f"❌ Automated collection failed: {e}")
        logger.error(f"Automated collection failed: {e}")
        traceback.print_exc()
        return False
        
    finally:
        if collector:
            collector.cleanup()

if __name__ == "__main__":
    success = run_automated_collection()
    sys.exit(0 if success else 1)
