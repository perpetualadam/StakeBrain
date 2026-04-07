"""
Value detection module for StakeBrain.
Identifies betting opportunities with positive expected value.
"""

import logging
from typing import Dict, Any, List, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class ValueDetector:
    """Detects value betting opportunities."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize value detector.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.betting_config = config.get('betting', {})
        
        # Betting thresholds
        self.min_edge = self.betting_config.get('min_edge', 0.05)
        self.min_odds = self.betting_config.get('min_odds', 1.5)
        self.max_odds = self.betting_config.get('max_odds', 10.0)
        self.min_probability = 0.1  # Don't bet on very unlikely events
        self.max_probability = 0.9  # Don't bet on very likely events
        
        logger.info(f"Value detector initialized with min_edge={self.min_edge}")
    
    def calculate_edge(self, model_probability: float, odds: float) -> float:
        """
        Calculate the edge of a bet.
        
        Edge = (Model Probability × Odds) - 1
        
        Args:
            model_probability: Model's estimated probability
            odds: Bookmaker odds
            
        Returns:
            Edge value (positive indicates value bet)
        """
        if model_probability <= 0 or odds <= 1:
            return -1.0
        
        edge = (model_probability * odds) - 1.0
        return edge
    
    def calculate_implied_probability(self, odds: float) -> float:
        """
        Calculate implied probability from odds.
        
        Args:
            odds: Decimal odds
            
        Returns:
            Implied probability
        """
        if odds <= 1:
            return 0.0
        
        return 1.0 / odds
    
    def calculate_overround(self, odds_list: List[float]) -> float:
        """
        Calculate bookmaker overround (margin).
        
        Args:
            odds_list: List of odds for all outcomes
            
        Returns:
            Overround percentage
        """
        if not odds_list:
            return 0.0
        
        implied_probs = [self.calculate_implied_probability(odds) for odds in odds_list]
        overround = sum(implied_probs) - 1.0
        return overround
    
    def is_value_bet(self, edge: float, model_probability: float, odds: float) -> bool:
        """
        Determine if a bet represents value.
        
        Args:
            edge: Calculated edge
            model_probability: Model's probability estimate
            odds: Bookmaker odds
            
        Returns:
            True if bet has value
        """
        # Check basic thresholds
        if edge < self.min_edge:
            return False
        
        if odds < self.min_odds or odds > self.max_odds:
            return False
        
        if model_probability < self.min_probability or model_probability > self.max_probability:
            return False
        
        # Additional value checks
        implied_prob = self.calculate_implied_probability(odds)
        prob_difference = model_probability - implied_prob
        
        # Require significant probability difference
        if prob_difference < 0.02:  # At least 2% difference
            return False
        
        return True
    
    def calculate_kelly_fraction(self, edge: float, odds: float) -> float:
        """
        Calculate Kelly criterion fraction.
        
        Kelly% = (bp - q) / b
        where:
        b = odds - 1 (net odds)
        p = probability of winning
        q = probability of losing (1 - p)
        
        Args:
            edge: Betting edge
            odds: Decimal odds
            
        Returns:
            Kelly fraction (0-1)
        """
        if edge <= 0 or odds <= 1:
            return 0.0
        
        # Calculate probability from edge
        # edge = (p * odds) - 1
        # p = (edge + 1) / odds
        probability = (edge + 1) / odds
        
        if probability <= 0 or probability >= 1:
            return 0.0
        
        b = odds - 1  # Net odds
        q = 1 - probability
        
        kelly_fraction = (b * probability - q) / b
        
        # Ensure non-negative
        return max(0.0, kelly_fraction)
    
    def adjust_for_confidence(self, edge: float, confidence: float) -> float:
        """
        Adjust edge based on model confidence.
        
        Args:
            edge: Raw edge calculation
            confidence: Model confidence (0-1)
            
        Returns:
            Confidence-adjusted edge
        """
        if confidence <= 0:
            return 0.0
        
        # Reduce edge for low confidence predictions
        confidence_factor = min(1.0, confidence)
        adjusted_edge = edge * confidence_factor
        
        return adjusted_edge
    
    def filter_correlated_bets(self, opportunities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter out highly correlated betting opportunities.
        
        Args:
            opportunities: List of betting opportunities
            
        Returns:
            Filtered list with reduced correlation
        """
        if len(opportunities) <= 1:
            return opportunities
        
        max_correlation = self.config.get('risk', {}).get('max_correlation', 0.7)
        filtered = []
        
        for opp in opportunities:
            is_correlated = False
            
            for existing in filtered:
                # Check if same fixture
                if opp['fixture_id'] == existing['fixture_id']:
                    # Keep the one with higher edge
                    if opp['edge'] > existing['edge']:
                        filtered.remove(existing)
                        break
                    else:
                        is_correlated = True
                        break
                
                # Check if same teams/players in different fixtures
                correlation = self._calculate_correlation(opp, existing)
                if correlation > max_correlation:
                    is_correlated = True
                    break
            
            if not is_correlated:
                filtered.append(opp)
        
        return filtered
    
    def _calculate_correlation(self, opp1: Dict[str, Any], opp2: Dict[str, Any]) -> float:
        """
        Calculate correlation between two betting opportunities.
        
        Args:
            opp1: First opportunity
            opp2: Second opportunity
            
        Returns:
            Correlation coefficient (0-1)
        """
        # Simple correlation based on common factors
        correlation = 0.0
        
        # Same sport increases correlation
        if opp1.get('sport') == opp2.get('sport'):
            correlation += 0.2
        
        # Same league/competition increases correlation
        if opp1.get('league') == opp2.get('league'):
            correlation += 0.3
        
        # Same teams/players increases correlation significantly
        teams1 = set([opp1.get('home_team'), opp1.get('away_team')])
        teams2 = set([opp2.get('home_team'), opp2.get('away_team')])
        
        if teams1 & teams2:  # Common teams
            correlation += 0.5
        
        return min(1.0, correlation)
    
    def rank_opportunities(self, opportunities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Rank betting opportunities by attractiveness.
        
        Args:
            opportunities: List of opportunities
            
        Returns:
            Sorted list (best opportunities first)
        """
        def opportunity_score(opp):
            """Calculate composite score for opportunity."""
            edge = opp.get('edge', 0)
            confidence = opp.get('confidence', 0.5)
            
            # Base score from edge
            score = edge
            
            # Boost for high confidence
            score *= (0.5 + confidence)
            
            # Boost for social signals
            if opp.get('social_signal_present', False):
                score *= 1.1
            
            # Penalty for extreme odds
            odds = opp.get('odds', 2.0)
            if odds > 5.0:
                score *= 0.9
            elif odds < 1.8:
                score *= 0.95
            
            return score
        
        return sorted(opportunities, key=opportunity_score, reverse=True)
    
    def validate_opportunity(self, opportunity: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate a betting opportunity.
        
        Args:
            opportunity: Opportunity to validate
            
        Returns:
            Tuple of (is_valid, reason)
        """
        edge = opportunity.get('edge', 0)
        odds = opportunity.get('odds', 0)
        probability = opportunity.get('model_probability', 0)
        
        if edge < self.min_edge:
            return False, f"Edge {edge:.3f} below minimum {self.min_edge}"
        
        if odds < self.min_odds:
            return False, f"Odds {odds:.2f} below minimum {self.min_odds}"
        
        if odds > self.max_odds:
            return False, f"Odds {odds:.2f} above maximum {self.max_odds}"
        
        if probability < self.min_probability:
            return False, f"Probability {probability:.3f} too low"
        
        if probability > self.max_probability:
            return False, f"Probability {probability:.3f} too high"
        
        return True, "Valid opportunity"
