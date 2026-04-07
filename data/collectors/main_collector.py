"""
Main data collection orchestrator for GitHub data sources.

Coordinates data collection from all configured GitHub repositories:
- openfootball/football.json (Soccer data)
- JeffSackmann/tennis_atp (ATP tennis data)
- JeffSackmann/tennis_wta (WTA tennis data)

Provides unified interface for running all collectors with proper error handling,
logging, and progress reporting.
"""

import logging
import sys
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
import traceback

# Add project root to path for standalone execution
if __name__ == "__main__":
    PROJECT_ROOT = Path(__file__).parent.parent.parent
    sys.path.insert(0, str(PROJECT_ROOT))

from data.collectors.config import CollectorConfig
from data.collectors.soccer_collector import SoccerDataCollector
from data.collectors.tennis_atp_collector import TennisATPCollector
from data.collectors.tennis_wta_collector import TennisWTACollector
from data.collectors.football_api_collector import FootballAPICollector
from data.collectors.fpl_elo_collector import FPLEloCollector
from data.collectors.nba_data_collector import NBADataCollector
from data.collectors.nba_api_collector import NBAAPICollector
from data.collectors.nfl_data_collector import NFLDataCollector
from data.collectors.nfl_fantasy_collector import NFLFantasyCollector


class MainDataCollector:
    """
    Main orchestrator for all GitHub data source collectors.
    
    Manages the execution of multiple collectors with proper error handling,
    progress reporting, and result aggregation.
    """
    
    def __init__(self, db_path: str = None):
        """
        Initialize the main collector.
        
        Args:
            db_path: Optional path to database file (defaults to production DB)
        """
        self.db_path = db_path or "data/stakebrain_production.db"
        
        # Set up logging
        self._setup_logging()
        
        # Initialize collectors
        self.collectors = {}
        self._initialize_collectors()
        
        # Track overall statistics
        self.overall_stats = {
            'start_time': None,
            'end_time': None,
            'total_collectors_run': 0,
            'successful_collectors': 0,
            'failed_collectors': 0,
            'total_records_processed': 0,
            'total_records_inserted': 0,
            'total_errors': 0
        }
    
    def _setup_logging(self):
        """Set up logging for the main collector."""
        self.logger = logging.getLogger("collector.MainCollector")
        self.logger.setLevel(getattr(logging, CollectorConfig.LOG_LEVEL))
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
    
    def _initialize_collectors(self):
        """Initialize all available collectors."""
        enabled_repos = CollectorConfig.get_enabled_repositories()
        
        for repo_name, repo_config in enabled_repos.items():
            try:
                if repo_name == 'openfootball':
                    self.collectors['soccer'] = SoccerDataCollector(self.db_path)
                elif repo_name == 'tennis_atp':
                    self.collectors['tennis_atp'] = TennisATPCollector(self.db_path)
                elif repo_name == 'tennis_wta':
                    self.collectors['tennis_wta'] = TennisWTACollector(self.db_path)
                elif repo_name == 'football_api':
                    self.collectors['football_api'] = FootballAPICollector(self.db_path)
                elif repo_name == 'fpl_elo':
                    self.collectors['fpl_elo'] = FPLEloCollector(self.db_path)
                elif repo_name == 'nba_data':
                    self.collectors['nba_data'] = NBADataCollector(self.db_path)
                elif repo_name == 'nba_api':
                    self.collectors['nba_api'] = NBAAPICollector(self.db_path)
                elif repo_name == 'nfl_data':
                    self.collectors['nfl_data'] = NFLDataCollector(self.db_path)
                elif repo_name == 'nfl_fantasy':
                    self.collectors['nfl_fantasy'] = NFLFantasyCollector(self.db_path)
                else:
                    self.logger.warning(f"Unknown repository type: {repo_name}")
                    
            except Exception as e:
                self.logger.error(f"Failed to initialize collector for {repo_name}: {e}")
        
        self.logger.info(f"Initialized {len(self.collectors)} collectors: {list(self.collectors.keys())}")
    
    def run_collector(self, collector_name: str) -> Dict[str, Any]:
        """
        Run a specific collector.
        
        Args:
            collector_name: Name of the collector to run
            
        Returns:
            Dictionary with collection results
        """
        if collector_name not in self.collectors:
            return {
                'success': False,
                'error': f"Unknown collector: {collector_name}",
                'collector': collector_name
            }
        
        collector = self.collectors[collector_name]
        
        try:
            self.logger.info(f"Starting {collector_name} data collection")
            result = collector.collect_data()
            
            if result.get('success', False):
                self.logger.info(f"✅ {collector_name} collection completed successfully")
                self.overall_stats['successful_collectors'] += 1
            else:
                self.logger.error(f"❌ {collector_name} collection failed: {result.get('error', 'Unknown error')}")
                self.overall_stats['failed_collectors'] += 1
            
            # Aggregate statistics
            stats = result.get('statistics', {})
            self.overall_stats['total_records_processed'] += stats.get('records_processed', 0)
            self.overall_stats['total_records_inserted'] += stats.get('records_inserted', 0)
            self.overall_stats['total_errors'] += stats.get('errors_encountered', 0)
            
            result['collector'] = collector_name
            return result
            
        except Exception as e:
            error_msg = f"Unexpected error in {collector_name}: {e}"
            self.logger.error(error_msg)
            self.logger.error(traceback.format_exc())
            
            self.overall_stats['failed_collectors'] += 1
            
            return {
                'success': False,
                'error': error_msg,
                'collector': collector_name
            }
    
    def run_all_collectors(self, collectors_to_run: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Run all or specified collectors.
        
        Args:
            collectors_to_run: Optional list of collector names to run.
                              If None, runs all available collectors.
            
        Returns:
            Dictionary with overall results and individual collector results
        """
        self.overall_stats['start_time'] = datetime.now(timezone.utc)
        
        # Determine which collectors to run
        if collectors_to_run is None:
            collectors_to_run = list(self.collectors.keys())
        
        # Validate collector names
        invalid_collectors = [name for name in collectors_to_run if name not in self.collectors]
        if invalid_collectors:
            return {
                'success': False,
                'error': f"Invalid collectors: {invalid_collectors}",
                'available_collectors': list(self.collectors.keys())
            }
        
        self.logger.info(f"🚀 Starting data collection from {len(collectors_to_run)} sources")
        self.logger.info(f"Collectors to run: {collectors_to_run}")
        
        # Run each collector
        results = {}
        for collector_name in collectors_to_run:
            self.overall_stats['total_collectors_run'] += 1
            result = self.run_collector(collector_name)
            results[collector_name] = result
        
        self.overall_stats['end_time'] = datetime.now(timezone.utc)
        duration = self.overall_stats['end_time'] - self.overall_stats['start_time']
        
        # Prepare final results
        overall_success = self.overall_stats['failed_collectors'] == 0
        
        final_results = {
            'success': overall_success,
            'duration_seconds': duration.total_seconds(),
            'overall_statistics': self.overall_stats,
            'individual_results': results,
            'summary': {
                'total_collectors': self.overall_stats['total_collectors_run'],
                'successful': self.overall_stats['successful_collectors'],
                'failed': self.overall_stats['failed_collectors'],
                'total_records_processed': self.overall_stats['total_records_processed'],
                'total_records_inserted': self.overall_stats['total_records_inserted'],
                'total_errors': self.overall_stats['total_errors']
            }
        }
        
        # Log final summary
        self.logger.info(f"🏁 Data collection completed in {duration}")
        self.logger.info(f"📊 Summary: {final_results['summary']}")
        
        if overall_success:
            self.logger.info("✅ All collectors completed successfully!")
        else:
            self.logger.warning(f"⚠️ {self.overall_stats['failed_collectors']} collectors failed")
        
        return final_results
    
    def get_available_collectors(self) -> List[str]:
        """Get list of available collector names."""
        return list(self.collectors.keys())
    
    def get_collector_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all available collectors."""
        info = {}
        
        for name, collector in self.collectors.items():
            repo_config = collector.repo_config
            info[name] = {
                'repository_name': repo_config.name,
                'repository_url': repo_config.url,
                'license': repo_config.license,
                'attribution': repo_config.attribution,
                'enabled': repo_config.enabled,
                'rate_limit_delay': repo_config.rate_limit_delay
            }
        
        return info


def main():
    """Main function for command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description='StakeBrain GitHub Data Collection')
    parser.add_argument(
        '--collectors',
        nargs='*',
        help='Specific collectors to run (default: all)',
        choices=['soccer', 'tennis_atp', 'tennis_wta']
    )
    parser.add_argument(
        '--db-path',
        help='Path to database file (default: production DB)',
        default=None
    )
    parser.add_argument(
        '--list-collectors',
        action='store_true',
        help='List available collectors and exit'
    )
    parser.add_argument(
        '--info',
        action='store_true',
        help='Show collector information and exit'
    )
    
    args = parser.parse_args()
    
    # Initialize main collector
    try:
        main_collector = MainDataCollector(args.db_path)
    except Exception as e:
        print(f"❌ Failed to initialize collectors: {e}")
        sys.exit(1)
    
    # Handle info commands
    if args.list_collectors:
        collectors = main_collector.get_available_collectors()
        print(f"Available collectors: {', '.join(collectors)}")
        sys.exit(0)
    
    if args.info:
        info = main_collector.get_collector_info()
        print("📋 Collector Information:")
        for name, details in info.items():
            print(f"\n{name}:")
            for key, value in details.items():
                print(f"  {key}: {value}")
        sys.exit(0)
    
    # Run data collection
    try:
        results = main_collector.run_all_collectors(args.collectors)
        
        if results['success']:
            print("✅ Data collection completed successfully!")
            sys.exit(0)
        else:
            print("❌ Data collection completed with errors")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⚠️ Data collection interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
