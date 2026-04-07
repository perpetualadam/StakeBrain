"""
Stake calculation module for StakeBrain.
Implements various staking strategies including Kelly criterion.
"""

import logging
from typing import Dict, Any, Optional
import numpy as np

logger = logging.getLogger(__name__)


class StakeCalculator:
    """Calculates optimal stake sizes for betting opportunities."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize stake calculator.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.betting_config = config.get('betting', {})
        
        # Staking parameters
        self.bankroll = self.betting_config.get('bankroll', 1000.0)
        self.max_stake_pct = self.betting_config.get('max_stake_pct', 0.02)
        self.kelly_fraction = self.betting_config.get('kelly_fraction', 0.25)
        self.stake_strategy = self.betting_config.get('stake_strategy', 'kelly')
        self.min_stake = 1.0  # Minimum stake amount
        self.max_stake = self.bankroll * self.max_stake_pct
        
        logger.info(f"Stake calculator initialized: strategy={self.stake_strategy}, "
                   f"bankroll={self.bankroll}, max_stake_pct={self.max_stake_pct}")
    
    def calculate_stake(self, edge: float, probability: float, odds: float,
                       confidence: float = 1.0) -> float:
        """
        Calculate optimal stake for a betting opportunity.
        
        Args:
            edge: Betting edge
            probability: Model probability
            odds: Decimal odds
            confidence: Model confidence (0-1)
            
        Returns:
            Stake amount
        """
        if edge <= 0 or probability <= 0 or odds <= 1:
            return 0.0
        
        if self.stake_strategy == 'kelly':
            stake = self._kelly_stake(edge, probability, odds, confidence)
        elif self.stake_strategy == 'fixed':
            stake = self._fixed_stake()
        elif self.stake_strategy == 'percentage':
            stake = self._percentage_stake(edge, confidence)
        else:
            logger.warning(f"Unknown stake strategy: {self.stake_strategy}")
            stake = self._kelly_stake(edge, probability, odds, confidence)
        
        # Apply constraints
        stake = self._apply_constraints(stake)
        
        return stake
    
    def _kelly_stake(self, edge: float, probability: float, odds: float,
                    confidence: float) -> float:
        """
        Calculate Kelly criterion stake.
        
        Args:
            edge: Betting edge
            probability: Win probability
            odds: Decimal odds
            confidence: Model confidence
            
        Returns:
            Kelly stake amount
        """
        # Kelly formula: f = (bp - q) / b
        # where b = odds - 1, p = probability, q = 1 - p
        
        b = odds - 1  # Net odds
        q = 1 - probability
        
        if b <= 0:
            return 0.0
        
        kelly_fraction = (b * probability - q) / b
        
        if kelly_fraction <= 0:
            return 0.0
        
        # Apply fractional Kelly for risk management
        kelly_fraction *= self.kelly_fraction
        
        # Adjust for confidence
        kelly_fraction *= confidence
        
        # Calculate stake
        stake = self.bankroll * kelly_fraction
        
        return stake
    
    def _fixed_stake(self) -> float:
        """
        Calculate fixed stake amount.
        
        Returns:
            Fixed stake amount
        """
        fixed_amount = self.betting_config.get('fixed_stake', 10.0)
        return fixed_amount
    
    def _percentage_stake(self, edge: float, confidence: float) -> float:
        """
        Calculate percentage-based stake.
        
        Args:
            edge: Betting edge
            confidence: Model confidence
            
        Returns:
            Percentage-based stake
        """
        base_percentage = self.betting_config.get('base_percentage', 0.01)
        
        # Scale by edge and confidence
        percentage = base_percentage * (1 + edge) * confidence
        
        stake = self.bankroll * percentage
        
        return stake
    
    def _apply_constraints(self, stake: float) -> float:
        """
        Apply stake constraints.
        
        Args:
            stake: Raw stake amount
            
        Returns:
            Constrained stake amount
        """
        # Minimum stake
        if stake < self.min_stake:
            return 0.0  # Don't bet if below minimum
        
        # Maximum stake
        stake = min(stake, self.max_stake)
        
        # Round to reasonable precision
        stake = round(stake, 2)
        
        return stake
    
    def update_bankroll(self, new_bankroll: float) -> None:
        """
        Update bankroll amount.
        
        Args:
            new_bankroll: New bankroll amount
        """
        old_bankroll = self.bankroll
        self.bankroll = new_bankroll
        self.max_stake = self.bankroll * self.max_stake_pct
        
        logger.info(f"Bankroll updated: {old_bankroll} -> {new_bankroll}")
    
    def calculate_position_size(self, opportunities: list) -> Dict[str, float]:
        """
        Calculate position sizes for multiple opportunities.
        
        Args:
            opportunities: List of betting opportunities
            
        Returns:
            Dictionary mapping opportunity ID to stake
        """
        if not opportunities:
            return {}
        
        total_kelly = sum(
            self._calculate_raw_kelly(opp.get('edge', 0), 
                                    opp.get('model_probability', 0),
                                    opp.get('odds', 2.0))
            for opp in opportunities
        )
        
        # If total Kelly exceeds safe limit, scale down proportionally
        max_total_kelly = 0.1  # Maximum 10% of bankroll across all bets
        
        if total_kelly > max_total_kelly:
            scale_factor = max_total_kelly / total_kelly
        else:
            scale_factor = 1.0
        
        position_sizes = {}
        
        for i, opp in enumerate(opportunities):
            raw_kelly = self._calculate_raw_kelly(
                opp.get('edge', 0),
                opp.get('model_probability', 0),
                opp.get('odds', 2.0)
            )
            
            scaled_kelly = raw_kelly * scale_factor * self.kelly_fraction
            stake = self.bankroll * scaled_kelly
            stake = self._apply_constraints(stake)
            
            position_sizes[f"opp_{i}"] = stake
        
        return position_sizes
    
    def _calculate_raw_kelly(self, edge: float, probability: float, odds: float) -> float:
        """
        Calculate raw Kelly fraction without adjustments.
        
        Args:
            edge: Betting edge
            probability: Win probability
            odds: Decimal odds
            
        Returns:
            Raw Kelly fraction
        """
        if edge <= 0 or probability <= 0 or odds <= 1:
            return 0.0
        
        b = odds - 1
        q = 1 - probability
        
        if b <= 0:
            return 0.0
        
        kelly_fraction = (b * probability - q) / b
        
        return max(0.0, kelly_fraction)
    
    def calculate_risk_adjusted_stake(self, edge: float, probability: float,
                                    odds: float, volatility: float = 0.1) -> float:
        """
        Calculate risk-adjusted stake considering volatility.
        
        Args:
            edge: Betting edge
            probability: Win probability
            odds: Decimal odds
            volatility: Estimated volatility of returns
            
        Returns:
            Risk-adjusted stake
        """
        base_stake = self._kelly_stake(edge, probability, odds, 1.0)
        
        # Adjust for volatility
        volatility_factor = 1.0 / (1.0 + volatility)
        adjusted_stake = base_stake * volatility_factor
        
        return self._apply_constraints(adjusted_stake)
    
    def get_stake_summary(self) -> Dict[str, Any]:
        """
        Get summary of staking configuration.
        
        Returns:
            Dictionary with staking parameters
        """
        return {
            'strategy': self.stake_strategy,
            'bankroll': self.bankroll,
            'max_stake_pct': self.max_stake_pct,
            'max_stake': self.max_stake,
            'kelly_fraction': self.kelly_fraction,
            'min_stake': self.min_stake
        }
