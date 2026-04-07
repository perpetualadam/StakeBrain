#!/usr/bin/env python3
"""
Real-time greyhound statistics updater.
Ensures predictions always use the most current data.
"""

import sys
from pathlib import Path
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import time

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from data.greyhound_stats_dao import GreyhoundStatsDAO
from automation.greyhound_data_collector import GreyhoundDataCollector

logger = logging.getLogger(__name__)

class RealtimeGreyhoundUpdater:
    """Real-time greyhound statistics updater."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the real-time updater."""
        self.config = config
        self.db = None
        self.dao = None
        self.collector = None
        
        # Configuration
        self.staleness_threshold_hours = config.get('automation', {}).get('data_staleness_threshold', 24)
        self.update_timeout_seconds = config.get('automation', {}).get('update_timeout', 300)  # 5 minutes
        self.batch_update_size = config.get('automation', {}).get('realtime_batch_size', 5)
        
        logger.info(f"Real-time updater initialized")
        logger.info(f"  Staleness threshold: {self.staleness_threshold_hours} hours")
        logger.info(f"  Update timeout: {self.update_timeout_seconds} seconds")
        logger.info(f"  Batch size: {self.batch_update_size}")
    
    def initialize_components(self) -> bool:
        """Initialize database and collector components."""
        try:
            # Initialize database
            self.db = StakeBrainDB('data/stakebrain_production.db')
            self.dao = GreyhoundStatsDAO(self.db.connection)
            
            # Initialize collector
            self.collector = GreyhoundDataCollector(self.config)
            if not self.collector.initialize_components():
                logger.error("Failed to initialize data collector")
                return False
            
            logger.info("Real-time updater components initialized")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize real-time updater: {e}")
            return False
    
    def check_and_update_stale_data(self, greyhound_ids: List[int]) -> Dict[str, Any]:
        """
        Check for stale data and update if needed.
        
        Args:
            greyhound_ids: List of greyhound team IDs to check
            
        Returns:
            Dictionary with update results
        """
        start_time = datetime.now()
        
        results = {
            'checked_count': len(greyhound_ids),
            'stale_count': 0,
            'updated_count': 0,
            'failed_count': 0,
            'skipped_count': 0,
            'processing_time': 0,
            'stale_greyhounds': [],
            'updated_greyhounds': [],
            'failed_greyhounds': []
        }
        
        logger.info(f"Checking {len(greyhound_ids)} greyhounds for stale data")
        
        try:
            # Check each greyhound for stale data
            stale_greyhounds = []
            
            for greyhound_id in greyhound_ids:
                if self.dao.is_data_stale(greyhound_id, self.staleness_threshold_hours):
                    # Get greyhound name
                    cursor = self.db.connection.execute("""
                        SELECT name FROM teams WHERE id = ?
                    """, (greyhound_id,))
                    
                    result = cursor.fetchone()
                    if result:
                        greyhound_name = result[0]
                        stale_greyhounds.append((greyhound_id, greyhound_name))
                        results['stale_greyhounds'].append({
                            'id': greyhound_id,
                            'name': greyhound_name
                        })
            
            results['stale_count'] = len(stale_greyhounds)
            
            if not stale_greyhounds:
                logger.info("No stale data found")
                results['processing_time'] = (datetime.now() - start_time).total_seconds()
                return results
            
            logger.info(f"Found {len(stale_greyhounds)} greyhounds with stale data")
            
            # Update stale data in batches
            for i in range(0, len(stale_greyhounds), self.batch_update_size):
                batch = stale_greyhounds[i:i + self.batch_update_size]
                batch_results = self._update_batch(batch)
                
                # Aggregate results
                results['updated_count'] += batch_results['updated_count']
                results['failed_count'] += batch_results['failed_count']
                results['skipped_count'] += batch_results['skipped_count']
                results['updated_greyhounds'].extend(batch_results['updated_greyhounds'])
                results['failed_greyhounds'].extend(batch_results['failed_greyhounds'])
                
                # Check timeout
                elapsed = (datetime.now() - start_time).total_seconds()
                if elapsed > self.update_timeout_seconds:
                    logger.warning(f"Update timeout reached ({self.update_timeout_seconds}s)")
                    break
            
            results['processing_time'] = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Real-time update completed: {results['updated_count']} updated, "
                       f"{results['failed_count']} failed in {results['processing_time']:.1f}s")
            
            return results
            
        except Exception as e:
            logger.error(f"Error in real-time update: {e}")
            results['processing_time'] = (datetime.now() - start_time).total_seconds()
            return results
    
    def _update_batch(self, batch: List[Tuple[int, str]]) -> Dict[str, Any]:
        """Update a batch of greyhounds."""
        results = {
            'updated_count': 0,
            'failed_count': 0,
            'skipped_count': 0,
            'updated_greyhounds': [],
            'failed_greyhounds': []
        }
        
        for greyhound_id, greyhound_name in batch:
            try:
                logger.debug(f"Updating {greyhound_name} (ID: {greyhound_id})")
                
                update_result = self.collector.update_single_greyhound(greyhound_id, greyhound_name)
                
                if update_result['success']:
                    results['updated_count'] += 1
                    results['updated_greyhounds'].append({
                        'id': greyhound_id,
                        'name': greyhound_name
                    })
                    logger.debug(f"✅ Updated {greyhound_name}")
                    
                elif update_result['skipped']:
                    results['skipped_count'] += 1
                    logger.debug(f"⏭️ Skipped {greyhound_name}: {update_result['reason']}")
                    
                else:
                    results['failed_count'] += 1
                    results['failed_greyhounds'].append({
                        'id': greyhound_id,
                        'name': greyhound_name,
                        'error': update_result['error']
                    })
                    logger.warning(f"❌ Failed to update {greyhound_name}: {update_result['error']}")
                
            except Exception as e:
                results['failed_count'] += 1
                results['failed_greyhounds'].append({
                    'id': greyhound_id,
                    'name': greyhound_name,
                    'error': str(e)
                })
                logger.error(f"Error updating {greyhound_name}: {e}")
        
        return results
    
    def get_data_freshness_report(self) -> Dict[str, Any]:
        """Get a report on data freshness for all greyhounds."""
        try:
            cursor = self.db.connection.execute("""
                SELECT 
                    t.id,
                    t.name,
                    gs.last_updated,
                    gs.data_quality_score,
                    CASE 
                        WHEN gs.last_updated IS NULL THEN 'never'
                        WHEN gs.last_updated < datetime('now', '-{} hours') THEN 'stale'
                        ELSE 'fresh'
                    END as status
                FROM teams t
                JOIN sports s ON t.sport_id = s.id
                LEFT JOIN greyhound_stats gs ON t.id = gs.team_id
                WHERE s.name = 'greyhound'
                ORDER BY gs.last_updated DESC NULLS LAST
            """.format(self.staleness_threshold_hours))
            
            greyhounds = cursor.fetchall()
            
            report = {
                'total_greyhounds': len(greyhounds),
                'fresh_count': 0,
                'stale_count': 0,
                'never_updated_count': 0,
                'average_quality_score': 0.0,
                'oldest_update': None,
                'newest_update': None,
                'greyhounds': []
            }
            
            quality_scores = []
            update_times = []
            
            for row in greyhounds:
                greyhound_id, name, last_updated, quality_score, status = row
                
                greyhound_info = {
                    'id': greyhound_id,
                    'name': name,
                    'last_updated': last_updated,
                    'quality_score': quality_score or 0.0,
                    'status': status
                }
                
                report['greyhounds'].append(greyhound_info)
                
                if status == 'fresh':
                    report['fresh_count'] += 1
                elif status == 'stale':
                    report['stale_count'] += 1
                else:
                    report['never_updated_count'] += 1
                
                if quality_score:
                    quality_scores.append(quality_score)
                
                if last_updated:
                    update_times.append(last_updated)
            
            # Calculate averages
            if quality_scores:
                report['average_quality_score'] = sum(quality_scores) / len(quality_scores)
            
            if update_times:
                report['oldest_update'] = min(update_times)
                report['newest_update'] = max(update_times)
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating freshness report: {e}")
            return {'error': str(e)}
    
    def force_update_all(self) -> Dict[str, Any]:
        """Force update all greyhounds regardless of staleness."""
        try:
            # Get all greyhound IDs
            cursor = self.db.connection.execute("""
                SELECT t.id
                FROM teams t
                JOIN sports s ON t.sport_id = s.id
                WHERE s.name = 'greyhound'
            """)
            
            greyhound_ids = [row[0] for row in cursor.fetchall()]
            
            logger.info(f"Force updating all {len(greyhound_ids)} greyhounds")
            
            # Temporarily set staleness threshold to 0 to force updates
            original_threshold = self.staleness_threshold_hours
            self.staleness_threshold_hours = 0
            
            try:
                results = self.check_and_update_stale_data(greyhound_ids)
                results['forced_update'] = True
                return results
            finally:
                # Restore original threshold
                self.staleness_threshold_hours = original_threshold
            
        except Exception as e:
            logger.error(f"Error in force update: {e}")
            return {'error': str(e), 'forced_update': True}
    
    def cleanup(self):
        """Clean up resources."""
        try:
            if self.collector:
                self.collector.cleanup()
            if self.db:
                self.db.close()
                logger.info("Real-time updater cleaned up")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

def create_realtime_updater(config: Dict[str, Any]) -> RealtimeGreyhoundUpdater:
    """Create and initialize a real-time updater."""
    updater = RealtimeGreyhoundUpdater(config)
    
    if not updater.initialize_components():
        raise RuntimeError("Failed to initialize real-time updater")
    
    return updater
