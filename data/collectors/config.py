"""
Configuration management for GitHub data source collectors.
Manages repository URLs, update schedules, and collection settings.
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Optional
from datetime import timedelta


@dataclass
class RepositoryConfig:
    """Configuration for a single GitHub repository data source."""
    name: str
    url: str
    license: str
    attribution: str
    rate_limit_delay: float = 1.0  # seconds between requests
    enabled: bool = True


@dataclass
class CollectorConfig:
    """Main configuration class for all data collectors."""
    
    # GitHub repository configurations
    REPOSITORIES = {
        'openfootball': RepositoryConfig(
            name='openfootball/football.json',
            url='https://raw.githubusercontent.com/openfootball/football.json/master',
            license='CC0-1.0 (Public Domain)',
            attribution='Data provided by openfootball.github.io',
            rate_limit_delay=0.5,
            enabled=True
        ),
        'tennis_atp': RepositoryConfig(
            name='JeffSackmann/tennis_atp',
            url='https://raw.githubusercontent.com/JeffSackmann/tennis_atp/master',
            license='CC BY-NC-SA 4.0',
            attribution='Data provided by Jeff Sackmann (tennis_atp)',
            rate_limit_delay=1.0,
            enabled=True
        ),
        'tennis_wta': RepositoryConfig(
            name='JeffSackmann/tennis_wta',
            url='https://raw.githubusercontent.com/JeffSackmann/tennis_wta/master',
            license='CC BY-NC-SA 4.0',
            attribution='Data provided by Jeff Sackmann (tennis_wta)',
            rate_limit_delay=1.0,
            enabled=True
        ),
        'football_api': RepositoryConfig(
            name='akshdeepsingh7/football-api',
            url='https://raw.githubusercontent.com/akshdeepsingh7/football-api/main',
            license='Public Domain',
            attribution='Data provided by akshdeepsingh7/football-api',
            rate_limit_delay=2.0,
            enabled=True
        ),
        'fpl_elo': RepositoryConfig(
            name='olbauday/FPL-Elo-Insights',
            url='https://raw.githubusercontent.com/olbauday/FPL-Elo-Insights/main',
            license='CC BY-NC-SA 4.0',
            attribution='Data provided by olbauday/FPL-Elo-Insights (CC BY-NC-SA 4.0)',
            rate_limit_delay=1.5,
            enabled=True
        ),

        # Basketball Data Sources (Phase 2)
        'nba_data': RepositoryConfig(
            name='shufinskiy/nba_data',
            url='https://raw.githubusercontent.com/shufinskiy/nba_data',
            license='Apache-2.0',
            attribution='Data provided by shufinskiy/nba_data (Apache-2.0)',
            rate_limit_delay=2.0,
            enabled=True
        ),
        'nba_api': RepositoryConfig(
            name='swar/nba_api',
            url='https://stats.nba.com/stats',  # NBA.com API endpoints
            license='MIT',
            attribution='Data provided via NBA.com APIs (swar/nba_api approach)',
            rate_limit_delay=1.0,
            enabled=True
        ),

        # American Football Data Sources (Phase 2)
        'nfl_data': RepositoryConfig(
            name='nflverse/nflverse-data',
            url='https://raw.githubusercontent.com/nflverse/nflverse-data',
            license='CC-BY-4.0',
            attribution='Data provided by nflverse/nflverse-data (CC-BY-4.0)',
            rate_limit_delay=2.0,
            enabled=True
        ),
        'nfl_fantasy': RepositoryConfig(
            name='hvpkod/NFL-Data',
            url='https://raw.githubusercontent.com/hvpkod/NFL-Data',
            license='MIT',
            attribution='Data provided by hvpkod/NFL-Data (MIT)',
            rate_limit_delay=1.5,
            enabled=True
        )
    }
    
    # Data collection settings
    MAX_RETRIES: int = 3
    TIMEOUT_SECONDS: int = 30
    BATCH_SIZE: int = 100
    
    # Database settings
    DUPLICATE_CHECK_ENABLED: bool = True
    DATA_VALIDATION_ENABLED: bool = True
    
    # Logging settings
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = 'data/collectors/collection.log'
    
    # Update schedules (in hours)
    UPDATE_INTERVALS = {
        'soccer_fixtures': 24,      # Daily updates for soccer fixtures
        'tennis_matches': 24,       # Daily updates for tennis matches
        'player_rankings': 168,     # Weekly updates for rankings
        'team_data': 720           # Monthly updates for team/player databases
    }
    
    @classmethod
    def get_repository(cls, repo_name: str) -> Optional[RepositoryConfig]:
        """Get configuration for a specific repository."""
        return cls.REPOSITORIES.get(repo_name)
    
    @classmethod
    def get_enabled_repositories(cls) -> Dict[str, RepositoryConfig]:
        """Get all enabled repository configurations."""
        return {name: config for name, config in cls.REPOSITORIES.items() 
                if config.enabled}
    
    @classmethod
    def get_update_interval(cls, data_type: str) -> timedelta:
        """Get update interval for a specific data type."""
        hours = cls.UPDATE_INTERVALS.get(data_type, 24)
        return timedelta(hours=hours)


# Environment-specific overrides
if os.getenv('STAKEBRAIN_ENV') == 'development':
    CollectorConfig.LOG_LEVEL = 'DEBUG'
    CollectorConfig.BATCH_SIZE = 50
elif os.getenv('STAKEBRAIN_ENV') == 'testing':
    CollectorConfig.LOG_LEVEL = 'WARNING'
    CollectorConfig.BATCH_SIZE = 10
    # Disable actual data collection in tests
    for repo_config in CollectorConfig.REPOSITORIES.values():
        repo_config.enabled = False
