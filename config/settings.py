"""
Configuration management for StakeBrain.
Handles loading and validation of YAML configuration files.
"""

import yaml
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class BettingConfig:
    """Betting configuration parameters."""
    min_edge: float = 0.05
    max_stake_pct: float = 0.02
    kelly_fraction: float = 0.25
    min_odds: float = 1.5
    max_odds: float = 10.0
    bankroll: float = 1000.0
    max_daily_stakes: int = 10


@dataclass
class ModelConfig:
    """Model configuration parameters."""
    retrain_frequency: int = 7  # days
    min_training_samples: int = 100
    validation_split: float = 0.2
    feature_selection: bool = True
    ensemble_weights: Dict[str, float] = None


@dataclass
class ScrapingConfig:
    """Web scraping configuration."""
    request_delay: float = 1.0
    max_retries: int = 3
    timeout: int = 30
    user_agents_rotation: bool = True
    proxy_enabled: bool = False


@dataclass
class SocialConfig:
    """Social media monitoring configuration."""
    twitter_enabled: bool = True
    reddit_enabled: bool = True
    telegram_enabled: bool = False
    update_frequency: int = 300  # seconds
    sentiment_threshold: float = 0.5


def load_config(config_path: str = "config/config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Configuration dictionary
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is invalid
    """
    config_file = Path(config_path)
    
    if not config_file.exists():
        logger.warning(f"Config file {config_path} not found, creating default")
        create_default_config(config_path)
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # Validate and set defaults
        config = validate_config(config)
        
        # Load environment variables for sensitive data
        config = load_env_variables(config)
        
        logger.info(f"Configuration loaded from {config_path}")
        return config
        
    except yaml.YAMLError as e:
        logger.error(f"Error parsing YAML config: {e}")
        raise
    except Exception as e:
        logger.error(f"Error loading config: {e}")
        raise


def validate_config(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate configuration and set defaults.
    
    Args:
        config: Raw configuration dictionary
        
    Returns:
        Validated configuration dictionary
    """
    # Set default sections if missing
    default_sections = {
        'betting': {},
        'models': {},
        'scraping': {},
        'social': {},
        'apis': {},
        'database': {},
        'logging': {}
    }
    
    for section, defaults in default_sections.items():
        if section not in config:
            config[section] = defaults
    
    # Validate betting parameters
    betting = config['betting']
    if 'min_edge' not in betting:
        betting['min_edge'] = 0.05
    if 'max_stake_pct' not in betting:
        betting['max_stake_pct'] = 0.02
    if 'kelly_fraction' not in betting:
        betting['kelly_fraction'] = 0.25
    
    # Validate model parameters
    models = config['models']
    for sport in ['soccer', 'tennis', 'greyhound']:
        if sport not in models:
            models[sport] = {}
    
    # Validate logging
    if 'level' not in config['logging']:
        config['logging']['level'] = 'INFO'
    
    return config


def load_env_variables(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Load sensitive configuration from environment variables.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        Updated configuration with environment variables
    """
    # API Keys from environment
    env_mappings = {
        'TWITTER_BEARER_TOKEN': ['apis', 'twitter', 'bearer_token'],
        'BETFAIR_APP_KEY': ['apis', 'betfair', 'app_key'],
        'BETFAIR_USERNAME': ['apis', 'betfair', 'username'],
        'BETFAIR_PASSWORD': ['apis', 'betfair', 'password'],
        'REDDIT_CLIENT_ID': ['apis', 'reddit', 'client_id'],
        'REDDIT_CLIENT_SECRET': ['apis', 'reddit', 'client_secret'],
        'TELEGRAM_BOT_TOKEN': ['apis', 'telegram', 'bot_token'],
        'DATABASE_URL': ['database', 'url'],
        'STAKEBRAIN_BANKROLL': ['betting', 'bankroll']
    }
    
    for env_var, config_path in env_mappings.items():
        value = os.getenv(env_var)
        if value:
            # Navigate to nested config location
            current = config
            for key in config_path[:-1]:
                if key not in current:
                    current[key] = {}
                current = current[key]
            
            # Set the value, converting to appropriate type
            if env_var == 'STAKEBRAIN_BANKROLL':
                current[config_path[-1]] = float(value)
            else:
                current[config_path[-1]] = value
    
    return config


def create_default_config(config_path: str) -> None:
    """
    Create a default configuration file.
    
    Args:
        config_path: Path where to create the config file
    """
    default_config = {
        'betting': {
            'min_edge': 0.05,
            'max_stake_pct': 0.02,
            'kelly_fraction': 0.25,
            'min_odds': 1.5,
            'max_odds': 10.0,
            'bankroll': 1000.0,
            'max_daily_stakes': 10
        },
        'models': {
            'soccer': {
                'poisson_weight': 0.4,
                'xg_weight': 0.3,
                'elo_weight': 0.3,
                'retrain_days': 7
            },
            'tennis': {
                'elo_weight': 0.6,
                'fatigue_weight': 0.2,
                'surface_weight': 0.2,
                'retrain_days': 7
            },
            'greyhound': {
                'bradley_terry_weight': 0.5,
                'form_weight': 0.3,
                'trap_weight': 0.2,
                'retrain_days': 3
            }
        },
        'scraping': {
            'request_delay': 1.0,
            'max_retries': 3,
            'timeout': 30,
            'user_agents_rotation': True
        },
        'social': {
            'twitter_enabled': True,
            'reddit_enabled': True,
            'telegram_enabled': False,
            'update_frequency': 300,
            'sentiment_threshold': 0.5
        },
        'apis': {
            'twitter': {
                'bearer_token': 'your_twitter_bearer_token_here'
            },
            'betfair': {
                'app_key': 'your_betfair_app_key_here',
                'username': 'your_betfair_username_here',
                'password': 'your_betfair_password_here'
            },
            'reddit': {
                'client_id': 'your_reddit_client_id_here',
                'client_secret': 'your_reddit_client_secret_here'
            }
        },
        'database': {
            'type': 'sqlite',
            'path': 'data/stakebrain.db'
        },
        'logging': {
            'level': 'INFO',
            'file': 'logs/stakebrain.log'
        }
    }
    
    # Create config directory if it doesn't exist
    config_file = Path(config_path)
    config_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(config_file, 'w', encoding='utf-8') as f:
        yaml.dump(default_config, f, default_flow_style=False, indent=2)
    
    logger.info(f"Default configuration created at {config_path}")


def get_sport_config(config: Dict[str, Any], sport: str) -> Dict[str, Any]:
    """
    Get sport-specific configuration.
    
    Args:
        config: Main configuration dictionary
        sport: Sport name (soccer, tennis, greyhound)
        
    Returns:
        Sport-specific configuration
    """
    return config.get('models', {}).get(sport, {})


def update_config(config_path: str, updates: Dict[str, Any]) -> None:
    """
    Update configuration file with new values.
    
    Args:
        config_path: Path to configuration file
        updates: Dictionary of updates to apply
    """
    config = load_config(config_path)
    
    # Deep merge updates
    def deep_merge(base: dict, updates: dict) -> dict:
        for key, value in updates.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                deep_merge(base[key], value)
            else:
                base[key] = value
        return base
    
    config = deep_merge(config, updates)
    
    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config, f, default_flow_style=False, indent=2)
    
    logger.info(f"Configuration updated at {config_path}")
