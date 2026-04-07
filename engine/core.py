"""
Core betting engine for StakeBrain.
Orchestrates data collection, model predictions, and bet detection.
"""

import time
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from dataclasses import dataclass

from config.settings import load_config
from data.database import StakeBrainDB
from engine.value_detector import ValueDetector
from engine.stake_calculator import StakeCalculator
from engine.risk_manager import RiskManager


logger = logging.getLogger(__name__)


@dataclass
class BettingOpportunity:
    """Represents a potential betting opportunity."""
    fixture_id: int
    sport: str
    market_type: str
    selection: str
    odds: float
    model_probability: float
    edge: float
    confidence: float
    stake: float
    potential_return: float
    bookmaker: str
    social_signal_present: bool = False
    metadata: Dict[str, Any] = None


class StakeBrainEngine:
    """Main betting engine that orchestrates the entire system."""
    
    def __init__(self, config: Dict[str, Any], sport: str = "all", dry_run: bool = True):
        """
        Initialize the StakeBrain engine.
        
        Args:
            config: Configuration dictionary
            sport: Sport to focus on (soccer, tennis, greyhound, all)
            dry_run: If True, don't place actual bets
        """
        self.config = config
        self.sport = sport
        self.dry_run = dry_run
        self.running = False
        
        # Initialize components
        self.db = StakeBrainDB(config.get('database', {}).get('path', 'data/stakebrain.db'))
        self.value_detector = ValueDetector(config)
        self.stake_calculator = StakeCalculator(config)
        self.risk_manager = RiskManager(config)
        
        # Initialize sport-specific components
        self.scrapers = {}
        self.models = {}
        self.feature_engines = {}
        
        self._initialize_components()
        
        logger.info(f"StakeBrain engine initialized for {sport} (dry_run={dry_run})")
    
    def _initialize_components(self) -> None:
        """Initialize sport-specific components."""
        sports_to_load = [self.sport] if self.sport != "all" else ["soccer", "tennis", "greyhound"]
        
        for sport in sports_to_load:
            try:
                # Initialize scrapers
                if sport == "soccer":
                    from scrapers.soccer_scraper import SoccerScraper
                    self.scrapers[sport] = SoccerScraper(self.config)
                elif sport == "tennis":
                    from scrapers.tennis_scraper import TennisScraper
                    self.scrapers[sport] = TennisScraper(self.config)
                elif sport == "greyhound":
                    try:
                        from scrapers.greyhound_scraper import GreyhoundScraper
                        self.scrapers[sport] = GreyhoundScraper(self.config)
                    except ImportError:
                        logger.warning("GreyhoundScraper not available, using stats scraper only")

                    from scrapers.greyhound_stats_scraper import GreyhoundStatsScraper
                    self.greyhound_stats_scraper = GreyhoundStatsScraper(self.config)
                
                # Initialize models
                if sport == "soccer":
                    from models.soccer.ensemble import SoccerEnsemble
                    self.models[sport] = SoccerEnsemble(self.config)
                elif sport == "tennis":
                    from models.tennis.ensemble import TennisEnsemble
                    self.models[sport] = TennisEnsemble(self.config)
                elif sport == "greyhound":
                    from models.greyhound.ensemble import GreyhoundEnsemble
                    self.models[sport] = GreyhoundEnsemble(self.config)
                
                # Initialize feature engines
                if sport == "soccer":
                    from features.soccer.feature_engine import SoccerFeatureEngine
                    self.feature_engines[sport] = SoccerFeatureEngine(self.config)
                elif sport == "tennis":
                    from features.tennis.feature_engine import TennisFeatureEngine
                    self.feature_engines[sport] = TennisFeatureEngine(self.config)
                elif sport == "greyhound":
                    from features.greyhound.feature_engine import GreyhoundFeatureEngine
                    self.feature_engines[sport] = GreyhoundFeatureEngine(self.config)
                
                logger.info(f"Initialized components for {sport}")
                
            except ImportError as e:
                logger.warning(f"Could not initialize {sport} components: {e}")
    
    def run_live(self) -> None:
        """Run the engine in live mode."""
        logger.info("Starting StakeBrain in live mode")
        self.running = True
        
        # Start background threads
        data_thread = threading.Thread(target=self._data_collection_loop, daemon=True)
        betting_thread = threading.Thread(target=self._betting_loop, daemon=True)
        
        data_thread.start()
        betting_thread.start()
        
        try:
            while self.running:
                time.sleep(60)  # Main thread sleeps, workers do the job
        except KeyboardInterrupt:
            logger.info("Shutting down StakeBrain...")
            self.running = False
    
    def _data_collection_loop(self) -> None:
        """Background loop for data collection."""
        while self.running:
            try:
                self.collect_data()
                time.sleep(self.config.get('automation', {}).get('data_collection_interval', 3600))
            except Exception as e:
                logger.error(f"Error in data collection loop: {e}", exc_info=True)
                time.sleep(300)  # Wait 5 minutes before retrying
    
    def _betting_loop(self) -> None:
        """Background loop for bet detection and placement."""
        while self.running:
            try:
                opportunities = self.detect_opportunities()
                for opportunity in opportunities:
                    self.process_opportunity(opportunity)
                
                time.sleep(self.config.get('automation', {}).get('bet_check_interval', 300))
            except Exception as e:
                logger.error(f"Error in betting loop: {e}", exc_info=True)
                time.sleep(60)  # Wait 1 minute before retrying
    
    def collect_data(self) -> None:
        """Collect data from all sources."""
        logger.info("Starting data collection")
        
        for sport, scraper in self.scrapers.items():
            try:
                logger.info(f"Collecting {sport} data")
                
                # Collect fixtures
                fixtures = scraper.get_upcoming_fixtures()
                for fixture in fixtures:
                    self._store_fixture(fixture, sport)
                
                # Collect odds
                odds_data = scraper.get_odds()
                for odds in odds_data:
                    self._store_odds(odds)
                
                # Collect match statistics
                stats = scraper.get_match_statistics()
                for stat in stats:
                    self._store_match_stat(stat)
                
                logger.info(f"Completed {sport} data collection")
                
            except Exception as e:
                logger.error(f"Error collecting {sport} data: {e}", exc_info=True)
        
        # Collect social media signals
        try:
            from social_monitor.monitor import SocialMonitor
            social_monitor = SocialMonitor(self.config)
            signals = social_monitor.get_recent_signals()
            for signal in signals:
                self._store_social_signal(signal)
        except Exception as e:
            logger.error(f"Error collecting social signals: {e}", exc_info=True)
    
    def detect_opportunities(self) -> List[BettingOpportunity]:
        """Detect betting opportunities."""
        opportunities = []
        
        # Get upcoming fixtures
        start_time = datetime.now()
        end_time = start_time + timedelta(hours=24)
        fixtures = self.db.get_fixtures(start_date=start_time, end_date=end_time)
        
        for _, fixture in fixtures.iterrows():
            try:
                sport = fixture['sport_name']
                if sport not in self.models:
                    continue

                # Ensure fresh data for greyhound races
                if sport == 'greyhound':
                    # Extract greyhound IDs from fixture
                    greyhound_ids = []
                    if fixture.get('home_team_id'):
                        greyhound_ids.append(fixture['home_team_id'])
                    if fixture.get('away_team_id'):
                        greyhound_ids.append(fixture['away_team_id'])

                    # Get all participants for greyhound races (multiple participants)
                    if 'participants' in fixture:
                        participant_ids = [p.get('team_id') for p in fixture['participants'] if p.get('team_id')]
                        greyhound_ids.extend(participant_ids)

                    if greyhound_ids:
                        logger.debug(f"Ensuring fresh data for {len(greyhound_ids)} greyhounds in race {fixture['id']}")
                        update_results = self.ensure_fresh_greyhound_data(greyhound_ids)

                        if update_results.get('updated_count', 0) > 0:
                            logger.info(f"Updated {update_results['updated_count']} greyhounds for race {fixture['id']}")

                # Generate features
                features = self.feature_engines[sport].generate_features(fixture)

                # Get model predictions
                predictions = self.models[sport].predict(features)
                
                # Get latest odds
                odds_df = self.db.get_latest_odds(fixture['id'])
                
                # Check for value bets
                for _, odds_row in odds_df.iterrows():
                    market_type = odds_row['market_type']
                    selection = odds_row['selection']
                    
                    if selection in predictions:
                        model_prob = predictions[selection]
                        odds = odds_row['odds']
                        
                        # Calculate edge
                        edge = self.value_detector.calculate_edge(model_prob, odds)
                        
                        if self.value_detector.is_value_bet(edge, model_prob, odds):
                            # Calculate stake
                            stake = self.stake_calculator.calculate_stake(
                                edge, model_prob, odds
                            )
                            
                            # Check risk management
                            if self.risk_manager.approve_bet(fixture, stake, odds):
                                # Check for social signals
                                social_signal = self._has_social_signal(fixture['id'])
                                
                                opportunity = BettingOpportunity(
                                    fixture_id=fixture['id'],
                                    sport=sport,
                                    market_type=market_type,
                                    selection=selection,
                                    odds=odds,
                                    model_probability=model_prob,
                                    edge=edge,
                                    confidence=predictions.get(f"{selection}_confidence", 0.5),
                                    stake=stake,
                                    potential_return=stake * odds,
                                    bookmaker=odds_row['bookmaker'],
                                    social_signal_present=social_signal
                                )
                                
                                opportunities.append(opportunity)
                                logger.info(f"Found opportunity: {sport} {selection} edge={edge:.3f}")
                
            except Exception as e:
                logger.error(f"Error processing fixture {fixture['id']}: {e}", exc_info=True)
        
        return opportunities
    
    def process_opportunity(self, opportunity: BettingOpportunity) -> None:
        """Process a betting opportunity."""
        logger.info(f"Processing opportunity: {opportunity.sport} {opportunity.selection}")
        
        if self.dry_run:
            logger.info(f"DRY RUN: Would place bet - {opportunity}")
            # Store as simulated bet
            self._store_bet(opportunity, simulated=True)
        else:
            # Place actual bet
            success = self._place_bet(opportunity)
            if success:
                self._store_bet(opportunity, simulated=False)
    
    def _store_fixture(self, fixture_data: Dict[str, Any], sport: str) -> None:
        """Store fixture in database."""
        try:
            # Get or create sport ID
            sport_id = self.db.insert_sport(sport)
            fixture_data['sport_id'] = sport_id
            
            # Get or create league ID if provided
            if 'league' in fixture_data:
                league_id = self.db.insert_league(sport_id, fixture_data['league'])
                fixture_data['league_id'] = league_id
            
            # Get or create team IDs for team sports
            if 'home_team' in fixture_data:
                home_team_id = self.db.insert_team(fixture_data['home_team'], sport_id)
                fixture_data['home_team_id'] = home_team_id
            
            if 'away_team' in fixture_data:
                away_team_id = self.db.insert_team(fixture_data['away_team'], sport_id)
                fixture_data['away_team_id'] = away_team_id
            
            self.db.insert_fixture(fixture_data)
            
        except Exception as e:
            logger.error(f"Error storing fixture: {e}", exc_info=True)
    
    def _store_odds(self, odds_data: Dict[str, Any]) -> None:
        """Store odds in database."""
        try:
            self.db.insert_odds(odds_data)
        except Exception as e:
            logger.error(f"Error storing odds: {e}", exc_info=True)
    
    def _store_match_stat(self, stat_data: Dict[str, Any]) -> None:
        """Store match statistic in database."""
        try:
            # Implementation depends on stat_data structure
            pass
        except Exception as e:
            logger.error(f"Error storing match stat: {e}", exc_info=True)
    
    def _store_social_signal(self, signal_data: Dict[str, Any]) -> None:
        """Store social signal in database."""
        try:
            # Implementation depends on signal_data structure
            pass
        except Exception as e:
            logger.error(f"Error storing social signal: {e}", exc_info=True)
    
    def _store_bet(self, opportunity: BettingOpportunity, simulated: bool = False) -> None:
        """Store bet in database."""
        try:
            bet_data = {
                'fixture_id': opportunity.fixture_id,
                'market_type': opportunity.market_type,
                'selection': opportunity.selection,
                'odds': opportunity.odds,
                'stake': opportunity.stake,
                'potential_return': opportunity.potential_return,
                'edge': opportunity.edge,
                'model_probability': opportunity.model_probability,
                'bookmaker': opportunity.bookmaker,
                'social_signal_present': opportunity.social_signal_present,
                'metadata': {
                    'simulated': simulated,
                    'confidence': opportunity.confidence,
                    'sport': opportunity.sport
                }
            }
            
            self.db.insert_bet(bet_data)
            logger.info(f"Stored bet: {opportunity.selection} stake={opportunity.stake}")
            
        except Exception as e:
            logger.error(f"Error storing bet: {e}", exc_info=True)
    
    def _has_social_signal(self, fixture_id: int) -> bool:
        """Check if fixture has recent social signals."""
        # Implementation would check social_signals table
        return False
    
    def _place_bet(self, opportunity: BettingOpportunity) -> bool:
        """Place actual bet (placeholder for real implementation)."""
        # This would integrate with betting APIs like Betfair
        logger.warning("Actual bet placement not implemented yet")
        return False
    
    def collect_data_only(self) -> None:
        """Run data collection only (no betting)."""
        logger.info("Running data collection only")
        self.collect_data()
        logger.info("Data collection completed")
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        return self.db.get_performance_summary()

    def update_greyhound_data(self) -> Dict[str, Any]:
        """
        Update greyhound statistics from external sources using the automated collector.

        Returns:
            Dictionary with update statistics
        """
        logger.info("Starting greyhound data update via automated collector")

        try:
            from automation.greyhound_data_collector import GreyhoundDataCollector

            # Initialize collector
            collector = GreyhoundDataCollector(self.config)

            if not collector.initialize_components():
                logger.error("Failed to initialize greyhound data collector")
                return {'success': False, 'error': 'Collector initialization failed'}

            # Run collection
            stats = collector.collect_all_greyhound_data()

            # Update models with new data if available
            if stats['successful_updates'] > 0 and 'greyhound' in self.models:
                self._update_greyhound_models_from_database()

            # Cleanup
            collector.cleanup()

            logger.info(f"Greyhound data update completed: {stats['successful_updates']} successful updates")
            return stats

        except Exception as e:
            logger.error(f"Error during greyhound data update: {e}")
            return {'success': False, 'error': str(e)}

    def _update_greyhound_models_from_database(self) -> None:
        """Update greyhound models with data from the database."""
        try:
            from data.greyhound_stats_dao import GreyhoundStatsDAO

            dao = GreyhoundStatsDAO(self.db.connection)
            greyhound_model = self.models.get('greyhound')

            if not greyhound_model or not hasattr(greyhound_model, 'bradley_terry_model'):
                logger.warning("Greyhound Bradley-Terry model not available")
                return

            # Get all greyhound teams with recent data
            cursor = self.db.connection.execute("""
                SELECT t.id, t.name
                FROM teams t
                JOIN sports s ON t.sport_id = s.id
                JOIN greyhound_stats gs ON t.id = gs.team_id
                WHERE s.name = 'greyhound'
                AND gs.last_updated > datetime('now', '-7 days')
            """)

            teams_with_data = cursor.fetchall()
            updated_models = 0

            for team_id, team_name in teams_with_data:
                try:
                    # Get stats from database
                    stats = dao.get_greyhound_stats(team_id)

                    if stats:
                        # Update Bradley-Terry model
                        greyhound_model.bradley_terry_model.update_greyhound_stats(
                            str(team_id), stats
                        )
                        updated_models += 1

                except Exception as e:
                    logger.warning(f"Error updating model for {team_name}: {e}")
                    continue

            logger.info(f"Updated {updated_models} greyhound models from database")

        except Exception as e:
            logger.error(f"Error updating greyhound models from database: {e}")

    def ensure_fresh_greyhound_data(self, greyhound_ids: List[int]) -> Dict[str, Any]:
        """
        Ensure greyhound data is fresh before generating predictions.

        Args:
            greyhound_ids: List of greyhound team IDs that will be used in predictions

        Returns:
            Dictionary with update results
        """
        logger.info(f"Ensuring fresh data for {len(greyhound_ids)} greyhounds")

        try:
            from engine.realtime_updater import create_realtime_updater

            # Create real-time updater
            updater = create_realtime_updater(self.config)

            # Check and update stale data
            results = updater.check_and_update_stale_data(greyhound_ids)

            # Update models if any data was updated
            if results['updated_count'] > 0:
                logger.info(f"Updated {results['updated_count']} greyhounds, refreshing models")
                self._update_greyhound_models_from_database()

            # Cleanup
            updater.cleanup()

            return results

        except Exception as e:
            logger.error(f"Error ensuring fresh greyhound data: {e}")
            return {'error': str(e), 'checked_count': len(greyhound_ids)}

    def get_greyhound_data_freshness(self) -> Dict[str, Any]:
        """Get data freshness report for all greyhounds."""
        try:
            from engine.realtime_updater import create_realtime_updater

            updater = create_realtime_updater(self.config)
            report = updater.get_data_freshness_report()
            updater.cleanup()

            return report

        except Exception as e:
            logger.error(f"Error getting data freshness report: {e}")
            return {'error': str(e)}

    def shutdown(self) -> None:
        """Shutdown the engine."""
        self.running = False
        self.db.close()
        logger.info("StakeBrain engine shutdown complete")
