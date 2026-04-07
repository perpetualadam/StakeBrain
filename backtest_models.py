#!/usr/bin/env python3
"""
Backtesting framework for StakeBrain models.
Validates model accuracy and calculates performance metrics on historical data.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import pickle
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import json

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class BacktestEngine:
    """Backtesting engine for validating model performance."""
    
    def __init__(self, initial_bankroll: float = 1000.0, min_edge: float = 0.05):
        """
        Initialize backtesting engine.
        
        Args:
            initial_bankroll: Starting bankroll for simulation
            min_edge: Minimum edge required to place a bet
        """
        self.initial_bankroll = initial_bankroll
        self.min_edge = min_edge
        self.bets = []
        self.bankroll_history = []
        
    def calculate_edge(self, predicted_prob: float, bookmaker_odds: float) -> float:
        """
        Calculate betting edge.
        
        Args:
            predicted_prob: Model's predicted probability
            bookmaker_odds: Bookmaker's decimal odds
            
        Returns:
            Edge percentage (positive = value bet)
        """
        if bookmaker_odds <= 1.0 or predicted_prob <= 0:
            return -1.0
        
        implied_prob = 1.0 / bookmaker_odds
        edge = (predicted_prob - implied_prob) / implied_prob
        return edge
    
    def kelly_stake(self, edge: float, odds: float, bankroll: float,
                   max_stake_pct: float = 0.02) -> float:
        """
        Calculate Kelly Criterion stake size.
        
        Args:
            edge: Betting edge
            odds: Decimal odds
            bankroll: Current bankroll
            max_stake_pct: Maximum stake as percentage of bankroll
            
        Returns:
            Stake amount
        """
        if edge <= 0 or odds <= 1:
            return 0.0
        
        # Kelly formula: f = (bp - q) / b
        # where b = odds - 1, p = win probability, q = lose probability
        b = odds - 1
        p = 1 / odds + edge / odds  # Adjusted probability
        q = 1 - p
        
        kelly_fraction = (b * p - q) / b
        kelly_fraction = max(0, min(kelly_fraction, max_stake_pct))
        
        return bankroll * kelly_fraction
    
    def simulate_bet(self, predicted_prob: float, actual_result: bool, 
                    odds: float, bankroll: float) -> Tuple[float, float, bool]:
        """
        Simulate a single bet.
        
        Args:
            predicted_prob: Model's predicted probability
            actual_result: True if bet won, False if lost
            odds: Decimal odds
            bankroll: Current bankroll
            
        Returns:
            Tuple of (stake, profit_loss, bet_placed)
        """
        edge = self.calculate_edge(predicted_prob, odds)
        
        if edge < self.min_edge:
            return 0.0, 0.0, False
        
        stake = self.kelly_stake(edge, odds, bankroll)
        
        if stake < 1.0:  # Minimum bet size
            return 0.0, 0.0, False
        
        if actual_result:
            profit_loss = stake * (odds - 1)  # Win
        else:
            profit_loss = -stake  # Loss
        
        return stake, profit_loss, True
    
    def backtest_tennis_model(self, model_path: str) -> Dict:
        """Backtest tennis Elo model."""
        print("🎾 Backtesting Tennis Elo Model")
        print("=" * 40)
        
        # Load tennis model
        try:
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            print(f"   ✅ Loaded model from {model_path}")
        except Exception as e:
            print(f"   ❌ Error loading model: {e}")
            return {}
        
        # Get tennis predictions from model
        predictions = model_data.get('match_predictions', [])
        if not predictions:
            print("   ❌ No predictions found in model")
            return {}
        
        print(f"   📊 Found {len(predictions)} predictions")
        
        # Simulate betting
        bankroll = self.initial_bankroll
        total_bets = 0
        winning_bets = 0
        total_staked = 0.0
        total_profit = 0.0
        
        for pred in predictions:
            # Use player 1 win probability and simulate odds
            predicted_prob = pred.get('player1_prob', 0.5)
            actual_winner = pred.get('winner_name', '')
            player1_name = pred.get('player1_name', '')

            # Skip if no clear prediction or data
            if predicted_prob < 0.1 or predicted_prob > 0.9 or not actual_winner or not player1_name:
                continue

            # Simulate realistic bookmaker odds with noise
            # Add random noise to make odds more realistic
            noise = np.random.normal(0, 0.1)  # 10% noise
            adjusted_prob = max(0.1, min(0.9, predicted_prob + noise))

            margin = 0.08  # 8% bookmaker margin
            fair_odds = 1 / adjusted_prob
            bookmaker_odds = fair_odds * (1 + margin)

            # Determine if bet won
            bet_won = (actual_winner == player1_name)
            
            # Simulate bet
            stake, profit_loss, bet_placed = self.simulate_bet(
                predicted_prob, bet_won, bookmaker_odds, bankroll
            )
            
            if bet_placed:
                bankroll += profit_loss
                total_bets += 1
                total_staked += stake
                total_profit += profit_loss
                
                if profit_loss > 0:
                    winning_bets += 1
                
                self.bets.append({
                    'sport': 'tennis',
                    'date': pred.get('date', ''),
                    'match': f"{pred.get('player1_name', '')} vs {pred.get('player2_name', '')}",
                    'predicted_prob': predicted_prob,
                    'odds': bookmaker_odds,
                    'stake': stake,
                    'profit_loss': profit_loss,
                    'bankroll': bankroll,
                    'won': bet_won
                })
                
                self.bankroll_history.append({
                    'date': pred.get('date', ''),
                    'bankroll': bankroll,
                    'sport': 'tennis'
                })
        
        # Calculate metrics
        win_rate = winning_bets / total_bets if total_bets > 0 else 0
        roi = (total_profit / total_staked * 100) if total_staked > 0 else 0
        final_bankroll = bankroll
        
        results = {
            'sport': 'tennis',
            'total_bets': total_bets,
            'winning_bets': winning_bets,
            'win_rate': win_rate,
            'total_staked': total_staked,
            'total_profit': total_profit,
            'roi': roi,
            'initial_bankroll': self.initial_bankroll,
            'final_bankroll': final_bankroll,
            'bankroll_growth': ((final_bankroll / self.initial_bankroll) - 1) * 100
        }
        
        print(f"   📊 Bets placed: {total_bets}")
        print(f"   🎯 Win rate: {win_rate:.1%}")
        print(f"   💰 ROI: {roi:.1%}")
        print(f"   📈 Bankroll growth: {results['bankroll_growth']:.1%}")
        
        return results
    
    def backtest_soccer_model(self, model_path: str) -> Dict:
        """Backtest soccer model."""
        print("⚽ Backtesting Soccer Model")
        print("=" * 40)
        
        # Load soccer model
        try:
            with open(model_path, 'rb') as f:
                model_data = pickle.load(f)
            print(f"   ✅ Loaded model from {model_path}")
        except Exception as e:
            print(f"   ❌ Error loading model: {e}")
            return {}
        
        # Get soccer predictions from model
        predictions = model_data.get('match_predictions', [])
        if not predictions:
            print("   ❌ No predictions found in model")
            return {}
        
        print(f"   📊 Found {len(predictions)} predictions")
        
        # Simulate betting on home wins only (for simplicity)
        bankroll = self.initial_bankroll
        total_bets = 0
        winning_bets = 0
        total_staked = 0.0
        total_profit = 0.0
        
        for pred in predictions:
            # Use home win probability
            predicted_prob = pred.get('home_prob', 0.33)
            actual_result = pred.get('actual', '')

            # Skip if probability too low or too high, or no data
            if predicted_prob < 0.35 or predicted_prob > 0.75 or not actual_result:
                continue

            # Add realistic noise to odds
            noise = np.random.normal(0, 0.05)  # 5% noise
            adjusted_prob = max(0.1, min(0.9, predicted_prob + noise))

            # Simulate bookmaker odds
            margin = 0.08  # 8% bookmaker margin
            fair_odds = 1 / adjusted_prob
            bookmaker_odds = fair_odds * (1 + margin)

            # Determine if bet won
            bet_won = (actual_result == 'home')
            
            # Simulate bet
            stake, profit_loss, bet_placed = self.simulate_bet(
                predicted_prob, bet_won, bookmaker_odds, bankroll
            )
            
            if bet_placed:
                bankroll += profit_loss
                total_bets += 1
                total_staked += stake
                total_profit += profit_loss
                
                if profit_loss > 0:
                    winning_bets += 1
                
                self.bets.append({
                    'sport': 'soccer',
                    'date': pred.get('date', ''),
                    'match': f"{pred.get('home_team', '')} vs {pred.get('away_team', '')}",
                    'predicted_prob': predicted_prob,
                    'odds': bookmaker_odds,
                    'stake': stake,
                    'profit_loss': profit_loss,
                    'bankroll': bankroll,
                    'won': bet_won
                })
                
                self.bankroll_history.append({
                    'date': pred.get('date', ''),
                    'bankroll': bankroll,
                    'sport': 'soccer'
                })
        
        # Calculate metrics
        win_rate = winning_bets / total_bets if total_bets > 0 else 0
        roi = (total_profit / total_staked * 100) if total_staked > 0 else 0
        final_bankroll = bankroll
        
        results = {
            'sport': 'soccer',
            'total_bets': total_bets,
            'winning_bets': winning_bets,
            'win_rate': win_rate,
            'total_staked': total_staked,
            'total_profit': total_profit,
            'roi': roi,
            'initial_bankroll': self.initial_bankroll,
            'final_bankroll': final_bankroll,
            'bankroll_growth': ((final_bankroll / self.initial_bankroll) - 1) * 100
        }
        
        print(f"   📊 Bets placed: {total_bets}")
        print(f"   🎯 Win rate: {win_rate:.1%}")
        print(f"   💰 ROI: {roi:.1%}")
        print(f"   📈 Bankroll growth: {results['bankroll_growth']:.1%}")
        
        return results
    
    def calculate_sharpe_ratio(self) -> float:
        """Calculate Sharpe ratio from bankroll history."""
        if len(self.bankroll_history) < 2:
            return 0.0
        
        # Calculate daily returns
        returns = []
        for i in range(1, len(self.bankroll_history)):
            prev_bankroll = self.bankroll_history[i-1]['bankroll']
            curr_bankroll = self.bankroll_history[i]['bankroll']
            daily_return = (curr_bankroll - prev_bankroll) / prev_bankroll
            returns.append(daily_return)
        
        if not returns:
            return 0.0
        
        mean_return = np.mean(returns)
        std_return = np.std(returns)
        
        if std_return == 0:
            return 0.0
        
        # Annualized Sharpe ratio (assuming 252 trading days)
        sharpe = (mean_return / std_return) * np.sqrt(252)
        return sharpe
    
    def calculate_max_drawdown(self) -> float:
        """Calculate maximum drawdown."""
        if not self.bankroll_history:
            return 0.0
        
        bankrolls = [entry['bankroll'] for entry in self.bankroll_history]
        peak = bankrolls[0]
        max_drawdown = 0.0
        
        for bankroll in bankrolls:
            if bankroll > peak:
                peak = bankroll
            drawdown = (peak - bankroll) / peak
            max_drawdown = max(max_drawdown, drawdown)
        
        return max_drawdown * 100  # Return as percentage
    
    def generate_report(self, results: List[Dict]) -> Dict:
        """Generate comprehensive backtest report."""
        print("\n📋 Backtesting Report")
        print("=" * 50)
        
        total_bets = sum(r.get('total_bets', 0) for r in results)
        total_profit = sum(r.get('total_profit', 0) for r in results)
        total_staked = sum(r.get('total_staked', 0) for r in results)
        
        overall_roi = (total_profit / total_staked * 100) if total_staked > 0 else 0
        sharpe_ratio = self.calculate_sharpe_ratio()
        max_drawdown = self.calculate_max_drawdown()
        
        final_bankroll = self.bankroll_history[-1]['bankroll'] if self.bankroll_history else self.initial_bankroll
        total_return = ((final_bankroll / self.initial_bankroll) - 1) * 100
        
        report = {
            'total_bets': total_bets,
            'total_staked': total_staked,
            'total_profit': total_profit,
            'overall_roi': overall_roi,
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'initial_bankroll': self.initial_bankroll,
            'final_bankroll': final_bankroll,
            'sport_results': results
        }
        
        print(f"💰 Overall Performance:")
        print(f"   • Total bets: {total_bets}")
        print(f"   • Total staked: ${total_staked:.2f}")
        print(f"   • Total profit: ${total_profit:.2f}")
        print(f"   • Overall ROI: {overall_roi:.1%}")
        print(f"   • Total return: {total_return:.1%}")
        print(f"   • Sharpe ratio: {sharpe_ratio:.2f}")
        print(f"   • Max drawdown: {max_drawdown:.1%}")
        print(f"   • Final bankroll: ${final_bankroll:.2f}")
        
        return report

def main():
    """Run comprehensive backtesting."""
    print("🔍 StakeBrain Model Backtesting")
    print("=" * 50)
    
    # Initialize backtest engine
    backtest = BacktestEngine(initial_bankroll=1000.0, min_edge=0.05)
    
    results = []
    
    # Backtest tennis model
    tennis_model_path = "models/tennis/elo_model.pkl"
    if Path(tennis_model_path).exists():
        tennis_results = backtest.backtest_tennis_model(tennis_model_path)
        if tennis_results:
            results.append(tennis_results)
    else:
        print(f"⚠️ Tennis model not found: {tennis_model_path}")
    
    # Backtest soccer model
    soccer_model_path = "models/soccer/simplified_model.pkl"
    if Path(soccer_model_path).exists():
        soccer_results = backtest.backtest_soccer_model(soccer_model_path)
        if soccer_results:
            results.append(soccer_results)
    else:
        print(f"⚠️ Soccer model not found: {soccer_model_path}")
    
    # Generate comprehensive report
    if results:
        report = backtest.generate_report(results)
        
        # Save report
        report_path = "backtest_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"\n💾 Report saved to: {report_path}")
        
        return report
    else:
        print("❌ No models found for backtesting")
        return {}

if __name__ == "__main__":
    main()
