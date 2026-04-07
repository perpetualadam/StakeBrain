"""
American Football prediction models for StakeBrain.
"""

from .elo_model import AmericanFootballEloModel
from .ensemble import AmericanFootballEnsemble

__all__ = ['AmericanFootballEloModel', 'AmericanFootballEnsemble']
