#!/usr/bin/env python3
"""
Odds Comparison System for StakeBrain Enhancement #4
Compares odds across multiple bookmakers and identifies best value opportunities.
"""

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import logging

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OddsComparisonSystem:
    """System for comparing odds across multiple bookmakers."""
    
    def __init__(self):
        """Initialize the odds comparison system."""
        self.db = StakeBrainDB("data/stakebrain_production.db")
        logger.info("Odds comparison system initialized")
    
    def get_all_bookmakers(self) -> List[str]:
        """Get list of all bookmakers in the database."""
        cursor = self.db.connection.execute("""
            SELECT DISTINCT bookmaker 
            FROM odds 
            WHERE timestamp > datetime('now', '-24 hours')
            ORDER BY bookmaker
        """)
        
        bookmakers = [row[0] for row in cursor.fetchall()]
        logger.info(f"Found {len(bookmakers)} active bookmakers")
        return bookmakers
    
    def compare_odds_for_fixture(self, fixture_id: int) -> Dict[str, Any]:
        """Compare odds across all bookmakers for a specific fixture."""
        cursor = self.db.connection.execute("""
            SELECT 
                f.id,
                COALESCE(ht.name, f.player1_name) as home_team,
                COALESCE(at.name, f.player2_name) as away_team,
                s.name as sport,
                l.name as league,
                f.start_time
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN leagues l ON f.league_id = l.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE f.id = ?
        """, (fixture_id,))
        
        fixture_info = cursor.fetchone()
        if not fixture_info:
            return {}
        
        # Get all odds for this fixture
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
            AND o.timestamp > datetime('now', '-4 hours')
            ORDER BY o.market_type, o.selection, o.odds DESC
        """, (fixture_id,))
        
        odds_data = cursor.fetchall()
        
        # Organize odds by market and selection
        markets = {}
        for bookmaker, market_type, selection, odds, timestamp, is_live in odds_data:
            if market_type not in markets:
                markets[market_type] = {}
            
            if selection not in markets[market_type]:
                markets[market_type][selection] = []
            
            markets[market_type][selection].append({
                'bookmaker': bookmaker,
                'odds': odds,
                'timestamp': timestamp,
                'is_live': bool(is_live)
            })
        
        # Find best odds for each selection
        best_odds = {}
        for market_type, selections in markets.items():
            best_odds[market_type] = {}
            for selection, bookmaker_odds in selections.items():
                # Sort by odds (highest first)
                sorted_odds = sorted(bookmaker_odds, key=lambda x: x['odds'], reverse=True)
                best_odds[market_type][selection] = {
                    'best': sorted_odds[0] if sorted_odds else None,
                    'all_odds': sorted_odds,
                    'bookmaker_count': len(sorted_odds),
                    'odds_range': {
                        'highest': sorted_odds[0]['odds'] if sorted_odds else 0,
                        'lowest': sorted_odds[-1]['odds'] if sorted_odds else 0,
                        'spread': sorted_odds[0]['odds'] - sorted_odds[-1]['odds'] if len(sorted_odds) > 1 else 0
                    }
                }
        
        return {
            'fixture_info': {
                'id': fixture_info[0],
                'home_team': fixture_info[1],
                'away_team': fixture_info[2],
                'sport': fixture_info[3],
                'league': fixture_info[4],
                'start_time': fixture_info[5]
            },
            'markets': best_odds,
            'total_bookmakers': len(set(item['bookmaker'] for sublist in odds_data for item in [{'bookmaker': sublist[0]}])),
            'last_updated': max([item[4] for item in odds_data]) if odds_data else None
        }
    
    def find_arbitrage_opportunities(self) -> List[Dict[str, Any]]:
        """Find arbitrage opportunities across all fixtures."""
        logger.info("🔍 Searching for arbitrage opportunities")
        
        # Get fixtures with recent odds from multiple bookmakers
        cursor = self.db.connection.execute("""
            SELECT DISTINCT o.fixture_id
            FROM odds o
            WHERE o.timestamp > datetime('now', '-2 hours')
            GROUP BY o.fixture_id
            HAVING COUNT(DISTINCT o.bookmaker) >= 2
        """)
        
        fixture_ids = [row[0] for row in cursor.fetchall()]
        arbitrage_opportunities = []
        
        for fixture_id in fixture_ids:
            comparison = self.compare_odds_for_fixture(fixture_id)
            
            if not comparison or 'markets' not in comparison:
                continue
            
            # Check h2h market for arbitrage
            if 'h2h' in comparison['markets']:
                h2h_market = comparison['markets']['h2h']
                selections = list(h2h_market.keys())
                
                # For 2-way markets (most common arbitrage scenario)
                if len(selections) == 2:
                    best_odds_1 = h2h_market[selections[0]]['best']['odds']
                    best_odds_2 = h2h_market[selections[1]]['best']['odds']
                    
                    # Calculate arbitrage percentage
                    arbitrage_percentage = (1/best_odds_1 + 1/best_odds_2) * 100
                    
                    if arbitrage_percentage < 100:
                        profit_percentage = 100 - arbitrage_percentage
                        
                        arbitrage_opportunities.append({
                            'fixture_id': fixture_id,
                            'fixture_info': comparison['fixture_info'],
                            'profit_percentage': profit_percentage,
                            'arbitrage_percentage': arbitrage_percentage,
                            'selections': {
                                selections[0]: {
                                    'odds': best_odds_1,
                                    'bookmaker': h2h_market[selections[0]]['best']['bookmaker'],
                                    'stake_percentage': (1/best_odds_1) / (1/best_odds_1 + 1/best_odds_2) * 100
                                },
                                selections[1]: {
                                    'odds': best_odds_2,
                                    'bookmaker': h2h_market[selections[1]]['best']['bookmaker'],
                                    'stake_percentage': (1/best_odds_2) / (1/best_odds_1 + 1/best_odds_2) * 100
                                }
                            }
                        })
                
                # For 3-way markets (soccer with draw)
                elif len(selections) == 3:
                    odds_values = [h2h_market[sel]['best']['odds'] for sel in selections]
                    arbitrage_percentage = sum(1/odds for odds in odds_values) * 100
                    
                    if arbitrage_percentage < 100:
                        profit_percentage = 100 - arbitrage_percentage
                        
                        stake_percentages = [(1/odds) / sum(1/o for o in odds_values) * 100 for odds in odds_values]
                        
                        arbitrage_opportunities.append({
                            'fixture_id': fixture_id,
                            'fixture_info': comparison['fixture_info'],
                            'profit_percentage': profit_percentage,
                            'arbitrage_percentage': arbitrage_percentage,
                            'market_type': '3-way',
                            'selections': {
                                selections[i]: {
                                    'odds': odds_values[i],
                                    'bookmaker': h2h_market[selections[i]]['best']['bookmaker'],
                                    'stake_percentage': stake_percentages[i]
                                } for i in range(3)
                            }
                        })
        
        # Sort by profit percentage
        arbitrage_opportunities.sort(key=lambda x: x['profit_percentage'], reverse=True)
        
        logger.info(f"Found {len(arbitrage_opportunities)} arbitrage opportunities")
        return arbitrage_opportunities
    
    def get_best_odds_summary(self) -> Dict[str, Any]:
        """Get summary of best odds across all current opportunities."""
        logger.info("📊 Generating best odds summary")
        
        cursor = self.db.connection.execute("""
            SELECT 
                f.id as fixture_id,
                COALESCE(ht.name, f.player1_name) as home_team,
                COALESCE(at.name, f.player2_name) as away_team,
                s.name as sport,
                p.market_type,
                p.selection,
                p.probability,
                MAX(o.odds) as best_odds,
                o.bookmaker as best_bookmaker,
                COUNT(DISTINCT o.bookmaker) as bookmaker_count,
                (p.probability * MAX(o.odds) - 1) * 100 as edge_percentage,
                AVG(o.odds) as avg_odds,
                MIN(o.odds) as worst_odds
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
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
            LIMIT 20
        """)
        
        opportunities = []
        for row in cursor.fetchall():
            odds_advantage = ((row[7] - row[12]) / row[12] * 100) if row[12] > 0 else 0
            
            opportunities.append({
                'fixture_id': row[0],
                'home_team': row[1],
                'away_team': row[2],
                'sport': row[3],
                'market_type': row[4],
                'selection': row[5],
                'probability': row[6],
                'best_odds': row[7],
                'best_bookmaker': row[8],
                'bookmaker_count': row[9],
                'edge_percentage': row[10],
                'avg_odds': row[11],
                'worst_odds': row[12],
                'odds_advantage_percentage': odds_advantage
            })
        
        # Get bookmaker statistics
        cursor = self.db.connection.execute("""
            SELECT 
                o.bookmaker,
                COUNT(*) as odds_count,
                AVG(o.odds) as avg_odds,
                COUNT(DISTINCT o.fixture_id) as fixtures_covered
            FROM odds o
            WHERE o.timestamp > datetime('now', '-2 hours')
            GROUP BY o.bookmaker
            ORDER BY odds_count DESC
        """)
        
        bookmaker_stats = []
        for row in cursor.fetchall():
            bookmaker_stats.append({
                'bookmaker': row[0],
                'odds_count': row[1],
                'avg_odds': row[2],
                'fixtures_covered': row[3]
            })
        
        return {
            'best_opportunities': opportunities,
            'bookmaker_statistics': bookmaker_stats,
            'summary': {
                'total_opportunities': len(opportunities),
                'top_edge': opportunities[0]['edge_percentage'] if opportunities else 0,
                'avg_bookmaker_count': sum(opp['bookmaker_count'] for opp in opportunities) / len(opportunities) if opportunities else 0,
                'total_bookmakers': len(bookmaker_stats)
            }
        }
    
    def generate_odds_comparison_report(self) -> Dict[str, Any]:
        """Generate comprehensive odds comparison report."""
        logger.info("📋 Generating odds comparison report")
        
        start_time = datetime.now()
        
        # Get best odds summary
        best_odds = self.get_best_odds_summary()
        
        # Find arbitrage opportunities
        arbitrage_opps = self.find_arbitrage_opportunities()
        
        # Get all bookmakers
        bookmakers = self.get_all_bookmakers()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'duration_seconds': duration,
            'best_odds_summary': best_odds,
            'arbitrage_opportunities': arbitrage_opps,
            'bookmaker_list': bookmakers,
            'report_summary': {
                'total_opportunities': best_odds['summary']['total_opportunities'],
                'arbitrage_count': len(arbitrage_opps),
                'bookmaker_count': len(bookmakers),
                'top_edge': best_odds['summary']['top_edge'],
                'top_arbitrage_profit': arbitrage_opps[0]['profit_percentage'] if arbitrage_opps else 0
            }
        }
        
        logger.info(f"✅ Odds comparison report generated in {duration:.1f}s")
        return report

def main():
    """Main function for testing odds comparison system."""
    print("📊 ODDS COMPARISON SYSTEM TEST")
    print("=" * 60)
    
    system = OddsComparisonSystem()
    
    # Generate comprehensive report
    report = system.generate_odds_comparison_report()
    
    print(f"\n📋 COMPARISON REPORT:")
    print(f"   Duration: {report['duration_seconds']:.1f}s")
    print(f"   Opportunities: {report['report_summary']['total_opportunities']}")
    print(f"   Arbitrage: {report['report_summary']['arbitrage_count']}")
    print(f"   Bookmakers: {report['report_summary']['bookmaker_count']}")
    print(f"   Top edge: {report['report_summary']['top_edge']:.1f}%")
    
    if report['arbitrage_opportunities']:
        print(f"\n💰 ARBITRAGE OPPORTUNITIES:")
        for i, arb in enumerate(report['arbitrage_opportunities'][:3], 1):
            print(f"   {i}. {arb['fixture_info']['home_team']} vs {arb['fixture_info']['away_team']}")
            print(f"      Profit: {arb['profit_percentage']:.2f}%")
            for selection, details in arb['selections'].items():
                print(f"      {selection}: {details['odds']:.2f} @ {details['bookmaker']} ({details['stake_percentage']:.1f}%)")
    
    if report['best_odds_summary']['best_opportunities']:
        print(f"\n🎯 TOP OPPORTUNITIES:")
        for i, opp in enumerate(report['best_odds_summary']['best_opportunities'][:5], 1):
            print(f"   {i}. {opp['home_team']} vs {opp['away_team']}")
            print(f"      {opp['market_type']} {opp['selection']} | {opp['best_odds']:.2f} @ {opp['best_bookmaker']}")
            print(f"      Edge: {opp['edge_percentage']:.1f}% | Advantage: {opp['odds_advantage_percentage']:.1f}%")
    
    print("\n✅ Odds comparison system test completed")

if __name__ == "__main__":
    main()
