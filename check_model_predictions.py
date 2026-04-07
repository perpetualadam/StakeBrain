#!/usr/bin/env python3
"""Check model predictions for backtesting."""

import pickle
import json
from pathlib import Path

def check_tennis_model():
    """Check tennis model predictions."""
    print("🎾 Checking Tennis Model Predictions")
    print("=" * 40)
    
    model_path = "models/tennis/elo_model.pkl"
    if not Path(model_path).exists():
        print(f"❌ Model not found: {model_path}")
        return
    
    with open(model_path, 'rb') as f:
        model_data = pickle.load(f)
    
    predictions = model_data.get('match_predictions', [])
    print(f"📊 Total predictions: {len(predictions)}")
    
    if predictions:
        print("\n📋 Sample predictions:")
        for i, pred in enumerate(predictions[:5]):
            print(f"   {i+1}. {pred}")
        
        # Check data structure
        sample = predictions[0]
        print(f"\n🔍 Sample prediction keys: {list(sample.keys())}")
        
        # Check for winner data
        winners = [p.get('winner_name', '') for p in predictions[:10]]
        print(f"\n👥 Sample winners: {winners}")

def check_soccer_model():
    """Check soccer model predictions."""
    print("\n⚽ Checking Soccer Model Predictions")
    print("=" * 40)
    
    model_path = "models/soccer/simplified_model.pkl"
    if not Path(model_path).exists():
        print(f"❌ Model not found: {model_path}")
        return
    
    with open(model_path, 'rb') as f:
        model_data = pickle.load(f)
    
    predictions = model_data.get('match_predictions', [])
    print(f"📊 Total predictions: {len(predictions)}")
    
    if predictions:
        print("\n📋 Sample predictions:")
        for i, pred in enumerate(predictions[:5]):
            print(f"   {i+1}. {pred}")
        
        # Check data structure
        sample = predictions[0]
        print(f"\n🔍 Sample prediction keys: {list(sample.keys())}")
        
        # Check probabilities
        home_probs = [p.get('home_prob', 0) for p in predictions[:10]]
        print(f"\n📊 Sample home probabilities: {home_probs}")

def main():
    """Check both models."""
    check_tennis_model()
    check_soccer_model()

if __name__ == "__main__":
    main()
