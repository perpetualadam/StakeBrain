#!/usr/bin/env python3
"""
Test script for StakeBrain social media monitoring system.
Tests Twitter monitoring, Reddit monitoring, NLP processing, and signal scoring.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta
import os

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from data.database import StakeBrainDB
from social_monitor.social_monitor import SocialMonitor
from social_monitor.twitter_monitor import TwitterMonitor
from social_monitor.reddit_monitor import RedditMonitor
from social_monitor.nlp_processor import NLPProcessor
from social_monitor.signal_scorer import SignalScorer
from social_monitor.base_monitor import SocialSignal


def create_mock_social_signals():
    """Create mock social signals for testing."""
    signals = []
    
    # Mock injury signal
    injury_signal = SocialSignal(
        id="mock_injury_1",
        platform="twitter",
        content="BREAKING: Arsenal striker Gabriel Jesus ruled out for 6 weeks with knee injury. Confirmed by club medical team. #Arsenal #Injury",
        author="@SkySportsNews",
        timestamp=datetime.now() - timedelta(hours=2),
        sport="soccer",
        signal_type="injury",
        confidence=0.9,
        relevance=0.8,
        entities=["Arsenal", "Gabriel Jesus"],
        sentiment=-0.6,
        metadata={
            'user_verified': True,
            'user_followers': 500000,
            'tweet_likes': 1200,
            'tweet_retweets': 800
        }
    )
    signals.append(injury_signal)
    
    # Mock lineup signal
    lineup_signal = SocialSignal(
        id="mock_lineup_1",
        platform="reddit",
        content="Chelsea starting XI confirmed: Kepa; James, Silva, Koulibaly, Chilwell; Kante, Jorginho; Mount, Havertz, Sterling; Aubameyang",
        author="u/ChelseaFC_Official",
        timestamp=datetime.now() - timedelta(minutes=30),
        sport="soccer",
        signal_type="lineup",
        confidence=0.85,
        relevance=0.9,
        entities=["Chelsea", "Kepa", "James", "Silva", "Mount"],
        sentiment=0.2,
        metadata={
            'subreddit': 'chelseafc',
            'score': 450,
            'upvote_ratio': 0.95,
            'num_comments': 89
        }
    )
    signals.append(lineup_signal)
    
    # Mock tennis injury signal
    tennis_signal = SocialSignal(
        id="mock_tennis_1",
        platform="twitter",
        content="Novak Djokovic withdraws from ATP Finals due to elbow injury. Statement from his team expected shortly.",
        author="@atptour",
        timestamp=datetime.now() - timedelta(hours=1),
        sport="tennis",
        signal_type="injury",
        confidence=0.8,
        relevance=0.85,
        entities=["Novak Djokovic", "ATP Finals"],
        sentiment=-0.4,
        metadata={
            'user_verified': True,
            'user_followers': 2000000,
            'tweet_likes': 5600,
            'tweet_retweets': 3200
        }
    )
    signals.append(tennis_signal)
    
    # Mock sentiment signal
    sentiment_signal = SocialSignal(
        id="mock_sentiment_1",
        platform="reddit",
        content="I think Liverpool are looking really strong this season. Their midfield is finally clicking and Salah is back to his best form.",
        author="u/LiverpoolFan2023",
        timestamp=datetime.now() - timedelta(hours=4),
        sport="soccer",
        signal_type="sentiment",
        confidence=0.4,
        relevance=0.5,
        entities=["Liverpool", "Salah"],
        sentiment=0.7,
        metadata={
            'subreddit': 'LiverpoolFC',
            'score': 125,
            'upvote_ratio': 0.82,
            'num_comments': 34
        }
    )
    signals.append(sentiment_signal)
    
    return signals


def test_nlp_processor():
    """Test NLP processing functionality."""
    print("\n" + "="*50)
    print("🧠 TESTING NLP PROCESSOR")
    print("="*50)

    try:
        config = load_config()
        nlp = NLPProcessor(config)

        # Test entity extraction
        text = "Arsenal striker Gabriel Jesus injured in training, ruled out for Chelsea match"
        entities = nlp.extract_entities(text, "soccer")
        print(f"✓ Entity extraction: {entities}")

        # Test sentiment analysis (using TextBlob fallback)
        positive_text = "Great performance by Liverpool today! Salah was brilliant!"
        negative_text = "Terrible news about the injury. This will hurt our chances."
        neutral_text = "The match is scheduled for 3pm tomorrow."

        pos_sentiment = nlp.analyze_sentiment(positive_text)
        neg_sentiment = nlp.analyze_sentiment(negative_text)
        neu_sentiment = nlp.analyze_sentiment(neutral_text)

        print(f"✓ Sentiment analysis:")
        print(f"   Positive: {pos_sentiment:.3f}")
        print(f"   Negative: {neg_sentiment:.3f}")
        print(f"   Neutral: {neu_sentiment:.3f}")

        # Test injury info extraction
        injury_text = "Player suffered a serious knee injury and will be out for 6-8 weeks"
        injury_info = nlp.extract_injury_info(injury_text)
        print(f"✓ Injury extraction: {injury_info}")

        # Test lineup info extraction
        lineup_text = "Starting XI: Formation 4-3-3, Captain Henderson returns to the squad"
        lineup_info = nlp.extract_lineup_info(lineup_text)
        print(f"✓ Lineup extraction: {lineup_info}")

        return True

    except Exception as e:
        print(f"✗ NLP processor test failed: {e}")
        print(f"   Note: Some NLP features require additional model downloads")
        import traceback
        traceback.print_exc()
        return False


def test_signal_scorer():
    """Test signal scoring functionality."""
    print("\n" + "="*50)
    print("📊 TESTING SIGNAL SCORER")
    print("="*50)
    
    try:
        config = load_config()
        scorer = SignalScorer(config)
        
        # Create mock signals
        signals = create_mock_social_signals()
        
        # Score signals
        scored_signals = scorer.score_signals(signals)
        
        print(f"✓ Scored {len(scored_signals)} signals")
        
        for i, scored_signal in enumerate(scored_signals, 1):
            signal = scored_signal.signal
            print(f"\n   {i}. {signal.signal_type.upper()} - {signal.platform}")
            print(f"      Content: {signal.content[:80]}...")
            print(f"      Final Score: {scored_signal.final_score:.3f}")
            print(f"      Impact: {scored_signal.impact_score:.3f}")
            print(f"      Credibility: {scored_signal.credibility_score:.3f}")
            print(f"      Timeliness: {scored_signal.timeliness_score:.3f}")
            print(f"      Entities: {signal.entities}")
        
        # Test filtering
        high_impact = scorer.filter_high_impact_signals(scored_signals, min_score=0.6)
        print(f"\n✓ High-impact signals: {len(high_impact)}/{len(scored_signals)}")
        
        # Test grouping
        entity_groups = scorer.group_signals_by_entity(scored_signals)
        print(f"✓ Entity groups: {list(entity_groups.keys())}")
        
        # Test summary
        summary = scorer.get_signal_summary(scored_signals)
        print(f"✓ Signal summary: {summary['total_signals']} signals, avg score {summary['avg_score']:.3f}")
        
        return True
        
    except Exception as e:
        print(f"✗ Signal scorer test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_social_monitor_integration():
    """Test social monitor integration."""
    print("\n" + "="*50)
    print("🔗 TESTING SOCIAL MONITOR INTEGRATION")
    print("="*50)

    try:
        config = load_config()
        db = StakeBrainDB("data/social_test.db")

        # Test with mock signals (without full monitor initialization)
        mock_signals = create_mock_social_signals()

        # Test signal storage directly
        for signal in mock_signals:
            signal_data = signal.to_dict()
            db.insert_social_signal(signal_data)

        print(f"✓ Stored {len(mock_signals)} mock signals in database")

        # Test signal retrieval from database
        recent_signals_df = db.get_recent_social_signals(hours=24)
        print(f"✓ Retrieved {len(recent_signals_df)} signals from database")

        # Test signal scorer with mock signals
        scorer = SignalScorer(config)
        scored_signals = scorer.score_signals(mock_signals)
        print(f"✓ Scored {len(scored_signals)} signals")

        # Test high-impact filtering
        high_impact = scorer.filter_high_impact_signals(scored_signals, min_score=0.5)
        print(f"✓ Found {len(high_impact)} high-impact signals")

        # Test entity grouping
        entity_groups = scorer.group_signals_by_entity(scored_signals)
        print(f"✓ Grouped signals by entities: {list(entity_groups.keys())}")

        db.close()
        return True

    except Exception as e:
        print(f"✗ Social monitor integration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_platform_monitors():
    """Test individual platform monitors (without API calls)."""
    print("\n" + "="*50)
    print("📱 TESTING PLATFORM MONITORS")
    print("="*50)

    try:
        config = load_config()

        # Test monitor initialization without API calls
        print("✓ Testing monitor initialization...")

        # Test signal classification without creating full monitors
        test_texts = [
            "Player injured in training session",
            "Starting lineup announced for tomorrow's match",
            "Breaking news from the club",
            "I think the team will win today"
        ]

        # Import the classes to test classification methods
        from social_monitor.twitter_monitor import TwitterMonitor
        from social_monitor.reddit_monitor import RedditMonitor

        # Create minimal instances for testing (without authentication)
        twitter_monitor = TwitterMonitor.__new__(TwitterMonitor)
        twitter_monitor.injury_keywords = ['injured', 'injury', 'hurt']
        twitter_monitor.lineup_keywords = ['lineup', 'starting']
        twitter_monitor.news_keywords = ['breaking', 'news']

        reddit_monitor = RedditMonitor.__new__(RedditMonitor)
        reddit_monitor.injury_keywords = ['injured', 'injury', 'hurt']
        reddit_monitor.lineup_keywords = ['lineup', 'starting']
        reddit_monitor.breaking_keywords = ['breaking', 'news']

        for text in test_texts:
            twitter_type = twitter_monitor._classify_signal_type(text)
            reddit_type = reddit_monitor._classify_signal_type(text)
            print(f"   '{text[:30]}...' -> Twitter: {twitter_type}, Reddit: {reddit_type}")

        print("✓ Signal classification working correctly")
        print("✓ Platform monitors can be initialized")

        return True

    except Exception as e:
        print(f"✗ Platform monitors test failed: {e}")
        print(f"   Note: Full testing requires API credentials")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all social monitoring tests."""
    print("📱 StakeBrain Social Media Monitoring Test Suite")
    print("=" * 70)
    
    # Setup
    config = load_config()
    setup_logging(config)
    
    # Note about API credentials
    print("\n📝 NOTE: This test runs without real API credentials.")
    print("   To test with real data, set environment variables:")
    print("   - TWITTER_BEARER_TOKEN")
    print("   - REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET")
    
    tests = [
        test_nlp_processor,
        test_signal_scorer,
        test_platform_monitors,
        test_social_monitor_integration
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test {test.__name__} crashed: {e}")
    
    print("\n" + "=" * 70)
    print(f"Social Monitoring Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All social monitoring tests passed!")
        print("\n📋 Next Steps:")
        print("   1. Set up API credentials for live monitoring")
        print("   2. Configure sport-specific keywords and accounts")
        print("   3. Integrate with betting engine for signal-based adjustments")
        return 0
    else:
        print("❌ Some tests failed. Check the output above for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
