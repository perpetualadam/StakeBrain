#!/usr/bin/env python3
"""
Enhanced Live Prediction System for StakeBrain (Task 4.4).

This system provides:
1. Real-time prediction updates during live matches
2. Dynamic confidence adjustments based on match state
3. Live prediction generation for basketball and American football
4. Integration with existing prediction models
5. Live prediction storage and retrieval
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB
from config.settings import load_config
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LivePredictionSystem:
    """Enhanced live prediction system for real-time match analysis."""
    
    def __init__(self, db_path: str = "data/stakebrain_production.db"):
        """Initialize the live prediction system."""
        self.db = StakeBrainDB(db_path)
        self.config = load_config()
        self.models = {}
        self._load_prediction_models()
        
        print("🔮 Live Prediction System initialized")
        print(f"   Loaded models: {list(self.models.keys())}")
    
    def _load_prediction_models(self):
        """Load all available prediction models."""
        try:
            # Load basketball model
            from models.basketball.ensemble import BasketballEnsemble
            import pickle
            
            basketball_model_path = Path("models/basketball/ensemble_model.pkl")
            if basketball_model_path.exists():
                with open(basketball_model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                config = {'models': {'basketball': {}}}
                basketball_model = BasketballEnsemble(config)
                basketball_model._set_model_state(model_data['model_state'])
                basketball_model.is_trained = model_data['is_trained']
                
                self.models['basketball'] = basketball_model
                logger.info("Basketball prediction model loaded")
            
            # Load American football model
            from models.american_football.ensemble import AmericanFootballEnsemble
            
            football_model_path = Path("models/american_football/ensemble_model.pkl")
            if football_model_path.exists():
                with open(football_model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                config = {'models': {'american_football': {}}}
                football_model = AmericanFootballEnsemble(config)
                football_model._set_model_state(model_data['model_state'])
                football_model.is_trained = model_data['is_trained']
                
                self.models['american_football'] = football_model
                logger.info("American football prediction model loaded")
                
        except Exception as e:
            logger.error(f"Error loading prediction models: {e}")
    
    def generate_live_predictions(self) -> Dict[str, Any]:
        """Generate live predictions for all active matches."""
        results = {
            'predictions_generated': 0,
            'predictions_updated': 0,
            'errors': [],
            'timestamp': datetime.now().isoformat()
        }
        
        print("🔮 GENERATING LIVE PREDICTIONS")
        print("=" * 50)
        
        try:
            # Get live matches for basketball and American football
            live_matches = self._get_live_matches()
            
            for match in live_matches:
                try:
                    sport_name = match['sport_name']
                    if sport_name in self.models:
                        prediction = self._generate_match_prediction(match)
                        if prediction:
                            self._store_live_prediction(match['fixture_id'], prediction)
                            results['predictions_generated'] += 1
                            
                            print(f"   🏀 {match['home_team']} vs {match['away_team']}")
                            print(f"      Home: {prediction['home']:.1%}, Away: {prediction['away']:.1%}")
                            print(f"      Confidence: {prediction['confidence']:.1%}")
                
                except Exception as e:
                    error_msg = f"Error generating prediction for match {match['fixture_id']}: {str(e)}"
                    results['errors'].append(error_msg)
                    logger.error(error_msg)
            
            self.db.connection.commit()
            
        except Exception as e:
            error_msg = f"Error in live prediction generation: {str(e)}"
            results['errors'].append(error_msg)
            logger.error(error_msg)
        
        return results
    
    def _get_live_matches(self) -> List[Dict[str, Any]]:
        """Get all live matches that need prediction updates."""
        cursor = self.db.connection.execute('''
            SELECT f.id as fixture_id, f.home_team_id, f.away_team_id, f.home_score, f.away_score,
                   f.start_time, f.status, f.metadata, s.name as sport_name,
                   ht.name as home_team, at.name as away_team
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE s.name IN ('basketball', 'american_football')
            AND f.status IN ('in_progress', 'live')
            ORDER BY f.start_time ASC
        ''')
        
        matches = []
        for row in cursor.fetchall():
            match_data = {
                'fixture_id': row[0],
                'home_team_id': row[1],
                'away_team_id': row[2],
                'home_score': row[3],
                'away_score': row[4],
                'start_time': row[5],
                'status': row[6],
                'metadata': json.loads(row[7]) if row[7] else {},
                'sport_name': row[8],
                'home_team': row[9],
                'away_team': row[10]
            }
            matches.append(match_data)
        
        return matches
    
    def _generate_match_prediction(self, match: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Generate prediction for a specific match."""
        try:
            sport_name = match['sport_name']
            model = self.models.get(sport_name)
            
            if not model or not model.is_trained:
                return None
            
            # Prepare features for prediction
            features = {
                'home_team_id': match['home_team_id'],
                'away_team_id': match['away_team_id']
            }
            
            # Generate base prediction
            base_prediction = model.predict(features)
            
            # Apply live adjustments based on current score and match state
            live_prediction = self._apply_live_adjustments(base_prediction, match)
            
            return live_prediction
            
        except Exception as e:
            logger.error(f"Error generating match prediction: {e}")
            return None
    
    def _apply_live_adjustments(self, base_prediction: Dict[str, float], match: Dict[str, Any]) -> Dict[str, Any]:
        """Apply live adjustments to base prediction based on current match state."""
        home_prob = base_prediction['home']
        away_prob = base_prediction['away']
        
        # Get current scores
        home_score = match.get('home_score', 0) or 0
        away_score = match.get('away_score', 0) or 0
        
        # Calculate score difference impact
        score_diff = home_score - away_score
        
        # Adjust probabilities based on current score
        if score_diff > 0:  # Home team leading
            adjustment = min(0.1, score_diff * 0.02)  # Max 10% adjustment
            home_prob = min(0.95, home_prob + adjustment)
            away_prob = max(0.05, away_prob - adjustment)
        elif score_diff < 0:  # Away team leading
            adjustment = min(0.1, abs(score_diff) * 0.02)
            away_prob = min(0.95, away_prob + adjustment)
            home_prob = max(0.05, home_prob - adjustment)
        
        # Normalize probabilities
        total = home_prob + away_prob
        home_prob = home_prob / total
        away_prob = away_prob / total
        
        # Calculate confidence based on score difference and time
        base_confidence = 0.7  # Base confidence for live predictions
        score_confidence = min(0.2, abs(score_diff) * 0.03)  # Higher confidence with larger score differences
        
        # Get match progress (estimate based on sport)
        match_progress = self._estimate_match_progress(match)
        time_confidence = match_progress * 0.2  # Higher confidence as match progresses
        
        final_confidence = min(0.95, base_confidence + score_confidence + time_confidence)
        
        return {
            'home': home_prob,
            'away': away_prob,
            'confidence': final_confidence,
            'live_adjustments': {
                'score_difference': score_diff,
                'match_progress': match_progress,
                'base_prediction': base_prediction
            }
        }
    
    def _estimate_match_progress(self, match: Dict[str, Any]) -> float:
        """Estimate match progress as a percentage (0.0 to 1.0)."""
        try:
            start_time = datetime.fromisoformat(match['start_time'].replace('Z', '+00:00').replace('+00:00', ''))
            now = datetime.now()
            elapsed_minutes = (now - start_time).total_seconds() / 60
            
            sport_name = match['sport_name']
            
            if sport_name == 'basketball':
                # NBA games are ~120 minutes (48 min game + breaks)
                total_duration = 120
            elif sport_name == 'american_football':
                # NFL games are ~180 minutes (60 min game + breaks)
                total_duration = 180
            else:
                total_duration = 120  # Default
            
            progress = min(1.0, elapsed_minutes / total_duration)
            return progress
            
        except Exception as e:
            logger.error(f"Error estimating match progress: {e}")
            return 0.5  # Default to 50% if calculation fails
    
    def _store_live_prediction(self, fixture_id: int, prediction: Dict[str, Any]):
        """Store live prediction in database."""
        try:
            # Store as a live prediction with timestamp
            self.db.connection.execute('''
                INSERT INTO predictions (
                    fixture_id, model_name, model_version, market_type, selection,
                    probability, confidence, features, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                fixture_id,
                'live_prediction_system',
                '1.0',
                'match_winner',
                'home',
                prediction['home'],
                prediction['confidence'],
                json.dumps(prediction.get('live_adjustments', {})),
                datetime.now().isoformat()
            ))
            
            # Also store away prediction
            self.db.connection.execute('''
                INSERT INTO predictions (
                    fixture_id, model_name, model_version, market_type, selection,
                    probability, confidence, features, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                fixture_id,
                'live_prediction_system',
                '1.0',
                'match_winner',
                'away',
                prediction['away'],
                prediction['confidence'],
                json.dumps(prediction.get('live_adjustments', {})),
                datetime.now().isoformat()
            ))
            
        except Exception as e:
            logger.error(f"Error storing live prediction: {e}")
    
    def get_live_predictions(self, sport_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get current live predictions."""
        where_clause = ""
        params = []
        
        if sport_name:
            where_clause = "AND s.name = ?"
            params.append(sport_name)
        
        cursor = self.db.connection.execute(f'''
            SELECT f.id, ht.name as home_team, at.name as away_team, s.name as sport,
                   f.home_score, f.away_score, f.status,
                   p1.probability as home_prob, p2.probability as away_prob,
                   p1.confidence, p1.created_at
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            JOIN predictions p1 ON f.id = p1.fixture_id
                AND p1.model_name = 'live_prediction_system'
                AND p1.selection = 'home'
            JOIN predictions p2 ON f.id = p2.fixture_id
                AND p2.model_name = 'live_prediction_system'
                AND p2.selection = 'away'
                AND p2.fixture_id = p1.fixture_id
            WHERE f.status IN ('in_progress', 'live')
            AND s.name IN ('basketball', 'american_football')
            {where_clause}
            GROUP BY f.id, p1.created_at
            ORDER BY p1.created_at DESC
        ''', params)
        
        predictions = []
        for row in cursor.fetchall():
            prediction = {
                'fixture_id': row[0],
                'home_team': row[1],
                'away_team': row[2],
                'sport': row[3],
                'home_score': row[4],
                'away_score': row[5],
                'status': row[6],
                'home_probability': row[7],
                'away_probability': row[8],
                'confidence': row[9],
                'updated_at': row[10]
            }
            predictions.append(prediction)
        
        return predictions
    
    def close(self):
        """Close database connection."""
        self.db.close()

def run_live_prediction_updates():
    """Run live prediction updates (for scheduled execution)."""
    system = LivePredictionSystem()
    
    try:
        print("🔮 SCHEDULED LIVE PREDICTION UPDATES")
        print("=" * 50)
        
        # Generate live predictions
        results = system.generate_live_predictions()
        
        print(f"\n✅ Live prediction update complete:")
        print(f"   Predictions generated: {results['predictions_generated']}")
        print(f"   Errors: {len(results['errors'])}")
        
        if results['errors']:
            for error in results['errors']:
                print(f"   ❌ Error: {error}")
        
        return results
        
    finally:
        system.close()

if __name__ == "__main__":
    # Test the live prediction system
    system = LivePredictionSystem()
    
    try:
        # Generate live predictions
        results = system.generate_live_predictions()
        print(f"\nGenerated {results['predictions_generated']} live predictions")
        
        # Show current live predictions
        live_predictions = system.get_live_predictions()
        if live_predictions:
            print(f"\nCurrent Live Predictions ({len(live_predictions)}):")
            for pred in live_predictions[:5]:  # Show first 5
                print(f"  {pred['home_team']} vs {pred['away_team']} ({pred['sport']})")
                print(f"    Home: {pred['home_probability']:.1%}, Away: {pred['away_probability']:.1%}")
                print(f"    Confidence: {pred['confidence']:.1%}")
        else:
            print("\nNo live predictions available")
        
    finally:
        system.close()
