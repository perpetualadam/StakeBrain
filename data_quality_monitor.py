#!/usr/bin/env python3
"""
Data Quality Monitoring System for StakeBrain.
Monitors data freshness, quality, and automated collection scheduling.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import sqlite3
import requests
import yaml

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class DataQualityMonitor:
    """Monitor data quality and freshness for StakeBrain."""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize data quality monitor."""
        self.config_path = config_path
        self.db = StakeBrainDB("data/stakebrain_production.db")
        self.alerts = []
        
        # Load configuration
        self.load_config()
        
        # Quality thresholds
        self.thresholds = {
            'max_data_age_hours': 24,
            'min_daily_fixtures': 10,
            'max_missing_odds_pct': 20,
            'min_prediction_accuracy': 0.45,
            'max_odds_variance': 0.5,
            'min_teams_per_sport': 10
        }
    
    def load_config(self):
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        except Exception as e:
            print(f"⚠️ Warning: Could not load config: {e}")
            self.config = {}
    
    def check_data_freshness(self) -> Dict:
        """Check if data is fresh and up-to-date."""
        print("🕐 Checking Data Freshness")
        print("=" * 30)
        
        freshness_report = {
            'status': 'healthy',
            'issues': [],
            'last_updates': {}
        }
        
        # Check fixtures freshness
        cursor = self.db.connection.execute("""
            SELECT 
                s.name as sport,
                MAX(f.created_at) as last_fixture,
                COUNT(*) as total_fixtures,
                COUNT(CASE WHEN f.created_at > datetime('now', '-24 hours') THEN 1 END) as recent_fixtures
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            GROUP BY s.name
        """)
        
        for row in cursor.fetchall():
            sport, last_fixture, total_fixtures, recent_fixtures = row
            
            # Calculate hours since last update
            if last_fixture:
                last_update = datetime.fromisoformat(last_fixture.replace('Z', '+00:00'))
                hours_old = (datetime.now() - last_update).total_seconds() / 3600
            else:
                hours_old = float('inf')
            
            freshness_report['last_updates'][sport] = {
                'last_fixture': last_fixture,
                'hours_old': hours_old,
                'total_fixtures': total_fixtures,
                'recent_fixtures': recent_fixtures
            }
            
            # Check if data is too old
            if hours_old > self.thresholds['max_data_age_hours']:
                issue = f"{sport} data is {hours_old:.1f} hours old (max: {self.thresholds['max_data_age_hours']})"
                freshness_report['issues'].append(issue)
                freshness_report['status'] = 'warning'
                print(f"   ⚠️ {issue}")
            else:
                print(f"   ✅ {sport}: {hours_old:.1f} hours old ({total_fixtures} fixtures)")
        
        return freshness_report
    
    def check_data_completeness(self) -> Dict:
        """Check data completeness and missing values."""
        print("\n📊 Checking Data Completeness")
        print("=" * 35)
        
        completeness_report = {
            'status': 'healthy',
            'issues': [],
            'completeness_scores': {}
        }
        
        # Check fixtures completeness
        cursor = self.db.connection.execute("""
            SELECT 
                s.name as sport,
                COUNT(*) as total_fixtures,
                COUNT(CASE WHEN f.start_time IS NOT NULL THEN 1 END) as with_start_time,
                COUNT(CASE WHEN f.metadata IS NOT NULL THEN 1 END) as with_metadata,
                COUNT(CASE WHEN f.status IS NOT NULL THEN 1 END) as with_status
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            WHERE f.created_at > datetime('now', '-7 days')
            GROUP BY s.name
        """)
        
        for row in cursor.fetchall():
            sport, total, with_start_time, with_metadata, with_status = row
            
            if total == 0:
                continue
            
            completeness_score = {
                'total_fixtures': total,
                'start_time_pct': (with_start_time / total) * 100,
                'metadata_pct': (with_metadata / total) * 100,
                'status_pct': (with_status / total) * 100
            }
            
            completeness_report['completeness_scores'][sport] = completeness_score
            
            # Check for issues
            if completeness_score['metadata_pct'] < 90:
                issue = f"{sport}: Only {completeness_score['metadata_pct']:.1f}% fixtures have metadata"
                completeness_report['issues'].append(issue)
                completeness_report['status'] = 'warning'
                print(f"   ⚠️ {issue}")
            else:
                print(f"   ✅ {sport}: {completeness_score['metadata_pct']:.1f}% complete")
        
        return completeness_report
    
    def check_odds_quality(self) -> Dict:
        """Check odds data quality and variance."""
        print("\n💰 Checking Odds Quality")
        print("=" * 25)
        
        odds_report = {
            'status': 'healthy',
            'issues': [],
            'odds_stats': {}
        }
        
        # Check odds variance and reasonableness
        cursor = self.db.connection.execute("""
            SELECT 
                s.name as sport,
                COUNT(*) as total_odds,
                AVG(o.odds) as avg_odds,
                MIN(o.odds) as min_odds,
                MAX(o.odds) as max_odds,
                COUNT(CASE WHEN o.odds < 1.1 OR o.odds > 50 THEN 1 END) as unreasonable_odds
            FROM odds o
            JOIN fixtures f ON o.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            WHERE o.timestamp > datetime('now', '-7 days')
            GROUP BY s.name
        """)
        
        for row in cursor.fetchall():
            sport, total_odds, avg_odds, min_odds, max_odds, unreasonable_odds = row
            
            if total_odds == 0:
                continue
            
            unreasonable_pct = (unreasonable_odds / total_odds) * 100
            
            odds_stats = {
                'total_odds': total_odds,
                'avg_odds': avg_odds,
                'min_odds': min_odds,
                'max_odds': max_odds,
                'unreasonable_pct': unreasonable_pct
            }
            
            odds_report['odds_stats'][sport] = odds_stats
            
            # Check for issues
            if unreasonable_pct > 5:
                issue = f"{sport}: {unreasonable_pct:.1f}% odds are unreasonable (< 1.1 or > 50)"
                odds_report['issues'].append(issue)
                odds_report['status'] = 'warning'
                print(f"   ⚠️ {issue}")
            else:
                print(f"   ✅ {sport}: {unreasonable_pct:.1f}% unreasonable odds (avg: {avg_odds:.2f})")
        
        return odds_report
    
    def check_prediction_accuracy(self) -> Dict:
        """Check model prediction accuracy."""
        print("\n🎯 Checking Prediction Accuracy")
        print("=" * 35)
        
        accuracy_report = {
            'status': 'healthy',
            'issues': [],
            'accuracy_scores': {}
        }
        
        # Check recent prediction accuracy
        cursor = self.db.connection.execute("""
            SELECT 
                s.name as sport,
                COUNT(*) as total_predictions,
                AVG(CASE WHEN p.confidence > 0.6 THEN 1.0 ELSE 0.0 END) as high_confidence_pct
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            WHERE p.created_at > datetime('now', '-7 days')
            GROUP BY s.name
        """)
        
        for row in cursor.fetchall():
            sport, total_predictions, high_confidence_pct = row
            
            accuracy_stats = {
                'total_predictions': total_predictions,
                'high_confidence_pct': high_confidence_pct * 100 if high_confidence_pct else 0
            }
            
            accuracy_report['accuracy_scores'][sport] = accuracy_stats
            
            # Check for issues
            if total_predictions < 10:
                issue = f"{sport}: Only {total_predictions} predictions in last 7 days"
                accuracy_report['issues'].append(issue)
                accuracy_report['status'] = 'warning'
                print(f"   ⚠️ {issue}")
            else:
                print(f"   ✅ {sport}: {total_predictions} predictions ({accuracy_stats['high_confidence_pct']:.1f}% high confidence)")
        
        return accuracy_report
    
    def check_api_connectivity(self) -> Dict:
        """Check API connectivity and rate limits."""
        print("\n🌐 Checking API Connectivity")
        print("=" * 30)
        
        api_report = {
            'status': 'healthy',
            'issues': [],
            'api_status': {}
        }
        
        # Check Football-Data.org API
        if 'apis' in self.config and 'football_data' in self.config['apis']:
            api_key = self.config['apis']['football_data'].get('api_key')
            base_url = self.config['apis']['football_data'].get('base_url')
            
            if api_key and base_url:
                try:
                    headers = {'X-Auth-Token': api_key}
                    response = requests.get(f"{base_url}/competitions", headers=headers, timeout=10)
                    
                    if response.status_code == 200:
                        api_report['api_status']['football_data'] = 'healthy'
                        print("   ✅ Football-Data.org API: Connected")
                    else:
                        issue = f"Football-Data.org API returned status {response.status_code}"
                        api_report['issues'].append(issue)
                        api_report['status'] = 'warning'
                        print(f"   ⚠️ {issue}")
                        
                except Exception as e:
                    issue = f"Football-Data.org API connection failed: {str(e)}"
                    api_report['issues'].append(issue)
                    api_report['status'] = 'error'
                    print(f"   ❌ {issue}")
            else:
                print("   ⚠️ Football-Data.org API: No credentials configured")
        
        return api_report
    
    def generate_quality_report(self) -> Dict:
        """Generate comprehensive data quality report."""
        print("📋 Data Quality Report")
        print("=" * 50)
        
        # Run all checks
        freshness = self.check_data_freshness()
        completeness = self.check_data_completeness()
        odds_quality = self.check_odds_quality()
        accuracy = self.check_prediction_accuracy()
        api_status = self.check_api_connectivity()
        
        # Aggregate results
        all_issues = (
            freshness['issues'] + 
            completeness['issues'] + 
            odds_quality['issues'] + 
            accuracy['issues'] + 
            api_status['issues']
        )
        
        # Determine overall status
        if any(report['status'] == 'error' for report in [freshness, completeness, odds_quality, accuracy, api_status]):
            overall_status = 'error'
        elif any(report['status'] == 'warning' for report in [freshness, completeness, odds_quality, accuracy, api_status]):
            overall_status = 'warning'
        else:
            overall_status = 'healthy'
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': overall_status,
            'total_issues': len(all_issues),
            'all_issues': all_issues,
            'freshness': freshness,
            'completeness': completeness,
            'odds_quality': odds_quality,
            'prediction_accuracy': accuracy,
            'api_connectivity': api_status,
            'recommendations': self.generate_recommendations(all_issues)
        }
        
        # Print summary
        print(f"\n📊 Overall Status: {overall_status.upper()}")
        print(f"🚨 Total Issues: {len(all_issues)}")
        
        if all_issues:
            print("\n⚠️ Issues Found:")
            for i, issue in enumerate(all_issues, 1):
                print(f"   {i}. {issue}")
        
        return report
    
    def generate_recommendations(self, issues: List[str]) -> List[str]:
        """Generate recommendations based on issues found."""
        recommendations = []
        
        if any('data is' in issue and 'hours old' in issue for issue in issues):
            recommendations.append("Set up automated data collection scheduling")
            recommendations.append("Implement data freshness alerts")
        
        if any('metadata' in issue for issue in issues):
            recommendations.append("Improve data collection to include more metadata")
            recommendations.append("Add data validation during collection")
        
        if any('unreasonable odds' in issue for issue in issues):
            recommendations.append("Implement odds validation and filtering")
            recommendations.append("Add multiple bookmaker sources for comparison")
        
        if any('predictions' in issue for issue in issues):
            recommendations.append("Increase prediction generation frequency")
            recommendations.append("Review model performance and retrain if needed")
        
        if any('API' in issue for issue in issues):
            recommendations.append("Check API credentials and rate limits")
            recommendations.append("Implement API failover mechanisms")
        
        if not recommendations:
            recommendations.append("Data quality is good - continue monitoring")
            recommendations.append("Consider expanding to additional data sources")
        
        return recommendations
    
    def save_report(self, report: Dict, filename: str = None):
        """Save quality report to file."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data_quality_report_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\n💾 Report saved to: {filename}")
    
    def close(self):
        """Close database connection."""
        self.db.close()

def main():
    """Run data quality monitoring."""
    print("🔍 StakeBrain Data Quality Monitor")
    print("=" * 50)
    
    monitor = DataQualityMonitor()
    
    try:
        # Generate comprehensive report
        report = monitor.generate_quality_report()
        
        # Save report
        monitor.save_report(report)
        
        # Print recommendations
        if report['recommendations']:
            print(f"\n💡 Recommendations:")
            for i, rec in enumerate(report['recommendations'], 1):
                print(f"   {i}. {rec}")
        
        return report
        
    finally:
        monitor.close()

if __name__ == "__main__":
    main()
