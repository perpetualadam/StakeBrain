"""
Social Media Monitor Coordinator
Main coordinator for all social media monitoring activities.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from .base_monitor import SocialSignal
from .twitter_monitor import TwitterMonitor
from .reddit_monitor import RedditMonitor
from .signal_scorer import SignalScorer, SignalScore
from data.database import StakeBrainDB

logger = logging.getLogger(__name__)


class SocialMonitor:
    """Coordinates all social media monitoring activities."""
    
    def __init__(self, config: Dict[str, Any], database: StakeBrainDB):
        self.config = config
        self.db = database
        self.monitoring_config = config.get('social_monitoring', {})
        
        # Initialize monitors
        self.monitors = {}
        self.signal_scorer = SignalScorer(config)
        
        # Monitoring settings
        self.enabled = self.monitoring_config.get('enabled', True)
        self.monitoring_interval = self.monitoring_config.get('monitoring_interval_minutes', 15)
        self.max_workers = self.monitoring_config.get('max_workers', 3)
        
        # Sport configurations
        self.sport_configs = {
            'soccer': {
                'name': 'soccer',
                'keywords': [
                    'injury', 'injured', 'lineup', 'starting xi', 'team news',
                    'ruled out', 'doubtful', 'fitness test', 'surgery', 'hospital'
                ],
                'accounts': [
                    '@SkySportsNews', '@BBCSport', '@premierleague',
                    '@Arsenal', '@ChelseaFC', '@LFC', '@ManCity', '@ManUtd'
                ]
            },
            'tennis': {
                'name': 'tennis',
                'keywords': [
                    'injury', 'injured', 'withdrawal', 'retired', 'fitness',
                    'tournament', 'match', 'upset', 'ranking'
                ],
                'accounts': [
                    '@atptour', '@WTA', '@Wimbledon', '@usopen',
                    '@rolandgarros', '@AustralianOpen'
                ]
            },
            'greyhound': {
                'name': 'greyhound',
                'keywords': [
                    'greyhound', 'racing', 'track', 'form', 'trainer',
                    'odds', 'betting', 'tip', 'selection'
                ],
                'accounts': []  # Fewer dedicated accounts for greyhound racing
            }
        }
        
        # Initialize platform monitors
        self._initialize_monitors()
        
        # Monitoring state
        self.is_monitoring = False
        self.monitoring_thread = None
        self.last_monitoring_cycle = None
        
        # Signal storage
        self.recent_signals = []
        self.scored_signals = []
        
        logger.info(f"Social monitor initialized (enabled={self.enabled})")
    
    def _initialize_monitors(self):
        """Initialize platform-specific monitors."""
        try:
            # Twitter monitor
            if self.monitoring_config.get('twitter', {}).get('enabled', False):
                self.monitors['twitter'] = TwitterMonitor(self.config)
                logger.info("Twitter monitor initialized")
            
            # Reddit monitor
            if self.monitoring_config.get('reddit', {}).get('enabled', False):
                self.monitors['reddit'] = RedditMonitor(self.config)
                logger.info("Reddit monitor initialized")
            
        except Exception as e:
            logger.error(f"Error initializing monitors: {e}")
    
    def start_monitoring(self):
        """Start continuous social media monitoring."""
        if not self.enabled:
            logger.info("Social monitoring is disabled")
            return
        
        if self.is_monitoring:
            logger.warning("Social monitoring is already running")
            return
        
        self.is_monitoring = True
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        logger.info("Social media monitoring started")
    
    def stop_monitoring(self):
        """Stop social media monitoring."""
        self.is_monitoring = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=30)
        
        logger.info("Social media monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop."""
        while self.is_monitoring:
            try:
                start_time = time.time()
                
                # Run monitoring cycle
                new_signals = self.run_monitoring_cycle()
                
                # Store signals in database
                if new_signals:
                    self._store_signals(new_signals)
                
                # Update last cycle time
                self.last_monitoring_cycle = datetime.now()
                
                cycle_time = time.time() - start_time
                logger.info(f"Monitoring cycle completed in {cycle_time:.1f}s, found {len(new_signals)} new signals")
                
                # Wait for next cycle
                sleep_time = max(0, self.monitoring_interval * 60 - cycle_time)
                time.sleep(sleep_time)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(60)  # Wait 1 minute before retrying
    
    def run_monitoring_cycle(self) -> List[SocialSignal]:
        """Run a single monitoring cycle for all sports and platforms."""
        all_signals = []
        
        if not self.monitors:
            logger.warning("No monitors available")
            return all_signals
        
        # Use thread pool for parallel monitoring
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = []
            
            # Submit monitoring tasks for each sport and platform
            for sport, sport_config in self.sport_configs.items():
                for platform_name, monitor in self.monitors.items():
                    if monitor.enabled:
                        future = executor.submit(monitor.run_monitoring_cycle, sport_config)
                        futures.append((future, sport, platform_name))
            
            # Collect results
            for future, sport, platform_name in futures:
                try:
                    signals = future.result(timeout=300)  # 5 minute timeout
                    all_signals.extend(signals)
                    logger.debug(f"{platform_name} monitoring for {sport}: {len(signals)} signals")
                except Exception as e:
                    logger.error(f"Error in {platform_name} monitoring for {sport}: {e}")
        
        # Score and filter signals
        if all_signals:
            market_context = self._get_market_context()
            scored_signals = self.signal_scorer.score_signals(all_signals, market_context)
            
            # Filter high-impact signals
            high_impact_signals = self.signal_scorer.filter_high_impact_signals(scored_signals, min_score=0.5)
            
            # Update stored signals
            self.recent_signals.extend(all_signals)
            self.scored_signals.extend(high_impact_signals)
            
            # Clean old signals
            self._clean_old_signals()
            
            logger.info(f"Found {len(high_impact_signals)} high-impact signals out of {len(all_signals)} total")
            
            return [s.signal for s in high_impact_signals]
        
        return []
    
    def _get_market_context(self) -> Dict[str, Any]:
        """Get current market context for signal scoring."""
        try:
            # Get upcoming fixtures from database
            query = """
                SELECT f.*, s.name as sport_name, l.name as league_name
                FROM fixtures f
                JOIN sports s ON f.sport_id = s.id
                JOIN leagues l ON f.league_id = l.id
                WHERE f.start_time > datetime('now')
                AND f.start_time < datetime('now', '+7 days')
                ORDER BY f.start_time
                LIMIT 50
            """
            
            fixtures_df = self.db.execute_query(query)
            upcoming_fixtures = fixtures_df.to_dict('records') if not fixtures_df.empty else []
            
            return {
                'upcoming_fixtures': upcoming_fixtures,
                'current_time': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Error getting market context: {e}")
            return {}
    
    def _store_signals(self, signals: List[SocialSignal]):
        """Store signals in database."""
        try:
            for signal in signals:
                signal_data = signal.to_dict()
                self.db.insert_social_signal(signal_data)
            
            logger.debug(f"Stored {len(signals)} signals in database")
            
        except Exception as e:
            logger.error(f"Error storing signals: {e}")
    
    def _clean_old_signals(self):
        """Clean old signals from memory."""
        cutoff = datetime.now() - timedelta(hours=24)
        
        # Clean recent signals
        self.recent_signals = [s for s in self.recent_signals if s.timestamp >= cutoff]
        
        # Clean scored signals
        self.scored_signals = [s for s in self.scored_signals if s.signal.timestamp >= cutoff]
    
    def get_recent_signals(self, hours: int = 24, min_score: float = 0.5) -> List[SignalScore]:
        """Get recent high-scoring signals."""
        cutoff = datetime.now() - timedelta(hours=hours)
        
        recent_scored = [
            s for s in self.scored_signals 
            if s.signal.timestamp >= cutoff and s.final_score >= min_score
        ]
        
        # Sort by score
        recent_scored.sort(key=lambda x: x.final_score, reverse=True)
        
        return recent_scored
    
    def get_signals_for_entity(self, entity: str, hours: int = 24) -> List[SignalScore]:
        """Get signals mentioning a specific entity (team, player, etc.)."""
        cutoff = datetime.now() - timedelta(hours=hours)
        entity_lower = entity.lower()
        
        matching_signals = []
        for scored_signal in self.scored_signals:
            if scored_signal.signal.timestamp >= cutoff:
                # Check if entity is mentioned
                signal_entities = [e.lower() for e in scored_signal.signal.entities]
                if any(entity_lower in e or e in entity_lower for e in signal_entities):
                    matching_signals.append(scored_signal)
        
        # Sort by score
        matching_signals.sort(key=lambda x: x.final_score, reverse=True)
        
        return matching_signals
    
    def get_monitoring_stats(self) -> Dict[str, Any]:
        """Get monitoring statistics."""
        stats = {
            'enabled': self.enabled,
            'is_monitoring': self.is_monitoring,
            'last_cycle': self.last_monitoring_cycle,
            'total_recent_signals': len(self.recent_signals),
            'total_scored_signals': len(self.scored_signals),
            'monitors': {}
        }
        
        # Get stats from each monitor
        for platform_name, monitor in self.monitors.items():
            stats['monitors'][platform_name] = monitor.get_platform_stats()
        
        # Get signal summary
        if self.scored_signals:
            signal_summary = self.signal_scorer.get_signal_summary(self.scored_signals)
            stats['signal_summary'] = signal_summary
        
        return stats
    
    def force_monitoring_cycle(self) -> List[SocialSignal]:
        """Force an immediate monitoring cycle (for testing/manual triggers)."""
        logger.info("Running forced monitoring cycle")
        return self.run_monitoring_cycle()
    
    def get_top_signals_by_sport(self, sport: str, limit: int = 10) -> List[SignalScore]:
        """Get top signals for a specific sport."""
        sport_signals = [
            s for s in self.scored_signals 
            if s.signal.sport == sport
        ]
        
        # Sort by score and return top N
        sport_signals.sort(key=lambda x: x.final_score, reverse=True)
        return sport_signals[:limit]
