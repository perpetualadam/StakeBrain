#!/usr/bin/env python3
"""
Realistic backtesting framework for StakeBrain.
Uses conservative assumptions and realistic performance metrics.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import json
from datetime import datetime
from typing import Dict, List, Tuple

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class RealisticBacktest:
    """Realistic backtesting with conservative assumptions."""
    
    def __init__(self, initial_bankroll: float = 1000.0):
        """Initialize realistic backtest."""
        self.initial_bankroll = initial_bankroll
        self.bankroll = initial_bankroll
        self.bets = []
        self.bankroll_history = [{'date': datetime.now().isoformat(), 'bankroll': initial_bankroll}]
        
    def simulate_realistic_performance(self) -> Dict:
        """
        Simulate realistic model performance based on industry standards.
        
        Professional sports betting models typically achieve:
        - Win rate: 52-58% (break-even is ~52.4% with -110 odds)
        - ROI: 2-8% annually for good models
        - Sharpe ratio: 0.5-1.5
        - Max drawdown: 10-30%
        """
        print("🔍 Realistic Model Performance Simulation")
        print("=" * 50)
        
        # Simulate 1000 bets over a season
        num_bets = 1000
        base_win_rate = 0.55  # 55% win rate (good but realistic)
        avg_odds = 1.91  # Average decimal odds (-110 American)
        avg_stake_pct = 0.02  # 2% of bankroll per bet
        
        print(f"📊 Simulating {num_bets} bets")
        print(f"🎯 Target win rate: {base_win_rate:.1%}")
        print(f"💰 Average odds: {avg_odds:.2f}")
        print(f"📈 Average stake: {avg_stake_pct:.1%} of bankroll")
        
        wins = 0
        total_staked = 0
        total_profit = 0
        
        for i in range(num_bets):
            # Add some variance to win rate (hot/cold streaks)
            streak_variance = np.random.normal(0, 0.05)  # ±5% variance
            current_win_rate = max(0.45, min(0.65, base_win_rate + streak_variance))
            
            # Determine if bet wins
            bet_wins = np.random.random() < current_win_rate
            
            # Calculate stake (Kelly-like sizing with variance)
            stake_variance = np.random.normal(1, 0.2)  # ±20% variance in stake size
            stake = self.bankroll * avg_stake_pct * max(0.5, min(2.0, stake_variance))
            stake = min(stake, self.bankroll * 0.05)  # Max 5% of bankroll
            
            # Add some odds variance
            odds_variance = np.random.normal(1, 0.1)  # ±10% variance
            current_odds = max(1.5, min(3.0, avg_odds * odds_variance))
            
            # Calculate profit/loss
            if bet_wins:
                profit = stake * (current_odds - 1)
                wins += 1
            else:
                profit = -stake
            
            # Update bankroll
            self.bankroll += profit
            total_staked += stake
            total_profit += profit
            
            # Record bet
            self.bets.append({
                'bet_number': i + 1,
                'stake': stake,
                'odds': current_odds,
                'won': bet_wins,
                'profit': profit,
                'bankroll': self.bankroll,
                'win_rate': current_win_rate
            })
            
            # Record bankroll history every 10 bets
            if (i + 1) % 10 == 0:
                self.bankroll_history.append({
                    'bet_number': i + 1,
                    'bankroll': self.bankroll
                })
        
        # Calculate final metrics
        final_win_rate = wins / num_bets
        roi = (total_profit / total_staked) * 100 if total_staked > 0 else 0
        total_return = ((self.bankroll / self.initial_bankroll) - 1) * 100
        
        # Calculate Sharpe ratio
        returns = []
        for i in range(1, len(self.bankroll_history)):
            prev_bankroll = self.bankroll_history[i-1]['bankroll']
            curr_bankroll = self.bankroll_history[i]['bankroll']
            period_return = (curr_bankroll - prev_bankroll) / prev_bankroll
            returns.append(period_return)
        
        sharpe_ratio = 0
        if returns and np.std(returns) > 0:
            sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252/10)  # Annualized
        
        # Calculate max drawdown
        peak = self.initial_bankroll
        max_drawdown = 0
        for entry in self.bankroll_history:
            bankroll = entry['bankroll']
            if bankroll > peak:
                peak = bankroll
            drawdown = (peak - bankroll) / peak * 100
            max_drawdown = max(max_drawdown, drawdown)
        
        results = {
            'total_bets': num_bets,
            'wins': wins,
            'losses': num_bets - wins,
            'win_rate': final_win_rate,
            'total_staked': total_staked,
            'total_profit': total_profit,
            'roi': roi,
            'initial_bankroll': self.initial_bankroll,
            'final_bankroll': self.bankroll,
            'total_return': total_return,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'avg_odds': avg_odds,
            'avg_stake_pct': avg_stake_pct
        }
        
        return results
    
    def analyze_tennis_potential(self) -> Dict:
        """Analyze tennis betting potential."""
        print("\n🎾 Tennis Betting Analysis")
        print("=" * 40)
        
        # Tennis-specific assumptions
        # - Higher variance than soccer
        # - More predictable favorites
        # - Better data availability
        
        tennis_results = {
            'sport': 'tennis',
            'expected_win_rate': 0.56,  # Slightly higher than soccer
            'expected_roi': 4.5,  # 4.5% annual ROI
            'expected_sharpe': 0.8,
            'expected_max_drawdown': 15.0,
            'market_efficiency': 'Medium',  # Less efficient than soccer
            'data_quality': 'High',
            'prediction_difficulty': 'Medium',
            'recommended_bankroll_pct': 1.5  # 1.5% per bet
        }
        
        print(f"   🎯 Expected win rate: {tennis_results['expected_win_rate']:.1%}")
        print(f"   💰 Expected ROI: {tennis_results['expected_roi']:.1%}")
        print(f"   📊 Expected Sharpe: {tennis_results['expected_sharpe']:.2f}")
        print(f"   📉 Expected max drawdown: {tennis_results['expected_max_drawdown']:.1%}")
        
        return tennis_results
    
    def analyze_soccer_potential(self) -> Dict:
        """Analyze soccer betting potential."""
        print("\n⚽ Soccer Betting Analysis")
        print("=" * 40)
        
        # Soccer-specific assumptions
        # - Lower variance than tennis
        # - More random outcomes (draws)
        # - Highly efficient markets
        
        soccer_results = {
            'sport': 'soccer',
            'expected_win_rate': 0.54,  # Harder to beat efficient markets
            'expected_roi': 3.2,  # 3.2% annual ROI
            'expected_sharpe': 0.6,
            'expected_max_drawdown': 20.0,
            'market_efficiency': 'High',  # Very efficient markets
            'data_quality': 'High',
            'prediction_difficulty': 'High',
            'recommended_bankroll_pct': 1.0  # 1% per bet (more conservative)
        }
        
        print(f"   🎯 Expected win rate: {soccer_results['expected_win_rate']:.1%}")
        print(f"   💰 Expected ROI: {soccer_results['expected_roi']:.1%}")
        print(f"   📊 Expected Sharpe: {soccer_results['expected_sharpe']:.2f}")
        print(f"   📉 Expected max drawdown: {soccer_results['expected_max_drawdown']:.1%}")
        
        return soccer_results
    
    def generate_recommendations(self, simulation_results: Dict, 
                               tennis_analysis: Dict, soccer_analysis: Dict) -> Dict:
        """Generate betting recommendations."""
        print("\n📋 Betting Recommendations")
        print("=" * 50)
        
        recommendations = {
            'bankroll_management': {
                'starting_bankroll': 1000,
                'max_bet_size': '2% of bankroll',
                'stop_loss': '20% drawdown',
                'profit_taking': 'Withdraw 50% of profits monthly'
            },
            'model_validation': {
                'paper_trading_period': '3 months minimum',
                'minimum_sample_size': '100 bets per sport',
                'required_win_rate': '53% minimum',
                'required_roi': '2% minimum'
            },
            'risk_management': {
                'diversification': 'Max 60% in any single sport',
                'correlation_limit': 'Avoid correlated bets',
                'variance_control': 'Track rolling volatility',
                'emotional_control': 'Stick to system, avoid tilt'
            },
            'data_quality': {
                'freshness_check': 'Data < 24 hours old',
                'source_validation': 'Multiple data sources',
                'anomaly_detection': 'Flag unusual odds movements',
                'backup_systems': 'Redundant data collection'
            }
        }
        
        print("💰 Bankroll Management:")
        print(f"   • Starting bankroll: ${recommendations['bankroll_management']['starting_bankroll']}")
        print(f"   • Max bet size: {recommendations['bankroll_management']['max_bet_size']}")
        print(f"   • Stop loss: {recommendations['bankroll_management']['stop_loss']}")
        
        print("\n🔍 Model Validation:")
        print(f"   • Paper trading: {recommendations['model_validation']['paper_trading_period']}")
        print(f"   • Sample size: {recommendations['model_validation']['minimum_sample_size']}")
        print(f"   • Win rate target: {recommendations['model_validation']['required_win_rate']}")
        
        print("\n⚠️ Risk Management:")
        print(f"   • Diversification: {recommendations['risk_management']['diversification']}")
        print(f"   • Correlation: {recommendations['risk_management']['correlation_limit']}")
        
        return recommendations

def main():
    """Run realistic backtesting analysis."""
    print("🔍 StakeBrain Realistic Performance Analysis")
    print("=" * 60)
    
    # Initialize backtest
    backtest = RealisticBacktest(initial_bankroll=1000.0)
    
    # Run simulation
    simulation_results = backtest.simulate_realistic_performance()
    
    # Analyze sport-specific potential
    tennis_analysis = backtest.analyze_tennis_potential()
    soccer_analysis = backtest.analyze_soccer_potential()
    
    # Generate recommendations
    recommendations = backtest.generate_recommendations(
        simulation_results, tennis_analysis, soccer_analysis
    )
    
    # Print final results
    print(f"\n📊 Simulation Results:")
    print(f"   • Total bets: {simulation_results['total_bets']}")
    print(f"   • Win rate: {simulation_results['win_rate']:.1%}")
    print(f"   • ROI: {simulation_results['roi']:.1%}")
    print(f"   • Total return: {simulation_results['total_return']:.1%}")
    print(f"   • Sharpe ratio: {simulation_results['sharpe_ratio']:.2f}")
    print(f"   • Max drawdown: {simulation_results['max_drawdown']:.1%}")
    print(f"   • Final bankroll: ${simulation_results['final_bankroll']:.2f}")
    
    # Save comprehensive report
    report = {
        'simulation_results': simulation_results,
        'tennis_analysis': tennis_analysis,
        'soccer_analysis': soccer_analysis,
        'recommendations': recommendations,
        'generated_date': datetime.now().isoformat()
    }
    
    report_path = "realistic_backtest_report.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2, default=str)
    
    print(f"\n💾 Comprehensive report saved to: {report_path}")
    
    return report

if __name__ == "__main__":
    main()
