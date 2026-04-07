#!/usr/bin/env python3
"""
Enhanced Odds Collection System for StakeBrain Enhancement #4
Integrates real bookmaker odds with existing prediction system.
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from bookmaker_api import BookmakerAPI
from data.database import StakeBrainDB
from config.settings import load_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedOddsCollector:
    """Enhanced odds collection with real bookmaker integration."""
    
    def __init__(self):
        """Initialize the enhanced odds collector."""
        self.config = load_config()
        self.db = StakeBrainDB("data/stakebrain_production.db")
        
        # Initialize bookmaker API
        self.bookmaker_api = BookmakerAPI()
        
        # Fallback to simulated odds if no API key
        self.use_real_odds = bool(self.bookmaker_api.api_key)
        
        logger.info(f"Enhanced odds collector initialized (real odds: {self.use_real_odds})")
    
    def collect_real_bookmaker_odds(self) -> Dict[str, Any]:
        """Collect real odds from bookmaker APIs."""
        logger.info("🔗 Collecting real bookmaker odds")
        
        if not self.use_real_odds:
            logger.warning("No API key configured - using simulated odds")
            return self._generate_simulated_odds()
        
        try:
            # Get odds from all supported sports
            results = self.bookmaker_api.run_full_odds_update()
            
            logger.info(f"✅ Real odds collection completed: {results['update_stats']}")
            return results
            
        except Exception as e:
            logger.error(f"Real odds collection failed: {e}")
            logger.info("Falling back to simulated odds")
            return self._generate_simulated_odds()
    
    def _generate_simulated_odds(self) -> Dict[str, Any]:
        """Generate simulated odds as fallback."""
        logger.info("📊 Generating simulated bookmaker odds")
        
        start_time = datetime.now()
        
        # Get recent predictions that need odds
        cursor = self.db.connection.execute("""
            SELECT DISTINCT p.fixture_id, p.market_type, p.selection, p.probability
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            WHERE p.created_at > datetime('now', '-24 hours')
            AND NOT EXISTS (
                SELECT 1 FROM odds o 
                WHERE o.fixture_id = p.fixture_id 
                AND o.market_type = p.market_type 
                AND o.selection = p.selection
                AND o.timestamp > datetime('now', '-1 hour')
            )
            LIMIT 100
        """)
        
        predictions = cursor.fetchall()
        odds_created = 0
        
        # Simulate multiple bookmakers
        bookmakers = ['Bet365', 'William Hill', 'Ladbrokes', 'Betfair', 'Unibet']
        
        for fixture_id, market_type, selection, probability in predictions:
            for bookmaker in bookmakers:
                # Generate realistic odds with slight variations between bookmakers
                base_odds = 1 / probability if probability > 0 else 2.0
                
                # Add bookmaker-specific variation (±5%)
                import random
                variation = random.uniform(0.95, 1.05)
                odds = base_odds * variation
                
                # Ensure odds are reasonable
                odds = max(1.01, min(odds, 50.0))
                
                # Insert simulated odds
                self.db.connection.execute("""
                    INSERT OR REPLACE INTO odds 
                    (fixture_id, bookmaker, market_type, selection, odds, timestamp, is_live)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    fixture_id,
                    f"{bookmaker} (Simulated)",
                    market_type,
                    selection,
                    odds,
                    datetime.now().isoformat(),
                    False
                ))
                
                odds_created += 1
        
        # Commit changes
        self.db.connection.commit()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        results = {
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_seconds': duration,
            'mode': 'simulated',
            'update_stats': {
                'odds_updated': odds_created,
                'predictions_processed': len(predictions),
                'bookmakers_simulated': len(bookmakers),
                'errors': 0
            },
            'success': True
        }
        
        logger.info(f"✅ Simulated odds generation completed: {odds_created} odds created")
        return results
    
    def find_best_odds_opportunities(self) -> List[Dict[str, Any]]:
        """Find the best odds across all bookmakers for current opportunities."""
        logger.info("🔍 Finding best odds opportunities")
        
        cursor = self.db.connection.execute("""
            SELECT 
                f.id as fixture_id,
                COALESCE(ht.name, f.player1_name) as home_team,
                COALESCE(at.name, f.player2_name) as away_team,
                s.name as sport,
                l.name as league,
                p.market_type,
                p.selection,
                p.probability,
                MAX(o.odds) as best_odds,
                o.bookmaker as best_bookmaker,
                COUNT(DISTINCT o.bookmaker) as bookmaker_count,
                (p.probability * MAX(o.odds) - 1) * 100 as edge_percentage
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN leagues l ON f.league_id = l.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            JOIN odds o ON f.id = o.fixture_id 
                AND p.market_type = o.market_type 
                AND p.selection = o.selection
            WHERE p.created_at > datetime('now', '-24 hours')
            AND o.timestamp > datetime('now', '-2 hours')
            GROUP BY f.id, p.market_type, p.selection
            HAVING edge_percentage > 5.0
            ORDER BY edge_percentage DESC
            LIMIT 50
        """)
        
        opportunities = []
        for row in cursor.fetchall():
            opportunities.append({
                'fixture_id': row[0],
                'home_team': row[1],
                'away_team': row[2],
                'sport': row[3],
                'league': row[4],
                'market_type': row[5],
                'selection': row[6],
                'probability': row[7],
                'best_odds': row[8],
                'best_bookmaker': row[9],
                'bookmaker_count': row[10],
                'edge_percentage': row[11]
            })
        
        logger.info(f"Found {len(opportunities)} best odds opportunities")
        return opportunities
    
    def get_odds_comparison_for_fixture(self, fixture_id: int) -> Dict[str, Any]:
        """Get odds comparison across all bookmakers for a specific fixture."""
        cursor = self.db.connection.execute("""
            SELECT 
                o.bookmaker,
                o.market_type,
                o.selection,
                o.odds,
                o.timestamp,
                o.is_live
            FROM odds o
            WHERE o.fixture_id = ?
            AND o.timestamp > datetime('now', '-2 hours')
            ORDER BY o.market_type, o.selection, o.odds DESC
        """, (fixture_id,))
        
        odds_data = cursor.fetchall()
        
        # Organize by market and selection
        comparison = {}
        for bookmaker, market_type, selection, odds, timestamp, is_live in odds_data:
            if market_type not in comparison:
                comparison[market_type] = {}
            
            if selection not in comparison[market_type]:
                comparison[market_type][selection] = []
            
            comparison[market_type][selection].append({
                'bookmaker': bookmaker,
                'odds': odds,
                'timestamp': timestamp,
                'is_live': bool(is_live)
            })
        
        return comparison
    
    def update_odds_with_arbitrage_detection(self) -> Dict[str, Any]:
        """Update odds and detect arbitrage opportunities."""
        logger.info("🔄 Updating odds with arbitrage detection")
        
        # First, collect latest odds
        odds_results = self.collect_real_bookmaker_odds()
        
        # Then find arbitrage opportunities
        arbitrage_opportunities = []
        
        cursor = self.db.connection.execute("""
            SELECT DISTINCT fixture_id FROM odds 
            WHERE timestamp > datetime('now', '-1 hour')
        """)
        
        fixture_ids = [row[0] for row in cursor.fetchall()]
        
        for fixture_id in fixture_ids:
            comparison = self.get_odds_comparison_for_fixture(fixture_id)
            
            # Check for arbitrage in h2h markets
            if 'h2h' in comparison:
                h2h_odds = comparison['h2h']
                
                # For 2-way markets (tennis, soccer draw excluded)
                if len(h2h_odds) == 2:
                    selections = list(h2h_odds.keys())
                    
                    if all(h2h_odds[sel] for sel in selections):
                        best_odds_1 = max(h2h_odds[selections[0]], key=lambda x: x['odds'])['odds']
                        best_odds_2 = max(h2h_odds[selections[1]], key=lambda x: x['odds'])['odds']
                        
                        # Calculate arbitrage
                        arbitrage_percentage = (1/best_odds_1 + 1/best_odds_2) * 100
                        
                        if arbitrage_percentage < 100:
                            profit_percentage = 100 - arbitrage_percentage
                            
                            arbitrage_opportunities.append({
                                'fixture_id': fixture_id,
                                'profit_percentage': profit_percentage,
                                'selection_1': selections[0],
                                'odds_1': best_odds_1,
                                'selection_2': selections[1],
                                'odds_2': best_odds_2
                            })
        
        results = {
            'odds_update': odds_results,
            'arbitrage_opportunities': arbitrage_opportunities,
            'arbitrage_count': len(arbitrage_opportunities)
        }
        
        if arbitrage_opportunities:
            logger.info(f"🚨 Found {len(arbitrage_opportunities)} arbitrage opportunities!")
            for arb in arbitrage_opportunities[:3]:
                logger.info(f"   💰 Fixture {arb['fixture_id']}: {arb['profit_percentage']:.2f}% profit")
        
        return results
    
    def run_enhanced_odds_collection(self) -> Dict[str, Any]:
        """Run the complete enhanced odds collection process."""
        logger.info("🚀 Starting enhanced odds collection")
        
        start_time = datetime.now()
        
        # Update odds with arbitrage detection
        results = self.update_odds_with_arbitrage_detection()
        
        # Find best opportunities
        best_opportunities = self.find_best_odds_opportunities()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        final_results = {
            'start_time': start_time.isoformat(),
            'end_time': end_time.isoformat(),
            'duration_seconds': duration,
            'odds_collection': results['odds_update'],
            'arbitrage_opportunities': results['arbitrage_opportunities'],
            'best_opportunities': best_opportunities,
            'summary': {
                'total_opportunities': len(best_opportunities),
                'arbitrage_count': results['arbitrage_count'],
                'using_real_odds': self.use_real_odds,
                'top_edge': best_opportunities[0]['edge_percentage'] if best_opportunities else 0
            }
        }
        
        logger.info(f"✅ Enhanced odds collection completed in {duration:.1f}s")
        logger.info(f"   📊 {len(best_opportunities)} opportunities found")
        logger.info(f"   💰 {results['arbitrage_count']} arbitrage opportunities")
        
        return final_results

def main():
    """Main function for testing enhanced odds collection."""
    print("🔗 ENHANCED ODDS COLLECTION TEST")
    print("=" * 60)
    
    collector = EnhancedOddsCollector()
    
    print(f"Real odds enabled: {collector.use_real_odds}")
    print()
    
    # Run enhanced collection
    results = collector.run_enhanced_odds_collection()
    
    print("\n📊 COLLECTION RESULTS:")
    print(f"   Duration: {results['duration_seconds']:.1f}s")
    print(f"   Opportunities: {results['summary']['total_opportunities']}")
    print(f"   Arbitrage: {results['summary']['arbitrage_count']}")
    print(f"   Top edge: {results['summary']['top_edge']:.1f}%")
    
    if results['best_opportunities']:
        print("\n🎯 TOP 5 OPPORTUNITIES:")
        for i, opp in enumerate(results['best_opportunities'][:5], 1):
            print(f"   {i}. {opp['home_team']} vs {opp['away_team']}")
            print(f"      {opp['market_type']} {opp['selection']} | {opp['best_odds']:.2f} @ {opp['best_bookmaker']}")
            print(f"      Edge: {opp['edge_percentage']:.1f}% | Bookmakers: {opp['bookmaker_count']}")
    
    if results['arbitrage_opportunities']:
        print("\n💰 ARBITRAGE OPPORTUNITIES:")
        for i, arb in enumerate(results['arbitrage_opportunities'][:3], 1):
            print(f"   {i}. Fixture {arb['fixture_id']}: {arb['profit_percentage']:.2f}% profit")
    
    print("\n✅ Enhanced odds collection test completed")

if __name__ == "__main__":
    main()
