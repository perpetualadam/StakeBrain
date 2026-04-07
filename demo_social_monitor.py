#!/usr/bin/env python3
"""
Demo script for StakeBrain social media monitoring system.
Shows how social signals can influence betting decisions.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from data.database import StakeBrainDB
from engine.core import StakeBrainEngine
from social_monitor.base_monitor import SocialSignal
from social_monitor.signal_scorer import SignalScorer


def create_demo_social_signals():
    """Create demo social signals for different scenarios."""
    signals = []
    
    # High-impact injury signal
    injury_signal = SocialSignal(
        id="demo_injury_1",
        platform="twitter",
        content="🚨 BREAKING: Manchester City confirm Kevin De Bruyne will miss next 3 matches due to hamstring injury sustained in training. Pep Guardiola: 'It's a significant blow to our midfield creativity.' #MCFC",
        author="@ManCity",
        timestamp=datetime.now() - timedelta(minutes=15),
        sport="soccer",
        signal_type="injury",
        confidence=0.95,
        relevance=0.9,
        entities=["Manchester City", "Kevin De Bruyne", "Pep Guardiola"],
        sentiment=-0.7,
        metadata={
            'user_verified': True,
            'user_followers': 15000000,
            'tweet_likes': 8500,
            'tweet_retweets': 4200,
            'official_source': True
        }
    )
    signals.append(injury_signal)
    
    # Lineup change signal
    lineup_signal = SocialSignal(
        id="demo_lineup_1",
        platform="twitter",
        content="🔥 TEAM NEWS: Erling Haaland returns to Manchester City starting XI after missing last match. Expected formation: 4-3-3 with Haaland leading the attack. #MCFC #Haaland",
        author="@FabrizioRomano",
        timestamp=datetime.now() - timedelta(hours=2),
        sport="soccer",
        signal_type="lineup",
        confidence=0.85,
        relevance=0.8,
        entities=["Manchester City", "Erling Haaland"],
        sentiment=0.6,
        metadata={
            'user_verified': True,
            'user_followers': 18000000,
            'tweet_likes': 12000,
            'tweet_retweets': 6800,
            'reliability_score': 0.95
        }
    )
    signals.append(lineup_signal)
    
    # Weather/conditions signal
    weather_signal = SocialSignal(
        id="demo_weather_1",
        platform="reddit",
        content="Heavy rain expected at Etihad Stadium for tonight's match. Pitch conditions could favor defensive play and under 2.5 goals. Historical data shows City scores 0.8 fewer goals per game in heavy rain.",
        author="u/WeatherBetting",
        timestamp=datetime.now() - timedelta(hours=4),
        sport="soccer",
        signal_type="news",
        confidence=0.7,
        relevance=0.6,
        entities=["Manchester City", "Etihad Stadium"],
        sentiment=-0.3,
        metadata={
            'subreddit': 'soccerbetting',
            'score': 245,
            'upvote_ratio': 0.89,
            'num_comments': 67,
            'data_backed': True
        }
    )
    signals.append(weather_signal)
    
    # Sentiment signal
    sentiment_signal = SocialSignal(
        id="demo_sentiment_1",
        platform="reddit",
        content="After watching City's last 5 matches, their defense looks shaky without Stones. Opposition teams are exploiting the left side consistently. Might be worth backing goals against them.",
        author="u/TacticalAnalyst",
        timestamp=datetime.now() - timedelta(hours=6),
        sport="soccer",
        signal_type="sentiment",
        confidence=0.6,
        relevance=0.5,
        entities=["Manchester City", "Stones"],
        sentiment=-0.4,
        metadata={
            'subreddit': 'soccer',
            'score': 156,
            'upvote_ratio': 0.82,
            'num_comments': 43,
            'analysis_quality': 'high'
        }
    )
    signals.append(sentiment_signal)
    
    return signals


def demonstrate_signal_impact():
    """Demonstrate how social signals impact betting decisions."""
    print("🧠 StakeBrain Social Media Intelligence Demo")
    print("=" * 60)
    
    # Setup
    config = load_config()
    setup_logging(config)
    db = StakeBrainDB("data/demo_social.db")
    
    # Create demo signals
    signals = create_demo_social_signals()
    
    # Score signals
    scorer = SignalScorer(config)
    scored_signals = scorer.score_signals(signals)
    
    print(f"\n📊 SOCIAL SIGNAL ANALYSIS")
    print("-" * 40)
    
    for i, scored_signal in enumerate(scored_signals, 1):
        signal = scored_signal.signal
        print(f"\n{i}. {signal.signal_type.upper()} SIGNAL")
        print(f"   Platform: {signal.platform}")
        print(f"   Author: {signal.author}")
        print(f"   Content: {signal.content[:100]}...")
        print(f"   Entities: {', '.join(signal.entities)}")
        print(f"   Confidence: {signal.confidence:.1%}")
        print(f"   Sentiment: {signal.sentiment:+.2f}")
        print(f"   Final Score: {scored_signal.final_score:.3f}")
        print(f"   Components:")
        print(f"     • Impact: {scored_signal.impact_score:.3f}")
        print(f"     • Credibility: {scored_signal.credibility_score:.3f}")
        print(f"     • Timeliness: {scored_signal.timeliness_score:.3f}")
        print(f"     • Market Relevance: {scored_signal.market_relevance:.3f}")
    
    # Show how signals would affect betting
    print(f"\n🎯 BETTING IMPACT ANALYSIS")
    print("-" * 40)
    
    # Group signals by entity
    entity_groups = scorer.group_signals_by_entity(scored_signals)
    
    for entity, entity_signals in entity_groups.items():
        if entity == "Manchester City":
            print(f"\n📈 Impact on {entity} markets:")
            
            total_impact = sum(s.final_score for s in entity_signals)
            avg_sentiment = sum(s.signal.sentiment for s in entity_signals) / len(entity_signals)
            
            print(f"   • Total Signal Strength: {total_impact:.2f}")
            print(f"   • Average Sentiment: {avg_sentiment:+.2f}")
            
            # Determine market adjustments
            if total_impact > 2.0:
                print(f"   • Recommendation: SIGNIFICANT market adjustment needed")
                if avg_sentiment < -0.3:
                    print(f"     - Reduce backing odds for {entity}")
                    print(f"     - Consider opposing {entity} in key markets")
                    print(f"     - Increase under goals probability")
                elif avg_sentiment > 0.3:
                    print(f"     - Increase backing odds for {entity}")
                    print(f"     - Consider supporting {entity} in key markets")
            elif total_impact > 1.0:
                print(f"   • Recommendation: MODERATE market adjustment")
            else:
                print(f"   • Recommendation: MINIMAL market adjustment")
    
    # Show filtered high-impact signals
    high_impact = scorer.filter_high_impact_signals(scored_signals, min_score=0.8)
    
    print(f"\n🚨 HIGH-IMPACT SIGNALS ({len(high_impact)} found)")
    print("-" * 40)
    
    for signal_score in high_impact:
        signal = signal_score.signal
        print(f"• {signal.signal_type.upper()}: {signal.content[:80]}...")
        print(f"  Score: {signal_score.final_score:.3f} | Entities: {', '.join(signal.entities)}")
    
    # Store signals in database
    for signal in signals:
        signal_data = signal.to_dict()
        db.insert_social_signal(signal_data)
    
    print(f"\n💾 Stored {len(signals)} signals in database")
    
    # Show summary
    summary = scorer.get_signal_summary(scored_signals)
    print(f"\n📋 SUMMARY")
    print("-" * 40)
    print(f"Total Signals: {summary['total_signals']}")
    print(f"Average Score: {summary['avg_score']:.3f}")
    print(f"High Impact: {len(high_impact)}")
    print(f"Signal Types: {', '.join(summary['signal_types'].keys())}")
    print(f"Platforms: {', '.join(summary['platforms'].keys())}")
    
    print(f"\n🎯 NEXT STEPS")
    print("-" * 40)
    print("1. Integrate signals with betting engine")
    print("2. Adjust model probabilities based on signal strength")
    print("3. Update stake sizing for affected markets")
    print("4. Monitor signal evolution over time")
    print("5. Set up real-time monitoring with API credentials")
    
    db.close()
    return True


def main():
    """Run the social monitoring demo."""
    try:
        demonstrate_signal_impact()
        print(f"\n✅ Social monitoring demo completed successfully!")
        return 0
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
