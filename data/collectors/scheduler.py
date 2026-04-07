#!/usr/bin/env python3
"""
Automated Data Collection Scheduler for StakeBrain
Handles daily automated collection from GitHub data sources
"""

import os
import sys
import time
import logging
import schedule
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from data.collectors.main_collector import MainDataCollector
from data.collectors.config import CollectorConfig

class DataCollectionScheduler:
    """Automated scheduler for GitHub data collection."""
    
    def __init__(self, db_path: str = "data/stakebrain_production.db", log_path: str = "logs/collection_scheduler.log"):
        """
        Initialize the scheduler.
        
        Args:
            db_path: Path to production database
            log_path: Path to log file
        """
        self.db_path = db_path
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.setup_logging()
        
        # Initialize collector
        self.collector = MainDataCollector(db_path=db_path)
        
        self.logger.info("[INIT] Data Collection Scheduler initialized")
        self.logger.info(f"Database: {db_path}")
        self.logger.info(f"Log file: {log_path}")
    
    def setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_path),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger('scheduler')
    
    def run_daily_collection(self) -> Dict[str, Any]:
        """
        Run daily data collection from all sources.
        
        Returns:
            Collection results summary
        """
        self.logger.info("[DAILY] Starting daily data collection")
        start_time = datetime.now(timezone.utc)
        
        try:
            # Run all collectors
            results = self.collector.run_all_collectors()
            
            # Log results
            if results['success']:
                self.logger.info("[SUCCESS] Daily collection completed successfully")
                self.logger.info(f"[STATS] Summary: {results['summary']}")
                
                # Log detailed results
                for collector_name, collector_result in results['results'].items():
                    if collector_result['success']:
                        stats = collector_result['statistics']
                        self.logger.info(f"  {collector_name}: {stats['records_inserted']} new records")
                    else:
                        self.logger.error(f"  {collector_name}: FAILED - {collector_result['error']}")
            else:
                self.logger.error("❌ Daily collection failed")
                self.logger.error(f"Error: {results['error']}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"💥 Daily collection crashed: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'start_time': start_time,
                'end_time': datetime.now(timezone.utc)
            }
    
    def run_soccer_collection(self) -> Dict[str, Any]:
        """Run soccer-only data collection."""
        self.logger.info("[SOCCER] Starting soccer data collection")

        try:
            results = self.collector.run_all_collectors(['soccer'])

            if results['success']:
                self.logger.info("[SUCCESS] Soccer collection completed successfully")
                stats = results['results']['soccer']['statistics']
                self.logger.info(f"[STATS] Soccer: {stats['records_inserted']} new fixtures")
            else:
                self.logger.error("❌ Soccer collection failed")

            return results

        except Exception as e:
            self.logger.error(f"💥 Soccer collection crashed: {str(e)}")
            return {'success': False, 'error': str(e)}

    def run_enhanced_soccer_collection(self) -> Dict[str, Any]:
        """Run enhanced soccer data collection with new sources."""
        self.logger.info("[SOCCER+] Starting enhanced soccer data collection")

        try:
            # Run all soccer-related collectors including new ones
            soccer_collectors = ['soccer', 'football_api', 'fpl_elo']
            results = self.collector.run_all_collectors(soccer_collectors)

            if results['success']:
                self.logger.info("[SUCCESS] Enhanced soccer collection completed successfully")

                # Log results for each collector
                for collector_name in soccer_collectors:
                    if collector_name in results['results']:
                        stats = results['results'][collector_name]['statistics']
                        self.logger.info(f"📊 {collector_name}: {stats['records_inserted']} new records")
            else:
                self.logger.error("❌ Enhanced soccer collection failed")

            return results

        except Exception as e:
            self.logger.error(f"💥 Enhanced soccer collection crashed: {str(e)}")
            return {'success': False, 'error': str(e)}

    def run_basketball_collection(self) -> Dict[str, Any]:
        """Run basketball data collection with NBA sources."""
        self.logger.info("🏀 Starting basketball data collection")

        try:
            # Run all basketball-related collectors
            basketball_collectors = ['nba_data', 'nba_api']
            results = self.collector.run_all_collectors(basketball_collectors)

            if results['success']:
                self.logger.info("[SUCCESS] Basketball collection completed successfully")

                # Log results for each collector
                for collector_name in basketball_collectors:
                    if collector_name in results['results']:
                        stats = results['results'][collector_name]['statistics']
                        self.logger.info(f"📊 {collector_name}: {stats['records_inserted']} new records")
            else:
                self.logger.error("❌ Basketball collection failed")

            return results

        except Exception as e:
            self.logger.error(f"💥 Basketball collection crashed: {str(e)}")
            return {'success': False, 'error': str(e)}

    def run_american_football_collection(self) -> Dict[str, Any]:
        """Run American football data collection with NFL sources."""
        self.logger.info("Starting American football data collection")

        try:
            # Run all American football-related collectors
            american_football_collectors = ['nfl_data', 'nfl_fantasy']
            results = self.collector.run_all_collectors(american_football_collectors)

            if results['success']:
                self.logger.info("American football collection completed successfully")

                # Log results for each collector
                for collector_name in american_football_collectors:
                    if collector_name in results['results']:
                        stats = results['results'][collector_name]['statistics']
                        self.logger.info(f"{collector_name}: {stats['records_inserted']} new records")
            else:
                self.logger.error("American football collection failed")

            return results

        except Exception as e:
            self.logger.error(f"American football collection crashed: {str(e)}")
            return {'success': False, 'error': str(e)}

    def run_tennis_collection(self) -> Dict[str, Any]:
        """Run tennis-only data collection."""
        self.logger.info("[TENNIS] Starting tennis data collection")
        
        try:
            results = self.collector.run_all_collectors(['tennis_atp', 'tennis_wta'])
            
            if results['success']:
                self.logger.info("[SUCCESS] Tennis collection completed successfully")
                atp_stats = results['results']['tennis_atp']['statistics']
                wta_stats = results['results']['tennis_wta']['statistics']
                self.logger.info(f"📊 ATP: {atp_stats['records_inserted']} new records")
                self.logger.info(f"📊 WTA: {wta_stats['records_inserted']} new records")
            else:
                self.logger.error("❌ Tennis collection failed")
            
            return results
            
        except Exception as e:
            self.logger.error(f"💥 Tennis collection crashed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def setup_schedules(self):
        """Setup automated collection schedules."""
        self.logger.info("[SCHEDULE] Setting up collection schedules")

        # Daily full collection at 6:00 AM UTC
        schedule.every().day.at("06:00").do(self.run_daily_collection)
        self.logger.info("  [DAILY] Daily full collection: 06:00 UTC")
        
        # Enhanced soccer fixtures update twice daily (morning and evening)
        schedule.every().day.at("12:00").do(self.run_enhanced_soccer_collection)
        schedule.every().day.at("18:00").do(self.run_enhanced_soccer_collection)
        self.logger.info("  [SOCCER] Soccer updates: 12:00 and 18:00 UTC")

        # Basketball data collection (daily during NBA season)
        schedule.every().day.at("10:00").do(self.run_basketball_collection)
        schedule.every().day.at("22:00").do(self.run_basketball_collection)
        self.logger.info("  [BASKETBALL] Basketball updates: 10:00 and 22:00 UTC")

        # American football data collection (daily during NFL season)
        schedule.every().day.at("09:00").do(self.run_american_football_collection)
        schedule.every().day.at("21:00").do(self.run_american_football_collection)
        self.logger.info("  [FOOTBALL] American football updates: 09:00 and 21:00 UTC")

        # Tennis updates during active tournament periods (daily at 14:00 UTC)
        schedule.every().day.at("14:00").do(self.run_tennis_collection)
        self.logger.info("  [TENNIS] Tennis updates: 14:00 UTC")
        
        self.logger.info("[READY] All schedules configured")
    
    def run_scheduler(self):
        """Run the scheduler continuously."""
        self.logger.info("[START] Starting continuous scheduler")
        self.setup_schedules()
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            self.logger.info("⏹️ Scheduler stopped by user")
        except Exception as e:
            self.logger.error(f"💥 Scheduler crashed: {str(e)}")
            raise
    
    def run_manual_collection(self, collectors: Optional[list] = None):
        """Run manual collection for testing."""
        self.logger.info("🔧 Running manual collection")
        
        if collectors:
            results = self.collector.run_all_collectors(collectors)
        else:
            results = self.run_daily_collection()
        
        return results

def main():
    """Main entry point for the scheduler."""
    parser = argparse.ArgumentParser(description='StakeBrain Data Collection Scheduler')
    parser.add_argument('--db-path', default='data/stakebrain_production.db',
                       help='Path to production database')
    parser.add_argument('--log-path', default='logs/collection_scheduler.log',
                       help='Path to log file')
    parser.add_argument('--mode', choices=['schedule', 'manual', 'soccer', 'tennis'],
                       default='schedule', help='Scheduler mode')
    parser.add_argument('--collectors', nargs='*', 
                       help='Specific collectors to run (for manual mode)')
    
    args = parser.parse_args()
    
    # Initialize scheduler
    scheduler = DataCollectionScheduler(
        db_path=args.db_path,
        log_path=args.log_path
    )
    
    if args.mode == 'schedule':
        # Run continuous scheduler
        scheduler.run_scheduler()
    elif args.mode == 'manual':
        # Run manual collection
        results = scheduler.run_manual_collection(args.collectors)
        print(f"Collection completed: {results['success']}")
    elif args.mode == 'soccer':
        # Run soccer collection only
        results = scheduler.run_soccer_collection()
        print(f"Soccer collection completed: {results['success']}")
    elif args.mode == 'tennis':
        # Run tennis collection only
        results = scheduler.run_tennis_collection()
        print(f"Tennis collection completed: {results['success']}")

if __name__ == '__main__':
    main()
