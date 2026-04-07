"""
NLP Processing Pipeline
Extracts actionable signals from social media posts with sentiment analysis.
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
import spacy
from textblob import TextBlob
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)


class NLPProcessor:
    """Natural Language Processing for social media signals."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.nlp_config = config.get('nlp', {})
        
        # Initialize NLP models
        self.nlp = None
        self.sentiment_analyzer = None
        
        # Entity dictionaries for sports
        self.sport_entities = {
            'soccer': {
                'teams': [
                    'Arsenal', 'Chelsea', 'Liverpool', 'Manchester City', 'Manchester United',
                    'Tottenham', 'Newcastle', 'Brighton', 'Aston Villa', 'West Ham',
                    'Crystal Palace', 'Fulham', 'Wolves', 'Everton', 'Brentford',
                    'Nottingham Forest', 'Leeds United', 'Leicester City', 'Southampton',
                    'Bournemouth', 'Barcelona', 'Real Madrid', 'Atletico Madrid',
                    'Bayern Munich', 'Borussia Dortmund', 'PSG', 'Juventus', 'AC Milan',
                    'Inter Milan', 'Napoli', 'Roma'
                ],
                'players': [
                    'Haaland', 'Mbappe', 'Benzema', 'Lewandowski', 'Salah', 'Kane',
                    'De Bruyne', 'Modric', 'Vinicius', 'Pedri', 'Bellingham', 'Messi',
                    'Neymar', 'Ronaldo', 'Rashford', 'Saka', 'Odegaard', 'Son',
                    'Nunez', 'Gakpo', 'Grealish', 'Foden', 'Mount', 'Rice'
                ]
            },
            'tennis': {
                'players': [
                    'Djokovic', 'Nadal', 'Federer', 'Alcaraz', 'Tsitsipas', 'Medvedev',
                    'Zverev', 'Rublev', 'Ruud', 'Fritz', 'Hurkacz', 'Sinner',
                    'Swiatek', 'Sabalenka', 'Rybakina', 'Gauff', 'Pegula', 'Jabeur',
                    'Vondrousova', 'Keys', 'Ostapenko', 'Azarenka', 'Kvitova'
                ],
                'tournaments': [
                    'Wimbledon', 'US Open', 'French Open', 'Australian Open',
                    'Indian Wells', 'Miami Open', 'Monte Carlo', 'Madrid Open',
                    'Rome Masters', 'Cincinnati', 'Canada Masters', 'ATP Finals',
                    'WTA Finals'
                ]
            },
            'greyhound': {
                'tracks': [
                    'Romford', 'Crayford', 'Hove', 'Monmore', 'Nottingham',
                    'Sheffield', 'Sunderland', 'Towcester', 'Yarmouth'
                ]
            }
        }
        
        # Initialize models
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize NLP models."""
        try:
            # Try to load spaCy model
            try:
                self.nlp = spacy.load("en_core_web_sm")
                logger.info("Loaded spaCy English model")
            except OSError:
                logger.warning("spaCy English model not found, using basic processing")
                self.nlp = None
            
            # Initialize NLTK sentiment analyzer
            try:
                nltk.download('vader_lexicon', quiet=True)
                self.sentiment_analyzer = SentimentIntensityAnalyzer()
                logger.info("Initialized NLTK sentiment analyzer")
            except Exception as e:
                logger.warning(f"Could not initialize NLTK sentiment analyzer: {e}")
                self.sentiment_analyzer = None
                
        except Exception as e:
            logger.error(f"Error initializing NLP models: {e}")
    
    def extract_entities(self, text: str, sport: str) -> List[str]:
        """Extract relevant entities (teams, players, etc.) from text."""
        entities = []
        text_lower = text.lower()
        
        # Get sport-specific entities
        sport_data = self.sport_entities.get(sport, {})
        
        # Extract teams
        for team in sport_data.get('teams', []):
            if team.lower() in text_lower:
                entities.append(team)
        
        # Extract players
        for player in sport_data.get('players', []):
            if player.lower() in text_lower:
                entities.append(player)
        
        # Extract tournaments/tracks
        for venue in sport_data.get('tournaments', []) + sport_data.get('tracks', []):
            if venue.lower() in text_lower:
                entities.append(venue)
        
        # Use spaCy for additional entity extraction if available
        if self.nlp:
            try:
                doc = self.nlp(text)
                for ent in doc.ents:
                    if ent.label_ in ['PERSON', 'ORG', 'GPE'] and len(ent.text) > 2:
                        # Filter out common words that aren't entities
                        if ent.text.lower() not in ['the', 'and', 'or', 'but', 'in', 'on', 'at']:
                            entities.append(ent.text)
            except Exception as e:
                logger.debug(f"spaCy entity extraction error: {e}")
        
        # Remove duplicates and return
        return list(set(entities))
    
    def analyze_sentiment(self, text: str) -> float:
        """Analyze sentiment of text. Returns score from -1.0 (negative) to 1.0 (positive)."""
        try:
            # Use NLTK VADER if available
            if self.sentiment_analyzer:
                scores = self.sentiment_analyzer.polarity_scores(text)
                return scores['compound']
            
            # Fallback to TextBlob
            blob = TextBlob(text)
            return blob.sentiment.polarity
            
        except Exception as e:
            logger.debug(f"Sentiment analysis error: {e}")
            return 0.0
    
    def extract_injury_info(self, text: str) -> Dict[str, Any]:
        """Extract specific injury information from text."""
        injury_info = {
            'type': None,
            'severity': None,
            'duration': None,
            'player': None,
            'status': None
        }
        
        text_lower = text.lower()
        
        # Injury types
        injury_types = {
            'muscle': ['strain', 'pulled', 'tear', 'muscle'],
            'bone': ['fracture', 'break', 'broken'],
            'joint': ['sprain', 'twist', 'ankle', 'knee', 'shoulder'],
            'head': ['concussion', 'head', 'brain'],
            'back': ['back', 'spine', 'disc']
        }
        
        for category, keywords in injury_types.items():
            if any(keyword in text_lower for keyword in keywords):
                injury_info['type'] = category
                break
        
        # Severity indicators
        if any(word in text_lower for word in ['serious', 'severe', 'major', 'surgery']):
            injury_info['severity'] = 'high'
        elif any(word in text_lower for word in ['minor', 'slight', 'small']):
            injury_info['severity'] = 'low'
        else:
            injury_info['severity'] = 'medium'
        
        # Duration extraction
        duration_patterns = [
            r'(\d+)\s*(week|month|day)s?',
            r'(several|few)\s*(week|month|day)s?',
            r'(long[- ]?term|short[- ]?term)'
        ]
        
        for pattern in duration_patterns:
            match = re.search(pattern, text_lower)
            if match:
                injury_info['duration'] = match.group(0)
                break
        
        # Status indicators
        if any(word in text_lower for word in ['ruled out', 'out for', 'sidelined']):
            injury_info['status'] = 'out'
        elif any(word in text_lower for word in ['doubtful', 'fitness test', 'assessment']):
            injury_info['status'] = 'doubtful'
        elif any(word in text_lower for word in ['recovered', 'fit', 'available', 'returns']):
            injury_info['status'] = 'available'
        
        return injury_info
    
    def extract_lineup_info(self, text: str) -> Dict[str, Any]:
        """Extract lineup and team news information."""
        lineup_info = {
            'changes': [],
            'formation': None,
            'captain': None,
            'returns': [],
            'absences': []
        }
        
        text_lower = text.lower()
        
        # Formation patterns
        formation_pattern = r'\b(\d-\d-\d|\d-\d-\d-\d)\b'
        formation_match = re.search(formation_pattern, text)
        if formation_match:
            lineup_info['formation'] = formation_match.group(1)
        
        # Captain mentions
        captain_pattern = r'captain[:\s]+(\w+)'
        captain_match = re.search(captain_pattern, text_lower)
        if captain_match:
            lineup_info['captain'] = captain_match.group(1)
        
        # Returns and comebacks
        if any(word in text_lower for word in ['returns', 'back in', 'comeback', 'available']):
            # Extract player names near these keywords
            return_patterns = [
                r'(\w+)\s+returns',
                r'(\w+)\s+back in',
                r'(\w+)\s+available'
            ]
            for pattern in return_patterns:
                matches = re.findall(pattern, text_lower)
                lineup_info['returns'].extend(matches)
        
        # Absences
        if any(word in text_lower for word in ['out', 'absent', 'missing', 'unavailable']):
            absence_patterns = [
                r'(\w+)\s+out',
                r'(\w+)\s+absent',
                r'(\w+)\s+missing'
            ]
            for pattern in absence_patterns:
                matches = re.findall(pattern, text_lower)
                lineup_info['absences'].extend(matches)
        
        return lineup_info
    
    def calculate_signal_strength(self, text: str, signal_type: str, entities: List[str]) -> float:
        """Calculate the strength/importance of a signal."""
        strength = 0.5  # Base strength
        
        text_lower = text.lower()
        
        # Boost for official sources
        if any(word in text_lower for word in ['official', 'confirmed', 'announced']):
            strength += 0.2
        
        # Boost for breaking news
        if any(word in text_lower for word in ['breaking', 'just in', 'urgent']):
            strength += 0.15
        
        # Boost for specific signal types
        if signal_type == 'injury':
            if any(word in text_lower for word in ['surgery', 'hospital', 'scan']):
                strength += 0.1
        elif signal_type == 'lineup':
            if any(word in text_lower for word in ['starting xi', 'team sheet']):
                strength += 0.1
        
        # Boost for multiple entities
        if len(entities) > 1:
            strength += min(0.2, len(entities) * 0.05)
        
        # Penalty for uncertainty
        if any(word in text_lower for word in ['maybe', 'possibly', 'rumor', 'unconfirmed']):
            strength -= 0.15
        
        return min(1.0, max(0.0, strength))
    
    def extract_time_references(self, text: str) -> List[str]:
        """Extract time references from text."""
        time_patterns = [
            r'\b(today|tomorrow|yesterday)\b',
            r'\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
            r'\b(\d{1,2}[:/]\d{1,2})\b',  # Time format
            r'\b(\d{1,2}[st|nd|rd|th]?\s+\w+)\b',  # Date format
            r'\b(next\s+\w+|last\s+\w+)\b',
            r'\b(this\s+\w+)\b'
        ]
        
        time_refs = []
        for pattern in time_patterns:
            matches = re.findall(pattern, text.lower())
            time_refs.extend(matches)
        
        return time_refs
    
    def classify_urgency(self, text: str, timestamp) -> str:
        """Classify the urgency level of a signal."""
        text_lower = text.lower()
        
        # High urgency indicators
        if any(word in text_lower for word in ['breaking', 'urgent', 'just in', 'confirmed']):
            return 'high'
        
        # Medium urgency indicators
        if any(word in text_lower for word in ['today', 'now', 'currently']):
            return 'medium'
        
        # Low urgency (future events)
        if any(word in text_lower for word in ['tomorrow', 'next', 'upcoming']):
            return 'low'
        
        return 'medium'
