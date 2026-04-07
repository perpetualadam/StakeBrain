#!/usr/bin/env python3
"""
Comprehensive Dashboard Validation Script

This script validates all Phase 2 enhancements in the StakeBrain dashboard:
1. Sport filtering functionality (5 sports)
2. Sport icons display
3. Data integration for basketball and American football
4. Filtering logic and UI components
5. Performance metrics integration
"""

import sys
from pathlib import Path
from datetime import datetime
import pandas as pd

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from data.database import StakeBrainDB

class DashboardValidator:
    """Comprehensive dashboard validation class."""
    
    def __init__(self):
        self.db = StakeBrainDB('data/stakebrain_production.db')
        self.issues = []
        self.corrections = []
        
    def log_issue(self, severity, location, description, expected, actual):
        """Log a validation issue."""
        self.issues.append({
            'severity': severity,
            'location': location,
            'description': description,
            'expected': expected,
            'actual': actual
        })
        
    def log_correction(self, description, action):
        """Log a correction made."""
        self.corrections.append({
            'description': description,
            'action': action,
            'timestamp': datetime.now().isoformat()
        })
    
    def validate_sports_configuration(self):
        """Validate sports are properly configured in database."""
        print("🏆 VALIDATING SPORTS CONFIGURATION")
        print("-" * 40)
        
        # Check all 5 sports exist
        sports = self.db.connection.execute('SELECT id, name FROM sports ORDER BY id').fetchall()
        expected_sports = {1: 'tennis', 2: 'soccer', 3: 'greyhound', 4: 'basketball', 5: 'american_football'}
        
        for sport_id, sport_name in sports:
            if sport_id in expected_sports:
                if sport_name == expected_sports[sport_id]:
                    print(f"   ✅ Sport {sport_id}: {sport_name}")
                else:
                    self.log_issue('CRITICAL', 'Database', f'Sport {sport_id} name mismatch', 
                                 expected_sports[sport_id], sport_name)
                    print(f"   ❌ Sport {sport_id}: Expected {expected_sports[sport_id]}, got {sport_name}")
            else:
                print(f"   ⚠️  Unexpected sport {sport_id}: {sport_name}")
        
        # Check for missing sports
        existing_ids = [sport[0] for sport in sports]
        for expected_id, expected_name in expected_sports.items():
            if expected_id not in existing_ids:
                self.log_issue('CRITICAL', 'Database', f'Missing sport {expected_id}', 
                             expected_name, 'Not found')
                print(f"   ❌ Missing sport {expected_id}: {expected_name}")
    
    def validate_team_data(self):
        """Validate team data for new sports."""
        print("\n🏀 VALIDATING TEAM DATA")
        print("-" * 40)
        
        # Check basketball teams
        basketball_teams = self.db.connection.execute(
            'SELECT COUNT(*) FROM teams WHERE sport_id = 4'
        ).fetchone()[0]
        
        if basketball_teams >= 30:
            print(f"   ✅ Basketball teams: {basketball_teams} (NBA complete)")
        elif basketball_teams > 0:
            print(f"   ⚠️  Basketball teams: {basketball_teams} (incomplete)")
            self.log_issue('MAJOR', 'Database', 'Incomplete basketball teams', 
                         '30 NBA teams', f'{basketball_teams} teams')
        else:
            print(f"   ❌ Basketball teams: {basketball_teams}")
            self.log_issue('CRITICAL', 'Database', 'No basketball teams', 
                         '30 NBA teams', '0 teams')
        
        # Check American football teams
        football_teams = self.db.connection.execute(
            'SELECT COUNT(*) FROM teams WHERE sport_id = 5'
        ).fetchone()[0]
        
        if football_teams >= 32:
            print(f"   ✅ American Football teams: {football_teams} (NFL complete)")
        elif football_teams > 0:
            print(f"   ⚠️  American Football teams: {football_teams} (incomplete)")
            self.log_issue('MAJOR', 'Database', 'Incomplete American football teams', 
                         '32 NFL teams', f'{football_teams} teams')
        else:
            print(f"   ❌ American Football teams: {football_teams}")
            self.log_issue('CRITICAL', 'Database', 'No American football teams', 
                         '32 NFL teams', '0 teams')
    
    def validate_fixture_data(self):
        """Validate fixture data for new sports."""
        print("\n📅 VALIDATING FIXTURE DATA")
        print("-" * 40)
        
        # Check fixture counts by sport
        fixture_counts = self.db.connection.execute('''
            SELECT s.name, COUNT(f.id) as fixture_count
            FROM sports s
            LEFT JOIN fixtures f ON s.id = f.sport_id
            GROUP BY s.id, s.name
            ORDER BY s.id
        ''').fetchall()
        
        for sport_name, count in fixture_counts:
            if sport_name in ['basketball', 'american_football']:
                if count > 0:
                    print(f"   ✅ {sport_name}: {count} fixtures")
                else:
                    print(f"   ❌ {sport_name}: {count} fixtures")
                    self.log_issue('CRITICAL', 'Database', f'No {sport_name} fixtures', 
                                 '>0 fixtures', '0 fixtures')
            else:
                print(f"   ℹ️  {sport_name}: {count} fixtures")
        
        # Check fixture-team assignments for new sports
        print("\n   Checking fixture-team assignments...")
        assignment_check = self.db.connection.execute('''
            SELECT 
                s.name as sport_name,
                COUNT(f.id) as total_fixtures,
                COUNT(CASE WHEN ht.sport_id = f.sport_id AND at.sport_id = f.sport_id THEN 1 END) as correct_assignments
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE f.sport_id IN (4, 5)
            GROUP BY f.sport_id, s.name
            ORDER BY f.sport_id
        ''').fetchall()
        
        for sport_name, total, correct in assignment_check:
            if correct == total and total > 0:
                print(f"   ✅ {sport_name}: {correct}/{total} fixtures correctly assigned")
            elif total > 0:
                print(f"   ❌ {sport_name}: {correct}/{total} fixtures correctly assigned")
                self.log_issue('CRITICAL', 'Database', f'{sport_name} fixture assignments', 
                             f'{total}/{total} correct', f'{correct}/{total} correct')
            else:
                print(f"   ⚠️  {sport_name}: No fixtures to check")
    
    def validate_prediction_data(self):
        """Validate prediction data for new sports."""
        print("\n🎯 VALIDATING PREDICTION DATA")
        print("-" * 40)
        
        # Check predictions by sport and model
        predictions = self.db.connection.execute('''
            SELECT 
                s.name as sport_name,
                p.model_name,
                COUNT(p.id) as prediction_count
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            WHERE f.sport_id IN (4, 5)
            GROUP BY f.sport_id, s.name, p.model_name
            ORDER BY f.sport_id, p.model_name
        ''').fetchall()
        
        expected_models = {
            'basketball': ['BasketballEnsemble', 'BasketballEloModel'],
            'american_football': ['AmericanFootballEnsemble', 'AmericanFootballEloModel']
        }
        
        for sport_name, model_name, count in predictions:
            if sport_name in expected_models and model_name in expected_models[sport_name]:
                print(f"   ✅ {sport_name} - {model_name}: {count} predictions")
            else:
                print(f"   ⚠️  {sport_name} - {model_name}: {count} predictions (unexpected model)")
        
        # Check for missing models
        found_combinations = [(row[0], row[1]) for row in predictions]
        for sport, models in expected_models.items():
            for model in models:
                if (sport, model) not in found_combinations:
                    print(f"   ❌ Missing predictions: {sport} - {model}")
                    self.log_issue('MAJOR', 'Database', f'Missing predictions for {sport} - {model}', 
                                 '>0 predictions', '0 predictions')
    
    def validate_dashboard_code(self):
        """Validate dashboard code implementation."""
        print("\n🎮 VALIDATING DASHBOARD CODE")
        print("-" * 40)
        
        dashboard_file = PROJECT_ROOT / "dashboard" / "main.py"
        if not dashboard_file.exists():
            self.log_issue('CRITICAL', 'Dashboard', 'Dashboard file missing', 
                         'dashboard/main.py exists', 'File not found')
            print("   ❌ Dashboard file not found")
            return
        
        dashboard_content = dashboard_file.read_text(encoding='utf-8')
        
        # Check sports list
        if '"Basketball"' in dashboard_content and '"American Football"' in dashboard_content:
            print("   ✅ Basketball and American Football in sports list")
        else:
            self.log_issue('CRITICAL', 'Dashboard', 'New sports missing from sports list', 
                         'Basketball and American Football in list', 'Sports not found')
            print("   ❌ New sports missing from sports list")
        
        # Check sport icon function
        if 'def get_sport_icon(' in dashboard_content:
            print("   ✅ Sport icon function exists")
            
            # Check specific icons
            required_icons = ['🏀', '🏈', '⚽', '🎾', '🐕']
            missing_icons = []
            for icon in required_icons:
                if icon not in dashboard_content:
                    missing_icons.append(icon)
            
            if not missing_icons:
                print("   ✅ All sport icons present")
            else:
                print(f"   ❌ Missing sport icons: {missing_icons}")
                self.log_issue('MAJOR', 'Dashboard', 'Missing sport icons', 
                             'All 5 sport icons', f'Missing: {missing_icons}')
        else:
            self.log_issue('CRITICAL', 'Dashboard', 'Sport icon function missing', 
                         'get_sport_icon function', 'Function not found')
            print("   ❌ Sport icon function missing")
        
        # Check filter logic for 5 sports
        if 'len(selected_sports) < 5' in dashboard_content:
            print("   ✅ Filter logic updated for 5 sports")
        else:
            if 'len(selected_sports) < 3' in dashboard_content:
                print("   ❌ Filter logic still uses 3 sports (should be 5)")
                self.log_issue('MAJOR', 'Dashboard', 'Filter logic not updated', 
                             'len(selected_sports) < 5', 'len(selected_sports) < 3')
            else:
                print("   ⚠️  Filter logic pattern not found")
                self.log_issue('MINOR', 'Dashboard', 'Filter logic pattern unclear', 
                             'Clear filter logic', 'Pattern not found')
    
    def validate_sample_opportunities(self):
        """Validate that opportunities can be generated for new sports."""
        print("\n💰 VALIDATING SAMPLE OPPORTUNITIES")
        print("-" * 40)
        
        # Simulate opportunity generation query (simplified)
        opportunities_query = '''
            SELECT 
                s.name as sport,
                ht.name as home_team,
                at.name as away_team,
                f.start_time,
                f.status,
                p.model_name,
                p.probability,
                p.confidence
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            JOIN teams ht ON f.home_team_id = ht.id
            JOIN teams at ON f.away_team_id = at.id
            LEFT JOIN predictions p ON f.id = p.fixture_id
            WHERE f.sport_id IN (4, 5)
            AND f.start_time > datetime('now', '-1 day')
            ORDER BY f.start_time
            LIMIT 10
        '''
        
        opportunities = self.db.connection.execute(opportunities_query).fetchall()
        
        basketball_count = len([opp for opp in opportunities if opp[0] == 'basketball'])
        football_count = len([opp for opp in opportunities if opp[0] == 'american_football'])
        
        print(f"   Basketball opportunities: {basketball_count}")
        print(f"   American Football opportunities: {football_count}")
        
        if basketball_count > 0:
            print("   ✅ Basketball opportunities available")
        else:
            print("   ⚠️  No basketball opportunities found")
            self.log_issue('MINOR', 'Data', 'No basketball opportunities', 
                         '>0 opportunities', '0 opportunities')
        
        if football_count > 0:
            print("   ✅ American Football opportunities available")
        else:
            print("   ⚠️  No American Football opportunities found")
            self.log_issue('MINOR', 'Data', 'No American Football opportunities', 
                         '>0 opportunities', '0 opportunities')
        
        # Show sample opportunities
        if opportunities:
            print("\n   Sample opportunities:")
            for opp in opportunities[:3]:
                sport, home, away, time, status, model, prob, conf = opp
                print(f"   - {sport}: {home} vs {away} ({status})")
    
    def generate_report(self):
        """Generate comprehensive validation report."""
        print("\n" + "=" * 60)
        print("📊 DASHBOARD VALIDATION REPORT")
        print("=" * 60)
        
        # Count issues by severity
        critical_issues = [i for i in self.issues if i['severity'] == 'CRITICAL']
        major_issues = [i for i in self.issues if i['severity'] == 'MAJOR']
        minor_issues = [i for i in self.issues if i['severity'] == 'MINOR']
        
        print(f"Total Issues Found: {len(self.issues)}")
        print(f"  🔴 Critical: {len(critical_issues)}")
        print(f"  🟡 Major: {len(major_issues)}")
        print(f"  🟢 Minor: {len(minor_issues)}")
        print(f"Corrections Made: {len(self.corrections)}")
        
        # Overall status
        if len(critical_issues) == 0 and len(major_issues) == 0:
            print("\n🎉 OVERALL STATUS: PASS ✅")
            print("Dashboard is ready for production use")
        elif len(critical_issues) == 0:
            print("\n⚠️  OVERALL STATUS: PASS WITH WARNINGS")
            print("Dashboard is functional but has minor issues")
        else:
            print("\n❌ OVERALL STATUS: FAIL")
            print("Dashboard has critical issues that must be resolved")
        
        # Detailed issues
        if self.issues:
            print("\n📋 DETAILED ISSUES:")
            for i, issue in enumerate(self.issues, 1):
                severity_icon = {'CRITICAL': '🔴', 'MAJOR': '🟡', 'MINOR': '🟢'}[issue['severity']]
                print(f"\n{i}. {severity_icon} {issue['severity']} - {issue['location']}")
                print(f"   Description: {issue['description']}")
                print(f"   Expected: {issue['expected']}")
                print(f"   Actual: {issue['actual']}")
        
        # Corrections made
        if self.corrections:
            print("\n🔧 CORRECTIONS MADE:")
            for i, correction in enumerate(self.corrections, 1):
                print(f"{i}. {correction['description']}")
                print(f"   Action: {correction['action']}")
        
        return len(critical_issues) == 0 and len(major_issues) == 0
    
    def close(self):
        """Close database connection."""
        self.db.close()

def main():
    """Main validation function."""
    print("🎯 COMPREHENSIVE DASHBOARD VALIDATION")
    print("=" * 60)
    print("Validating Phase 2 enhancements integration...")
    print("=" * 60)
    
    validator = DashboardValidator()
    
    try:
        # Run all validations
        validator.validate_sports_configuration()
        validator.validate_team_data()
        validator.validate_fixture_data()
        validator.validate_prediction_data()
        validator.validate_dashboard_code()
        validator.validate_sample_opportunities()
        
        # Generate final report
        success = validator.generate_report()
        
        validator.close()
        return success
        
    except Exception as e:
        print(f"\n❌ Validation failed with error: {e}")
        import traceback
        traceback.print_exc()
        validator.close()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
