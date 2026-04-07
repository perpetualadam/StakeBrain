#!/usr/bin/env python3
"""
StakeBrain Demo Script
Demonstrates the core functionality of the betting system.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from data.database import StakeBrainDB
from engine.value_detector import ValueDetector
from engine.stake_calculator import StakeCalculator
from engine.risk_manager import RiskManager


def create_sample_data(db: StakeBrainDB):
    """Create sample data for demonstration."""
    print("Creating sample data...")
    
    # Create sports
    soccer_id = db.insert_sport("soccer")
    tennis_id = db.insert_sport("tennis")
    
    # Create leagues
    premier_league_id = db.insert_league(soccer_id, "Premier League", "England")
    atp_id = db.insert_league(tennis_id, "ATP Tour", "International")
    
    # Create teams
    arsenal_id = db.insert_team("Arsenal", soccer_id, premier_league_id, "England")
    chelsea_id = db.insert_team("Chelsea", soccer_id, premier_league_id, "England")
    
    # Create fixtures
    soccer_fixture = {
        'sport_id': soccer_id,
        'league_id': premier_league_id,
        'home_team_id': arsenal_id,
        'away_team_id': chelsea_id,
        'start_time': datetime.now() + timedelta(hours=2),
        'status': 'scheduled'
    }
    soccer_fixture_id = db.insert_fixture(soccer_fixture)
    
    tennis_fixture = {
        'sport_id': tennis_id,
        'league_id': atp_id,
        'player1_name': "Novak Djokovic",
        'player2_name': "Rafael Nadal",
        'start_time': datetime.now() + timedelta(hours=4),
        'status': 'scheduled'
    }
    tennis_fixture_id = db.insert_fixture(tennis_fixture)
    
    # Create odds data
    odds_data = [
        # Soccer match odds
        {
            'fixture_id': soccer_fixture_id,
            'bookmaker': 'Bet365',
            'market_type': '1x2',
            'selection': 'home',
            'odds': 2.10
        },
        {
            'fixture_id': soccer_fixture_id,
            'bookmaker': 'Bet365',
            'market_type': '1x2',
            'selection': 'draw',
            'odds': 3.40
        },
        {
            'fixture_id': soccer_fixture_id,
            'bookmaker': 'Bet365',
            'market_type': '1x2',
            'selection': 'away',
            'odds': 3.20
        },
        # Tennis match odds
        {
            'fixture_id': tennis_fixture_id,
            'bookmaker': 'Pinnacle',
            'market_type': 'match_winner',
            'selection': 'player1',
            'odds': 1.85
        },
        {
            'fixture_id': tennis_fixture_id,
            'bookmaker': 'Pinnacle',
            'market_type': 'match_winner',
            'selection': 'player2',
            'odds': 1.95
        }
    ]
    
    for odds in odds_data:
        db.insert_odds(odds)
    
    print(f"✓ Created sample data:")
    print(f"  - Soccer fixture: Arsenal vs Chelsea (ID: {soccer_fixture_id})")
    print(f"  - Tennis fixture: Djokovic vs Nadal (ID: {tennis_fixture_id})")
    print(f"  - {len(odds_data)} odds records")
    
    return soccer_fixture_id, tennis_fixture_id


def simulate_model_predictions():
    """Simulate model predictions for demo."""
    return {
        'soccer_predictions': {
            'home': 0.55,  # 55% chance Arsenal wins
            'draw': 0.25,  # 25% chance draw
            'away': 0.20   # 20% chance Chelsea wins
        },
        'tennis_predictions': {
            'player1': 0.60,  # 60% chance Djokovic wins
            'player2': 0.40   # 40% chance Nadal wins
        }
    }


def analyze_betting_opportunities(db: StakeBrainDB, detector: ValueDetector, 
                                calculator: StakeCalculator, risk_manager: RiskManager):
    """Analyze betting opportunities."""
    print("\n" + "="*60)
    print("🔍 ANALYZING BETTING OPPORTUNITIES")
    print("="*60)
    
    # Get fixtures
    fixtures = db.get_fixtures()
    predictions = simulate_model_predictions()
    
    opportunities = []
    
    for _, fixture in fixtures.iterrows():
        fixture_id = fixture['id']
        sport = fixture['sport_name']
        
        print(f"\n📊 Fixture: {fixture['home_team'] or fixture['player1_name']} vs "
              f"{fixture['away_team'] or fixture['player2_name']} ({sport})")
        
        # Get odds for this fixture
        odds_df = db.get_latest_odds(fixture_id)
        
        # Get model predictions
        if sport == 'soccer':
            model_probs = predictions['soccer_predictions']
        else:
            model_probs = predictions['tennis_predictions']
        
        print(f"   Model Predictions: {model_probs}")
        
        # Analyze each market
        for _, odds_row in odds_df.iterrows():
            selection = odds_row['selection']
            odds = odds_row['odds']
            bookmaker = odds_row['bookmaker']
            
            if selection in model_probs:
                model_prob = model_probs[selection]
                
                # Calculate edge
                edge = detector.calculate_edge(model_prob, odds)
                
                # Check if it's a value bet
                is_value = detector.is_value_bet(edge, model_prob, odds)
                
                print(f"   {selection.upper()}: {bookmaker} @ {odds:.2f}")
                print(f"     Model Prob: {model_prob:.1%}, Implied Prob: {1/odds:.1%}")
                print(f"     Edge: {edge:.3f} ({'VALUE BET' if is_value else 'No value'})")
                
                if is_value:
                    # Calculate stake
                    stake = calculator.calculate_stake(edge, model_prob, odds)
                    
                    # Check risk management
                    fixture_dict = fixture.to_dict()
                    approved = risk_manager.approve_bet(fixture_dict, stake, odds)
                    
                    if approved:
                        opportunity = {
                            'fixture_id': fixture_id,
                            'sport': sport,
                            'selection': selection,
                            'odds': odds,
                            'model_probability': model_prob,
                            'edge': edge,
                            'stake': stake,
                            'potential_return': stake * odds,
                            'bookmaker': bookmaker
                        }
                        opportunities.append(opportunity)
                        
                        print(f"     💰 RECOMMENDED BET: ${stake:.2f} stake")
                        print(f"     Potential return: ${stake * odds:.2f}")
                    else:
                        print(f"     ❌ REJECTED by risk management")
                
                print()
    
    return opportunities


def display_betting_summary(opportunities, risk_manager: RiskManager):
    """Display betting summary."""
    print("\n" + "="*60)
    print("📋 BETTING SUMMARY")
    print("="*60)
    
    if not opportunities:
        print("❌ No betting opportunities found.")
        return
    
    total_stake = sum(opp['stake'] for opp in opportunities)
    total_potential = sum(opp['potential_return'] for opp in opportunities)
    avg_edge = sum(opp['edge'] for opp in opportunities) / len(opportunities)
    
    print(f"🎯 Found {len(opportunities)} betting opportunities:")
    print(f"   Total stake: ${total_stake:.2f}")
    print(f"   Total potential return: ${total_potential:.2f}")
    print(f"   Average edge: {avg_edge:.3f}")
    
    print(f"\n📊 Individual Bets:")
    for i, opp in enumerate(opportunities, 1):
        print(f"   {i}. {opp['sport'].upper()} - {opp['selection']} @ {opp['odds']:.2f}")
        print(f"      Stake: ${opp['stake']:.2f}, Edge: {opp['edge']:.3f}")
        print(f"      Potential profit: ${opp['potential_return'] - opp['stake']:.2f}")
    
    # Risk summary
    risk_summary = risk_manager.get_risk_summary()
    print(f"\n⚠️  Risk Summary:")
    print(f"   Daily bets: {risk_summary['daily_bet_count']}/{risk_summary['max_daily_stakes']}")
    print(f"   Total exposure: ${risk_summary['total_exposure']:.2f} "
          f"({risk_summary['exposure_percentage']:.1%} of bankroll)")
    print(f"   Active positions: {risk_summary['active_positions']}")


def main():
    """Run the demo."""
    print("🧠 StakeBrain - Sports Betting Value Engine Demo")
    print("="*60)
    
    # Load configuration and setup logging
    config = load_config()
    setup_logging(config)
    
    # Initialize components
    db = StakeBrainDB("data/demo_stakebrain.db")
    detector = ValueDetector(config)
    calculator = StakeCalculator(config)
    risk_manager = RiskManager(config)
    
    try:
        # Create sample data
        soccer_fixture_id, tennis_fixture_id = create_sample_data(db)
        
        # Analyze opportunities
        opportunities = analyze_betting_opportunities(db, detector, calculator, risk_manager)
        
        # Display summary
        display_betting_summary(opportunities, risk_manager)
        
        print(f"\n✅ Demo completed successfully!")
        print(f"📁 Demo database saved to: data/demo_stakebrain.db")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()


if __name__ == "__main__":
    main()
