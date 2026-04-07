#!/usr/bin/env python3
"""
Automated scheduler for StakeBrain data collection and model updates.
Handles scheduled tasks including greyhound data collection.
"""

import sys
from pathlib import Path
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Callable
import threading
import schedule
import traceback

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config

logger = logging.getLogger(__name__)

class StakeBrainScheduler:
    """Automated scheduler for StakeBrain tasks."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the scheduler."""
        self.config = config
        self.running = False
        self.scheduler_thread = None
        
        # Get automation configuration
        automation_config = config.get('automation', {})
        self.enabled = automation_config.get('enabled', True)
        
        # Schedule configuration
        schedules = automation_config.get('schedules', {})
        self.greyhound_schedule = schedules.get('greyhound_data_update', ['03:00'])
        self.data_collection_schedule = schedules.get('data_collection', ['06:00', '12:00', '18:00'])
        self.model_training_schedule = schedules.get('model_training', ['02:00'])
        
        logger.info(f"StakeBrain scheduler initialized")
        logger.info(f"  Enabled: {self.enabled}")
        logger.info(f"  Greyhound data updates: {self.greyhound_schedule}")
        logger.info(f"  Data collection: {self.data_collection_schedule}")
        logger.info(f"  Model training: {self.model_training_schedule}")
    
    def setup_schedules(self):
        """Set up all scheduled tasks."""
        if not self.enabled:
            logger.info("Automation disabled, skipping schedule setup")
            return
        
        # Clear any existing schedules
        schedule.clear()
        
        # Greyhound data updates disabled - needs proper discovery mechanism
        # for time_str in self.greyhound_schedule:
        #     schedule.every().day.at(time_str).do(self._run_greyhound_data_update)
        #     logger.info(f"Scheduled greyhound data update at {time_str}")
        logger.info("Greyhound data collection disabled - requires proper greyhound discovery mechanism")
        
        # Schedule general data collection
        for time_str in self.data_collection_schedule:
            schedule.every().day.at(time_str).do(self._run_data_collection)
            logger.info(f"Scheduled data collection at {time_str}")

        # Schedule daily soccer score collection (early morning)
        schedule.every().day.at("02:00").do(self._run_soccer_score_collection)
        logger.info("Scheduled daily soccer score collection at 02:00")

        # Schedule model training
        for time_str in self.model_training_schedule:
            schedule.every().day.at(time_str).do(self._run_model_training)
            logger.info(f"Scheduled model training at {time_str}")
        
        logger.info(f"Set up {len(schedule.jobs)} scheduled tasks")
    
    def start(self):
        """Start the scheduler in a background thread."""
        if not self.enabled:
            logger.info("Automation disabled, scheduler not started")
            return
        
        if self.running:
            logger.warning("Scheduler already running")
            return
        
        self.setup_schedules()
        self.running = True
        
        # Start scheduler thread
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("StakeBrain scheduler started")
    
    def stop(self):
        """Stop the scheduler."""
        if not self.running:
            return
        
        self.running = False
        
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        
        schedule.clear()
        logger.info("StakeBrain scheduler stopped")
    
    def _run_scheduler(self):
        """Main scheduler loop."""
        logger.info("Scheduler thread started")
        
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(60)
        
        logger.info("Scheduler thread stopped")
    
    def _run_greyhound_data_update(self):
        """Run greyhound data update task - DISABLED."""
        logger.warning("🐕 Greyhound data update disabled - requires proper greyhound discovery mechanism")
        logger.warning("   Current scraper can only process known greyhounds, cannot discover new ones")
        logger.warning("   Database sport categorization needs improvement to separate greyhounds from soccer teams")
        return False

    def _run_soccer_score_collection(self):
        """Run daily soccer score collection."""
        logger.info("⚽ Running daily soccer score collection...")

        try:
            # Import here to avoid circular imports
            from score_collection_system import SoccerScoreCollector

            collector = SoccerScoreCollector()

            # Only collect recent scores (last 7 days) for daily updates
            collected_count = collector.collect_recent_scores_from_api(days_back=7)

            # Get status
            status = collector.get_score_collection_status()

            collector.close()

            logger.info(f"   ✅ Updated scores for {collected_count} matches")
            logger.info(f"   📊 Score completion rate: {status['completion_rate']:.1f}%")

            return collected_count >= 0  # Return True even if 0 matches (successful run)

        except Exception as e:
            logger.error(f"   ❌ Error in soccer score collection: {e}")
            return False
    
    def _run_data_collection(self):
        """Run general data collection task."""
        logger.info("📊 Starting scheduled data collection")
        
        try:
            from engine.core import StakeBrainEngine
            
            # Initialize engine
            engine = StakeBrainEngine(self.config)
            
            # Run data collection
            start_time = datetime.now()
            engine.run_data_collection_only()
            duration = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"✅ Data collection completed in {duration:.1f}s")
            
        except Exception as e:
            logger.error(f"Error in scheduled data collection: {e}")
            traceback.print_exc()
    
    def _run_model_training(self):
        """Run model training task."""
        logger.info("🧠 Starting scheduled model training")
        
        try:
            from engine.core import StakeBrainEngine
            
            # Initialize engine
            engine = StakeBrainEngine(self.config)
            
            # Train models
            start_time = datetime.now()
            
            for sport in ['soccer', 'tennis', 'greyhound']:
                if sport in engine.models:
                    logger.info(f"Training {sport} model...")
                    engine.models[sport].train()
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"✅ Model training completed in {duration:.1f}s")
            
        except Exception as e:
            logger.error(f"Error in scheduled model training: {e}")
            traceback.print_exc()
    
    def get_next_runs(self) -> List[Dict[str, Any]]:
        """Get information about next scheduled runs."""
        if not self.enabled:
            return []
        
        next_runs = []
        
        for job in schedule.jobs:
            next_run = {
                'task': job.job_func.__name__,
                'next_run': job.next_run,
                'interval': str(job.interval),
                'unit': job.unit
            }
            next_runs.append(next_run)
        
        # Sort by next run time
        next_runs.sort(key=lambda x: x['next_run'])
        
        return next_runs
    
    def run_task_now(self, task_name: str) -> bool:
        """Run a specific task immediately."""
        task_map = {
            'greyhound_data_update': self._run_greyhound_data_update,
            'data_collection': self._run_data_collection,
            'model_training': self._run_model_training,
            'soccer_score_collection': self._run_soccer_score_collection
        }
        
        if task_name not in task_map:
            logger.error(f"Unknown task: {task_name}")
            return False
        
        try:
            logger.info(f"Running task immediately: {task_name}")
            task_map[task_name]()
            return True
            
        except Exception as e:
            logger.error(f"Error running task {task_name}: {e}")
            return False

def create_scheduler() -> StakeBrainScheduler:
    """Create and configure the StakeBrain scheduler."""
    config = load_config()
    return StakeBrainScheduler(config)

def run_scheduler_daemon():
    """Run the scheduler as a daemon process."""
    print("🕐 Starting StakeBrain Scheduler Daemon")
    print("=" * 50)
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('logs/scheduler.log'),
            logging.StreamHandler()
        ]
    )
    
    try:
        # Create and start scheduler
        scheduler = create_scheduler()
        scheduler.start()
        
        if not scheduler.enabled:
            print("❌ Automation is disabled in configuration")
            return
        
        # Display next scheduled runs
        next_runs = scheduler.get_next_runs()
        if next_runs:
            print("\n📅 Next Scheduled Tasks:")
            for run in next_runs[:5]:  # Show next 5 tasks
                print(f"   • {run['task']}: {run['next_run']}")
        
        print("\n✅ Scheduler started successfully")
        print("   Press Ctrl+C to stop...")
        
        # Keep running until interrupted
        try:
            while True:
                time.sleep(60)
                
        except KeyboardInterrupt:
            print("\n🛑 Stopping scheduler...")
            scheduler.stop()
            print("✅ Scheduler stopped")
            
    except Exception as e:
        print(f"❌ Scheduler failed: {e}")
        logger.error(f"Scheduler failed: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    run_scheduler_daemon()
