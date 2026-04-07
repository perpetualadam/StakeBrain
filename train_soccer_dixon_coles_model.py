#!/usr/bin/env python3
"""
Train proper Soccer Dixon-Coles Model on real historical data.
Implements full Dixon-Coles Poisson model with parameter optimization.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
from datetime import datetime, timedelta
from typing import Dict, Tuple, List
import math
from scipy.optimize import minimize
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class DixonColesTrainer:
    """Professional Dixon-Coles Model with parameter optimization."""
    
    def __init__(self, home_advantage: float = 0.3, rho: float = 0.0):
        """
        Initialize Dixon-Coles trainer.
        
        Args:
            home_advantage: Home advantage parameter
            rho: Dixon-Coles correlation parameter
        """
        self.home_advantage = home_advantage
        self.rho = rho
        self.team_attack = {}  # team -> attack strength
        self.team_defense = {}  # team -> defense strength
        self.match_predictions = []  # Store predictions for validation
        self.league_avg_goals = 1.4  # Average goals per team per match
        
    def get_team_strength(self, team: str) -> Tuple[float, float]:
        """Get attack and defense strength for team."""
        if team not in self.team_attack:
            self.team_attack[team] = 1.0  # Neutral attack
            self.team_defense[team] = 1.0  # Neutral defense
        return self.team_attack[team], self.team_defense[team]
    
    def poisson_prob(self, k: int, lam: float) -> float:
        """Calculate Poisson probability."""
        if lam <= 0:
            return 0.0
        return (lam ** k) * math.exp(-lam) / math.factorial(k)
    
    def dixon_coles_adjustment(self, home_goals: int, away_goals: int, 
                              home_expected: float, away_expected: float) -> float:
        """Apply Dixon-Coles adjustment for low-scoring games."""
        if home_goals == 0 and away_goals == 0:
            return 1 - self.home_advantage * self.rho
        elif home_goals == 0 and away_goals == 1:
            return 1 + self.home_advantage * self.rho
        elif home_goals == 1 and away_goals == 0:
            return 1 + self.rho
        elif home_goals == 1 and away_goals == 1:
            return 1 - self.rho
        else:
            return 1.0
    
    def calculate_match_probabilities(self, home_team: str, away_team: str) -> Tuple[float, float, float]:
        """
        Calculate match probabilities using Dixon-Coles model.
        
        Returns:
            Tuple of (home_win_prob, draw_prob, away_win_prob)
        """
        home_attack, home_defense = self.get_team_strength(home_team)
        away_attack, away_defense = self.get_team_strength(away_team)
        
        # Expected goals
        home_expected = home_attack * away_defense * self.league_avg_goals * (1 + self.home_advantage)
        away_expected = away_attack * home_defense * self.league_avg_goals
        
        # Calculate probabilities for different scorelines
        home_win_prob = 0.0
        draw_prob = 0.0
        away_win_prob = 0.0
        
        # Consider scorelines up to 5-5
        for home_goals in range(6):
            for away_goals in range(6):
                # Basic Poisson probability
                prob = self.poisson_prob(home_goals, home_expected) * self.poisson_prob(away_goals, away_expected)
                
                # Apply Dixon-Coles adjustment
                adjustment = self.dixon_coles_adjustment(home_goals, away_goals, home_expected, away_expected)
                prob *= adjustment
                
                # Accumulate match result probabilities
                if home_goals > away_goals:
                    home_win_prob += prob
                elif home_goals == away_goals:
                    draw_prob += prob
                else:
                    away_win_prob += prob
        
        # Normalize probabilities
        total = home_win_prob + draw_prob + away_win_prob
        if total > 0:
            home_win_prob /= total
            draw_prob /= total
            away_win_prob /= total
        
        return home_win_prob, draw_prob, away_win_prob
    
    def log_likelihood(self, params: np.ndarray, matches_df: pd.DataFrame) -> float:
        """Calculate log-likelihood for parameter optimization."""
        # Extract parameters
        n_teams = len(set(matches_df['home_team']) | set(matches_df['away_team']))
        
        # Attack strengths (first n_teams-1 parameters)
        attack_params = params[:n_teams-1]
        # Defense strengths (next n_teams-1 parameters)  
        defense_params = params[n_teams-1:2*(n_teams-1)]
        # Home advantage
        home_adv = params[-2]
        # Rho parameter
        rho = params[-1]
        
        # Set team strengths (last team is reference with strength 1.0)
        teams = sorted(set(matches_df['home_team']) | set(matches_df['away_team']))
        for i, team in enumerate(teams[:-1]):
            self.team_attack[team] = math.exp(attack_params[i])
            self.team_defense[team] = math.exp(defense_params[i])
        
        # Reference team
        self.team_attack[teams[-1]] = 1.0
        self.team_defense[teams[-1]] = 1.0
        
        self.home_advantage = home_adv
        self.rho = rho
        
        # Calculate log-likelihood
        log_likelihood = 0.0
        
        for _, match in matches_df.iterrows():
            home_team = match['home_team']
            away_team = match['away_team']
            home_goals = match['home_goals']
            away_goals = match['away_goals']
            
            home_attack, home_defense = self.get_team_strength(home_team)
            away_attack, away_defense = self.get_team_strength(away_team)
            
            # Expected goals
            home_expected = home_attack * away_defense * self.league_avg_goals * (1 + self.home_advantage)
            away_expected = away_attack * home_defense * self.league_avg_goals
            
            # Poisson probabilities
            home_prob = self.poisson_prob(home_goals, home_expected)
            away_prob = self.poisson_prob(away_goals, away_expected)
            
            # Dixon-Coles adjustment
            adjustment = self.dixon_coles_adjustment(home_goals, away_goals, home_expected, away_expected)
            
            # Match probability
            match_prob = home_prob * away_prob * adjustment
            
            if match_prob > 0:
                log_likelihood += math.log(match_prob)
            else:
                log_likelihood -= 10  # Penalty for impossible outcomes
        
        return -log_likelihood  # Return negative for minimization
    
    def train_on_historical_data(self, matches_df: pd.DataFrame) -> Dict:
        """
        Train Dixon-Coles model on historical matches.
        
        Args:
            matches_df: DataFrame with columns: date, home_team, away_team, home_goals, away_goals
            
        Returns:
            Training statistics and validation metrics
        """
        print("⚽ Training Soccer Dixon-Coles Model")
        print("=" * 40)
        
        # Sort matches chronologically
        matches_df = matches_df.sort_values('date').reset_index(drop=True)
        
        print(f"📊 Training on {len(matches_df)} matches")
        print(f"📅 Date range: {matches_df['date'].min()} to {matches_df['date'].max()}")
        print(f"🏟️ Teams: {len(set(matches_df['home_team']) | set(matches_df['away_team']))}")
        
        # Prepare for optimization
        teams = sorted(set(matches_df['home_team']) | set(matches_df['away_team']))
        n_teams = len(teams)
        
        # Initial parameters: attack strengths, defense strengths, home advantage, rho
        initial_params = np.concatenate([
            np.zeros(n_teams - 1),  # Attack strengths (log scale)
            np.zeros(n_teams - 1),  # Defense strengths (log scale)
            [0.3],  # Home advantage
            [0.0]   # Rho parameter
        ])
        
        print("🔧 Optimizing model parameters...")
        
        # Optimize parameters
        result = minimize(
            self.log_likelihood,
            initial_params,
            args=(matches_df,),
            method='L-BFGS-B',
            options={'maxiter': 1000, 'disp': False}
        )
        
        if result.success:
            print("   ✅ Optimization successful")
        else:
            print("   ⚠️ Optimization completed with warnings")
        
        # Extract optimized parameters
        optimized_params = result.x
        attack_params = optimized_params[:n_teams-1]
        defense_params = optimized_params[n_teams-1:2*(n_teams-1)]
        self.home_advantage = optimized_params[-2]
        self.rho = optimized_params[-1]
        
        # Set final team strengths
        for i, team in enumerate(teams[:-1]):
            self.team_attack[team] = math.exp(attack_params[i])
            self.team_defense[team] = math.exp(defense_params[i])
        self.team_attack[teams[-1]] = 1.0
        self.team_defense[teams[-1]] = 1.0
        
        print(f"   📊 Home advantage: {self.home_advantage:.3f}")
        print(f"   📊 Rho parameter: {self.rho:.3f}")
        
        # Validate model on training data
        correct_predictions = 0
        total_predictions = 0
        
        for _, match in matches_df.iterrows():
            home_team = match['home_team']
            away_team = match['away_team']
            home_goals = match['home_goals']
            away_goals = match['away_goals']
            
            home_prob, draw_prob, away_prob = self.calculate_match_probabilities(home_team, away_team)
            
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
        print(f"   🏟️ Teams modeled: {len(teams)}")
        
        # Get strongest teams
        team_ratings = []
        for team in teams:
            attack, defense = self.get_team_strength(team)
            overall_strength = attack / defense  # Higher attack, lower defense = stronger
            team_ratings.append((team, overall_strength, attack, defense))
        
        team_ratings.sort(key=lambda x: x[1], reverse=True)
        
        print(f"\n🏆 Top 10 Teams by Overall Strength:")
        for i, (team, strength, attack, defense) in enumerate(team_ratings[:10], 1):
            print(f"   {i:2d}. {team}: {strength:.3f} (A:{attack:.3f}, D:{defense:.3f})")
        
        return {
            'total_matches': total_predictions,
            'accuracy': accuracy,
            'num_teams': len(teams),
            'home_advantage': self.home_advantage,
            'rho': self.rho,
            'top_teams': team_ratings[:10],
            'optimization_success': result.success
        }
    
    def save_model(self, filepath: str):
        """Save trained model to disk."""
        model_data = {
            'team_attack': self.team_attack,
            'team_defense': self.team_defense,
            'match_predictions': self.match_predictions,
            'home_advantage': self.home_advantage,
            'rho': self.rho,
            'league_avg_goals': self.league_avg_goals,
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
            home_advantage=model_data['home_advantage'],
            rho=model_data['rho']
        )
        trainer.team_attack = model_data['team_attack']
        trainer.team_defense = model_data['team_defense']
        trainer.match_predictions = model_data['match_predictions']
        trainer.league_avg_goals = model_data['league_avg_goals']
        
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

    # Extract goals from metadata for matches without direct scores
    valid_matches = []

    for idx, row in matches_df.iterrows():
        home_goals = row['home_score']
        away_goals = row['away_score']

        # If no direct scores, try to extract from metadata
        if pd.isna(home_goals) or pd.isna(away_goals):
            try:
                metadata = json.loads(row['metadata'])
                if 'home_score' in metadata and 'away_score' in metadata:
                    home_goals = int(metadata['home_score'])
                    away_goals = int(metadata['away_score'])
                elif 'FTHG' in metadata and 'FTAG' in metadata:
                    home_goals = int(metadata['FTHG'])
                    away_goals = int(metadata['FTAG'])
                elif 'home_goals' in metadata and 'away_goals' in metadata:
                    home_goals = int(metadata['home_goals'])
                    away_goals = int(metadata['away_goals'])
                else:
                    continue  # Skip if no goal data
            except:
                continue  # Skip if metadata parsing fails

        # Add valid match
        valid_matches.append({
            'date': row['date'],
            'home_team': row['home_team'],
            'away_team': row['away_team'],
            'home_goals': int(home_goals),
            'away_goals': int(away_goals)
        })

    matches_df = pd.DataFrame(valid_matches)

    print(f"   ✅ Loaded {len(matches_df)} soccer matches with results")
    if len(matches_df) > 0:
        print(f"   📅 Date range: {matches_df['date'].min()} to {matches_df['date'].max()}")
        print(f"   🏟️ Unique teams: {len(set(matches_df['home_team']) | set(matches_df['away_team']))}")
        print(f"   ⚽ Average goals per match: {(matches_df['home_goals'] + matches_df['away_goals']).mean():.2f}")

    return matches_df

def main():
    """Train Soccer Dixon-Coles model on real historical data."""
    print("⚽ Soccer Dixon-Coles Model Training")
    print("=" * 50)

    # Load historical soccer matches
    matches_df = load_soccer_matches()

    if len(matches_df) == 0:
        print("❌ No soccer matches found in database")
        return

    # Create and train model
    trainer = DixonColesTrainer()

    # Train on historical data
    training_stats = trainer.train_on_historical_data(matches_df)

    # Save trained model
    model_path = "models/soccer/dixon_coles_model.pkl"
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
    print(f"   • Model type: Dixon-Coles Poisson Model")
    print(f"   • Training data: {training_stats['total_matches']:,} matches")
    print(f"   • Overall accuracy: {training_stats['accuracy']:.1%}")
    print(f"   • Teams modeled: {training_stats['num_teams']}")
    print(f"   • Home advantage: {training_stats['home_advantage']:.3f}")
    print(f"   • Rho parameter: {training_stats['rho']:.3f}")
    print(f"   • Model saved: models/soccer/dixon_coles_model.pkl")

    return training_stats

if __name__ == "__main__":
    main()
