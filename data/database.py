"""
Database management for StakeBrain.
Handles SQLite database operations, schema creation, and data access.
"""

import sqlite3
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
import json
import logging

logger = logging.getLogger(__name__)


class StakeBrainDB:
    """Database manager for StakeBrain betting system."""
    
    def __init__(self, db_path: str = "data/stakebrain.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = None
        self.connect()
        self.create_tables()
    
    def connect(self) -> None:
        """Establish database connection."""
        try:
            self.connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
                timeout=30.0
            )
            self.connection.row_factory = sqlite3.Row
            # Enable foreign keys
            self.connection.execute("PRAGMA foreign_keys = ON")
            logger.info(f"Connected to database: {self.db_path}")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise
    
    def create_tables(self) -> None:
        """Create database tables if they don't exist."""
        
        # Sports and leagues
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS sports (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS leagues (
                id INTEGER PRIMARY KEY,
                sport_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                country TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sport_id) REFERENCES sports (id),
                UNIQUE(sport_id, name)
            )
        """)
        
        # Teams and players
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS teams (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                sport_id INTEGER NOT NULL,
                league_id INTEGER,
                country TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sport_id) REFERENCES sports (id),
                FOREIGN KEY (league_id) REFERENCES leagues (id),
                UNIQUE(name, sport_id)
            )
        """)
        
        # Fixtures/Events
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS fixtures (
                id INTEGER PRIMARY KEY,
                sport_id INTEGER NOT NULL,
                league_id INTEGER,
                home_team_id INTEGER,
                away_team_id INTEGER,
                player1_name TEXT,  -- For tennis/individual sports
                player2_name TEXT,
                event_name TEXT,    -- For greyhound racing
                start_time TIMESTAMP NOT NULL,
                status TEXT DEFAULT 'scheduled',  -- scheduled, live, finished, postponed
                home_score INTEGER,
                away_score INTEGER,
                result TEXT,        -- home_win, away_win, draw, player1_win, etc.
                metadata TEXT,      -- JSON for additional data
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (sport_id) REFERENCES sports (id),
                FOREIGN KEY (league_id) REFERENCES leagues (id),
                FOREIGN KEY (home_team_id) REFERENCES teams (id),
                FOREIGN KEY (away_team_id) REFERENCES teams (id)
            )
        """)
        
        # Odds data
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS odds (
                id INTEGER PRIMARY KEY,
                fixture_id INTEGER NOT NULL,
                bookmaker TEXT NOT NULL,
                market_type TEXT NOT NULL,  -- 1x2, over_under, handicap, etc.
                selection TEXT NOT NULL,    -- home, away, draw, over, under, etc.
                odds REAL NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_live BOOLEAN DEFAULT FALSE,
                volume REAL,               -- For exchange odds
                back_price REAL,          -- Betfair back price
                lay_price REAL,           -- Betfair lay price
                FOREIGN KEY (fixture_id) REFERENCES fixtures (id)
            )
        """)
        
        # Match statistics
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS match_stats (
                id INTEGER PRIMARY KEY,
                fixture_id INTEGER NOT NULL,
                stat_type TEXT NOT NULL,   -- possession, shots, corners, cards, etc.
                home_value REAL,
                away_value REAL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (fixture_id) REFERENCES fixtures (id)
            )
        """)
        
        # Social media signals
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS social_signals (
                id INTEGER PRIMARY KEY,
                signal_id TEXT UNIQUE,
                platform TEXT NOT NULL,     -- twitter, reddit, telegram
                content TEXT NOT NULL,
                author TEXT,
                timestamp TIMESTAMP NOT NULL,
                sport TEXT NOT NULL,
                signal_type TEXT NOT NULL,   -- injury, lineup, news, sentiment
                confidence REAL NOT NULL,
                relevance REAL NOT NULL,
                entities TEXT,               -- JSON array of entities
                sentiment REAL,
                metadata TEXT,               -- JSON metadata
                fixture_id INTEGER,
                team_id INTEGER,
                player_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (fixture_id) REFERENCES fixtures (id),
                FOREIGN KEY (team_id) REFERENCES teams (id)
            )
        """)
        
        # Model predictions
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY,
                fixture_id INTEGER NOT NULL,
                model_name TEXT NOT NULL,
                model_version TEXT,
                market_type TEXT NOT NULL,
                selection TEXT NOT NULL,
                probability REAL NOT NULL,
                confidence REAL,
                features TEXT,            -- JSON of features used
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (fixture_id) REFERENCES fixtures (id)
            )
        """)
        
        # Bets placed
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS bets (
                id INTEGER PRIMARY KEY,
                fixture_id INTEGER NOT NULL,
                market_type TEXT NOT NULL,
                selection TEXT NOT NULL,
                odds REAL NOT NULL,
                stake REAL NOT NULL,
                potential_return REAL NOT NULL,
                edge REAL NOT NULL,
                model_probability REAL NOT NULL,
                bookmaker TEXT,
                bet_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                result TEXT,              -- win, lose, void, pending
                actual_return REAL,
                profit_loss REAL,
                settled_time TIMESTAMP,
                social_signal_present BOOLEAN DEFAULT FALSE,
                metadata TEXT,            -- JSON for additional data
                FOREIGN KEY (fixture_id) REFERENCES fixtures (id)
            )
        """)
        
        # Performance tracking
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS performance (
                id INTEGER PRIMARY KEY,
                date DATE NOT NULL,
                sport TEXT,
                total_bets INTEGER DEFAULT 0,
                total_stake REAL DEFAULT 0,
                total_return REAL DEFAULT 0,
                profit_loss REAL DEFAULT 0,
                roi REAL DEFAULT 0,
                yield REAL DEFAULT 0,
                hit_rate REAL DEFAULT 0,
                avg_odds REAL DEFAULT 0,
                max_drawdown REAL DEFAULT 0,
                bankroll REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, sport)
            )
        """)
        
        # Model performance
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS model_performance (
                id INTEGER PRIMARY KEY,
                model_name TEXT NOT NULL,
                sport TEXT NOT NULL,
                evaluation_date DATE NOT NULL,
                accuracy REAL,
                precision_score REAL,
                recall REAL,
                f1_score REAL,
                brier_score REAL,
                log_loss REAL,
                calibration_score REAL,
                sample_size INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(model_name, sport, evaluation_date)
            )
        """)
        
        # Create indexes for better performance
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_fixtures_start_time ON fixtures(start_time)",
            "CREATE INDEX IF NOT EXISTS idx_fixtures_sport ON fixtures(sport_id)",
            "CREATE INDEX IF NOT EXISTS idx_odds_fixture ON odds(fixture_id)",
            "CREATE INDEX IF NOT EXISTS idx_odds_timestamp ON odds(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_bets_fixture ON bets(fixture_id)",
            "CREATE INDEX IF NOT EXISTS idx_bets_time ON bets(bet_time)",
            "CREATE INDEX IF NOT EXISTS idx_social_fixture ON social_signals(fixture_id)",
            "CREATE INDEX IF NOT EXISTS idx_social_timestamp ON social_signals(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_predictions_fixture ON predictions(fixture_id)",
            "CREATE INDEX IF NOT EXISTS idx_performance_date ON performance(date)"
        ]
        
        for index_sql in indexes:
            self.connection.execute(index_sql)
        
        self.connection.commit()
        logger.info("Database tables created successfully")
    
    def insert_sport(self, name: str) -> int:
        """Insert sport and return ID."""
        cursor = self.connection.execute(
            "INSERT OR IGNORE INTO sports (name) VALUES (?)", (name,)
        )
        if cursor.rowcount == 0:
            cursor = self.connection.execute(
                "SELECT id FROM sports WHERE name = ?", (name,)
            )
        self.connection.commit()
        return cursor.lastrowid or cursor.fetchone()[0]
    
    def insert_league(self, sport_id: int, name: str, country: str = None) -> int:
        """Insert league and return ID."""
        cursor = self.connection.execute(
            "INSERT OR IGNORE INTO leagues (sport_id, name, country) VALUES (?, ?, ?)",
            (sport_id, name, country)
        )
        if cursor.rowcount == 0:
            cursor = self.connection.execute(
                "SELECT id FROM leagues WHERE sport_id = ? AND name = ?",
                (sport_id, name)
            )
        self.connection.commit()
        return cursor.lastrowid or cursor.fetchone()[0]
    
    def insert_team(self, name: str, sport_id: int, league_id: int = None, 
                   country: str = None) -> int:
        """Insert team and return ID."""
        cursor = self.connection.execute(
            "INSERT OR IGNORE INTO teams (name, sport_id, league_id, country) VALUES (?, ?, ?, ?)",
            (name, sport_id, league_id, country)
        )
        if cursor.rowcount == 0:
            cursor = self.connection.execute(
                "SELECT id FROM teams WHERE name = ? AND sport_id = ?",
                (name, sport_id)
            )
        self.connection.commit()
        return cursor.lastrowid or cursor.fetchone()[0]
    
    def insert_fixture(self, fixture_data: Dict[str, Any]) -> int:
        """Insert fixture and return ID."""
        cursor = self.connection.execute("""
            INSERT INTO fixtures (
                sport_id, league_id, home_team_id, away_team_id,
                player1_name, player2_name, event_name, start_time,
                status, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            fixture_data.get('sport_id'),
            fixture_data.get('league_id'),
            fixture_data.get('home_team_id'),
            fixture_data.get('away_team_id'),
            fixture_data.get('player1_name'),
            fixture_data.get('player2_name'),
            fixture_data.get('event_name'),
            fixture_data.get('start_time'),
            fixture_data.get('status', 'scheduled'),
            json.dumps(fixture_data.get('metadata', {}))
        ))
        self.connection.commit()
        return cursor.lastrowid
    
    def insert_odds(self, odds_data: Dict[str, Any]) -> int:
        """Insert odds data and return ID."""
        cursor = self.connection.execute("""
            INSERT INTO odds (
                fixture_id, bookmaker, market_type, selection, odds,
                timestamp, is_live, volume, back_price, lay_price
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            odds_data['fixture_id'],
            odds_data['bookmaker'],
            odds_data['market_type'],
            odds_data['selection'],
            odds_data['odds'],
            odds_data.get('timestamp', datetime.now()),
            odds_data.get('is_live', False),
            odds_data.get('volume'),
            odds_data.get('back_price'),
            odds_data.get('lay_price')
        ))
        self.connection.commit()
        return cursor.lastrowid
    
    def insert_bet(self, bet_data: Dict[str, Any]) -> int:
        """Insert bet and return ID."""
        cursor = self.connection.execute("""
            INSERT INTO bets (
                fixture_id, market_type, selection, odds, stake,
                potential_return, edge, model_probability, bookmaker,
                social_signal_present, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            bet_data['fixture_id'],
            bet_data['market_type'],
            bet_data['selection'],
            bet_data['odds'],
            bet_data['stake'],
            bet_data['potential_return'],
            bet_data['edge'],
            bet_data['model_probability'],
            bet_data.get('bookmaker'),
            bet_data.get('social_signal_present', False),
            json.dumps(bet_data.get('metadata', {}))
        ))
        self.connection.commit()
        return cursor.lastrowid
    
    def get_fixtures(self, sport: str = None, start_date: datetime = None,
                    end_date: datetime = None) -> pd.DataFrame:
        """Get fixtures with optional filtering."""
        query = """
            SELECT f.*, s.name as sport_name, l.name as league_name,
                   ht.name as home_team, at.name as away_team
            FROM fixtures f
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN leagues l ON f.league_id = l.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE 1=1
        """
        params = []
        
        if sport:
            query += " AND s.name = ?"
            params.append(sport)
        
        if start_date:
            query += " AND f.start_time >= ?"
            params.append(start_date)
        
        if end_date:
            query += " AND f.start_time <= ?"
            params.append(end_date)
        
        query += " ORDER BY f.start_time"
        
        return pd.read_sql_query(query, self.connection, params=params)
    
    def get_latest_odds(self, fixture_id: int, market_type: str = None) -> pd.DataFrame:
        """Get latest odds for a fixture."""
        query = """
            SELECT * FROM odds 
            WHERE fixture_id = ?
        """
        params = [fixture_id]
        
        if market_type:
            query += " AND market_type = ?"
            params.append(market_type)
        
        query += " ORDER BY timestamp DESC"
        
        return pd.read_sql_query(query, self.connection, params=params)
    
    def get_performance_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get performance summary for the last N days."""
        start_date = datetime.now() - timedelta(days=days)
        
        query = """
            SELECT 
                COUNT(*) as total_bets,
                SUM(stake) as total_stake,
                SUM(actual_return) as total_return,
                SUM(profit_loss) as total_profit,
                AVG(odds) as avg_odds,
                SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) * 1.0 / COUNT(*) as hit_rate
            FROM bets 
            WHERE bet_time >= ? AND result IS NOT NULL
        """
        
        cursor = self.connection.execute(query, (start_date,))
        result = cursor.fetchone()
        
        if result and result[0] > 0:
            return {
                'total_bets': result[0],
                'total_stake': result[1] or 0,
                'total_return': result[2] or 0,
                'total_profit': result[3] or 0,
                'roi': (result[3] or 0) / (result[1] or 1),
                'avg_odds': result[4] or 0,
                'hit_rate': result[5] or 0
            }
        else:
            return {
                'total_bets': 0,
                'total_stake': 0,
                'total_return': 0,
                'total_profit': 0,
                'roi': 0,
                'avg_odds': 0,
                'hit_rate': 0
            }
    
    def insert_social_signal(self, signal_data: Dict[str, Any]) -> int:
        """Insert social signal and return ID."""
        cursor = self.connection.execute("""
            INSERT INTO social_signals (
                signal_id, platform, content, author, timestamp, sport,
                signal_type, confidence, relevance, entities, sentiment,
                metadata, fixture_id, team_id, player_name
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            signal_data.get('signal_id'),
            signal_data.get('platform'),
            signal_data.get('content'),
            signal_data.get('author'),
            signal_data.get('timestamp'),
            signal_data.get('sport'),
            signal_data.get('signal_type'),
            signal_data.get('confidence'),
            signal_data.get('relevance'),
            signal_data.get('entities'),
            signal_data.get('sentiment'),
            signal_data.get('metadata'),
            signal_data.get('fixture_id'),
            signal_data.get('team_id'),
            signal_data.get('player_name')
        ))
        self.connection.commit()
        return cursor.lastrowid

    def get_recent_social_signals(self, hours: int = 24) -> pd.DataFrame:
        """Get recent social signals."""
        query = """
            SELECT * FROM social_signals
            WHERE timestamp > datetime('now', '-{} hours')
            ORDER BY timestamp DESC
        """.format(hours)
        return pd.read_sql_query(query, self.connection)

    def get_recent_opportunities(self, hours: int = 24) -> pd.DataFrame:
        """Get upcoming betting opportunities for fixtures starting in the next X hours."""
        query = f"""
            SELECT
                COALESCE(ht.name, f.player1_name) as home_team,
                COALESCE(at.name, f.player2_name) as away_team,
                s.name as sport,
                p.market_type as market,
                p.selection,
                p.probability as predicted_probability,
                p.confidence,
                p.created_at as timestamp,
                f.start_time as fixture_date,
                f.status as fixture_status,
                COALESCE(o.odds, 2.0) as odds,
                (p.probability * COALESCE(o.odds, 2.0) - 1) * 100 as edge_percentage,
                CASE
                    WHEN p.probability * COALESCE(o.odds, 2.0) > 1.02
                    THEN 20.0
                    ELSE 0.0
                END as recommended_stake,
                CASE
                    WHEN p.probability * COALESCE(o.odds, 2.0) > 1.02
                    THEN 20.0 * (COALESCE(o.odds, 2.0) - 1)
                    ELSE 0.0
                END as potential_profit,
                f.id as fixture_id,
                p.model_name
            FROM predictions p
            JOIN fixtures f ON p.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            LEFT JOIN odds o ON f.id = o.fixture_id AND p.market_type = o.market_type AND p.selection = o.selection
            WHERE f.start_time > datetime('now', 'utc')
            AND f.start_time < datetime('now', 'utc', '+{hours} hours')
            AND p.probability * COALESCE(o.odds, 2.0) > 1.02
            ORDER BY edge_percentage DESC
        """
        return pd.read_sql_query(query, self.connection)

    def get_performance_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get performance summary for the last N days."""
        query = f"""
            SELECT
                COUNT(*) as total_bets,
                COALESCE(SUM(stake), 0) as total_staked,
                COALESCE(SUM(profit_loss), 0) as total_profit,
                COALESCE(AVG(CASE WHEN result = 'win' THEN 1.0 ELSE 0.0 END), 0) as win_rate,
                COUNT(CASE WHEN result = 'win' THEN 1 END) as wins,
                COUNT(CASE WHEN result = 'lose' THEN 1 END) as losses
            FROM bets
            WHERE bet_time > datetime('now', '-{days} days')
        """
        result = pd.read_sql_query(query, self.connection)
        if not result.empty:
            row = result.iloc[0]
            total_bets = int(row['total_bets']) if row['total_bets'] is not None else 0
            total_staked = float(row['total_staked']) if row['total_staked'] is not None else 0.0
            total_profit = float(row['total_profit']) if row['total_profit'] is not None else 0.0
            win_rate = float(row['win_rate']) if row['win_rate'] is not None else 0.0
            wins = int(row['wins']) if row['wins'] is not None else 0
            losses = int(row['losses']) if row['losses'] is not None else 0

            return {
                'total_bets': total_bets,
                'total_staked': total_staked,
                'total_profit': total_profit,
                'win_rate': win_rate,
                'wins': wins,
                'losses': losses,
                'roi': (total_profit / total_staked * 100) if total_staked > 0 else 0.0
            }
        return {
            'total_bets': 0,
            'total_staked': 0.0,
            'total_profit': 0.0,
            'win_rate': 0.0,
            'wins': 0,
            'losses': 0,
            'roi': 0.0
        }

    def get_recent_bets(self, days: int = 7) -> pd.DataFrame:
        """Get recent bets."""
        query = f"""
            SELECT
                b.*,
                COALESCE(ht.name, f.player1_name) as home_team,
                COALESCE(at.name, f.player2_name) as away_team,
                s.name as sport,
                b.profit_loss as profit
            FROM bets b
            JOIN fixtures f ON b.fixture_id = f.id
            JOIN sports s ON f.sport_id = s.id
            LEFT JOIN teams ht ON f.home_team_id = ht.id
            LEFT JOIN teams at ON f.away_team_id = at.id
            WHERE b.bet_time > datetime('now', '-{days} days')
            ORDER BY b.bet_time DESC
        """
        return pd.read_sql_query(query, self.connection)

    def close(self) -> None:
        """Close database connection."""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
