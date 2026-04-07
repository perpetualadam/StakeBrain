"""
Base Social Media Monitor
Abstract base class for all social media monitoring components.
"""

import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import time
import json
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class SocialSignal:
    """Represents a social media signal."""
    id: str
    platform: str
    content: str
    author: str
    timestamp: datetime
    sport: str
    signal_type: str  # 'injury', 'lineup', 'news', 'sentiment'
    confidence: float  # 0.0 to 1.0
    relevance: float   # 0.0 to 1.0
    entities: List[str]  # Teams, players, etc.
    sentiment: float   # -1.0 to 1.0
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage."""
        return {
            'signal_id': self.id,
            'platform': self.platform,
            'content': self.content,
            'author': self.author,
            'timestamp': self.timestamp,
            'sport': self.sport,
            'signal_type': self.signal_type,
            'confidence': self.confidence,
            'relevance': self.relevance,
            'entities': json.dumps(self.entities),
            'sentiment': self.sentiment,
            'metadata': json.dumps(self.metadata)
        }


class BaseSocialMonitor(ABC):
    """Abstract base class for social media monitors."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.platform_config = config.get('social_monitoring', {}).get(self.platform_name, {})
        self.enabled = self.platform_config.get('enabled', False)
        self.rate_limit_delay = self.platform_config.get('rate_limit_delay', 1.0)
        self.max_requests_per_hour = self.platform_config.get('max_requests_per_hour', 100)
        
        # Rate limiting
        self.request_times = []
        self.last_request_time = 0
        
        # Signal storage
        self.signals = []
        self.signal_cache = {}
        
        logger.info(f"Initialized {self.platform_name} monitor (enabled={self.enabled})")
    
    @property
    @abstractmethod
    def platform_name(self) -> str:
        """Return the platform name."""
        pass
    
    @abstractmethod
    def authenticate(self) -> bool:
        """Authenticate with the platform API."""
        pass
    
    @abstractmethod
    def search_keywords(self, keywords: List[str], sport: str, limit: int = 100) -> List[SocialSignal]:
        """Search for posts containing specific keywords."""
        pass
    
    @abstractmethod
    def monitor_accounts(self, accounts: List[str], sport: str, limit: int = 100) -> List[SocialSignal]:
        """Monitor specific accounts for new posts."""
        pass
    
    def is_rate_limited(self) -> bool:
        """Check if we're hitting rate limits."""
        now = time.time()
        
        # Remove old requests (older than 1 hour)
        cutoff = now - 3600
        self.request_times = [t for t in self.request_times if t > cutoff]
        
        # Check if we're at the limit
        if len(self.request_times) >= self.max_requests_per_hour:
            return True
        
        # Check minimum delay between requests
        if now - self.last_request_time < self.rate_limit_delay:
            return True
        
        return False
    
    def wait_for_rate_limit(self) -> None:
        """Wait if rate limited."""
        if self.is_rate_limited():
            wait_time = self.rate_limit_delay - (time.time() - self.last_request_time)
            if wait_time > 0:
                logger.info(f"Rate limited, waiting {wait_time:.1f} seconds")
                time.sleep(wait_time)
    
    def record_request(self) -> None:
        """Record a request for rate limiting."""
        now = time.time()
        self.request_times.append(now)
        self.last_request_time = now
    
    def filter_signals(self, signals: List[SocialSignal], min_confidence: float = 0.3) -> List[SocialSignal]:
        """Filter signals by confidence and relevance."""
        filtered = []
        for signal in signals:
            if signal.confidence >= min_confidence and signal.relevance >= min_confidence:
                # Check for duplicates
                signal_key = f"{signal.platform}_{signal.content[:50]}_{signal.timestamp.date()}"
                if signal_key not in self.signal_cache:
                    self.signal_cache[signal_key] = signal
                    filtered.append(signal)
                    logger.debug(f"Added signal: {signal.signal_type} - {signal.content[:100]}")
        
        return filtered
    
    def get_recent_signals(self, hours: int = 24) -> List[SocialSignal]:
        """Get signals from the last N hours."""
        cutoff = datetime.now() - timedelta(hours=hours)
        return [s for s in self.signals if s.timestamp >= cutoff]
    
    def get_signals_by_type(self, signal_type: str) -> List[SocialSignal]:
        """Get signals of a specific type."""
        return [s for s in self.signals if s.signal_type == signal_type]
    
    def get_signals_by_sport(self, sport: str) -> List[SocialSignal]:
        """Get signals for a specific sport."""
        return [s for s in self.signals if s.sport == sport]
    
    def clear_old_signals(self, days: int = 7) -> None:
        """Clear signals older than N days."""
        cutoff = datetime.now() - timedelta(days=days)
        old_count = len(self.signals)
        self.signals = [s for s in self.signals if s.timestamp >= cutoff]
        
        # Clear cache entries
        old_cache_keys = []
        for key, signal in self.signal_cache.items():
            if signal.timestamp < cutoff:
                old_cache_keys.append(key)
        
        for key in old_cache_keys:
            del self.signal_cache[key]
        
        logger.info(f"Cleared {old_count - len(self.signals)} old signals")
    
    def get_platform_stats(self) -> Dict[str, Any]:
        """Get platform monitoring statistics."""
        total_signals = len(self.signals)
        recent_signals = len(self.get_recent_signals(24))
        
        signal_types = {}
        for signal in self.signals:
            signal_types[signal.signal_type] = signal_types.get(signal.signal_type, 0) + 1
        
        avg_confidence = sum(s.confidence for s in self.signals) / max(1, total_signals)
        avg_relevance = sum(s.relevance for s in self.signals) / max(1, total_signals)
        
        return {
            'platform': self.platform_name,
            'enabled': self.enabled,
            'total_signals': total_signals,
            'recent_signals_24h': recent_signals,
            'signal_types': signal_types,
            'avg_confidence': avg_confidence,
            'avg_relevance': avg_relevance,
            'requests_last_hour': len(self.request_times)
        }
    
    def run_monitoring_cycle(self, sport_config: Dict[str, Any]) -> List[SocialSignal]:
        """Run a complete monitoring cycle for a sport."""
        if not self.enabled:
            return []
        
        new_signals = []
        
        try:
            # Authenticate if needed
            if not self.authenticate():
                logger.error(f"Failed to authenticate with {self.platform_name}")
                return []
            
            # Monitor keywords
            keywords = sport_config.get('keywords', [])
            if keywords:
                keyword_signals = self.search_keywords(keywords, sport_config['name'])
                new_signals.extend(keyword_signals)
            
            # Monitor accounts
            accounts = sport_config.get('accounts', [])
            if accounts:
                account_signals = self.monitor_accounts(accounts, sport_config['name'])
                new_signals.extend(account_signals)
            
            # Filter and store signals
            filtered_signals = self.filter_signals(new_signals)
            self.signals.extend(filtered_signals)
            
            logger.info(f"{self.platform_name}: Found {len(filtered_signals)} new signals for {sport_config['name']}")
            
            return filtered_signals
            
        except Exception as e:
            logger.error(f"Error in {self.platform_name} monitoring cycle: {e}")
            return []
