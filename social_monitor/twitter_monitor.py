"""
Twitter/X Social Media Monitor
Monitors Twitter/X for injury news, lineup changes, and breaking news.
"""

import logging
import re
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import tweepy
import time

from .base_monitor import BaseSocialMonitor, SocialSignal
from .nlp_processor import NLPProcessor

logger = logging.getLogger(__name__)


class TwitterMonitor(BaseSocialMonitor):
    """Twitter/X monitoring for sports betting intelligence."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api = None
        self.client = None
        self.nlp_processor = NLPProcessor(config)
        
        # Twitter-specific config
        self.bearer_token = os.getenv('TWITTER_BEARER_TOKEN')
        self.api_key = os.getenv('TWITTER_API_KEY')
        self.api_secret = os.getenv('TWITTER_API_SECRET')
        self.access_token = os.getenv('TWITTER_ACCESS_TOKEN')
        self.access_token_secret = os.getenv('TWITTER_ACCESS_TOKEN_SECRET')
        
        # Monitoring settings
        self.max_tweets_per_search = self.platform_config.get('max_tweets_per_search', 100)
        self.min_followers = self.platform_config.get('min_followers', 1000)
        self.verified_only = self.platform_config.get('verified_only', False)
        
        # Signal keywords for different types
        self.injury_keywords = [
            'injured', 'injury', 'hurt', 'strain', 'pulled', 'torn', 'fracture',
            'surgery', 'out for', 'sidelined', 'ruled out', 'doubtful', 'fitness test'
        ]
        
        self.lineup_keywords = [
            'starting xi', 'lineup', 'team news', 'starting eleven', 'formation',
            'bench', 'substitutes', 'captain', 'returns to', 'back in the squad'
        ]
        
        self.news_keywords = [
            'breaking', 'confirmed', 'official', 'announcement', 'statement',
            'press conference', 'manager says', 'coach confirms'
        ]
    
    @property
    def platform_name(self) -> str:
        return "twitter"
    
    def authenticate(self) -> bool:
        """Authenticate with Twitter API v2."""
        try:
            if not self.bearer_token:
                logger.error("Twitter Bearer Token not found in environment variables")
                return False
            
            # Initialize Twitter API v2 client
            self.client = tweepy.Client(
                bearer_token=self.bearer_token,
                consumer_key=self.api_key,
                consumer_secret=self.api_secret,
                access_token=self.access_token,
                access_token_secret=self.access_token_secret,
                wait_on_rate_limit=True
            )
            
            # Test authentication
            me = self.client.get_me()
            if me.data:
                logger.info(f"Twitter authentication successful: @{me.data.username}")
                return True
            else:
                logger.error("Twitter authentication failed")
                return False
                
        except Exception as e:
            logger.error(f"Twitter authentication error: {e}")
            return False
    
    def search_keywords(self, keywords: List[str], sport: str, limit: int = 100) -> List[SocialSignal]:
        """Search Twitter for posts containing specific keywords."""
        if not self.client:
            return []
        
        signals = []
        
        try:
            # Build search query
            query_parts = []
            for keyword in keywords:
                query_parts.append(f'"{keyword}"')
            
            # Add sport-specific filters
            if sport == 'soccer':
                query_parts.extend(['-is:retweet', 'lang:en', '(football OR soccer OR premier OR league)'])
            elif sport == 'tennis':
                query_parts.extend(['-is:retweet', 'lang:en', '(tennis OR ATP OR WTA OR tournament)'])
            elif sport == 'greyhound':
                query_parts.extend(['-is:retweet', 'lang:en', '(greyhound OR racing OR track)'])
            
            query = ' '.join(query_parts)
            
            # Search tweets
            self.wait_for_rate_limit()
            tweets = self.client.search_recent_tweets(
                query=query,
                max_results=min(limit, self.max_tweets_per_search),
                tweet_fields=['created_at', 'author_id', 'public_metrics', 'context_annotations'],
                user_fields=['username', 'verified', 'public_metrics'],
                expansions=['author_id']
            )
            
            self.record_request()
            
            if not tweets.data:
                return signals
            
            # Process tweets
            users = {user.id: user for user in tweets.includes.get('users', [])}
            
            for tweet in tweets.data:
                user = users.get(tweet.author_id)
                if not user:
                    continue
                
                # Filter by user criteria
                if self.verified_only and not user.verified:
                    continue
                
                if user.public_metrics['followers_count'] < self.min_followers:
                    continue
                
                # Process tweet content
                signal = self._process_tweet(tweet, user, sport)
                if signal:
                    signals.append(signal)
            
            logger.info(f"Twitter search found {len(signals)} relevant signals for {sport}")
            
        except Exception as e:
            logger.error(f"Twitter search error: {e}")
        
        return signals
    
    def monitor_accounts(self, accounts: List[str], sport: str, limit: int = 100) -> List[SocialSignal]:
        """Monitor specific Twitter accounts for new posts."""
        if not self.client:
            return []
        
        signals = []
        
        try:
            for account in accounts:
                # Get user by username
                self.wait_for_rate_limit()
                user = self.client.get_user(username=account.replace('@', ''))
                self.record_request()
                
                if not user.data:
                    continue
                
                # Get recent tweets
                self.wait_for_rate_limit()
                tweets = self.client.get_users_tweets(
                    user.data.id,
                    max_results=min(limit, 100),
                    tweet_fields=['created_at', 'public_metrics', 'context_annotations'],
                    exclude=['retweets', 'replies']
                )
                self.record_request()
                
                if not tweets.data:
                    continue
                
                # Process tweets
                for tweet in tweets.data:
                    # Only process recent tweets (last 24 hours)
                    if tweet.created_at < datetime.now() - timedelta(hours=24):
                        continue
                    
                    signal = self._process_tweet(tweet, user.data, sport)
                    if signal:
                        signals.append(signal)
            
            logger.info(f"Twitter account monitoring found {len(signals)} signals for {sport}")
            
        except Exception as e:
            logger.error(f"Twitter account monitoring error: {e}")
        
        return signals
    
    def _process_tweet(self, tweet, user, sport: str) -> Optional[SocialSignal]:
        """Process a tweet and extract signal information."""
        try:
            content = tweet.text
            
            # Determine signal type
            signal_type = self._classify_signal_type(content)
            if signal_type == 'unknown':
                return None
            
            # Extract entities (teams, players)
            entities = self.nlp_processor.extract_entities(content, sport)
            
            # Calculate relevance based on entities and keywords
            relevance = self._calculate_relevance(content, entities, sport)
            if relevance < 0.3:
                return None
            
            # Calculate confidence based on user credibility and content
            confidence = self._calculate_confidence(user, content, tweet)
            
            # Analyze sentiment
            sentiment = self.nlp_processor.analyze_sentiment(content)
            
            # Create signal
            signal = SocialSignal(
                id=f"twitter_{tweet.id}",
                platform="twitter",
                content=content,
                author=f"@{user.username}",
                timestamp=tweet.created_at,
                sport=sport,
                signal_type=signal_type,
                confidence=confidence,
                relevance=relevance,
                entities=entities,
                sentiment=sentiment,
                metadata={
                    'user_id': user.id,
                    'user_verified': getattr(user, 'verified', False),
                    'user_followers': getattr(user, 'public_metrics', {}).get('followers_count', 0),
                    'tweet_likes': getattr(tweet, 'public_metrics', {}).get('like_count', 0),
                    'tweet_retweets': getattr(tweet, 'public_metrics', {}).get('retweet_count', 0),
                    'tweet_url': f"https://twitter.com/{user.username}/status/{tweet.id}"
                }
            )
            
            return signal
            
        except Exception as e:
            logger.error(f"Error processing tweet: {e}")
            return None
    
    def _classify_signal_type(self, content: str) -> str:
        """Classify the type of signal based on content."""
        content_lower = content.lower()
        
        # Check for injury signals
        if any(keyword in content_lower for keyword in self.injury_keywords):
            return 'injury'
        
        # Check for lineup signals
        if any(keyword in content_lower for keyword in self.lineup_keywords):
            return 'lineup'
        
        # Check for news signals
        if any(keyword in content_lower for keyword in self.news_keywords):
            return 'news'
        
        # Check for sentiment signals
        sentiment_keywords = ['confident', 'worried', 'excited', 'disappointed', 'optimistic', 'pessimistic']
        if any(keyword in content_lower for keyword in sentiment_keywords):
            return 'sentiment'
        
        return 'unknown'
    
    def _calculate_relevance(self, content: str, entities: List[str], sport: str) -> float:
        """Calculate relevance score for the signal."""
        score = 0.0
        
        # Base score for having entities
        if entities:
            score += 0.4
        
        # Bonus for multiple entities
        if len(entities) > 1:
            score += 0.2
        
        # Sport-specific keywords
        sport_keywords = {
            'soccer': ['football', 'soccer', 'premier', 'league', 'match', 'game', 'goal'],
            'tennis': ['tennis', 'ATP', 'WTA', 'tournament', 'match', 'set', 'game'],
            'greyhound': ['greyhound', 'racing', 'track', 'race', 'dog']
        }
        
        content_lower = content.lower()
        sport_words = sport_keywords.get(sport, [])
        sport_mentions = sum(1 for word in sport_words if word in content_lower)
        
        if sport_mentions > 0:
            score += min(0.3, sport_mentions * 0.1)
        
        # Penalty for generic content
        generic_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for']
        word_count = len(content.split())
        generic_ratio = sum(1 for word in content.lower().split() if word in generic_words) / max(1, word_count)
        
        if generic_ratio > 0.5:
            score *= 0.7
        
        return min(1.0, score)
    
    def _calculate_confidence(self, user, content: str, tweet) -> float:
        """Calculate confidence score for the signal."""
        score = 0.3  # Base score
        
        # User credibility factors
        if getattr(user, 'verified', False):
            score += 0.3
        
        followers = getattr(user, 'public_metrics', {}).get('followers_count', 0)
        if followers > 10000:
            score += 0.2
        elif followers > 1000:
            score += 0.1
        
        # Content factors
        if any(word in content.lower() for word in ['confirmed', 'official', 'breaking']):
            score += 0.2
        
        # Engagement factors
        metrics = getattr(tweet, 'public_metrics', {})
        likes = metrics.get('like_count', 0)
        retweets = metrics.get('retweet_count', 0)
        
        if likes > 100 or retweets > 50:
            score += 0.1
        
        # Length and detail bonus
        if len(content) > 100:
            score += 0.1
        
        return min(1.0, score)
