#!/usr/bin/env python3
"""
Create demo data for StakeBrain dashboard testing.
"""

import sys
import logging
from pathlib import Path
from datetime import datetime, timedelta
import random

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from config.logging_config import setup_logging
from data.database import StakeBrainDB


def create_demo_fixtures_and_odds():
    """Create demo fixtures and odds data."""
    config = load_config()
    db = StakeBrainDB("data/dashboard_demo.db")
    
    # Create sports
    sports = ['soccer', 'tennis', 'greyhound']

    for sport in sports:
        db.connection.execute(
            "INSERT OR IGNORE INTO sports (name) VALUES (?)",
            (sport,)
        )
    
    # Get sport IDs
    sport_ids = {}
    for sport in sports:
        cursor = db.connection.execute("SELECT id FROM sports WHERE name = ?", (sport,))
        result = cursor.fetchone()
        if result:
            sport_ids[sport] = result[0]

    # Create leagues
    leagues = [
        {'name': 'Premier League', 'sport_id': sport_ids['soccer'], 'country': 'England'},
        {'name': 'ATP Tour', 'sport_id': sport_ids['tennis'], 'country': 'International'},
        {'name': 'Romford Dogs', 'sport_id': sport_ids['greyhound'], 'country': 'England'}
    ]

    for league in leagues:
        db.connection.execute(
            "INSERT OR IGNORE INTO leagues (name, sport_id, country) VALUES (?, ?, ?)",
            (league['name'], league['sport_id'], league['country'])
        )
    
    # Create teams
    teams = [
        # Soccer teams
        {'name': 'Manchester City', 'sport': 'soccer'},
        {'name': 'Arsenal', 'sport': 'soccer'},
        {'name': 'Liverpool', 'sport': 'soccer'},
        {'name': 'Chelsea', 'sport': 'soccer'},
        {'name': 'Manchester United', 'sport': 'soccer'},
        {'name': 'Tottenham', 'sport': 'soccer'},
        
        # Tennis players
        {'name': 'Novak Djokovic', 'sport': 'tennis'},
        {'name': 'Rafael Nadal', 'sport': 'tennis'},
        {'name': 'Carlos Alcaraz', 'sport': 'tennis'},
        {'name': 'Jannik Sinner', 'sport': 'tennis'},
        
        # Greyhounds
        {'name': 'Trap 1', 'sport': 'greyhound'},
        {'name': 'Trap 2', 'sport': 'greyhound'},
        {'name': 'Trap 3', 'sport': 'greyhound'},
        {'name': 'Trap 4', 'sport': 'greyhound'},
    ]
    
    for team in teams:
        sport_id = sport_ids[team['sport']]
        db.connection.execute(
            "INSERT OR IGNORE INTO teams (name, sport_id) VALUES (?, ?)",
            (team['name'], sport_id)
        )
    
    # Get team IDs
    team_ids = {}
    cursor = db.connection.execute("SELECT id, name FROM teams")
    for row in cursor.fetchall():
        team_ids[row[1]] = row[0]

    # Get league IDs
    league_ids = {}
    cursor = db.connection.execute("SELECT id, name FROM leagues")
    for row in cursor.fetchall():
        league_ids[row[1]] = row[0]

    # Create fixtures
    fixtures = []
    now = datetime.now()

    # Soccer fixtures
    soccer_teams = ['Manchester City', 'Arsenal', 'Liverpool', 'Chelsea', 'Manchester United', 'Tottenham']
    for i in range(5):
        home_team = random.choice(soccer_teams)
        away_team = random.choice([t for t in soccer_teams if t != home_team])
        fixture_time = now + timedelta(hours=random.randint(1, 48))

        cursor = db.connection.execute("""
            INSERT INTO fixtures (sport_id, league_id, home_team_id, away_team_id, start_time, status)
            VALUES (?, ?, ?, ?, ?, 'scheduled')
        """, (sport_ids['soccer'], league_ids['Premier League'],
              team_ids[home_team], team_ids[away_team], fixture_time))

        fixture_id = cursor.lastrowid
        fixtures.append({
            'id': fixture_id,
            'home_team': home_team,
            'away_team': away_team,
            'sport': 'soccer'
        })

    # Tennis fixtures
    tennis_players = ['Novak Djokovic', 'Rafael Nadal', 'Carlos Alcaraz', 'Jannik Sinner']
    for i in range(3):
        player1 = random.choice(tennis_players)
        player2 = random.choice([p for p in tennis_players if p != player1])
        fixture_time = now + timedelta(hours=random.randint(1, 24))

        cursor = db.connection.execute("""
            INSERT INTO fixtures (sport_id, league_id, player1_name, player2_name, start_time, status)
            VALUES (?, ?, ?, ?, ?, 'scheduled')
        """, (sport_ids['tennis'], league_ids['ATP Tour'], player1, player2, fixture_time))

        fixture_id = cursor.lastrowid
        fixtures.append({
            'id': fixture_id,
            'home_team': player1,
            'away_team': player2,
            'sport': 'tennis'
        })
    
    # Create odds and predictions for fixtures
    for fixture in fixtures:
        fixture_id = fixture['id']
        sport = fixture['sport']
        
        if sport == 'soccer':
            # Soccer odds
            home_odds = round(random.uniform(1.5, 4.0), 2)
            draw_odds = round(random.uniform(2.8, 4.5), 2)
            away_odds = round(random.uniform(1.8, 5.0), 2)
            
            odds_data = [
                (fixture_id, 'match_result', 'home', home_odds),
                (fixture_id, 'match_result', 'draw', draw_odds),
                (fixture_id, 'match_result', 'away', away_odds),
            ]
            
            for odds in odds_data:
                db.connection.execute("""
                    INSERT INTO odds (fixture_id, market_type, selection, odds, bookmaker, timestamp)
                    VALUES (?, ?, ?, ?, 'Demo Bookmaker', ?)
                """, (*odds, now.isoformat()))
            
            # Create predictions with some value bets
            home_prob = random.uniform(0.2, 0.6)
            draw_prob = random.uniform(0.15, 0.35)
            away_prob = 1.0 - home_prob - draw_prob
            
            predictions = [
                (fixture_id, 'match_result', 'home', home_prob, random.uniform(0.7, 0.9)),
                (fixture_id, 'match_result', 'draw', draw_prob, random.uniform(0.6, 0.8)),
                (fixture_id, 'match_result', 'away', away_prob, random.uniform(0.7, 0.9)),
            ]
            
            for pred in predictions:
                db.connection.execute("""
                    INSERT INTO predictions (fixture_id, market_type, selection, probability, confidence, model_name, created_at)
                    VALUES (?, ?, ?, ?, ?, 'Demo Model', ?)
                """, (*pred, now.isoformat()))
        
        elif sport == 'tennis':
            # Tennis odds
            player1_odds = round(random.uniform(1.4, 3.0), 2)
            player2_odds = round(random.uniform(1.4, 3.0), 2)
            
            odds_data = [
                (fixture_id, 'match_winner', 'home', player1_odds),
                (fixture_id, 'match_winner', 'away', player2_odds),
            ]
            
            for odds in odds_data:
                db.connection.execute("""
                    INSERT INTO odds (fixture_id, market_type, selection, odds, bookmaker, timestamp)
                    VALUES (?, ?, ?, ?, 'Demo Bookmaker', ?)
                """, (*odds, now.isoformat()))
            
            # Create predictions
            player1_prob = random.uniform(0.3, 0.7)
            player2_prob = 1.0 - player1_prob
            
            predictions = [
                (fixture_id, 'match_winner', 'home', player1_prob, random.uniform(0.7, 0.9)),
                (fixture_id, 'match_winner', 'away', player2_prob, random.uniform(0.7, 0.9)),
            ]
            
            for pred in predictions:
                db.connection.execute("""
                    INSERT INTO predictions (fixture_id, market_type, selection, probability, confidence, model_name, created_at)
                    VALUES (?, ?, ?, ?, ?, 'Demo Model', ?)
                """, (*pred, now.isoformat()))
    
    # Create some historical bets
    for i in range(20):
        fixture_id = random.choice([f['id'] for f in fixtures])
        stake = round(random.uniform(10, 50), 2)
        odds = round(random.uniform(1.5, 4.0), 2)
        potential_return = stake * odds
        edge = random.uniform(0.05, 0.25)
        model_probability = random.uniform(0.3, 0.7)
        result = random.choice(['win', 'lose', 'pending'])

        if result == 'win':
            actual_return = potential_return
            profit_loss = actual_return - stake
        elif result == 'lose':
            actual_return = 0
            profit_loss = -stake
        else:
            actual_return = None
            profit_loss = None

        bet_time = now - timedelta(days=random.randint(0, 7))

        db.connection.execute("""
            INSERT INTO bets (fixture_id, market_type, selection, stake, odds, potential_return,
                             edge, model_probability, result, actual_return, profit_loss, bet_time)
            VALUES (?, 'match_result', 'home', ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (fixture_id, stake, odds, potential_return, edge, model_probability,
              result, actual_return, profit_loss, bet_time.isoformat()))
    
    db.connection.commit()
    db.close()
    
    print("✅ Demo data created successfully!")
    print(f"   - {len(fixtures)} fixtures created")
    print(f"   - Odds and predictions generated")
    print(f"   - 20 historical bets created")


if __name__ == "__main__":
    create_demo_fixtures_and_odds()
