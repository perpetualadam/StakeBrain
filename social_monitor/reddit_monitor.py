"""
Reddit Social Media Monitor
Monitors Reddit for sentiment analysis and breaking news.
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import praw
import time

from .base_monitor import BaseSocialMonitor, SocialSignal
from .nlp_processor import NLPProcessor

logger = logging.getLogger(__name__)


class RedditMonitor(BaseSocialMonitor):
    """Reddit monitoring for sports betting intelligence."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.reddit = None
        self.nlp_processor = NLPProcessor(config)
        
        # Reddit API credentials
        self.client_id = os.getenv('REDDIT_CLIENT_ID')
        self.client_secret = os.getenv('REDDIT_CLIENT_SECRET')
        self.user_agent = os.getenv('REDDIT_USER_AGENT', 'StakeBrain:1.0 (by /u/stakebrain)')
        
        # Monitoring settings
        self.max_posts_per_subreddit = self.platform_config.get('max_posts_per_subreddit', 50)
        self.min_score = self.platform_config.get('min_score', 10)
        self.min_comments = self.platform_config.get('min_comments', 5)
        
        # Sport-specific subreddits
        self.sport_subreddits = {
            'soccer': [
                'soccer', 'football', 'PremierLeague', 'reddevils', 'Gunners',
                'chelseafc', 'LiverpoolFC', 'MCFC', 'coys', 'hammers',
                'realmadrid', 'Barca', 'BayernMunich', 'Juve', 'ACMilan'
            ],
            'tennis': [
                'tennis', 'ATP_Tour', 'WTA', 'Wimbledon', 'USOpen',
                'FrenchOpen', 'AustralianOpen'
            ],
            'greyhound': [
                'greyhoundracing', 'gambling', 'sportsbook'
            ]
        }
        
        # Signal keywords
        self.breaking_keywords = [
            'breaking', 'just announced', 'confirmed', 'official',
            'update', 'news', 'report', 'sources say'
        ]
        
        self.injury_keywords = [
            'injured', 'injury', 'hurt', 'out', 'sidelined',
            'surgery', 'hospital', 'scan', 'fitness'
        ]
        
        self.lineup_keywords = [
            'lineup', 'starting xi', 'team news', 'squad',
            'formation', 'bench', 'captain'
        ]
    
    @property
    def platform_name(self) -> str:
        return "reddit"
    
    def authenticate(self) -> bool:
        """Authenticate with Reddit API."""
        try:
            if not self.client_id or not self.client_secret:
                logger.error("Reddit API credentials not found in environment variables")
                return False
            
            self.reddit = praw.Reddit(
                client_id=self.client_id,
                client_secret=self.client_secret,
                user_agent=self.user_agent
            )
            
            # Test authentication
            self.reddit.user.me()
            logger.info("Reddit authentication successful")
            return True
            
        except Exception as e:
            logger.error(f"Reddit authentication error: {e}")
            return False
    
    def search_keywords(self, keywords: List[str], sport: str, limit: int = 100) -> List[SocialSignal]:
        """Search Reddit for posts containing specific keywords."""
        if not self.reddit:
            return []
        
        signals = []
        subreddits = self.sport_subreddits.get(sport, [])
        
        try:
            for subreddit_name in subreddits:
                try:
                    subreddit = self.reddit.subreddit(subreddit_name)
                    
                    # Search for keywords in the subreddit
                    for keyword in keywords:
                        self.wait_for_rate_limit()
                        
                        # Search recent posts
                        search_results = subreddit.search(
                            keyword,
                            sort='new',
                            time_filter='day',
                            limit=min(limit // len(keywords), 25)
                        )
                        
                        self.record_request()
                        
                        for post in search_results:
                            signal = self._process_post(post, sport, 'search')
                            if signal:
                                signals.append(signal)
                
                except Exception as e:
                    logger.warning(f"Error searching subreddit {subreddit_name}: {e}")
                    continue
            
            logger.info(f"Reddit search found {len(signals)} signals for {sport}")
            
        except Exception as e:
            logger.error(f"Reddit search error: {e}")
        
        return signals
    
    def monitor_accounts(self, accounts: List[str], sport: str, limit: int = 100) -> List[SocialSignal]:
        """Monitor specific subreddits for new posts."""
        if not self.reddit:
            return []
        
        signals = []
        
        try:
            # Treat accounts as subreddit names for Reddit
            subreddits = accounts if accounts else self.sport_subreddits.get(sport, [])
            
            for subreddit_name in subreddits:
                try:
                    subreddit = self.reddit.subreddit(subreddit_name)
                    
                    self.wait_for_rate_limit()
                    
                    # Get new posts
                    new_posts = subreddit.new(limit=min(limit, self.max_posts_per_subreddit))
                    
                    self.record_request()
                    
                    for post in new_posts:
                        # Only process recent posts (last 24 hours)
                        post_time = datetime.fromtimestamp(post.created_utc)
                        if post_time < datetime.now() - timedelta(hours=24):
                            continue
                        
                        signal = self._process_post(post, sport, 'monitor')
                        if signal:
                            signals.append(signal)
                
                except Exception as e:
                    logger.warning(f"Error monitoring subreddit {subreddit_name}: {e}")
                    continue
            
            logger.info(f"Reddit monitoring found {len(signals)} signals for {sport}")
            
        except Exception as e:
            logger.error(f"Reddit monitoring error: {e}")
        
        return signals
    
    def _process_post(self, post, sport: str, source: str) -> Optional[SocialSignal]:
        """Process a Reddit post and extract signal information."""
        try:
            # Combine title and selftext for analysis
            content = post.title
            if hasattr(post, 'selftext') and post.selftext:
                content += f" {post.selftext}"
            
            # Filter by score and comments
            if post.score < self.min_score or post.num_comments < self.min_comments:
                return None
            
            # Determine signal type
            signal_type = self._classify_signal_type(content)
            if signal_type == 'unknown':
                return None
            
            # Extract entities
            entities = self.nlp_processor.extract_entities(content, sport)
            
            # Calculate relevance
            relevance = self._calculate_relevance(content, entities, sport, post)
            if relevance < 0.3:
                return None
            
            # Calculate confidence
            confidence = self._calculate_confidence(post, content)
            
            # Analyze sentiment
            sentiment = self.nlp_processor.analyze_sentiment(content)
            
            # Create signal
            signal = SocialSignal(
                id=f"reddit_{post.id}",
                platform="reddit",
                content=content[:500],  # Limit content length
                author=f"u/{post.author.name if post.author else 'deleted'}",
                timestamp=datetime.fromtimestamp(post.created_utc),
                sport=sport,
                signal_type=signal_type,
                confidence=confidence,
                relevance=relevance,
                entities=entities,
                sentiment=sentiment,
                metadata={
                    'subreddit': post.subreddit.display_name,
                    'score': post.score,
                    'upvote_ratio': post.upvote_ratio,
                    'num_comments': post.num_comments,
                    'post_url': f"https://reddit.com{post.permalink}",
                    'source': source,
                    'flair': post.link_flair_text if hasattr(post, 'link_flair_text') else None
                }
            )
            
            return signal
            
        except Exception as e:
            logger.error(f"Error processing Reddit post: {e}")
            return None
    
    def _classify_signal_type(self, content: str) -> str:
        """Classify the type of signal based on content."""
        content_lower = content.lower()
        
        # Check for breaking news
        if any(keyword in content_lower for keyword in self.breaking_keywords):
            return 'news'
        
        # Check for injury signals
        if any(keyword in content_lower for keyword in self.injury_keywords):
            return 'injury'
        
        # Check for lineup signals
        if any(keyword in content_lower for keyword in self.lineup_keywords):
            return 'lineup'
        
        # Check for sentiment/discussion
        sentiment_indicators = [
            'think', 'believe', 'opinion', 'feel', 'predict',
            'confident', 'worried', 'excited', 'disappointed'
        ]
        if any(keyword in content_lower for keyword in sentiment_indicators):
            return 'sentiment'
        
        return 'unknown'
    
    def _calculate_relevance(self, content: str, entities: List[str], sport: str, post) -> float:
        """Calculate relevance score for the signal."""
        score = 0.0
        
        # Base score for having entities
        if entities:
            score += 0.4
        
        # Bonus for multiple entities
        if len(entities) > 1:
            score += 0.2
        
        # Sport-specific subreddit bonus
        subreddit_name = post.subreddit.display_name.lower()
        sport_subreddits = [s.lower() for s in self.sport_subreddits.get(sport, [])]
        
        if subreddit_name in sport_subreddits:
            score += 0.3
        
        # Engagement bonus
        if post.score > 100:
            score += 0.1
        if post.num_comments > 50:
            score += 0.1
        
        # Upvote ratio bonus
        if hasattr(post, 'upvote_ratio') and post.upvote_ratio > 0.8:
            score += 0.1
        
        # Flair bonus for official content
        if hasattr(post, 'link_flair_text') and post.link_flair_text:
            flair = post.link_flair_text.lower()
            if any(word in flair for word in ['official', 'news', 'breaking', 'confirmed']):
                score += 0.2
        
        return min(1.0, score)
    
    def _calculate_confidence(self, post, content: str) -> float:
        """Calculate confidence score for the signal."""
        score = 0.3  # Base score
        
        # Author credibility (if available)
        if post.author:
            try:
                # Check if author has high karma (indicates credibility)
                if hasattr(post.author, 'comment_karma') and post.author.comment_karma > 10000:
                    score += 0.2
                elif hasattr(post.author, 'comment_karma') and post.author.comment_karma > 1000:
                    score += 0.1
            except:
                pass  # Author data might not be accessible
        
        # Content quality indicators
        if any(word in content.lower() for word in ['source', 'confirmed', 'official']):
            score += 0.2
        
        # Post engagement
        if post.score > 500:
            score += 0.2
        elif post.score > 100:
            score += 0.1
        
        if post.num_comments > 100:
            score += 0.1
        
        # Upvote ratio indicates community agreement
        if hasattr(post, 'upvote_ratio'):
            if post.upvote_ratio > 0.9:
                score += 0.2
            elif post.upvote_ratio > 0.8:
                score += 0.1
        
        # Length and detail bonus
        if len(content) > 200:
            score += 0.1
        
        return min(1.0, score)
    
    def get_subreddit_sentiment(self, sport: str, hours: int = 24) -> Dict[str, float]:
        """Get overall sentiment for sport-specific subreddits."""
        if not self.reddit:
            return {}
        
        sentiment_data = {}
        subreddits = self.sport_subreddits.get(sport, [])
        
        for subreddit_name in subreddits:
            try:
                subreddit = self.reddit.subreddit(subreddit_name)
                
                self.wait_for_rate_limit()
                posts = list(subreddit.hot(limit=25))
                self.record_request()
                
                sentiments = []
                for post in posts:
                    content = post.title
                    if hasattr(post, 'selftext') and post.selftext:
                        content += f" {post.selftext}"
                    
                    sentiment = self.nlp_processor.analyze_sentiment(content)
                    sentiments.append(sentiment)
                
                if sentiments:
                    avg_sentiment = sum(sentiments) / len(sentiments)
                    sentiment_data[subreddit_name] = avg_sentiment
                
            except Exception as e:
                logger.warning(f"Error getting sentiment for r/{subreddit_name}: {e}")
                continue
        
        return sentiment_data
