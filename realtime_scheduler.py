#!/usr/bin/env python3
"""
Real-time Update Scheduler for StakeBrain Enhancement #3.

This scheduler provides:
1. Automated live score updates every 5-10 minutes for in-progress matches
2. Odds monitoring and opportunity detection every 15-30 minutes
3. Background execution with configurable intervals
4. Rate limiting compliance and error handling
5. Graceful shutdown and restart capabilities
"""

import sys
import time
import threading
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import signal
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from score_collection_system import RealTimeScoreCollector, run_live_updates_only
from config.settings import load_config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/realtime_scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RealTimeScheduler:
    """Background scheduler for real-time updates."""
    
    def __init__(self):
        self.config = load_config()
        self.running = False
        self.threads = []
        
        # Configuration
        self.live_update_interval = 300  # 5 minutes for live matches
        self.odds_monitor_interval = 900  # 15 minutes for odds monitoring
        self.status_report_interval = 3600  # 1 hour for status reports
        
        # Statistics
        self.stats = {
            'start_time': None,
            'total_live_updates': 0,
            'total_odds_updates': 0,
            'total_opportunities_found': 0,
            'last_live_update': None,
            'last_odds_update': None,
            'errors': []
        }
        
        # Shutdown handling
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def start(self):
        """Start the real-time scheduler."""
        if self.running:
            logger.warning("Scheduler is already running")
            return
        
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        logger.info("🚀 Starting Real-time Update Scheduler")
        logger.info(f"   Live updates every: {self.live_update_interval}s")
        logger.info(f"   Odds monitoring every: {self.odds_monitor_interval}s")
        logger.info(f"   Status reports every: {self.status_report_interval}s")
        
        # Start background threads
        self._start_live_update_thread()
        self._start_odds_monitoring_thread()
        self._start_status_reporting_thread()
        
        logger.info("✅ Real-time scheduler started successfully")
        
        # Keep main thread alive
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        """Stop the real-time scheduler."""
        if not self.running:
            return
        
        logger.info("🛑 Stopping Real-time Update Scheduler...")
        self.running = False
        
        # Wait for threads to finish
        for thread in self.threads:
            if thread.is_alive():
                thread.join(timeout=10)
        
        # Generate final report
        self._generate_final_report()
        
        logger.info("✅ Real-time scheduler stopped")
    
    def _start_live_update_thread(self):
        """Start live update background thread."""
        def live_update_worker():
            logger.info("🔴 Live update thread started")
            
            while self.running:
                try:
                    start_time = time.time()
                    
                    # Run live updates
                    live_results, odds_results = run_live_updates_only()
                    
                    # Update statistics
                    total_updates = (live_results['soccer_updates'] + live_results['tennis_updates'] +
                                   live_results['basketball_updates'] + live_results['football_updates'])
                    self.stats['total_live_updates'] += total_updates
                    self.stats['total_odds_updates'] += odds_results['odds_updated']
                    self.stats['total_opportunities_found'] += odds_results['new_opportunities']
                    self.stats['last_live_update'] = datetime.now()
                    
                    # Log high-value opportunities
                    for alert in odds_results.get('high_value_alerts', []):
                        logger.info(f"🚨 HIGH VALUE: {alert['match']} - {alert['market']} ({alert['edge']}% edge)")
                    
                    execution_time = time.time() - start_time
                    logger.debug(f"Live update completed in {execution_time:.1f}s")
                    
                    # Sleep until next update
                    if self.running:
                        time.sleep(max(0, self.live_update_interval - execution_time))
                        
                except Exception as e:
                    error_msg = f"Live update error: {str(e)}"
                    logger.error(error_msg)
                    self.stats['errors'].append({
                        'timestamp': datetime.now().isoformat(),
                        'type': 'live_update',
                        'error': error_msg
                    })
                    
                    # Sleep before retry
                    if self.running:
                        time.sleep(60)  # Wait 1 minute before retry
            
            logger.info("🔴 Live update thread stopped")
        
        thread = threading.Thread(target=live_update_worker, daemon=True)
        thread.start()
        self.threads.append(thread)
    
    def _start_odds_monitoring_thread(self):
        """Start odds monitoring background thread."""
        def odds_monitoring_worker():
            logger.info("💰 Odds monitoring thread started")
            
            while self.running:
                try:
                    start_time = time.time()
                    
                    # Run odds monitoring
                    collector = RealTimeScoreCollector()
                    try:
                        odds_results = collector.monitor_odds_changes()
                        
                        # Update statistics
                        self.stats['total_odds_updates'] += odds_results['odds_updated']
                        self.stats['total_opportunities_found'] += odds_results['new_opportunities']
                        self.stats['last_odds_update'] = datetime.now()
                        
                        logger.debug(f"Odds monitoring: {odds_results['odds_updated']} updates, {odds_results['new_opportunities']} opportunities")
                        
                    finally:
                        collector.close()
                    
                    execution_time = time.time() - start_time
                    
                    # Sleep until next update
                    if self.running:
                        time.sleep(max(0, self.odds_monitor_interval - execution_time))
                        
                except Exception as e:
                    error_msg = f"Odds monitoring error: {str(e)}"
                    logger.error(error_msg)
                    self.stats['errors'].append({
                        'timestamp': datetime.now().isoformat(),
                        'type': 'odds_monitoring',
                        'error': error_msg
                    })
                    
                    # Sleep before retry
                    if self.running:
                        time.sleep(300)  # Wait 5 minutes before retry
            
            logger.info("💰 Odds monitoring thread stopped")
        
        thread = threading.Thread(target=odds_monitoring_worker, daemon=True)
        thread.start()
        self.threads.append(thread)
    
    def _start_status_reporting_thread(self):
        """Start status reporting background thread."""
        def status_reporting_worker():
            logger.info("📊 Status reporting thread started")
            
            while self.running:
                try:
                    # Generate status report
                    self._generate_status_report()
                    
                    # Sleep until next report
                    if self.running:
                        time.sleep(self.status_report_interval)
                        
                except Exception as e:
                    logger.error(f"Status reporting error: {str(e)}")
                    
                    # Sleep before retry
                    if self.running:
                        time.sleep(600)  # Wait 10 minutes before retry
            
            logger.info("📊 Status reporting thread stopped")
        
        thread = threading.Thread(target=status_reporting_worker, daemon=True)
        thread.start()
        self.threads.append(thread)
    
    def _generate_status_report(self):
        """Generate periodic status report."""
        uptime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)
        
        logger.info("📊 REAL-TIME SCHEDULER STATUS REPORT")
        logger.info(f"   Uptime: {uptime}")
        logger.info(f"   Total live updates: {self.stats['total_live_updates']}")
        logger.info(f"   Total odds updates: {self.stats['total_odds_updates']}")
        logger.info(f"   Total opportunities found: {self.stats['total_opportunities_found']}")
        logger.info(f"   Last live update: {self.stats['last_live_update']}")
        logger.info(f"   Last odds update: {self.stats['last_odds_update']}")
        logger.info(f"   Total errors: {len(self.stats['errors'])}")
    
    def _generate_final_report(self):
        """Generate final report on shutdown."""
        uptime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)
        
        logger.info("📋 FINAL SCHEDULER REPORT")
        logger.info(f"   Total uptime: {uptime}")
        logger.info(f"   Live updates processed: {self.stats['total_live_updates']}")
        logger.info(f"   Odds updates processed: {self.stats['total_odds_updates']}")
        logger.info(f"   Opportunities discovered: {self.stats['total_opportunities_found']}")
        logger.info(f"   Errors encountered: {len(self.stats['errors'])}")
        
        # Save stats to file
        try:
            stats_file = Path('logs/scheduler_stats.json')
            stats_file.parent.mkdir(exist_ok=True)
            
            with open(stats_file, 'w') as f:
                json.dump(self.stats, f, indent=2, default=str)
                
            logger.info(f"   Stats saved to: {stats_file}")
        except Exception as e:
            logger.error(f"Failed to save stats: {e}")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()

def main():
    """Main scheduler function."""
    # Ensure logs directory exists
    Path('logs').mkdir(exist_ok=True)
    
    scheduler = RealTimeScheduler()
    
    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.error(f"Scheduler error: {e}")
    finally:
        scheduler.stop()

if __name__ == "__main__":
    main()
