"""
Signal Scoring System
Scores and weights social media signals for betting intelligence.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass

from .base_monitor import SocialSignal

logger = logging.getLogger(__name__)


@dataclass
class SignalScore:
    """Represents a scored social signal."""
    signal: SocialSignal
    final_score: float
    impact_score: float
    credibility_score: float
    timeliness_score: float
    market_relevance: float
    risk_adjustment: float


class SignalScorer:
    """Scores and weights social media signals for betting decisions."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.scoring_config = config.get('signal_scoring', {})
        
        # Scoring weights
        self.weights = {
            'impact': self.scoring_config.get('impact_weight', 0.3),
            'credibility': self.scoring_config.get('credibility_weight', 0.25),
            'timeliness': self.scoring_config.get('timeliness_weight', 0.2),
            'market_relevance': self.scoring_config.get('market_relevance_weight', 0.15),
            'risk_adjustment': self.scoring_config.get('risk_adjustment_weight', 0.1)
        }
        
        # Signal type importance
        self.signal_importance = {
            'injury': 0.9,
            'lineup': 0.8,
            'news': 0.7,
            'sentiment': 0.4
        }
        
        # Platform credibility
        self.platform_credibility = {
            'twitter': 0.8,
            'reddit': 0.6,
            'telegram': 0.5
        }
        
        # Time decay parameters
        self.time_decay_hours = self.scoring_config.get('time_decay_hours', 24)
        self.max_signal_age_hours = self.scoring_config.get('max_signal_age_hours', 72)
        
        logger.info("Signal scorer initialized")
    
    def score_signal(self, signal: SocialSignal, market_context: Optional[Dict[str, Any]] = None) -> SignalScore:
        """Score a single social signal."""
        
        # Calculate component scores
        impact_score = self._calculate_impact_score(signal)
        credibility_score = self._calculate_credibility_score(signal)
        timeliness_score = self._calculate_timeliness_score(signal)
        market_relevance = self._calculate_market_relevance(signal, market_context)
        risk_adjustment = self._calculate_risk_adjustment(signal)
        
        # Calculate weighted final score
        final_score = (
            impact_score * self.weights['impact'] +
            credibility_score * self.weights['credibility'] +
            timeliness_score * self.weights['timeliness'] +
            market_relevance * self.weights['market_relevance'] +
            risk_adjustment * self.weights['risk_adjustment']
        )
        
        return SignalScore(
            signal=signal,
            final_score=final_score,
            impact_score=impact_score,
            credibility_score=credibility_score,
            timeliness_score=timeliness_score,
            market_relevance=market_relevance,
            risk_adjustment=risk_adjustment
        )
    
    def score_signals(self, signals: List[SocialSignal], market_context: Optional[Dict[str, Any]] = None) -> List[SignalScore]:
        """Score multiple signals and return sorted by final score."""
        scored_signals = []
        
        for signal in signals:
            try:
                scored_signal = self.score_signal(signal, market_context)
                scored_signals.append(scored_signal)
            except Exception as e:
                logger.error(f"Error scoring signal {signal.id}: {e}")
        
        # Sort by final score (highest first)
        scored_signals.sort(key=lambda x: x.final_score, reverse=True)
        
        return scored_signals
    
    def _calculate_impact_score(self, signal: SocialSignal) -> float:
        """Calculate the potential impact of the signal."""
        score = 0.5  # Base score
        
        # Signal type importance
        signal_weight = self.signal_importance.get(signal.signal_type, 0.3)
        score += signal_weight * 0.4
        
        # Confidence and relevance from the signal
        score += signal.confidence * 0.3
        score += signal.relevance * 0.3
        
        # Entity count bonus (more entities = more impact)
        entity_bonus = min(0.2, len(signal.entities) * 0.05)
        score += entity_bonus
        
        # Content analysis
        content_lower = signal.content.lower()
        
        # High impact keywords
        high_impact_words = [
            'breaking', 'confirmed', 'official', 'surgery', 'hospital',
            'ruled out', 'starting xi', 'captain', 'transfer'
        ]
        impact_word_count = sum(1 for word in high_impact_words if word in content_lower)
        score += min(0.2, impact_word_count * 0.05)
        
        # Sentiment extremes can have high impact
        if abs(signal.sentiment) > 0.7:
            score += 0.1
        
        return min(1.0, score)
    
    def _calculate_credibility_score(self, signal: SocialSignal) -> float:
        """Calculate the credibility of the signal source."""
        score = 0.3  # Base score
        
        # Platform credibility
        platform_weight = self.platform_credibility.get(signal.platform, 0.5)
        score += platform_weight * 0.4
        
        # Author credibility (from metadata)
        metadata = signal.metadata
        
        if signal.platform == 'twitter':
            # Twitter-specific credibility factors
            if metadata.get('user_verified', False):
                score += 0.3
            
            followers = metadata.get('user_followers', 0)
            if followers > 100000:
                score += 0.2
            elif followers > 10000:
                score += 0.1
            
            # Engagement indicates credibility
            likes = metadata.get('tweet_likes', 0)
            retweets = metadata.get('tweet_retweets', 0)
            if likes > 1000 or retweets > 500:
                score += 0.1
        
        elif signal.platform == 'reddit':
            # Reddit-specific credibility factors
            post_score = metadata.get('score', 0)
            if post_score > 1000:
                score += 0.2
            elif post_score > 100:
                score += 0.1
            
            upvote_ratio = metadata.get('upvote_ratio', 0.5)
            if upvote_ratio > 0.9:
                score += 0.2
            elif upvote_ratio > 0.8:
                score += 0.1
            
            # Official flair
            flair = metadata.get('flair', '')
            if flair and any(word in flair.lower() for word in ['official', 'verified', 'news']):
                score += 0.2
        
        # Content credibility indicators
        content_lower = signal.content.lower()
        credible_words = ['source', 'confirmed', 'official', 'statement', 'press conference']
        credible_word_count = sum(1 for word in credible_words if word in content_lower)
        score += min(0.2, credible_word_count * 0.05)
        
        # Penalty for uncertainty words
        uncertain_words = ['rumor', 'unconfirmed', 'maybe', 'possibly', 'allegedly']
        uncertain_count = sum(1 for word in uncertain_words if word in content_lower)
        score -= min(0.3, uncertain_count * 0.1)
        
        return max(0.0, min(1.0, score))
    
    def _calculate_timeliness_score(self, signal: SocialSignal) -> float:
        """Calculate the timeliness score based on signal age."""
        now = datetime.now()
        signal_age = now - signal.timestamp
        age_hours = signal_age.total_seconds() / 3600
        
        # Signals older than max age get zero score
        if age_hours > self.max_signal_age_hours:
            return 0.0
        
        # Exponential decay based on age
        decay_factor = np.exp(-age_hours / self.time_decay_hours)
        
        # Fresh signals (< 1 hour) get bonus
        if age_hours < 1:
            decay_factor = min(1.0, decay_factor + 0.2)
        
        return decay_factor
    
    def _calculate_market_relevance(self, signal: SocialSignal, market_context: Optional[Dict[str, Any]]) -> float:
        """Calculate relevance to current betting markets."""
        score = 0.5  # Base score
        
        if not market_context:
            return score
        
        # Check if signal entities match upcoming fixtures
        upcoming_fixtures = market_context.get('upcoming_fixtures', [])
        signal_entities_lower = [e.lower() for e in signal.entities]
        
        for fixture in upcoming_fixtures:
            fixture_entities = []
            
            # Extract entities from fixture
            if 'home_team' in fixture:
                fixture_entities.append(fixture['home_team'].lower())
            if 'away_team' in fixture:
                fixture_entities.append(fixture['away_team'].lower())
            if 'player1' in fixture:
                fixture_entities.append(fixture['player1'].lower())
            if 'player2' in fixture:
                fixture_entities.append(fixture['player2'].lower())
            
            # Check for matches
            matches = sum(1 for entity in signal_entities_lower 
                         if any(fe in entity or entity in fe for fe in fixture_entities))
            
            if matches > 0:
                # Bonus based on fixture timing
                fixture_time = fixture.get('start_time')
                if fixture_time:
                    time_to_fixture = (fixture_time - datetime.now()).total_seconds() / 3600
                    
                    # Higher relevance for fixtures happening soon
                    if time_to_fixture < 24:
                        score += 0.4
                    elif time_to_fixture < 72:
                        score += 0.3
                    else:
                        score += 0.2
                
                break  # Only count the first match
        
        # Signal type relevance to betting
        if signal.signal_type in ['injury', 'lineup']:
            score += 0.2  # High relevance for betting
        elif signal.signal_type == 'news':
            score += 0.1  # Medium relevance
        
        return min(1.0, score)
    
    def _calculate_risk_adjustment(self, signal: SocialSignal) -> float:
        """Calculate risk adjustment factor."""
        score = 0.5  # Neutral base
        
        # Positive adjustments for low-risk signals
        if signal.signal_type in ['injury', 'lineup']:
            score += 0.3  # These are typically factual
        
        if signal.confidence > 0.8:
            score += 0.2  # High confidence signals are lower risk
        
        # Negative adjustments for high-risk signals
        if signal.signal_type == 'sentiment':
            score -= 0.2  # Sentiment is subjective and risky
        
        content_lower = signal.content.lower()
        
        # Risk indicators
        risky_words = ['rumor', 'unconfirmed', 'speculation', 'gossip', 'allegedly']
        risk_count = sum(1 for word in risky_words if word in content_lower)
        score -= min(0.3, risk_count * 0.1)
        
        # Low engagement can indicate unreliable content
        if signal.platform == 'twitter':
            likes = signal.metadata.get('tweet_likes', 0)
            if likes < 10:
                score -= 0.1
        elif signal.platform == 'reddit':
            post_score = signal.metadata.get('score', 0)
            if post_score < 5:
                score -= 0.1
        
        return max(0.0, min(1.0, score))
    
    def get_signal_summary(self, scored_signals: List[SignalScore], top_n: int = 10) -> Dict[str, Any]:
        """Get a summary of the top signals."""
        top_signals = scored_signals[:top_n]
        
        if not top_signals:
            return {
                'total_signals': 0,
                'top_signals': [],
                'avg_score': 0.0,
                'signal_types': {},
                'platforms': {}
            }
        
        # Calculate statistics
        avg_score = sum(s.final_score for s in top_signals) / len(top_signals)
        
        signal_types = {}
        platforms = {}
        
        for scored_signal in top_signals:
            signal = scored_signal.signal
            signal_types[signal.signal_type] = signal_types.get(signal.signal_type, 0) + 1
            platforms[signal.platform] = platforms.get(signal.platform, 0) + 1
        
        return {
            'total_signals': len(scored_signals),
            'top_signals': [
                {
                    'id': s.signal.id,
                    'content': s.signal.content[:100],
                    'signal_type': s.signal.signal_type,
                    'platform': s.signal.platform,
                    'final_score': s.final_score,
                    'entities': s.signal.entities,
                    'timestamp': s.signal.timestamp
                }
                for s in top_signals
            ],
            'avg_score': avg_score,
            'signal_types': signal_types,
            'platforms': platforms
        }

    def filter_high_impact_signals(self, scored_signals: List[SignalScore], min_score: float = 0.7) -> List[SignalScore]:
        """Filter signals that meet minimum impact threshold."""
        return [s for s in scored_signals if s.final_score >= min_score]

    def group_signals_by_entity(self, scored_signals: List[SignalScore]) -> Dict[str, List[SignalScore]]:
        """Group signals by the entities they mention."""
        entity_groups = {}

        for scored_signal in scored_signals:
            for entity in scored_signal.signal.entities:
                if entity not in entity_groups:
                    entity_groups[entity] = []
                entity_groups[entity].append(scored_signal)

        return entity_groups
