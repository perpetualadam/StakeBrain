# Data Collectors Package
# GitHub Data Source Integration for StakeBrain
# 
# This package contains data collection modules for integrating free GitHub repositories
# providing soccer and tennis data into the StakeBrain system.
#
# Data Sources:
# - openfootball/football.json: Soccer fixtures and results (CC0-1.0 License)
# - JeffSackmann/tennis_atp: ATP tennis data (CC BY-NC-SA 4.0 License)  
# - JeffSackmann/tennis_wta: WTA tennis data (CC BY-NC-SA 4.0 License)

__version__ = "1.0.0"
__author__ = "StakeBrain Development Team"

from .base_collector import BaseDataCollector
from .config import CollectorConfig

__all__ = ['BaseDataCollector', 'CollectorConfig']
