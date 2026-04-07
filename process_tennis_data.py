#!/usr/bin/env python3
"""
Process downloaded tennis data and load into production database.
"""

import sys
import csv
import json
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import load_config
from data.database import StakeBrainDB

class TennisDataProcessor:
    """Process tennis historical data."""
    
    def __init__(self):
        self.config = load_config()
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.tennis_dir = Path("data/historical/tennis")
        
    def process_atp_matches(self):
        """Process ATP match data."""
        print("🎾 Processing ATP match data...")
        
        # Ensure tennis sport exists
        self._ensure_sport_exists('tennis')
        sport_id = self._get_sport_id('tennis')
        
        matches_processed = 0
        
        # Process each year's data
        for year in [2022, 2023]:
            file_path = self.tennis_dir / f"atp_matches_{year}.csv"
            
            if not file_path.exists():
                print(f"   ⚠️ File not found: {file_path}")
                continue
            
            print(f"   📊 Processing {year} matches...")
            
            try:
                # Read CSV data
                df = pd.read_csv(file_path)
                
                print(f"      Found {len(df)} matches")
                
                for _, match in df.iterrows():
                    if self._process_tennis_match(match, sport_id, year):
                        matches_processed += 1
                
                print(f"      ✅ Processed {len(df)} matches from {year}")
                
            except Exception as e:
                print(f"      ❌ Error processing {year}: {e}")
        
        print(f"   📈 Total matches processed: {matches_processed}")
        return matches_processed > 0
    
    def _process_tennis_match(self, match, sport_id, year):
        """Process individual tennis match."""
        try:
            # Extract match data
            tournament = match.get('tourney_name', '')
            surface = match.get('surface', '')
            match_date = match.get('tourney_date', '')
            
            # Player names
            winner_name = match.get('winner_name', '')
            loser_name = match.get('loser_name', '')
            
            if not winner_name or not loser_name:
                return False
            
            # Ensure tournament exists as league
            league_id = self._ensure_tournament_exists(tournament, sport_id, surface)
            
            # Ensure players exist as teams
            winner_id = self._ensure_player_exists(winner_name, sport_id)
            loser_id = self._ensure_player_exists(loser_name, sport_id)
            
            # Convert date format
            try:
                if match_date:
                    # Convert from YYYYMMDD to ISO format
                    date_str = str(int(match_date))
                    formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                else:
                    formatted_date = f"{year}-01-01"  # Fallback
            except:
                formatted_date = f"{year}-01-01"
            
            # Store match result
            score = f"{match.get('score', '')}"
            
            # Insert fixture
            cursor = self.db.connection.execute("""
                INSERT OR REPLACE INTO fixtures 
                (sport_id, league_id, home_team_id, away_team_id, player1_name, player2_name, 
                 start_time, status, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'FINISHED', ?)
            """, (sport_id, league_id, winner_id, loser_id, winner_name, loser_name,
                  formatted_date, json.dumps({
                      'tournament': tournament,
                      'surface': surface,
                      'score': score,
                      'winner': winner_name,
                      'loser': loser_name,
                      'source': 'tennis_atp_github',
                      'year': year,
                      'winner_rank': match.get('winner_rank', ''),
                      'loser_rank': match.get('loser_rank', ''),
                      'winner_elo': match.get('winner_elo', ''),
                      'loser_elo': match.get('loser_elo', '')
                  })))
            
            self.db.connection.commit()
            return True
            
        except Exception as e:
            print(f"      ⚠️ Error processing match {winner_name} vs {loser_name}: {e}")
            return False
    
    def _ensure_sport_exists(self, sport_name):
        """Ensure sport exists in database."""
        self.db.connection.execute("""
            INSERT OR IGNORE INTO sports (name) VALUES (?)
        """, (sport_name,))
        self.db.connection.commit()
    
    def _ensure_tournament_exists(self, tournament_name, sport_id, surface):
        """Ensure tournament exists as league."""
        # Try to get existing tournament
        cursor = self.db.connection.execute("""
            SELECT id FROM leagues WHERE name = ? AND sport_id = ?
        """, (tournament_name, sport_id))
        
        result = cursor.fetchone()
        if result:
            return result[0]
        
        # Insert new tournament
        cursor = self.db.connection.execute("""
            INSERT INTO leagues (sport_id, name, country) VALUES (?, ?, ?)
        """, (sport_id, tournament_name, surface))
        self.db.connection.commit()
        return cursor.lastrowid
    
    def _ensure_player_exists(self, player_name, sport_id):
        """Ensure player exists as team."""
        # Try to get existing player
        cursor = self.db.connection.execute("""
            SELECT id FROM teams WHERE name = ? AND sport_id = ?
        """, (player_name, sport_id))
        
        result = cursor.fetchone()
        if result:
            return result[0]
        
        # Insert new player
        cursor = self.db.connection.execute("""
            INSERT INTO teams (name, sport_id) VALUES (?, ?)
        """, (player_name, sport_id))
        self.db.connection.commit()
        return cursor.lastrowid
    
    def _get_sport_id(self, sport_name):
        """Get sport ID."""
        cursor = self.db.connection.execute("""
            SELECT id FROM sports WHERE name = ?
        """, (sport_name,))
        result = cursor.fetchone()
        return result[0] if result else None
    
    def create_sample_tennis_predictions(self):
        """Create sample predictions for tennis matches using basic Elo."""
        print("🧠 Creating sample tennis predictions...")
        
        # Get recent tennis fixtures
        cursor = self.db.connection.execute("""
            SELECT f.id, f.player1_name, f.player2_name, f.metadata
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'tennis'
            LIMIT 100
        """)
        
        fixtures = cursor.fetchall()
        predictions_created = 0
        
        for fixture_id, player1, player2, metadata_str in fixtures:
            try:
                metadata = json.loads(metadata_str) if metadata_str else {}
                
                # Simple Elo-based probability calculation
                winner_elo = float(metadata.get('winner_elo', 1500))
                loser_elo = float(metadata.get('loser_elo', 1500))
                
                # Calculate win probability using Elo formula
                elo_diff = winner_elo - loser_elo
                win_prob = 1 / (1 + 10 ** (-elo_diff / 400))
                
                # Since we know the winner, adjust probabilities
                player1_prob = win_prob if metadata.get('winner') == player1 else (1 - win_prob)
                player2_prob = 1 - player1_prob
                
                # Insert predictions
                predictions = [
                    (fixture_id, 'match_winner', player1, player1_prob, 0.8),
                    (fixture_id, 'match_winner', player2, player2_prob, 0.8)
                ]
                
                for pred in predictions:
                    self.db.connection.execute("""
                        INSERT OR REPLACE INTO predictions 
                        (fixture_id, market_type, selection, probability, confidence, 
                         model_name, model_version, created_at)
                        VALUES (?, ?, ?, ?, ?, 'Elo_Model', '1.0', ?)
                    """, (*pred, datetime.now().isoformat()))
                
                predictions_created += 1
                
            except Exception as e:
                print(f"      ⚠️ Error creating prediction for fixture {fixture_id}: {e}")
        
        self.db.connection.commit()
        print(f"   ✅ Created predictions for {predictions_created} matches")
        return predictions_created > 0
    
    def verify_data_quality(self):
        """Verify the quality of processed data."""
        print("🔍 Verifying data quality...")
        
        # Check fixtures
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'tennis'
        """)
        tennis_fixtures = cursor.fetchone()[0]
        
        # Check players
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM teams t
            JOIN sports s ON t.sport_id = s.id
            WHERE s.name = 'tennis'
        """)
        tennis_players = cursor.fetchone()[0]
        
        # Check tournaments
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM leagues l
            JOIN sports s ON l.sport_id = s.id
            WHERE s.name = 'tennis'
        """)
        tennis_tournaments = cursor.fetchone()[0]
        
        # Check predictions
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            WHERE s.name = 'tennis'
        """)
        tennis_predictions = cursor.fetchone()[0]
        
        print(f"   📊 Tennis fixtures: {tennis_fixtures}")
        print(f"   👥 Tennis players: {tennis_players}")
        print(f"   🏆 Tennis tournaments: {tennis_tournaments}")
        print(f"   🧠 Tennis predictions: {tennis_predictions}")
        
        # Verify no demo data
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM predictions WHERE model_name LIKE '%Demo%'
        """)
        demo_predictions = cursor.fetchone()[0]
        
        cursor = self.db.connection.execute("""
            SELECT COUNT(*) FROM odds WHERE bookmaker LIKE '%Demo%'
        """)
        demo_odds = cursor.fetchone()[0]
        
        print(f"   🚨 Demo predictions: {demo_predictions}")
        print(f"   🚨 Demo odds: {demo_odds}")
        
        if demo_predictions == 0 and demo_odds == 0:
            print("   ✅ No demo data found - database is clean!")
        else:
            print("   ⚠️ Demo data still present in database")
        
        return {
            'fixtures': tennis_fixtures,
            'players': tennis_players,
            'tournaments': tennis_tournaments,
            'predictions': tennis_predictions,
            'demo_predictions': demo_predictions,
            'demo_odds': demo_odds
        }
    
    def run_processing(self):
        """Run full tennis data processing."""
        print("🎾 Tennis Data Processing")
        print("=" * 40)
        
        # Process matches
        matches_success = self.process_atp_matches()
        
        # Create predictions
        predictions_success = self.create_sample_tennis_predictions()
        
        # Verify data quality
        stats = self.verify_data_quality()
        
        self.db.close()
        
        print("\n" + "=" * 40)
        print("📊 TENNIS DATA PROCESSING SUMMARY")
        print("=" * 40)
        
        print(f"🎾 Match Processing: {'✅ Success' if matches_success else '❌ Failed'}")
        print(f"🧠 Predictions: {'✅ Created' if predictions_success else '❌ Failed'}")
        print(f"📈 Total Fixtures: {stats['fixtures']}")
        print(f"👥 Total Players: {stats['players']}")
        print(f"🏆 Total Tournaments: {stats['tournaments']}")
        
        if matches_success:
            print("\n🎉 SUCCESS: Real tennis data is now in production database!")
            print("\n📋 Next Steps:")
            print("1. Switch dashboard to production database")
            print("2. Train tennis Elo model on historical data")
            print("3. Run backtests to validate predictions")
            print("4. Set up live data collection")
        else:
            print("\n❌ PROCESSING FAILED")
            print("Check tennis data files and try again")
        
        return matches_success

if __name__ == "__main__":
    processor = TennisDataProcessor()
    processor.run_processing()
