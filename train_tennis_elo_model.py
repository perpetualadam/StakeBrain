#!/usr/bin/env python3
"""
Train proper Tennis Elo Model on real historical data.
Implements chronological training with dynamic Elo updates.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
from datetime import datetime, timedelta
from typing import Dict, Tuple, List
import math

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class TennisEloTrainer:
    """Professional Tennis Elo Rating System with chronological training."""
    
    def __init__(self, k_factor: float = 32, initial_rating: float = 1500):
        """
        Initialize Elo trainer.
        
        Args:
            k_factor: Elo K-factor (higher = more volatile ratings)
            initial_rating: Starting rating for new players
        """
        self.k_factor = k_factor
        self.initial_rating = initial_rating
        self.player_ratings = {}  # player_name -> current_rating
        self.rating_history = {}  # player_name -> [(date, rating), ...]
        self.match_predictions = []  # Store predictions for validation
        
    def get_player_rating(self, player_name: str) -> float:
        """Get current rating for player, initialize if new."""
        if player_name not in self.player_ratings:
            self.player_ratings[player_name] = self.initial_rating
            self.rating_history[player_name] = []
        return self.player_ratings[player_name]
    
    def calculate_expected_score(self, rating_a: float, rating_b: float) -> float:
        """Calculate expected score for player A vs player B."""
        rating_diff = rating_b - rating_a
        expected = 1 / (1 + 10 ** (rating_diff / 400))
        return expected
    
    def update_ratings(self, winner: str, loser: str, match_date: str) -> Tuple[float, float]:
        """
        Update Elo ratings after a match.
        
        Args:
            winner: Name of winning player
            loser: Name of losing player
            match_date: Date of match (for history tracking)
            
        Returns:
            Tuple of (winner_new_rating, loser_new_rating)
        """
        winner_rating = self.get_player_rating(winner)
        loser_rating = self.get_player_rating(loser)
        
        # Calculate expected scores
        winner_expected = self.calculate_expected_score(winner_rating, loser_rating)
        loser_expected = 1 - winner_expected
        
        # Actual scores (winner gets 1, loser gets 0)
        winner_actual = 1.0
        loser_actual = 0.0
        
        # Update ratings
        winner_new = winner_rating + self.k_factor * (winner_actual - winner_expected)
        loser_new = loser_rating + self.k_factor * (loser_actual - loser_expected)
        
        # Store updated ratings
        self.player_ratings[winner] = winner_new
        self.player_ratings[loser] = loser_new
        
        # Store rating history
        self.rating_history[winner].append((match_date, winner_new))
        self.rating_history[loser].append((match_date, loser_new))
        
        return winner_new, loser_new
    
    def predict_match(self, player1: str, player2: str) -> Tuple[float, float]:
        """
        Predict match outcome probabilities.
        
        Args:
            player1: Name of first player
            player2: Name of second player
            
        Returns:
            Tuple of (player1_win_prob, player2_win_prob)
        """
        rating1 = self.get_player_rating(player1)
        rating2 = self.get_player_rating(player2)
        
        player1_prob = self.calculate_expected_score(rating1, rating2)
        player2_prob = 1 - player1_prob
        
        return player1_prob, player2_prob
    
    def train_on_historical_data(self, matches_df: pd.DataFrame) -> Dict:
        """
        Train Elo model on historical matches chronologically.
        
        Args:
            matches_df: DataFrame with columns: date, player1_name, player2_name, winner_name
            
        Returns:
            Training statistics and validation metrics
        """
        print("🧠 Training Tennis Elo Model")
        print("=" * 40)
        
        # Sort matches chronologically
        matches_df = matches_df.sort_values('date').reset_index(drop=True)
        
        print(f"📊 Training on {len(matches_df)} matches")
        print(f"📅 Date range: {matches_df['date'].min()} to {matches_df['date'].max()}")
        
        # Training statistics
        correct_predictions = 0
        total_predictions = 0
        log_loss_sum = 0.0
        
        # Process matches chronologically
        for idx, match in matches_df.iterrows():
            player1 = match['player1_name']
            player2 = match['player2_name']
            winner = match['winner_name']
            match_date = match['date']
            
            # Make prediction before updating ratings
            p1_prob, p2_prob = self.predict_match(player1, player2)
            
            # Store prediction for validation
            actual_winner = 1 if winner == player1 else 0
            predicted_winner = 1 if p1_prob > 0.5 else 0
            
            # Update statistics
            if actual_winner == predicted_winner:
                correct_predictions += 1
            total_predictions += 1
            
            # Calculate log loss
            predicted_prob = p1_prob if actual_winner == 1 else p2_prob
            predicted_prob = max(min(predicted_prob, 0.999), 0.001)  # Clip to avoid log(0)
            log_loss_sum += -math.log(predicted_prob)
            
            # Store prediction
            self.match_predictions.append({
                'date': match_date,
                'player1': player1,
                'player2': player2,
                'winner': winner,
                'p1_prob': p1_prob,
                'p2_prob': p2_prob,
                'correct': actual_winner == predicted_winner
            })
            
            # Update ratings based on actual result
            if winner == player1:
                self.update_ratings(player1, player2, match_date)
            else:
                self.update_ratings(player2, player1, match_date)
            
            # Progress update
            if (idx + 1) % 1000 == 0:
                accuracy = correct_predictions / total_predictions
                print(f"   Processed {idx + 1:,} matches | Accuracy: {accuracy:.1%}")
        
        # Final statistics
        final_accuracy = correct_predictions / total_predictions
        avg_log_loss = log_loss_sum / total_predictions
        
        print(f"\n✅ Training Complete!")
        print(f"   📊 Matches processed: {total_predictions:,}")
        print(f"   🎯 Prediction accuracy: {final_accuracy:.1%}")
        print(f"   📉 Average log loss: {avg_log_loss:.4f}")
        print(f"   👥 Players rated: {len(self.player_ratings):,}")
        
        # Get top players
        top_players = sorted(self.player_ratings.items(), key=lambda x: x[1], reverse=True)[:10]
        print(f"\n🏆 Top 10 Players by Elo Rating:")
        for i, (player, rating) in enumerate(top_players, 1):
            print(f"   {i:2d}. {player}: {rating:.0f}")
        
        return {
            'total_matches': total_predictions,
            'accuracy': final_accuracy,
            'log_loss': avg_log_loss,
            'num_players': len(self.player_ratings),
            'top_players': top_players[:10],
            'k_factor': self.k_factor,
            'initial_rating': self.initial_rating
        }
    
    def save_model(self, filepath: str):
        """Save trained model to disk."""
        model_data = {
            'player_ratings': self.player_ratings,
            'rating_history': self.rating_history,
            'match_predictions': self.match_predictions,
            'k_factor': self.k_factor,
            'initial_rating': self.initial_rating,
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
        
        trainer = cls(
            k_factor=model_data['k_factor'],
            initial_rating=model_data['initial_rating']
        )
        trainer.player_ratings = model_data['player_ratings']
        trainer.rating_history = model_data['rating_history']
        trainer.match_predictions = model_data['match_predictions']
        
        return trainer

def load_tennis_matches() -> pd.DataFrame:
    """Load tennis matches from database."""
    print("📥 Loading tennis matches from database...")

    db = StakeBrainDB("data/stakebrain_production.db")

    # Get all tennis matches with results
    query = """
        SELECT
            f.start_time as date,
            f.player1_name,
            f.player2_name,
            f.status,
            f.metadata
        FROM fixtures f
        JOIN sports s ON f.sport_id = s.id
        WHERE s.name = 'tennis'
        AND f.status = 'FINISHED'
        AND f.metadata IS NOT NULL
        ORDER BY f.start_time
    """

    matches_df = pd.read_sql_query(query, db.connection)
    db.close()

    # Extract winner from metadata
    import json
    winners = []
    valid_matches = []

    for idx, row in matches_df.iterrows():
        try:
            metadata = json.loads(row['metadata'])
            winner = metadata.get('winner')
            if winner and winner in [row['player1_name'], row['player2_name']]:
                winners.append(winner)
                valid_matches.append(idx)
            else:
                # Skip matches without clear winner info
                continue
        except:
            # Skip matches with invalid metadata
            continue

    # Filter to valid matches only
    matches_df = matches_df.iloc[valid_matches].copy()
    matches_df['winner_name'] = winners

    print(f"   ✅ Loaded {len(matches_df)} tennis matches with results")
    print(f"   📅 Date range: {matches_df['date'].min()} to {matches_df['date'].max()}")
    print(f"   👥 Unique players: {len(set(matches_df['player1_name']) | set(matches_df['player2_name']))}")

    return matches_df

def main():
    """Train Tennis Elo model on real historical data."""
    print("🎾 Tennis Elo Model Training")
    print("=" * 50)
    
    # Load historical tennis matches
    matches_df = load_tennis_matches()
    
    if len(matches_df) == 0:
        print("❌ No tennis matches found in database")
        return
    
    # Create and train model
    trainer = TennisEloTrainer(k_factor=32, initial_rating=1500)
    
    # Train on historical data
    training_stats = trainer.train_on_historical_data(matches_df)
    
    # Save trained model
    model_path = "models/tennis/elo_model.pkl"
    Path(model_path).parent.mkdir(parents=True, exist_ok=True)
    trainer.save_model(model_path)
    
    # Validation on recent matches
    print(f"\n🔍 Model Validation")
    print("=" * 40)
    
    recent_matches = matches_df.tail(500)  # Last 500 matches for validation
    correct = sum(1 for pred in trainer.match_predictions[-500:] if pred['correct'])
    validation_accuracy = correct / len(recent_matches)
    
    print(f"📊 Recent 500 matches accuracy: {validation_accuracy:.1%}")
    print(f"🎯 Model ready for live predictions!")
    
    print(f"\n📋 Training Summary:")
    print(f"   • Model type: Tennis Elo Rating System")
    print(f"   • Training data: {training_stats['total_matches']:,} matches")
    print(f"   • Overall accuracy: {training_stats['accuracy']:.1%}")
    print(f"   • Players rated: {training_stats['num_players']:,}")
    print(f"   • K-factor: {training_stats['k_factor']}")
    print(f"   • Model saved: models/tennis/elo_model.pkl")
    
    return training_stats

if __name__ == "__main__":
    main()
