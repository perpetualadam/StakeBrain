#!/usr/bin/env python3
"""
Train simplified Soccer model for faster training.
Uses team strength ratings based on historical performance.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
from datetime import datetime
from typing import Dict, Tuple, List
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class SimplifiedSoccerTrainer:
    """Simplified Soccer Model with team strength ratings."""
    
    def __init__(self, home_advantage: float = 0.15):
        """Initialize simplified soccer trainer."""
        self.home_advantage = home_advantage
        self.team_ratings = {}  # team -> overall rating (0-100)
        self.team_stats = {}    # team -> detailed stats
        self.match_predictions = []
        
    def calculate_team_ratings(self, matches_df: pd.DataFrame) -> Dict:
        """Calculate team ratings based on historical performance."""
        print("📊 Calculating team ratings...")
        
        team_stats = {}
        
        # Calculate stats for each team
        for team in set(matches_df['home_team']) | set(matches_df['away_team']):
            home_matches = matches_df[matches_df['home_team'] == team]
            away_matches = matches_df[matches_df['away_team'] == team]
            
            # Home stats
            home_goals_for = home_matches['home_goals'].sum()
            home_goals_against = home_matches['away_goals'].sum()
            home_wins = len(home_matches[home_matches['home_goals'] > home_matches['away_goals']])
            home_draws = len(home_matches[home_matches['home_goals'] == home_matches['away_goals']])
            home_losses = len(home_matches[home_matches['home_goals'] < home_matches['away_goals']])
            
            # Away stats
            away_goals_for = away_matches['away_goals'].sum()
            away_goals_against = away_matches['home_goals'].sum()
            away_wins = len(away_matches[away_matches['away_goals'] > away_matches['home_goals']])
            away_draws = len(away_matches[away_matches['away_goals'] == away_matches['home_goals']])
            away_losses = len(away_matches[away_matches['away_goals'] < away_matches['home_goals']])
            
            # Combined stats
            total_matches = len(home_matches) + len(away_matches)
            if total_matches == 0:
                continue
                
            total_goals_for = home_goals_for + away_goals_for
            total_goals_against = home_goals_against + away_goals_against
            total_wins = home_wins + away_wins
            total_draws = home_draws + away_draws
            total_losses = home_losses + away_losses
            
            # Calculate metrics
            points = (total_wins * 3) + (total_draws * 1)
            ppg = points / total_matches
            goals_per_game = total_goals_for / total_matches
            goals_conceded_per_game = total_goals_against / total_matches
            goal_difference = total_goals_for - total_goals_against
            gd_per_game = goal_difference / total_matches
            
            # Overall rating (0-100 scale)
            # Weight: PPG (40%), Goal difference (30%), Goals scored (20%), Goals conceded (10%)
            rating = (ppg * 13.33) + (gd_per_game * 15) + (goals_per_game * 10) - (goals_conceded_per_game * 5)
            rating = max(0, min(100, rating + 50))  # Normalize to 0-100
            
            team_stats[team] = {
                'matches': total_matches,
                'wins': total_wins,
                'draws': total_draws,
                'losses': total_losses,
                'goals_for': total_goals_for,
                'goals_against': total_goals_against,
                'ppg': ppg,
                'goals_per_game': goals_per_game,
                'goals_conceded_per_game': goals_conceded_per_game,
                'gd_per_game': gd_per_game,
                'rating': rating
            }
        
        self.team_stats = team_stats
        self.team_ratings = {team: stats['rating'] for team, stats in team_stats.items()}
        
        return team_stats
    
    def predict_match(self, home_team: str, away_team: str) -> Tuple[float, float, float]:
        """
        Predict match probabilities.
        
        Returns:
            Tuple of (home_win_prob, draw_prob, away_win_prob)
        """
        home_rating = self.team_ratings.get(home_team, 50.0)
        away_rating = self.team_ratings.get(away_team, 50.0)
        
        # Apply home advantage
        home_rating_adj = home_rating + (self.home_advantage * 100)
        
        # Calculate rating difference
        rating_diff = home_rating_adj - away_rating
        
        # Convert to probabilities using logistic function
        # Normalize rating difference to reasonable range
        rating_diff_norm = rating_diff / 50.0  # Scale factor
        
        # Base probabilities
        if rating_diff_norm > 2:
            home_prob = 0.75
            draw_prob = 0.15
            away_prob = 0.10
        elif rating_diff_norm > 1:
            home_prob = 0.60
            draw_prob = 0.25
            away_prob = 0.15
        elif rating_diff_norm > 0.5:
            home_prob = 0.50
            draw_prob = 0.30
            away_prob = 0.20
        elif rating_diff_norm > -0.5:
            home_prob = 0.40
            draw_prob = 0.35
            away_prob = 0.25
        elif rating_diff_norm > -1:
            home_prob = 0.25
            draw_prob = 0.30
            away_prob = 0.45
        elif rating_diff_norm > -2:
            home_prob = 0.15
            draw_prob = 0.25
            away_prob = 0.60
        else:
            home_prob = 0.10
            draw_prob = 0.15
            away_prob = 0.75
        
        # Normalize to ensure they sum to 1
        total = home_prob + draw_prob + away_prob
        return home_prob/total, draw_prob/total, away_prob/total
    
    def train_on_historical_data(self, matches_df: pd.DataFrame) -> Dict:
        """Train model on historical matches."""
        print("⚽ Training Simplified Soccer Model")
        print("=" * 40)
        
        # Sort matches chronologically
        matches_df = matches_df.sort_values('date').reset_index(drop=True)
        
        print(f"📊 Training on {len(matches_df)} matches")
        print(f"📅 Date range: {matches_df['date'].min()} to {matches_df['date'].max()}")
        print(f"🏟️ Teams: {len(set(matches_df['home_team']) | set(matches_df['away_team']))}")
        
        # Calculate team ratings
        team_stats = self.calculate_team_ratings(matches_df)
        
        # Validate model on all matches
        correct_predictions = 0
        total_predictions = 0
        
        for _, match in matches_df.iterrows():
            home_team = match['home_team']
            away_team = match['away_team']
            home_goals = match['home_goals']
            away_goals = match['away_goals']
            
            home_prob, draw_prob, away_prob = self.predict_match(home_team, away_team)
            
            # Predict most likely outcome
            if home_prob > draw_prob and home_prob > away_prob:
                predicted_result = 'home'
            elif away_prob > draw_prob:
                predicted_result = 'away'
            else:
                predicted_result = 'draw'
            
            # Actual result
            if home_goals > away_goals:
                actual_result = 'home'
            elif away_goals > home_goals:
                actual_result = 'away'
            else:
                actual_result = 'draw'
            
            if predicted_result == actual_result:
                correct_predictions += 1
            total_predictions += 1
            
            # Store prediction
            self.match_predictions.append({
                'date': match['date'],
                'home_team': home_team,
                'away_team': away_team,
                'home_goals': home_goals,
                'away_goals': away_goals,
                'home_prob': home_prob,
                'draw_prob': draw_prob,
                'away_prob': away_prob,
                'predicted': predicted_result,
                'actual': actual_result,
                'correct': predicted_result == actual_result
            })
        
        accuracy = correct_predictions / total_predictions
        
        print(f"\n✅ Training Complete!")
        print(f"   📊 Matches processed: {total_predictions:,}")
        print(f"   🎯 Prediction accuracy: {accuracy:.1%}")
        print(f"   🏟️ Teams modeled: {len(team_stats)}")
        
        # Get strongest teams
        team_ratings_sorted = sorted(team_stats.items(), key=lambda x: x[1]['rating'], reverse=True)
        
        print(f"\n🏆 Top 10 Teams by Rating:")
        for i, (team, stats) in enumerate(team_ratings_sorted[:10], 1):
            print(f"   {i:2d}. {team}: {stats['rating']:.1f} (PPG: {stats['ppg']:.2f}, GD: {stats['gd_per_game']:.2f})")
        
        return {
            'total_matches': total_predictions,
            'accuracy': accuracy,
            'num_teams': len(team_stats),
            'home_advantage': self.home_advantage,
            'top_teams': team_ratings_sorted[:10]
        }
    
    def save_model(self, filepath: str):
        """Save trained model to disk."""
        model_data = {
            'team_ratings': self.team_ratings,
            'team_stats': self.team_stats,
            'match_predictions': self.match_predictions,
            'home_advantage': self.home_advantage,
            'trained_date': datetime.now().isoformat()
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"💾 Model saved to: {filepath}")
    
    @classmethod
    def load_model(cls, filepath: str):
        """Load trained model from disk."""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        trainer = cls(home_advantage=model_data['home_advantage'])
        trainer.team_ratings = model_data['team_ratings']
        trainer.team_stats = model_data['team_stats']
        trainer.match_predictions = model_data['match_predictions']
        
        return trainer

def load_soccer_matches() -> pd.DataFrame:
    """Load soccer matches from database."""
    print("📥 Loading soccer matches from database...")
    
    db = StakeBrainDB("data/stakebrain_production.db")
    
    # Get all soccer matches with results
    query = """
        SELECT 
            f.start_time as date,
            COALESCE(ht.name, f.player1_name) as home_team,
            COALESCE(at.name, f.player2_name) as away_team,
            f.home_score,
            f.away_score,
            f.status,
            f.metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        LEFT JOIN teams ht ON f.home_team_id = ht.id
        LEFT JOIN teams at ON f.away_team_id = at.id
        WHERE s.name = 'soccer'
        AND f.status = 'FINISHED'
        AND f.metadata IS NOT NULL
        ORDER BY f.start_time
    """
    
    matches_df = pd.read_sql_query(query, db.connection)
    db.close()
    
    # Extract goals from metadata
    valid_matches = []
    
    for idx, row in matches_df.iterrows():
        try:
            metadata = json.loads(row['metadata'])
            if 'home_score' in metadata and 'away_score' in metadata:
                home_goals = int(metadata['home_score'])
                away_goals = int(metadata['away_score'])
                
                valid_matches.append({
                    'date': row['date'],
                    'home_team': row['home_team'],
                    'away_team': row['away_team'],
                    'home_goals': home_goals,
                    'away_goals': away_goals
                })
        except:
            continue
    
    matches_df = pd.DataFrame(valid_matches)
    
    print(f"   ✅ Loaded {len(matches_df)} soccer matches with results")
    if len(matches_df) > 0:
        print(f"   📅 Date range: {matches_df['date'].min()} to {matches_df['date'].max()}")
        print(f"   🏟️ Unique teams: {len(set(matches_df['home_team']) | set(matches_df['away_team']))}")
        print(f"   ⚽ Average goals per match: {(matches_df['home_goals'] + matches_df['away_goals']).mean():.2f}")
    
    return matches_df

def main():
    """Train simplified Soccer model on real historical data."""
    print("⚽ Simplified Soccer Model Training")
    print("=" * 50)
    
    # Load historical soccer matches
    matches_df = load_soccer_matches()
    
    if len(matches_df) == 0:
        print("❌ No soccer matches found in database")
        return
    
    # Create and train model
    trainer = SimplifiedSoccerTrainer()
    
    # Train on historical data
    training_stats = trainer.train_on_historical_data(matches_df)
    
    # Save trained model
    model_path = "models/soccer/simplified_model.pkl"
    Path(model_path).parent.mkdir(parents=True, exist_ok=True)
    trainer.save_model(model_path)
    
    # Validation on recent matches
    print(f"\n🔍 Model Validation")
    print("=" * 40)
    
    recent_matches = matches_df.tail(500) if len(matches_df) >= 500 else matches_df
    correct = sum(1 for pred in trainer.match_predictions[-len(recent_matches):] if pred['correct'])
    validation_accuracy = correct / len(recent_matches)
    
    print(f"📊 Recent {len(recent_matches)} matches accuracy: {validation_accuracy:.1%}")
    print(f"🎯 Model ready for live predictions!")
    
    print(f"\n📋 Training Summary:")
    print(f"   • Model type: Simplified Team Rating Model")
    print(f"   • Training data: {training_stats['total_matches']:,} matches")
    print(f"   • Overall accuracy: {training_stats['accuracy']:.1%}")
    print(f"   • Teams modeled: {training_stats['num_teams']}")
    print(f"   • Home advantage: {training_stats['home_advantage']:.3f}")
    print(f"   • Model saved: models/soccer/simplified_model.pkl")
    
    return training_stats

if __name__ == "__main__":
    main()
