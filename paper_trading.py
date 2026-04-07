#!/usr/bin/env python3
"""
Paper Trading System for StakeBrain.
Test predictions without real money and track hypothetical performance.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import sqlite3

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class PaperTradingEngine:
    """Paper trading engine for testing predictions without real money."""
    
    def __init__(self, initial_bankroll: float = 1000.0, config_path: str = "config/config.yaml"):
        """Initialize paper trading engine."""
        self.initial_bankroll = initial_bankroll
        self.current_bankroll = initial_bankroll
        self.paper_bets = []
        self.config_path = config_path
        self.paper_trading_enabled = True
        
        # Create paper trading database
        self.setup_paper_trading_db()
    
    def setup_paper_trading_db(self):
        """Set up paper trading database."""
        db_path = "data/paper_trading.db"
        self.paper_db = sqlite3.connect(db_path)
        
        # Create paper bets table
        self.paper_db.execute("""
            CREATE TABLE IF NOT EXISTS paper_bets (
                id INTEGER PRIMARY KEY,
                sport TEXT NOT NULL,
                match_description TEXT,
                bet_type TEXT,
                selection TEXT,
                predicted_prob REAL,
                bookmaker_odds REAL,
                stake REAL,
                potential_profit REAL,
                edge REAL,
                bet_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                match_time TIMESTAMP,
                status TEXT DEFAULT 'pending',  -- pending, won, lost, void
                actual_result TEXT,
                profit_loss REAL DEFAULT 0,
                bankroll_after REAL,
                notes TEXT
            )
        """)
        
        # Create bankroll history table
        self.paper_db.execute("""
            CREATE TABLE IF NOT EXISTS paper_bankroll_history (
                id INTEGER PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                bankroll REAL,
                change_amount REAL,
                change_reason TEXT,
                bet_id INTEGER,
                FOREIGN KEY (bet_id) REFERENCES paper_bets (id)
            )
        """)
        
        self.paper_db.commit()
        print(f"📊 Paper trading database initialized: data/paper_trading.db")
    
    def calculate_edge(self, predicted_prob: float, bookmaker_odds: float) -> float:
        """Calculate betting edge."""
        if bookmaker_odds <= 1.0 or predicted_prob <= 0:
            return -1.0
        
        implied_prob = 1.0 / bookmaker_odds
        edge = (predicted_prob - implied_prob) / implied_prob
        return edge
    
    def calculate_kelly_stake(self, edge: float, odds: float, max_stake_pct: float = 0.02) -> float:
        """Calculate Kelly Criterion stake size."""
        if edge <= 0 or odds <= 1:
            return 0.0
        
        # Kelly formula: f = (bp - q) / b
        b = odds - 1
        p = 1 / odds + edge / odds  # Adjusted probability
        q = 1 - p
        
        kelly_fraction = (b * p - q) / b
        kelly_fraction = max(0, min(kelly_fraction, max_stake_pct))
        
        return self.current_bankroll * kelly_fraction
    
    def place_paper_bet(self, sport: str, match_description: str, bet_type: str,
                       selection: str, predicted_prob: float, bookmaker_odds: float,
                       match_time: str = None, min_edge: float = 0.03) -> Dict:
        """
        Place a paper bet.
        
        Args:
            sport: Sport name (tennis, soccer, etc.)
            match_description: Description of the match
            bet_type: Type of bet (match_winner, over_under, etc.)
            selection: What we're betting on
            predicted_prob: Our model's predicted probability
            bookmaker_odds: Bookmaker's decimal odds
            match_time: When the match starts
            min_edge: Minimum edge required to place bet
            
        Returns:
            Dictionary with bet details and result
        """
        if not self.paper_trading_enabled:
            return {'status': 'disabled', 'message': 'Paper trading is disabled'}
        
        # Calculate edge
        edge = self.calculate_edge(predicted_prob, bookmaker_odds)
        
        if edge < min_edge:
            return {
                'status': 'rejected',
                'reason': 'insufficient_edge',
                'edge': edge,
                'min_edge': min_edge,
                'message': f'Edge {edge:.1%} below minimum {min_edge:.1%}'
            }
        
        # Calculate stake using Kelly Criterion
        stake = self.calculate_kelly_stake(edge, bookmaker_odds)
        
        if stake < 1.0:  # Minimum bet size
            return {
                'status': 'rejected',
                'reason': 'stake_too_small',
                'stake': stake,
                'message': f'Calculated stake ${stake:.2f} below minimum $1.00'
            }
        
        if stake > self.current_bankroll:
            return {
                'status': 'rejected',
                'reason': 'insufficient_funds',
                'stake': stake,
                'bankroll': self.current_bankroll,
                'message': f'Stake ${stake:.2f} exceeds bankroll ${self.current_bankroll:.2f}'
            }
        
        # Calculate potential profit
        potential_profit = stake * (bookmaker_odds - 1)
        
        # Insert bet into database
        cursor = self.paper_db.execute("""
            INSERT INTO paper_bets (
                sport, match_description, bet_type, selection,
                predicted_prob, bookmaker_odds, stake, potential_profit,
                edge, match_time, bankroll_after
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            sport, match_description, bet_type, selection,
            predicted_prob, bookmaker_odds, stake, potential_profit,
            edge, match_time, self.current_bankroll
        ))
        
        bet_id = cursor.lastrowid
        self.paper_db.commit()
        
        # Record bankroll change (stake deducted)
        self.record_bankroll_change(-stake, f"Stake for bet #{bet_id}", bet_id)
        
        bet_details = {
            'status': 'placed',
            'bet_id': bet_id,
            'sport': sport,
            'match': match_description,
            'selection': selection,
            'predicted_prob': predicted_prob,
            'odds': bookmaker_odds,
            'stake': stake,
            'potential_profit': potential_profit,
            'edge': edge,
            'bankroll_after': self.current_bankroll,
            'message': f'Paper bet placed: ${stake:.2f} at {bookmaker_odds:.2f} odds'
        }
        
        self.paper_bets.append(bet_details)
        
        print(f"📝 Paper bet placed:")
        print(f"   🎯 {match_description}")
        print(f"   💰 ${stake:.2f} at {bookmaker_odds:.2f} odds")
        print(f"   📊 Edge: {edge:.1%}")
        print(f"   💵 Potential profit: ${potential_profit:.2f}")
        
        return bet_details
    
    def settle_paper_bet(self, bet_id: int, actual_result: str, won: bool, notes: str = "") -> Dict:
        """
        Settle a paper bet with actual result.
        
        Args:
            bet_id: ID of the bet to settle
            actual_result: Description of actual result
            won: Whether the bet won
            notes: Additional notes
            
        Returns:
            Settlement details
        """
        # Get bet details
        cursor = self.paper_db.execute("""
            SELECT * FROM paper_bets WHERE id = ? AND status = 'pending'
        """, (bet_id,))
        
        bet = cursor.fetchone()
        if not bet:
            return {'status': 'error', 'message': f'Bet {bet_id} not found or already settled'}
        
        stake = bet[7]  # stake column
        odds = bet[6]   # bookmaker_odds column
        
        # Calculate profit/loss
        if won:
            profit_loss = stake * (odds - 1)  # Win: get stake back + profit
            status = 'won'
        else:
            profit_loss = -stake  # Loss: lose stake
            status = 'lost'
        
        # Update bet in database
        self.paper_db.execute("""
            UPDATE paper_bets 
            SET status = ?, actual_result = ?, profit_loss = ?, notes = ?
            WHERE id = ?
        """, (status, actual_result, profit_loss, notes, bet_id))
        
        # Record bankroll change
        self.record_bankroll_change(profit_loss + stake, f"Settlement for bet #{bet_id}", bet_id)
        
        self.paper_db.commit()
        
        settlement = {
            'bet_id': bet_id,
            'status': status,
            'profit_loss': profit_loss,
            'bankroll_after': self.current_bankroll,
            'message': f'Bet settled: {"WON" if won else "LOST"} ${abs(profit_loss):.2f}'
        }
        
        print(f"✅ Bet #{bet_id} settled: {'WON' if won else 'LOST'} ${abs(profit_loss):.2f}")
        
        return settlement
    
    def record_bankroll_change(self, amount: float, reason: str, bet_id: int = None):
        """Record bankroll change."""
        self.current_bankroll += amount
        
        self.paper_db.execute("""
            INSERT INTO paper_bankroll_history (bankroll, change_amount, change_reason, bet_id)
            VALUES (?, ?, ?, ?)
        """, (self.current_bankroll, amount, reason, bet_id))
        
        self.paper_db.commit()
    
    def get_performance_summary(self, days: int = 30) -> Dict:
        """Get performance summary for the last N days."""
        cursor = self.paper_db.execute("""
            SELECT 
                COUNT(*) as total_bets,
                SUM(CASE WHEN status = 'won' THEN 1 ELSE 0 END) as wins,
                SUM(CASE WHEN status = 'lost' THEN 1 ELSE 0 END) as losses,
                SUM(stake) as total_staked,
                SUM(profit_loss) as total_profit,
                AVG(edge) as avg_edge,
                AVG(bookmaker_odds) as avg_odds
            FROM paper_bets 
            WHERE bet_time > datetime('now', '-{} days')
            AND status IN ('won', 'lost')
        """.format(days))
        
        result = cursor.fetchone()
        
        if result and result[0] > 0:
            total_bets, wins, losses, total_staked, total_profit, avg_edge, avg_odds = result
            
            win_rate = wins / total_bets if total_bets > 0 else 0
            roi = (total_profit / total_staked * 100) if total_staked > 0 else 0
            
            return {
                'total_bets': total_bets,
                'wins': wins,
                'losses': losses,
                'win_rate': win_rate,
                'total_staked': total_staked or 0,
                'total_profit': total_profit or 0,
                'roi': roi,
                'avg_edge': avg_edge or 0,
                'avg_odds': avg_odds or 0,
                'current_bankroll': self.current_bankroll,
                'total_return': ((self.current_bankroll / self.initial_bankroll) - 1) * 100
            }
        
        return {
            'total_bets': 0,
            'wins': 0,
            'losses': 0,
            'win_rate': 0,
            'total_staked': 0,
            'total_profit': 0,
            'roi': 0,
            'avg_edge': 0,
            'avg_odds': 0,
            'current_bankroll': self.current_bankroll,
            'total_return': 0
        }
    
    def get_pending_bets(self) -> List[Dict]:
        """Get all pending bets."""
        cursor = self.paper_db.execute("""
            SELECT * FROM paper_bets WHERE status = 'pending' ORDER BY bet_time DESC
        """)
        
        pending_bets = []
        for row in cursor.fetchall():
            pending_bets.append({
                'bet_id': row[0],
                'sport': row[1],
                'match': row[2],
                'selection': row[4],
                'stake': row[7],
                'odds': row[6],
                'edge': row[9],
                'bet_time': row[10]
            })
        
        return pending_bets
    
    def close(self):
        """Close database connection."""
        if hasattr(self, 'paper_db'):
            self.paper_db.close()

def demo_paper_trading():
    """Demonstrate paper trading functionality."""
    print("📝 Paper Trading Demo")
    print("=" * 40)
    
    # Initialize paper trading
    paper_trader = PaperTradingEngine(initial_bankroll=1000.0)
    
    # Demo bets
    demo_bets = [
        {
            'sport': 'tennis',
            'match_description': 'Djokovic vs Alcaraz',
            'bet_type': 'match_winner',
            'selection': 'Djokovic',
            'predicted_prob': 0.65,
            'bookmaker_odds': 1.80
        },
        {
            'sport': 'soccer',
            'match_description': 'Arsenal vs Chelsea',
            'bet_type': 'match_winner',
            'selection': 'Arsenal',
            'predicted_prob': 0.55,
            'bookmaker_odds': 2.10
        },
        {
            'sport': 'tennis',
            'match_description': 'Swiatek vs Sabalenka',
            'bet_type': 'match_winner',
            'selection': 'Swiatek',
            'predicted_prob': 0.58,
            'bookmaker_odds': 1.75
        }
    ]
    
    # Place demo bets
    placed_bets = []
    for bet in demo_bets:
        result = paper_trader.place_paper_bet(**bet)
        if result['status'] == 'placed':
            placed_bets.append(result['bet_id'])
    
    # Simulate some results
    if placed_bets:
        # Settle first bet as win
        paper_trader.settle_paper_bet(placed_bets[0], "Djokovic won 6-4, 6-3", True)
        
        # Settle second bet as loss
        if len(placed_bets) > 1:
            paper_trader.settle_paper_bet(placed_bets[1], "Chelsea won 2-1", False)
    
    # Show performance summary
    print(f"\n📊 Performance Summary:")
    summary = paper_trader.get_performance_summary()
    print(f"   • Total bets: {summary['total_bets']}")
    print(f"   • Win rate: {summary['win_rate']:.1%}")
    print(f"   • ROI: {summary['roi']:.1%}")
    print(f"   • Current bankroll: ${summary['current_bankroll']:.2f}")
    print(f"   • Total return: {summary['total_return']:.1%}")
    
    # Show pending bets
    pending = paper_trader.get_pending_bets()
    print(f"\n📋 Pending bets: {len(pending)}")
    for bet in pending:
        print(f"   • #{bet['bet_id']}: {bet['match']} - ${bet['stake']:.2f}")
    
    paper_trader.close()
    
    return summary

if __name__ == "__main__":
    demo_paper_trading()
