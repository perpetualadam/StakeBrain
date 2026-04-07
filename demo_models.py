#!/usr/bin/env python3
"""
StakeBrain Models Demo
Demonstrates the predictive models working with the betting engine to find value bets.
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from data.database import StakeBrainDB
from models.soccer.ensemble import SoccerEnsemble
from models.tennis.ensemble import TennisEnsemble
from models.greyhound.ensemble import GreyhoundEnsemble
from engine.value_detector import ValueDetector
from engine.stake_calculator import StakeCalculator
from engine.risk_manager import RiskManager


def create_sample_data_and_train_models(db: StakeBrainDB):
    """Create sample data and train all models."""
    print("🏗️  Creating sample data and training models...")
    
    # Create sports
    soccer_id = db.insert_sport("soccer")
    tennis_id = db.insert_sport("tennis")
    greyhound_id = db.insert_sport("greyhound")
    
    # Create leagues
    premier_league_id = db.insert_league(soccer_id, "Premier League", "England")
    atp_id = db.insert_league(tennis_id, "ATP Tour", "International")
    greyhound_league_id = db.insert_league(greyhound_id, "UK Greyhound Racing", "UK")
    
    # Soccer data
    print("   Creating soccer data...")
    teams = ['Arsenal', 'Chelsea', 'Liverpool', 'Man City']
    team_ids = {}
    for team in teams:
        team_ids[team] = db.insert_team(team, soccer_id, premier_league_id, "England")
    
    # Create soccer training data
    soccer_training = []
    base_date = datetime.now() - timedelta(days=180)
    
    for i in range(100):
        home_team = np.random.choice(teams)
        away_team = np.random.choice([t for t in teams if t != home_team])
        
        # Simulate realistic scores
        home_goals = max(0, int(np.random.poisson(1.4)))
        away_goals = max(0, int(np.random.poisson(1.1)))
        
        match_date = base_date + timedelta(days=i*2)
        
        soccer_training.append({
            'home_team_id': team_ids[home_team],
            'away_team_id': team_ids[away_team],
            'home_goals': home_goals,
            'away_goals': away_goals,
            'match_date': match_date
        })
    
    # Tennis data
    print("   Creating tennis data...")
    players = ['Djokovic', 'Nadal', 'Federer', 'Murray']
    
    tennis_training = []
    for i in range(80):
        player1 = np.random.choice(players)
        player2 = np.random.choice([p for p in players if p != player1])
        surface = np.random.choice(['hard', 'clay', 'grass'])
        
        # Simulate winner (Djokovic slightly favored)
        if player1 == 'Djokovic' or player2 == 'Djokovic':
            winner = 'Djokovic' if np.random.random() < 0.6 else (player1 if player1 != 'Djokovic' else player2)
        else:
            winner = np.random.choice([player1, player2])
        
        match_date = base_date + timedelta(days=i*2)
        
        tennis_training.append({
            'player1_id': players.index(player1) + 1,
            'player2_id': players.index(player2) + 1,
            'winner_id': players.index(winner) + 1,
            'surface': surface,
            'match_date': match_date,
            'sets_played': np.random.choice([3, 4, 5])
        })
    
    # Greyhound data
    print("   Creating greyhound data...")
    greyhound_training = []
    for race_id in range(1, 51):
        race_date = base_date + timedelta(days=race_id)
        distance = np.random.choice([400, 500, 600])
        
        # 6 greyhounds per race
        positions = list(range(1, 7))
        np.random.shuffle(positions)
        
        for i in range(6):
            greyhound_training.append({
                'race_id': race_id,
                'greyhound_id': i + 1,
                'finishing_position': positions[i],
                'trap': i + 1,
                'distance': distance,
                'track_id': 'Track_1',
                'track_condition': 'good',
                'race_date': race_date
            })
    
    # Train models
    config = load_config()
    
    print("   Training soccer model...")
    soccer_model = SoccerEnsemble(config)
    soccer_model.train(pd.DataFrame(soccer_training))
    
    print("   Training tennis model...")
    tennis_model = TennisEnsemble(config)
    tennis_model.train(pd.DataFrame(tennis_training))
    
    print("   Training greyhound model...")
    greyhound_model = GreyhoundEnsemble(config)
    greyhound_model.train(pd.DataFrame(greyhound_training))
    
    return {
        'soccer': soccer_model,
        'tennis': tennis_model,
        'greyhound': greyhound_model
    }, {
        'soccer_teams': team_ids,
        'tennis_players': players,
        'soccer_id': soccer_id,
        'tennis_id': tennis_id,
        'greyhound_id': greyhound_id,
        'premier_league_id': premier_league_id,
        'atp_id': atp_id
    }


def create_upcoming_fixtures(db: StakeBrainDB, data_info):
    """Create upcoming fixtures for demonstration."""
    print("\n📅 Creating upcoming fixtures...")
    
    fixtures = []
    tomorrow = datetime.now() + timedelta(days=1)
    
    # Soccer fixture
    soccer_fixture = {
        'sport_id': data_info['soccer_id'],
        'league_id': data_info['premier_league_id'],
        'home_team_id': data_info['soccer_teams']['Arsenal'],
        'away_team_id': data_info['soccer_teams']['Chelsea'],
        'start_time': tomorrow + timedelta(hours=2),
        'status': 'scheduled'
    }
    soccer_fixture_id = db.insert_fixture(soccer_fixture)
    fixtures.append(('soccer', soccer_fixture_id, "Arsenal vs Chelsea"))
    
    # Tennis fixture
    tennis_fixture = {
        'sport_id': data_info['tennis_id'],
        'league_id': data_info['atp_id'],
        'player1_name': "Djokovic",
        'player2_name': "Nadal",
        'start_time': tomorrow + timedelta(hours=4),
        'status': 'scheduled'
    }
    tennis_fixture_id = db.insert_fixture(tennis_fixture)
    fixtures.append(('tennis', tennis_fixture_id, "Djokovic vs Nadal"))
    
    # Add odds for fixtures
    print("   Adding market odds...")
    
    # Soccer odds
    soccer_odds = [
        {'fixture_id': soccer_fixture_id, 'bookmaker': 'Bet365', 'market_type': '1x2', 
         'selection': 'home', 'odds': 2.20},
        {'fixture_id': soccer_fixture_id, 'bookmaker': 'Bet365', 'market_type': '1x2', 
         'selection': 'draw', 'odds': 3.30},
        {'fixture_id': soccer_fixture_id, 'bookmaker': 'Bet365', 'market_type': '1x2', 
         'selection': 'away', 'odds': 3.10}
    ]
    
    # Tennis odds
    tennis_odds = [
        {'fixture_id': tennis_fixture_id, 'bookmaker': 'Pinnacle', 'market_type': 'match_winner', 
         'selection': 'player1', 'odds': 1.75},
        {'fixture_id': tennis_fixture_id, 'bookmaker': 'Pinnacle', 'market_type': 'match_winner', 
         'selection': 'player2', 'odds': 2.05}
    ]
    
    for odds in soccer_odds + tennis_odds:
        db.insert_odds(odds)
    
    return fixtures


def analyze_value_opportunities(db: StakeBrainDB, models, fixtures, detector, calculator, risk_manager):
    """Analyze value betting opportunities using trained models."""
    print("\n" + "="*70)
    print("🔍 ANALYZING VALUE OPPORTUNITIES WITH PREDICTIVE MODELS")
    print("="*70)
    
    opportunities = []
    
    for sport, fixture_id, description in fixtures:
        print(f"\n📊 {description} ({sport})")
        
        # Get fixture details
        fixture_query = f"SELECT * FROM fixtures WHERE id = {fixture_id}"
        fixture_df = pd.read_sql_query(fixture_query, db.connection)
        fixture = fixture_df.iloc[0]
        
        # Get odds
        odds_df = db.get_latest_odds(fixture_id)
        
        # Prepare fixture data for model
        if sport == 'soccer':
            fixture_data = {
                'home_team_id': fixture['home_team_id'],
                'away_team_id': fixture['away_team_id']
            }
        elif sport == 'tennis':
            fixture_data = {
                'player1_id': 1,  # Djokovic
                'player2_id': 2,  # Nadal
                'surface': 'hard'
            }
        
        # Get model prediction
        model = models[sport]
        prediction = model.predict(fixture_data)
        
        print(f"   🤖 Model Prediction: {prediction}")
        
        # Analyze each market
        for _, odds_row in odds_df.iterrows():
            selection = odds_row['selection']
            odds = odds_row['odds']
            bookmaker = odds_row['bookmaker']
            
            # Map selection to prediction key
            if sport == 'soccer':
                pred_key = selection
            elif sport == 'tennis':
                pred_key = selection
            
            if pred_key in prediction:
                model_prob = prediction[pred_key]
                
                # Calculate edge
                edge = detector.calculate_edge(model_prob, odds)
                is_value = detector.is_value_bet(edge, model_prob, odds)
                
                print(f"   📈 {selection.upper()}: {bookmaker} @ {odds:.2f}")
                print(f"      Model Prob: {model_prob:.1%}, Implied Prob: {1/odds:.1%}")
                print(f"      Edge: {edge:.3f} ({'✅ VALUE BET' if is_value else '❌ No value'})")
                
                if is_value:
                    # Calculate stake
                    confidence = model.calculate_confidence(prediction)
                    stake = calculator.calculate_stake(edge, model_prob, odds, confidence)
                    
                    # Check risk management
                    fixture_dict = fixture.to_dict()
                    approved = risk_manager.approve_bet(fixture_dict, stake, odds)
                    
                    if approved:
                        opportunity = {
                            'sport': sport,
                            'fixture_id': fixture_id,
                            'description': description,
                            'selection': selection,
                            'odds': odds,
                            'model_probability': model_prob,
                            'edge': edge,
                            'confidence': confidence,
                            'stake': stake,
                            'potential_return': stake * odds,
                            'bookmaker': bookmaker
                        }
                        opportunities.append(opportunity)
                        
                        print(f"      💰 RECOMMENDED BET: ${stake:.2f}")
                        print(f"      Potential return: ${stake * odds:.2f}")
                        print(f"      Confidence: {confidence:.1%}")
                    else:
                        print(f"      ❌ REJECTED by risk management")
                
                print()
    
    return opportunities


def display_betting_recommendations(opportunities, risk_manager):
    """Display final betting recommendations."""
    print("\n" + "="*70)
    print("💡 BETTING RECOMMENDATIONS")
    print("="*70)
    
    if not opportunities:
        print("❌ No value betting opportunities found.")
        return
    
    total_stake = sum(opp['stake'] for opp in opportunities)
    total_potential = sum(opp['potential_return'] for opp in opportunities)
    avg_edge = sum(opp['edge'] for opp in opportunities) / len(opportunities)
    avg_confidence = sum(opp['confidence'] for opp in opportunities) / len(opportunities)
    
    print(f"🎯 Found {len(opportunities)} value betting opportunities:")
    print(f"   Total stake: ${total_stake:.2f}")
    print(f"   Total potential return: ${total_potential:.2f}")
    print(f"   Average edge: {avg_edge:.3f}")
    print(f"   Average confidence: {avg_confidence:.1%}")
    
    print(f"\n📋 Recommended Bets:")
    for i, opp in enumerate(opportunities, 1):
        print(f"\n   {i}. {opp['description']} - {opp['selection'].upper()}")
        print(f"      🏢 Bookmaker: {opp['bookmaker']}")
        print(f"      📊 Odds: {opp['odds']:.2f}")
        print(f"      🎯 Model Edge: {opp['edge']:.3f}")
        print(f"      💰 Stake: ${opp['stake']:.2f}")
        print(f"      📈 Potential Profit: ${opp['potential_return'] - opp['stake']:.2f}")
        print(f"      🔒 Confidence: {opp['confidence']:.1%}")
    
    # Risk summary
    risk_summary = risk_manager.get_risk_summary()
    print(f"\n⚠️  Risk Management Summary:")
    print(f"   Daily bets: {risk_summary['daily_bet_count']}/{risk_summary['max_daily_stakes']}")
    print(f"   Total exposure: ${risk_summary['total_exposure']:.2f}")
    print(f"   Exposure percentage: {risk_summary['exposure_percentage']:.1%}")


def main():
    """Run the models demo."""
    print("🧠 StakeBrain - Predictive Models Demo")
    print("="*70)
    
    # Setup
    config = load_config()
    setup_logging(config)
    
    # Initialize components
    db = StakeBrainDB("data/models_demo.db")
    detector = ValueDetector(config)
    calculator = StakeCalculator(config)
    risk_manager = RiskManager(config)
    
    try:
        # Create data and train models
        models, data_info = create_sample_data_and_train_models(db)
        
        # Create upcoming fixtures
        fixtures = create_upcoming_fixtures(db, data_info)
        
        # Analyze opportunities
        opportunities = analyze_value_opportunities(
            db, models, fixtures, detector, calculator, risk_manager
        )
        
        # Display recommendations
        display_betting_recommendations(opportunities, risk_manager)
        
        print(f"\n✅ Models demo completed successfully!")
        print(f"📁 Demo database saved to: data/models_demo.db")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()


if __name__ == "__main__":
    main()
