"""
Risk management module for StakeBrain.
Implements risk controls and position sizing limits.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import pandas as pd

logger = logging.getLogger(__name__)


class RiskManager:
    """Manages betting risk and position limits."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize risk manager.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.risk_config = config.get('risk', {})
        self.betting_config = config.get('betting', {})
        
        # Risk parameters
        self.max_correlation = self.risk_config.get('max_correlation', 0.7)
        self.max_exposure_per_event = self.risk_config.get('max_exposure_per_event', 0.05)
        self.stop_loss_threshold = self.risk_config.get('stop_loss_threshold', 0.15)
        self.max_daily_stakes = self.betting_config.get('max_daily_stakes', 10)
        self.max_drawdown = self.risk_config.get('max_drawdown', 0.1)
        
        # Tracking
        self.daily_bet_count = 0
        self.current_exposure = {}
        self.last_reset_date = datetime.now().date()
        
        logger.info("Risk manager initialized")
    
    def approve_bet(self, fixture: Dict[str, Any], stake: float, odds: float) -> bool:
        """
        Approve or reject a betting opportunity based on risk criteria.
        
        Args:
            fixture: Fixture information
            stake: Proposed stake amount
            odds: Betting odds
            
        Returns:
            True if bet is approved
        """
        # Reset daily counters if new day
        self._reset_daily_counters()
        
        # Check daily bet limit
        if not self._check_daily_limit():
            logger.info("Bet rejected: Daily limit reached")
            return False
        
        # Check exposure limits
        if not self._check_exposure_limit(fixture, stake):
            logger.info("Bet rejected: Exposure limit exceeded")
            return False
        
        # Check drawdown
        if not self._check_drawdown():
            logger.info("Bet rejected: Drawdown limit exceeded")
            return False
        
        # Check correlation with existing positions
        if not self._check_correlation(fixture):
            logger.info("Bet rejected: High correlation with existing positions")
            return False
        
        # Check odds reasonableness
        if not self._check_odds_limits(odds):
            logger.info(f"Bet rejected: Odds {odds} outside acceptable range")
            return False
        
        # All checks passed
        self._update_exposure(fixture, stake)
        self.daily_bet_count += 1
        
        logger.info(f"Bet approved: stake={stake}, exposure updated")
        return True
    
    def _reset_daily_counters(self) -> None:
        """Reset daily counters if new day."""
        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            self.daily_bet_count = 0
            self.last_reset_date = current_date
            logger.info("Daily counters reset")
    
    def _check_daily_limit(self) -> bool:
        """Check if daily bet limit is exceeded."""
        return self.daily_bet_count < self.max_daily_stakes
    
    def _check_exposure_limit(self, fixture: Dict[str, Any], stake: float) -> bool:
        """
        Check if bet would exceed exposure limits.
        
        Args:
            fixture: Fixture information
            stake: Proposed stake amount
            
        Returns:
            True if within limits
        """
        bankroll = self.betting_config.get('bankroll', 1000.0)
        max_exposure = bankroll * self.max_exposure_per_event
        
        # Get current exposure for this event
        fixture_id = fixture.get('id', 'unknown')
        current_exposure = self.current_exposure.get(fixture_id, 0.0)
        
        # Check if adding this stake would exceed limit
        total_exposure = current_exposure + stake
        
        return total_exposure <= max_exposure
    
    def _check_drawdown(self) -> bool:
        """
        Check if current drawdown exceeds threshold.
        
        Returns:
            True if drawdown is acceptable
        """
        try:
            # This would typically query the database for recent performance
            # For now, we'll assume drawdown is acceptable
            # In a real implementation, you'd calculate:
            # current_drawdown = (peak_bankroll - current_bankroll) / peak_bankroll
            current_drawdown = 0.0  # Placeholder
            
            return current_drawdown < self.stop_loss_threshold
            
        except Exception as e:
            logger.error(f"Error checking drawdown: {e}")
            return True  # Default to allowing bet if check fails
    
    def _check_correlation(self, fixture: Dict[str, Any]) -> bool:
        """
        Check correlation with existing positions.
        
        Args:
            fixture: Fixture information
            
        Returns:
            True if correlation is acceptable
        """
        # Simplified correlation check
        # In practice, this would analyze existing positions
        
        fixture_id = fixture.get('id')
        sport = fixture.get('sport_name', '')
        league = fixture.get('league_name', '')
        
        # Count existing positions in same sport/league
        same_sport_count = sum(1 for fid, exposure in self.current_exposure.items() 
                              if exposure > 0)  # Simplified check
        
        # Limit positions in same sport
        max_same_sport = 3
        
        return same_sport_count < max_same_sport
    
    def _check_odds_limits(self, odds: float) -> bool:
        """
        Check if odds are within acceptable range.
        
        Args:
            odds: Betting odds
            
        Returns:
            True if odds are acceptable
        """
        min_odds = self.betting_config.get('min_odds', 1.5)
        max_odds = self.betting_config.get('max_odds', 10.0)
        
        return min_odds <= odds <= max_odds
    
    def _update_exposure(self, fixture: Dict[str, Any], stake: float) -> None:
        """
        Update exposure tracking.
        
        Args:
            fixture: Fixture information
            stake: Stake amount
        """
        fixture_id = fixture.get('id', 'unknown')
        
        if fixture_id in self.current_exposure:
            self.current_exposure[fixture_id] += stake
        else:
            self.current_exposure[fixture_id] = stake
    
    def settle_bet(self, fixture_id: str, result: str, stake: float, 
                  payout: float = 0.0) -> None:
        """
        Settle a bet and update exposure.
        
        Args:
            fixture_id: Fixture identifier
            result: Bet result (win/lose/void)
            stake: Original stake
            payout: Payout amount (if won)
        """
        # Remove from current exposure
        if fixture_id in self.current_exposure:
            self.current_exposure[fixture_id] -= stake
            if self.current_exposure[fixture_id] <= 0:
                del self.current_exposure[fixture_id]
        
        logger.info(f"Bet settled: {fixture_id} {result} stake={stake} payout={payout}")
    
    def get_risk_summary(self) -> Dict[str, Any]:
        """
        Get current risk summary.
        
        Returns:
            Dictionary with risk metrics
        """
        total_exposure = sum(self.current_exposure.values())
        bankroll = self.betting_config.get('bankroll', 1000.0)
        
        return {
            'daily_bet_count': self.daily_bet_count,
            'max_daily_stakes': self.max_daily_stakes,
            'total_exposure': total_exposure,
            'exposure_percentage': total_exposure / bankroll if bankroll > 0 else 0,
            'active_positions': len(self.current_exposure),
            'max_exposure_per_event': self.max_exposure_per_event,
            'stop_loss_threshold': self.stop_loss_threshold
        }
    
    def check_emergency_stop(self) -> bool:
        """
        Check if emergency stop conditions are met.
        
        Returns:
            True if betting should be stopped
        """
        # Check severe drawdown
        if not self._check_drawdown():
            logger.warning("Emergency stop: Drawdown threshold exceeded")
            return True
        
        # Check excessive exposure
        total_exposure = sum(self.current_exposure.values())
        bankroll = self.betting_config.get('bankroll', 1000.0)
        
        if total_exposure > bankroll * 0.2:  # More than 20% exposed
            logger.warning("Emergency stop: Excessive exposure")
            return True
        
        return False
    
    def calculate_position_limit(self, current_positions: int) -> float:
        """
        Calculate position size limit based on current portfolio.
        
        Args:
            current_positions: Number of current positions
            
        Returns:
            Maximum position size as fraction of bankroll
        """
        base_limit = self.max_exposure_per_event
        
        # Reduce position size as number of positions increases
        if current_positions > 5:
            reduction_factor = 0.8 ** (current_positions - 5)
            return base_limit * reduction_factor
        
        return base_limit
    
    def validate_portfolio_risk(self, proposed_bets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Validate and filter proposed bets for portfolio risk.
        
        Args:
            proposed_bets: List of proposed betting opportunities
            
        Returns:
            Filtered list of approved bets
        """
        approved_bets = []
        temp_exposure = self.current_exposure.copy()
        temp_daily_count = self.daily_bet_count
        
        for bet in proposed_bets:
            # Simulate adding this bet
            fixture_id = bet.get('fixture_id', 'unknown')
            stake = bet.get('stake', 0)
            
            # Check if this bet would be approved
            if temp_daily_count < self.max_daily_stakes:
                current_fixture_exposure = temp_exposure.get(fixture_id, 0)
                bankroll = self.betting_config.get('bankroll', 1000.0)
                max_exposure = bankroll * self.max_exposure_per_event
                
                if current_fixture_exposure + stake <= max_exposure:
                    approved_bets.append(bet)
                    temp_exposure[fixture_id] = current_fixture_exposure + stake
                    temp_daily_count += 1
        
        logger.info(f"Portfolio risk validation: {len(proposed_bets)} -> {len(approved_bets)} bets")
        return approved_bets
