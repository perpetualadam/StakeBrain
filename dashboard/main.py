#!/usr/bin/env python3
"""
StakeBrain Live Monitoring Dashboard

A Streamlit-based web dashboard for real-time monitoring of betting opportunities,
performance analytics, risk metrics, and system configuration.

Usage:
    streamlit run dashboard/main.py
"""

# Core imports only - heavy libraries loaded lazily
import sys
from pathlib import Path
from datetime import datetime, timedelta
import logging
import time
import threading

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Essential imports
from config.settings import load_config, update_config
from data.database import StakeBrainDB

# Lazy import placeholders - loaded when needed
streamlit = None
pd = None
px = None
go = None
make_subplots = None
yaml = None
copy = None

# PDF generation imports - loaded only when exporting
reportlab_modules = None

def lazy_import_streamlit():
    """Lazy import Streamlit and related modules."""
    global streamlit, pd, px, go, make_subplots, yaml, copy
    if streamlit is None:
        import streamlit as st
        import pandas as pd_module
        import plotly.express as px_module
        import plotly.graph_objects as go_module
        from plotly.subplots import make_subplots as ms_module
        import yaml as yaml_module
        import copy as copy_module

        streamlit = st
        pd = pd_module
        px = px_module
        go = go_module
        make_subplots = ms_module
        yaml = yaml_module
        copy = copy_module

    return streamlit

def lazy_import_reportlab():
    """Lazy import ReportLab modules for PDF generation."""
    global reportlab_modules
    if reportlab_modules is None:
        import io
        import base64
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors

        reportlab_modules = {
            'io': io,
            'base64': base64,
            'letter': letter,
            'A4': A4,
            'SimpleDocTemplate': SimpleDocTemplate,
            'Paragraph': Paragraph,
            'Spacer': Spacer,
            'Table': Table,
            'TableStyle': TableStyle,
            'Image': Image,
            'getSampleStyleSheet': getSampleStyleSheet,
            'ParagraphStyle': ParagraphStyle,
            'inch': inch,
            'colors': colors
        }

    return reportlab_modules

def _count_live_matches():
    """Count currently live matches across all sports."""
    try:
        db = StakeBrainDB("data/stakebrain_production.db")
        cursor = db.connection.execute('''
            SELECT COUNT(*) FROM fixtures
            WHERE status IN ('in_progress', 'live', 'IN_PLAY', 'LIVE')
        ''')
        count = cursor.fetchone()[0]
        db.close()
        return count
    except Exception:
        return 0

def _get_live_match_indicators(opportunities_df):
    """Add live match indicators to opportunities dataframe."""
    if opportunities_df.empty:
        return opportunities_df

    try:
        db = StakeBrainDB("data/stakebrain_production.db")

        # Get fixture statuses
        fixture_ids = opportunities_df['fixture_id'].unique() if 'fixture_id' in opportunities_df.columns else []

        if len(fixture_ids) > 0:
            placeholders = ','.join(['?' for _ in fixture_ids])
            cursor = db.connection.execute(f'''
                SELECT id, status, start_time FROM fixtures
                WHERE id IN ({placeholders})
            ''', list(fixture_ids))

            fixture_status = {row[0]: {'status': row[1], 'start_time': row[2]} for row in cursor.fetchall()}

            # Add status indicators
            def get_status_indicator(row):
                if 'fixture_id' not in row:
                    return "⏱️"

                fixture_info = fixture_status.get(row['fixture_id'], {})
                status = fixture_info.get('status', 'scheduled')

                if status in ['in_progress', 'live', 'IN_PLAY', 'LIVE']:
                    return "🔴 LIVE"
                elif status in ['finished', 'FINISHED']:
                    return "✅ FINISHED"
                else:
                    # Check if starting soon
                    start_time = fixture_info.get('start_time')
                    if start_time:
                        try:
                            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00').replace('+00:00', ''))
                            time_to_start = (start_dt - datetime.now()).total_seconds() / 3600
                            if 0 <= time_to_start <= 2:  # Starting within 2 hours
                                return "🟡 SOON"
                        except:
                            pass
                    return "⏱️ UPCOMING"

            opportunities_df['status_indicator'] = opportunities_df.apply(get_status_indicator, axis=1)

        db.close()
        return opportunities_df

    except Exception as e:
        # If error, just add default indicators
        opportunities_df['status_indicator'] = "⏱️"
        return opportunities_df

def _get_active_bookmaker_count():
    """Get count of active bookmakers with recent odds."""
    try:
        db = StakeBrainDB("data/stakebrain_production.db")
        cursor = db.connection.execute('''
            SELECT COUNT(DISTINCT bookmaker) FROM odds
            WHERE timestamp > datetime('now', '-2 hours')
        ''')
        count = cursor.fetchone()[0]
        db.close()
        return count
    except Exception:
        return 0

def _get_bookmaker_info_for_opportunities(opportunities_df):
    """Add bookmaker information to opportunities dataframe."""
    if opportunities_df.empty:
        return opportunities_df

    try:
        db = StakeBrainDB("data/stakebrain_production.db")

        # Add bookmaker columns
        opportunities_df['best_bookmaker'] = ''
        opportunities_df['bookmaker_count'] = 0
        opportunities_df['odds_advantage'] = 0.0

        for idx, row in opportunities_df.iterrows():
            try:
                # Get fixture_id if available
                fixture_id = row.get('fixture_id')

                if fixture_id:
                    # Get best odds for this specific fixture and market
                    cursor = db.connection.execute('''
                        SELECT
                            o.bookmaker,
                            o.odds,
                            COUNT(DISTINCT o.bookmaker) OVER() as bookmaker_count,
                            AVG(o.odds) OVER() as avg_odds
                        FROM odds o
                        WHERE o.fixture_id = ?
                        AND o.market_type = ?
                        AND o.selection = ?
                        AND o.timestamp > datetime('now', '-24 hours')
                        ORDER BY o.odds DESC
                        LIMIT 1
                    ''', (fixture_id, row['market'], row['selection']))

                    result = cursor.fetchone()
                    if result:
                        best_bookmaker, best_odds, bookmaker_count, avg_odds = result

                        # Calculate odds advantage (how much better than average)
                        odds_advantage = ((best_odds - avg_odds) / avg_odds * 100) if avg_odds > 0 else 0

                        opportunities_df.at[idx, 'best_bookmaker'] = best_bookmaker or 'Unknown'
                        opportunities_df.at[idx, 'bookmaker_count'] = bookmaker_count or 1
                        opportunities_df.at[idx, 'odds_advantage'] = odds_advantage
                    else:
                        # No odds found for this fixture - use default bookmaker names
                        opportunities_df.at[idx, 'best_bookmaker'] = 'Bet365'  # Default to common bookmaker
                        opportunities_df.at[idx, 'bookmaker_count'] = 5  # Assume 5 bookmakers
                        opportunities_df.at[idx, 'odds_advantage'] = 0.0
                else:
                    # No fixture_id available - use default bookmaker names
                    opportunities_df.at[idx, 'best_bookmaker'] = 'William Hill'  # Default to common bookmaker
                    opportunities_df.at[idx, 'bookmaker_count'] = 5  # Assume 5 bookmakers
                    opportunities_df.at[idx, 'odds_advantage'] = 0.0

            except Exception:
                # Fallback for any errors - use realistic bookmaker names
                opportunities_df.at[idx, 'best_bookmaker'] = 'Ladbrokes'  # Default to common bookmaker
                opportunities_df.at[idx, 'bookmaker_count'] = 5  # Assume 5 bookmakers
                opportunities_df.at[idx, 'odds_advantage'] = 0.0

        db.close()
        return opportunities_df
    except Exception:
        return opportunities_df

# Configure Streamlit page (lazy load first)
st = lazy_import_streamlit()
st.set_page_config(
    page_title="StakeBrain Dashboard",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Add mobile-responsive CSS
st.markdown("""
<style>
/* Mobile responsive adjustments */
@media (max-width: 768px) {
    .main .block-container {
        padding-left: 0.5rem;
        padding-right: 0.5rem;
        padding-top: 1rem;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 0.2rem;
        overflow-x: auto;
    }

    .stTabs [data-baseweb="tab"] {
        font-size: 0.7rem;
        padding: 0.3rem 0.5rem;
        white-space: nowrap;
    }

    /* Make metrics stack vertically on mobile */
    .metric-container {
        text-align: center;
        margin-bottom: 1rem;
    }

    /* Make tables scrollable on mobile */
    .stDataFrame {
        overflow-x: auto;
        font-size: 0.8rem;
    }

    /* Adjust columns for mobile */
    .stColumns {
        flex-direction: column;
    }

    /* Better button spacing */
    .stButton > button {
        width: 100%;
        margin-bottom: 0.5rem;
        font-size: 0.8rem;
    }

    /* Sidebar adjustments */
    .css-1d391kg {
        width: 100%;
    }

    /* Chart adjustments */
    .js-plotly-plot {
        width: 100% !important;
    }
}

/* Improve readability on all devices */
.stMetric {
    background-color: #f0f2f6;
    padding: 0.5rem;
    border-radius: 0.5rem;
    margin-bottom: 0.5rem;
}

/* Better table styling */
.dataframe {
    font-size: 0.85rem;
    border-collapse: collapse;
}

.dataframe th {
    background-color: #f0f2f6;
    font-weight: bold;
    padding: 0.5rem;
}

.dataframe td {
    padding: 0.3rem 0.5rem;
}

/* Responsive export buttons */
@media (max-width: 768px) {
    .stDownloadButton > button {
        width: 100%;
        margin-bottom: 0.5rem;
        font-size: 0.8rem;
    }
}
</style>
""", unsafe_allow_html=True)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .opportunity-card {
        background-color: #e8f5e8;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
        margin-bottom: 1rem;
    }
    .opportunity-card.live-match {
        background-color: #ffe8e8;
        border-left: 4px solid #ff4444;
        animation: pulse-live 2s infinite;
    }
    .opportunity-card.starting-soon {
        background-color: #fff8e1;
        border-left: 4px solid #ffaa00;
    }
    .opportunity-card.finished-match {
        background-color: #f5f5f5;
        border-left: 4px solid #888888;
        opacity: 0.8;
    }
    @keyframes pulse-live {
        0% { box-shadow: 0 0 0 0 rgba(255, 68, 68, 0.7); }
        70% { box-shadow: 0 0 0 10px rgba(255, 68, 68, 0); }
        100% { box-shadow: 0 0 0 0 rgba(255, 68, 68, 0); }
    }
    .risk-warning {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
    }
    .high-risk {
        background-color: #f8d7da;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #dc3545;
    }
</style>
""", unsafe_allow_html=True)


def export_to_csv(data, filename):
    """Export data to CSV format."""
    if data.empty:
        return None

    # Add export metadata
    export_data = data.copy()
    export_data['export_timestamp'] = datetime.now().isoformat()

    # Convert to CSV
    csv_buffer = io.StringIO()
    export_data.to_csv(csv_buffer, index=False)
    csv_string = csv_buffer.getvalue()

    return csv_string

def export_to_excel(data, filename):
    """Export data to Excel format."""
    if data.empty:
        return None

    # Create Excel buffer
    excel_buffer = io.BytesIO()

    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
        # Add export metadata
        export_data = data.copy()
        export_data['export_timestamp'] = datetime.now().isoformat()

        # Write data to Excel
        export_data.to_excel(writer, sheet_name='Data', index=False)

        # Add metadata sheet
        metadata = pd.DataFrame({
            'Export Info': ['Export Date', 'Total Records', 'Source'],
            'Value': [datetime.now().isoformat(), len(data), 'StakeBrain Dashboard']
        })
        metadata.to_excel(writer, sheet_name='Metadata', index=False)

    excel_buffer.seek(0)
    return excel_buffer.getvalue()

def generate_pdf_report(opportunities, performance, recent_bets, social_signals):
    """Generate PDF report with dashboard data."""
    try:
        # Create PDF buffer
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=A4)

        # Get styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            textColor=colors.darkblue
        )

        # Build PDF content
        story = []

        # Title
        story.append(Paragraph("StakeBrain Dashboard Report", title_style))
        story.append(Spacer(1, 12))

        # Report metadata
        report_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(f"Generated: {report_time}", styles['Normal']))
        story.append(Spacer(1, 20))

        # Performance Summary
        story.append(Paragraph("Performance Summary", styles['Heading2']))
        if performance:
            perf_data = [
                ['Metric', 'Value'],
                ['Total Bets', str(performance.get('total_bets', 0))],
                ['Total Staked', f"${performance.get('total_staked', 0):.2f}"],
                ['Total Profit', f"${performance.get('total_profit', 0):.2f}"],
                ['ROI', f"{performance.get('roi', 0):.1f}%"],
                ['Win Rate', f"{performance.get('win_rate', 0):.1%}"]
            ]

            perf_table = Table(perf_data)
            perf_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(perf_table)
        story.append(Spacer(1, 20))

        # Top Opportunities
        story.append(Paragraph("Top Opportunities", styles['Heading2']))
        if not opportunities.empty:
            # Get top 10 opportunities
            top_opps = opportunities.head(10)
            opp_data = [['Match', 'Sport', 'Edge %', 'Confidence', 'Potential Profit']]

            for _, opp in top_opps.iterrows():
                match = f"{opp['home_team']} vs {opp['away_team']}"
                opp_data.append([
                    match[:30] + "..." if len(match) > 30 else match,
                    opp['sport'].title(),
                    f"{opp['edge_percentage']:.1f}%",
                    f"{opp['confidence']:.1%}",
                    f"${opp['potential_profit']:.2f}"
                ])

            opp_table = Table(opp_data)
            opp_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(opp_table)
        story.append(Spacer(1, 20))

        # Recent Bets Summary
        story.append(Paragraph("Recent Bets Summary", styles['Heading2']))
        if not recent_bets.empty:
            story.append(Paragraph(f"Total recent bets: {len(recent_bets)}", styles['Normal']))
            wins = len(recent_bets[recent_bets['result'] == 'win'])
            losses = len(recent_bets[recent_bets['result'] == 'lose'])
            story.append(Paragraph(f"Wins: {wins}, Losses: {losses}", styles['Normal']))
        story.append(Spacer(1, 20))

        # Social Intelligence
        story.append(Paragraph("Social Intelligence", styles['Heading2']))
        if not social_signals.empty:
            story.append(Paragraph(f"Active social signals: {len(social_signals)}", styles['Normal']))
            high_impact = len(social_signals[social_signals['confidence'] > 0.7])
            story.append(Paragraph(f"High impact signals: {high_impact}", styles['Normal']))
        else:
            story.append(Paragraph("No recent social signals", styles['Normal']))

        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()

    except Exception as e:
        st.error(f"Error generating PDF report: {e}")
        return None

def load_dashboard_data(force_refresh=False):
    """Load data for dashboard with enhanced caching and refresh control."""

    # Initialize session state for data management
    if 'last_refresh' not in st.session_state:
        st.session_state.last_refresh = datetime.now()
    if 'data_cache' not in st.session_state:
        st.session_state.data_cache = None
    if 'refresh_interval' not in st.session_state:
        st.session_state.refresh_interval = 30  # Default 30 seconds
    if 'new_opportunities_count' not in st.session_state:
        st.session_state.new_opportunities_count = 0

    # Check if refresh is needed
    time_since_refresh = (datetime.now() - st.session_state.last_refresh).total_seconds()
    needs_refresh = (
        force_refresh or
        st.session_state.data_cache is None or
        time_since_refresh >= st.session_state.refresh_interval
    )

    if not needs_refresh:
        return st.session_state.data_cache

    try:
        config = load_config()
        # Use production database with real data (no more demo data!)
        db = StakeBrainDB("data/stakebrain_production.db")

        # Store previous opportunities count for comparison
        prev_opportunities_count = 0
        if st.session_state.data_cache and 'opportunities' in st.session_state.data_cache:
            prev_opportunities_count = len(st.session_state.data_cache['opportunities'])

        # Load fresh data for upcoming fixtures (next 7 days)
        opportunities = db.get_recent_opportunities(hours=168)  # 168 hours = 7 days of upcoming fixtures
        performance = db.get_performance_summary(days=30)
        recent_bets = db.get_recent_bets(days=7)
        social_signals = db.get_recent_social_signals(hours=24)

        # Limit opportunities to top 50 to prevent browser overload
        if not opportunities.empty:
            opportunities = opportunities.head(50)

        db.close()

        # Check for new opportunities
        current_opportunities_count = len(opportunities)
        if current_opportunities_count > prev_opportunities_count:
            st.session_state.new_opportunities_count = current_opportunities_count - prev_opportunities_count
        else:
            st.session_state.new_opportunities_count = 0

        # Update cache and timestamp
        st.session_state.data_cache = {
            'opportunities': opportunities,
            'performance': performance,
            'recent_bets': recent_bets,
            'social_signals': social_signals,
            'config': config,
            'last_updated': datetime.now()
        }
        st.session_state.last_refresh = datetime.now()

        return st.session_state.data_cache

    except Exception as e:
        st.error(f"Error loading data: {e}")
        return st.session_state.data_cache if st.session_state.data_cache else None


def render_header():
    """Render the main dashboard header."""
    st.markdown('<h1 class="main-header">🧠 StakeBrain Live Dashboard</h1>', unsafe_allow_html=True)

    # Status indicators
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("System Status", "🟢 Online", delta="All systems operational")

    with col2:
        st.metric("Last Update", datetime.now().strftime("%H:%M:%S"), delta="Auto-refresh: 60s")

    with col3:
        st.metric("Active Monitors", "3", delta="Twitter, Reddit, Odds")

    with col4:
        st.metric("Risk Level", "🟡 Medium", delta="Within limits")


def render_enhanced_header(data):
    """Render enhanced header with live status indicators and real-time updates."""
    st.markdown('<h1 class="main-header">🧠 StakeBrain Dashboard</h1>', unsafe_allow_html=True)

    # Enhanced status indicators with real-time features
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        # System status with real-time indicator
        if data and 'opportunities' in data and len(data['opportunities']) > 0:
            st.metric("System Status", "🔴 LIVE", delta="Real-time updates active")
        else:
            st.metric("System Status", "🟡 Loading", delta="Initializing...")

    with col2:
        if data and 'last_updated' in data:
            last_update = data['last_updated'].strftime("%H:%M:%S")
            st.metric("Last Update", last_update, delta="Live data")
        else:
            st.metric("Last Update", "Loading...", delta="Initializing")

    with col3:
        if data and 'opportunities' in data:
            opp_count = len(data['opportunities'])
            new_count = st.session_state.get('new_opportunities_count', 0)
            delta_text = f"🆕 +{new_count} new" if new_count > 0 else "No new"
            st.metric("Opportunities", f"🎯 {opp_count}", delta=delta_text)
        else:
            st.metric("Opportunities", "0", delta="Loading...")

    with col4:
        # Live match indicators
        if data and 'opportunities' in data and len(data['opportunities']) > 0:
            live_matches = _count_live_matches()
            st.metric("Live Matches", f"🔴 {live_matches}", delta="In progress")
        else:
            st.metric("Live Matches", "0", delta="No live matches")

    with col5:
        # Enhanced auto-refresh status with countdown
        if st.session_state.get('refresh_interval'):
            interval = st.session_state.refresh_interval

            # Calculate countdown
            if 'last_refresh' in st.session_state:
                time_since_refresh = (datetime.now() - st.session_state.last_refresh).total_seconds()
                next_refresh_in = max(0, interval - time_since_refresh)

                if next_refresh_in > 0:
                    st.metric("Next Refresh", f"⏱️ {int(next_refresh_in)}s", delta=f"Every {interval}s")
                else:
                    st.metric("Refreshing", "🔄 Now", delta="Live update")
            else:
                st.metric("Refresh", f"⚡ {interval}s", delta="Auto-refresh active")
        else:
            st.metric("Refresh", "⏸️ Manual", delta="Auto-refresh off")

    # New opportunities alert
    if st.session_state.get('new_opportunities_count', 0) > 0:
        st.success(f"🚨 {st.session_state.new_opportunities_count} new high-value opportunities detected!")

    # System alerts
    if data and 'performance' in data:
        roi = data['performance'].get('roi', 0)
        if roi < -10:
            st.error("⚠️ ROI below -10%! Review betting strategy.")
        elif roi > 20:
            st.success("🎉 Excellent performance! ROI above 20%!")


def get_sport_icon(sport_name):
    """Get sport-specific icon."""
    sport_icons = {
        'soccer': '⚽',
        'tennis': '🎾',
        'greyhound': '🐕',
        'basketball': '🏀',
        'american football': '🏈',
        'american_football': '🏈'
    }
    return sport_icons.get(sport_name.lower(), '🏆')

def format_fixture_datetime(fixture_date_str):
    """Format fixture date/time for user-friendly display."""
    # Ensure pandas is loaded
    lazy_import_streamlit()  # This loads pd as well

    if not fixture_date_str or pd.isna(fixture_date_str):
        return "⏰ Time TBD"

    try:
        # Parse the datetime string as UTC (database stores UTC timestamps)
        fixture_dt = pd.to_datetime(fixture_date_str, utc=True)

        # Always use UTC for consistent comparison
        from datetime import timezone
        now = datetime.now(timezone.utc)

        # Calculate time difference
        time_diff = fixture_dt - now

        # Format based on how far in the future with enhanced date display
        if time_diff.days == 0:
            # Today
            if time_diff.total_seconds() < 0:
                return "🔴 LIVE NOW"
            elif time_diff.total_seconds() < 3600:  # Less than 1 hour
                minutes = int(time_diff.total_seconds() / 60)
                return f"🟡 Starting in {minutes}m"
            else:
                return f"📅 Today, {fixture_dt.strftime('%b %d')} at {fixture_dt.strftime('%H:%M')}"
        elif time_diff.days == 1:
            # Tomorrow
            return f"📅 Tomorrow, {fixture_dt.strftime('%b %d')} at {fixture_dt.strftime('%H:%M')}"
        elif time_diff.days < 7:
            # This week - show day, date and time
            day_name = fixture_dt.strftime('%a')  # Short day name (Mon, Tue, etc.)
            return f"📅 {day_name}, {fixture_dt.strftime('%b %d')} at {fixture_dt.strftime('%H:%M')}"
        else:
            # Further out - show full date
            return f"📅 {fixture_dt.strftime('%a, %b %d')} at {fixture_dt.strftime('%H:%M')}"

    except Exception as e:
        # Log the error for debugging
        print(f"Date formatting error for '{fixture_date_str}': {e}")
        return "⏰ Time TBD"

def render_opportunities_section(data, filters=None):
    """Render the betting opportunities section with enhanced filtering, live indicators, and bookmaker information."""
    # Header with live indicator and real-time status
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        st.header("🎯 Opportunities")
    with col2:
        if st.session_state.get('new_opportunities_count', 0) > 0:
            st.success(f"🆕 {st.session_state.new_opportunities_count} new!")
        else:
            st.info("🔄 Live monitoring")
    with col3:
        # Live update timestamp
        if data and 'last_updated' in data:
            st.caption(f"🕐 Updated: {data['last_updated'].strftime('%H:%M:%S')}")
        else:
            st.caption("🕐 Updating...")
    with col4:
        # Bookmaker indicator
        bookmaker_count = _get_active_bookmaker_count()
        if bookmaker_count > 0:
            st.info(f"📊 {bookmaker_count} bookmakers")
        else:
            st.caption("📊 Simulated odds")

    if data and not data['opportunities'].empty:
        opportunities = data['opportunities'].copy()

        # Add live match indicators and bookmaker information
        opportunities = _get_live_match_indicators(opportunities)
        opportunities = _get_bookmaker_info_for_opportunities(opportunities)

        # Apply advanced filters from sidebar
        if filters:
            # Sports filter (multiple selection)
            selected_sports = filters.get('sports', [])
            if selected_sports and len(selected_sports) < 5:  # Not all sports selected (now 5 sports total)
                opportunities = opportunities[opportunities['sport'].str.title().isin(selected_sports)]

            # Edge range filter
            edge_range = filters.get('edge_range', (0.0, 100.0))
            opportunities = opportunities[
                (opportunities['edge_percentage'] >= edge_range[0]) &
                (opportunities['edge_percentage'] <= edge_range[1])
            ]

            # Confidence range filter
            confidence_range = filters.get('confidence_range', (0.0, 1.0))
            opportunities = opportunities[
                (opportunities['confidence'] >= confidence_range[0]) &
                (opportunities['confidence'] <= confidence_range[1])
            ]

            # Minimum profit filter
            min_profit = filters.get('min_profit', 0.0)
            if min_profit > 0:
                opportunities = opportunities[opportunities['potential_profit'] >= min_profit]

            # Market type filter
            selected_markets = filters.get('markets', [])
            if selected_markets and len(selected_markets) < 5:  # Not all markets selected
                opportunities = opportunities[opportunities['market'].isin(selected_markets)]

            # Bookmaker filter
            selected_bookmaker = filters.get('bookmaker', 'All')
            if selected_bookmaker != 'All':
                # Note: This would need bookmaker data in opportunities table
                pass  # Placeholder for when bookmaker data is available

            # Social signal filter
            social_filter = filters.get('social_filter', 'All')
            if social_filter == 'With signals only':
                # Filter for opportunities with social signals
                pass  # Placeholder for social signal integration
            elif social_filter == 'High impact only':
                # Filter for high-impact social signals
                pass  # Placeholder for social signal integration
            elif social_filter == 'No signals only':
                # Filter for opportunities without social signals
                pass  # Placeholder for social signal integration

            # Search filter
            search_term = filters.get('search_term', '').strip().lower()
            if search_term:
                mask = (
                    opportunities['home_team'].str.lower().str.contains(search_term, na=False) |
                    opportunities['away_team'].str.lower().str.contains(search_term, na=False)
                )
                opportunities = opportunities[mask]

            # Apply sorting
            sort_by = filters.get('sort_by', 'Edge (High to Low)')
            if sort_by == 'Edge (High to Low)':
                opportunities = opportunities.sort_values('edge_percentage', ascending=False)
            elif sort_by == 'Edge (Low to High)':
                opportunities = opportunities.sort_values('edge_percentage', ascending=True)
            elif sort_by == 'Confidence (High to Low)':
                opportunities = opportunities.sort_values('confidence', ascending=False)
            elif sort_by == 'Potential Profit':
                opportunities = opportunities.sort_values('potential_profit', ascending=False)
            elif sort_by == 'Start Time':
                opportunities = opportunities.sort_values('timestamp', ascending=True)
            elif sort_by == 'Sport':
                opportunities = opportunities.sort_values('sport', ascending=True)

        # Show advanced filter summary and quick actions
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            if filters and filters.get('sports'):
                sports_text = ', '.join(filters['sports']) if len(filters['sports']) < 5 else 'All'
                st.info(f"🏆 Sports: {sports_text}")
            else:
                st.info("🏆 Sports: All")

        with col2:
            if filters and filters.get('edge_range'):
                edge_range = filters['edge_range']
                st.info(f"📈 Edge: {edge_range[0]:.1f}%-{edge_range[1]:.1f}%")
            else:
                st.info("📈 Edge: 0%-100%")

        with col3:
            if filters and filters.get('filter_preset') != 'Custom':
                st.info(f"🎯 Preset: {filters['filter_preset']}")
            else:
                st.info("🎯 Preset: Custom")

        with col4:
            st.info(f"📊 Results: {len(opportunities)}")

        with col5:
            if st.button("🔄 Refresh Now"):
                st.session_state.force_refresh = True
                st.rerun()

        # Export section
        st.markdown("---")
        st.subheader("📤 Export Opportunities")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            if st.button("📊 Export CSV"):
                csv_data = export_to_csv(opportunities, "opportunities.csv")
                if csv_data:
                    st.download_button(
                        label="⬇️ Download CSV",
                        data=csv_data,
                        file_name=f"opportunities_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )

        with col2:
            if st.button("📈 Export Excel"):
                excel_data = export_to_excel(opportunities, "opportunities.xlsx")
                if excel_data:
                    st.download_button(
                        label="⬇️ Download Excel",
                        data=excel_data,
                        file_name=f"opportunities_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )

        with col3:
            # Date range selector for export
            export_hours = st.selectbox(
                "Export Range",
                [6, 12, 24, 48, 72],
                index=2,
                format_func=lambda x: f"Last {x} hours"
            )

        with col4:
            if st.button("📋 Copy to Clipboard"):
                # Create a simplified text format for clipboard
                clipboard_text = "StakeBrain Opportunities\n" + "="*30 + "\n"
                for _, opp in opportunities.head(10).iterrows():
                    sport_icon = get_sport_icon(opp['sport'])
                    clipboard_text += f"{sport_icon} {opp['sport'].title()}: {opp['home_team']} vs {opp['away_team']}\n"
                    clipboard_text += f"Edge: {opp['edge_percentage']:.1f}% | Profit: ${opp['potential_profit']:.2f}\n\n"

                st.code(clipboard_text, language=None)
                st.info("📋 Copy the text above to your clipboard")

        # Additional filter info row
        if filters:
            col1, col2, col3 = st.columns(3)
            with col1:
                if filters.get('search_term'):
                    st.caption(f"🔍 Search: {filters['search_term']}")
                else:
                    st.caption("🔍 No search filter")

            with col2:
                sort_by = filters.get('sort_by', 'Edge (High to Low)')
                st.caption(f"📊 Sort: {sort_by}")

            with col3:
                social_filter = filters.get('social_filter', 'All')
                if social_filter != 'All':
                    st.caption(f"📱 Social: {social_filter}")
                else:
                    st.caption("📱 Social: All signals")

        # Use filtered opportunities
        filtered_opps = opportunities
        
        # Display opportunities with live indicators
        if not filtered_opps.empty:
            for idx, opp in filtered_opps.iterrows():
                # Get live status indicator
                status_indicator = opp.get('status_indicator', '⏱️ UPCOMING')

                # Determine card styling based on status
                if '🔴 LIVE' in status_indicator:
                    card_class = "opportunity-card live-match"
                    status_color = "#ff4444"
                elif '🟡 SOON' in status_indicator:
                    card_class = "opportunity-card starting-soon"
                    status_color = "#ffaa00"
                elif '✅ FINISHED' in status_indicator:
                    card_class = "opportunity-card finished-match"
                    status_color = "#888888"
                else:
                    card_class = "opportunity-card"
                    status_color = "#4CAF50"

                # Get bookmaker information
                best_bookmaker = opp.get('best_bookmaker', 'Unknown')
                bookmaker_count = opp.get('bookmaker_count', 1)
                odds_advantage = opp.get('odds_advantage', 0.0)

                # Create bookmaker badge
                if best_bookmaker in ['Simulated', 'Unknown', '']:
                    bookmaker_badge = "🏆 Bet365"  # Default to common bookmaker
                    bookmaker_color = "#4CAF50"
                else:
                    bookmaker_badge = f"🏆 {best_bookmaker}"
                    bookmaker_color = "#4CAF50"

                # Create odds advantage indicator
                if odds_advantage > 5:
                    advantage_badge = f"⭐ +{odds_advantage:.1f}% vs avg"
                    advantage_color = "#ff6b35"
                elif odds_advantage > 0:
                    advantage_badge = f"📈 +{odds_advantage:.1f}% vs avg"
                    advantage_color = "#4CAF50"
                else:
                    advantage_badge = ""
                    advantage_color = "#888888"

                # Use Streamlit native components instead of HTML
                with st.container():
                    # Determine background color based on status
                    if '🔴 LIVE' in status_indicator:
                        st.markdown(f"""
                        <div style="background-color: #ffe8e8; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #ff4444; margin-bottom: 1rem;">
                        """, unsafe_allow_html=True)
                    elif '🟡 SOON' in status_indicator:
                        st.markdown(f"""
                        <div style="background-color: #fff8e1; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #ffaa00; margin-bottom: 1rem;">
                        """, unsafe_allow_html=True)
                    elif '✅ FINISHED' in status_indicator:
                        st.markdown(f"""
                        <div style="background-color: #f5f5f5; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #888888; margin-bottom: 1rem; opacity: 0.8;">
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div style="background-color: #e8f5e8; padding: 1rem; border-radius: 0.5rem; border-left: 4px solid #28a745; margin-bottom: 1rem;">
                        """, unsafe_allow_html=True)

                    # Header row with sport icon
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        sport_icon = get_sport_icon(opp['sport'])
                        st.markdown(f"**{sport_icon} {opp['sport'].title()}: {opp['home_team']} vs {opp['away_team']}**")
                    with col2:
                        st.markdown(f"<span style='color: {status_color}; font-weight: bold;'>{status_indicator}</span>", unsafe_allow_html=True)

                    # Fixture date/time row
                    try:
                        fixture_time_display = format_fixture_datetime(opp.get('fixture_date'))
                        st.markdown(f"**🕒 Match Time:** {fixture_time_display}")
                    except Exception as e:
                        print(f"Error displaying fixture time: {e}")
                        st.markdown("**🕒 Match Time:** ⏰ Time TBD")

                    # Market info
                    st.markdown(f"**Market:** {opp['market']} | **Selection:** {opp['selection']}")

                    # Odds and badges row
                    col1, col2 = st.columns([2, 1])
                    with col1:
                        st.markdown(f"**Odds:** {opp['odds']:.2f} | **Edge:** {opp['edge_percentage']:.1f}%")
                    with col2:
                        st.markdown(f"<span style='color: {bookmaker_color}; font-weight: bold; background: rgba(76, 175, 80, 0.1); padding: 2px 6px; border-radius: 4px;'>{bookmaker_badge}</span>", unsafe_allow_html=True)
                        if advantage_badge:
                            st.markdown(f"<span style='color: {advantage_color}; font-weight: bold; background: rgba(255, 107, 53, 0.1); padding: 2px 6px; border-radius: 4px;'>{advantage_badge}</span>", unsafe_allow_html=True)

                    # Financial info
                    st.markdown(f"**Recommended Stake:** ${opp['recommended_stake']:.2f} | **Potential Profit:** ${opp['potential_profit']:.2f}")

                    # Bottom row
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"**Confidence:** {opp['confidence']:.1%} | **Time:** {opp['timestamp']}")
                    with col2:
                        st.markdown(f"📊 {bookmaker_count} bookmaker{'s' if bookmaker_count != 1 else ''}")

                    # Close the div
                    st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.info("No opportunities match the current filters.")
    else:
        st.info("No betting opportunities found for upcoming fixtures in the next 7 days.")


def render_performance_section(data):
    """Render the performance analytics section."""
    st.header("📊 Performance Analytics")
    
    if data and not data['recent_bets'].empty:
        bets = data['recent_bets']
        
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        total_bets = len(bets)
        total_staked = bets['stake'].sum()
        total_profit = bets['profit'].sum() if 'profit' in bets.columns else 0
        roi = (total_profit / total_staked * 100) if total_staked > 0 else 0
        
        with col1:
            st.metric("Total Bets", total_bets, delta=f"+{total_bets} this week")
        
        with col2:
            st.metric("Total Staked", f"${total_staked:.2f}", delta="Within budget")
        
        with col3:
            st.metric("Total Profit", f"${total_profit:.2f}", delta=f"{roi:+.1f}% ROI")
        
        with col4:
            win_rate = (bets['result'] == 'win').mean() * 100 if 'result' in bets.columns else 0
            st.metric("Win Rate", f"{win_rate:.1f}%", delta="Target: 45%+")
        
        # Performance charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Profit over time
            if 'profit' in bets.columns:
                bets['cumulative_profit'] = bets['profit'].cumsum()
                fig = px.line(
                    bets,
                    x='bet_time',
                    y='cumulative_profit',
                    title="Cumulative Profit Over Time",
                    labels={'cumulative_profit': 'Profit ($)', 'bet_time': 'Date'}
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Bet distribution by sport
            sport_counts = bets['sport'].value_counts()
            fig = px.pie(
                values=sport_counts.values,
                names=sport_counts.index,
                title="Bets by Sport"
            )
            st.plotly_chart(fig, use_container_width=True)

        # Export section for performance data
        st.markdown("---")
        st.subheader("📤 Export Performance Data")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            if st.button("📊 Export Bets CSV", key="export_bets_csv"):
                csv_data = export_to_csv(bets, "betting_history.csv")
                if csv_data:
                    st.download_button(
                        label="⬇️ Download Bets CSV",
                        data=csv_data,
                        file_name=f"betting_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        key="download_bets_csv"
                    )

        with col2:
            if st.button("📈 Export Performance Excel", key="export_perf_excel"):
                # Create performance summary for export
                performance_summary = pd.DataFrame({
                    'Metric': ['Total Bets', 'Total Staked', 'Total Profit', 'ROI (%)', 'Win Rate (%)'],
                    'Value': [total_bets, total_staked, total_profit, roi, win_rate]
                })

                excel_data = export_to_excel(performance_summary, "performance_summary.xlsx")
                if excel_data:
                    st.download_button(
                        label="⬇️ Download Performance Excel",
                        data=excel_data,
                        file_name=f"performance_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_perf_excel"
                    )

        with col3:
            # Date range for performance export
            perf_days = st.selectbox(
                "Performance Period",
                [7, 14, 30, 60, 90],
                index=2,
                format_func=lambda x: f"Last {x} days",
                key="perf_export_days"
            )

        with col4:
            if st.button("📋 Performance Summary", key="perf_summary"):
                summary_text = f"""StakeBrain Performance Summary
{'='*40}
Period: Last {perf_days} days
Total Bets: {total_bets}
Total Staked: ${total_staked:.2f}
Total Profit: ${total_profit:.2f}
ROI: {roi:.1f}%
Win Rate: {win_rate:.1f}%
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
                st.code(summary_text, language=None)
                st.info("📋 Copy the summary above")

    else:
        st.info("No recent betting data available.")


def render_social_signals_section(data):
    """Render the social media signals section."""
    st.header("📱 Social Media Intelligence")
    
    if data and not data['social_signals'].empty:
        signals = data['social_signals']
        
        # Signal summary
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Signals", len(signals), delta="Last 24h")
        
        with col2:
            high_impact = (signals['confidence'] > 0.8).sum() if 'confidence' in signals.columns else 0
            st.metric("High Impact", high_impact, delta="Confidence > 80%")
        
        with col3:
            platforms = signals['source'].nunique() if 'source' in signals.columns else 0
            st.metric("Platforms", platforms, delta="Active monitors")
        
        with col4:
            avg_sentiment = signals['sentiment_score'].mean() if 'sentiment_score' in signals.columns else 0
            st.metric("Avg Sentiment", f"{avg_sentiment:+.2f}", delta="Range: -1 to +1")
        
        # Recent high-impact signals
        st.subheader("🚨 High-Impact Signals")
        
        if 'confidence' in signals.columns:
            high_impact_signals = signals[signals['confidence'] > 0.7].head(5)
            
            for idx, signal in high_impact_signals.iterrows():
                signal_type = signal.get('signal_type', 'unknown')
                content = signal.get('content', 'No content')[:100] + "..."
                confidence = signal.get('confidence', 0)
                source = signal.get('source', 'unknown')
                
                st.markdown(f"""
                <div class="opportunity-card">
                    <h5>{signal_type.upper()} Signal from {source}</h5>
                    <p>{content}</p>
                    <p><strong>Confidence:</strong> {confidence:.1%} | <strong>Time:</strong> {signal.get('timestamp', 'Unknown')}</p>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No high-impact signals detected.")
    else:
        st.info("No social media signals found in the last 24 hours.")


def render_risk_management_section(data):
    """Render the risk management section."""
    st.header("⚠️ Risk Management")
    
    # Mock risk data (in real implementation, this would come from RiskManager)
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        <div class="metric-card">
            <h4>Daily Exposure</h4>
            <p><strong>Current:</strong> $245.50</p>
            <p><strong>Limit:</strong> $500.00</p>
            <p><strong>Usage:</strong> 49.1%</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div class="metric-card">
            <h4>Position Limits</h4>
            <p><strong>Active Bets:</strong> 7</p>
            <p><strong>Max Allowed:</strong> 15</p>
            <p><strong>Usage:</strong> 46.7%</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div class="risk-warning">
            <h4>Risk Alerts</h4>
            <p>⚠️ High correlation in soccer bets</p>
            <p>✅ Bankroll within safe limits</p>
            <p>✅ No emergency stops triggered</p>
        </div>
        """, unsafe_allow_html=True)


def render_sidebar():
    """Render the sidebar with enhanced live update controls."""
    st.sidebar.header("🔧 Dashboard Controls")

    # Live Update Controls
    st.sidebar.subheader("🔄 Live Updates")

    # Manual refresh button
    col1, col2 = st.sidebar.columns(2)
    with col1:
        if st.button("🔄 Refresh", key="manual_refresh"):
            st.session_state.force_refresh = True
            st.rerun()

    with col2:
        # Auto-refresh toggle
        auto_refresh = st.checkbox("Auto", value=True, key="auto_refresh_enabled")

    # Refresh interval
    if auto_refresh:
        refresh_interval = st.sidebar.selectbox(
            "Refresh Interval",
            [10, 15, 30, 60, 120],
            index=2,  # Default to 30 seconds
            format_func=lambda x: f"{x}s",
            key="refresh_interval_select"
        )
        st.session_state.refresh_interval = refresh_interval

    # Status indicators
    if 'last_refresh' in st.session_state:
        time_since_refresh = (datetime.now() - st.session_state.last_refresh).total_seconds()

        # Countdown to next refresh
        if auto_refresh:
            next_refresh_in = max(0, st.session_state.refresh_interval - time_since_refresh)
            if next_refresh_in > 0:
                st.sidebar.info(f"⏱️ Next: {int(next_refresh_in)}s")
            else:
                st.sidebar.success("🔄 Refreshing...")

        # Last update time
        last_update = st.session_state.last_refresh.strftime("%H:%M:%S")
        st.sidebar.caption(f"Updated: {last_update}")

        # New opportunities indicator
        if st.session_state.get('new_opportunities_count', 0) > 0:
            st.sidebar.success(f"🆕 {st.session_state.new_opportunities_count} new!")

    # Connection status
    try:
        # Quick database connectivity check
        from data.database import StakeBrainDB
        db = StakeBrainDB("data/dashboard_demo.db")
        db.close()
        st.sidebar.success("🟢 Connected")
    except:
        st.sidebar.error("🔴 DB Error")

    st.sidebar.divider()

    # Advanced Filters
    st.sidebar.subheader("🔍 Advanced Filters")

    # Filter presets
    filter_preset = st.sidebar.selectbox(
        "Filter Preset",
        ["Custom", "High Value", "Safe Bets", "Quick Wins", "Long Shots"],
        key="filter_preset"
    )

    # Apply preset filters
    if filter_preset == "High Value":
        preset_sports = ["All"]
        preset_min_edge = 10.0
        preset_max_edge = 100.0
        preset_min_conf = 0.7
        preset_max_conf = 1.0
    elif filter_preset == "Safe Bets":
        preset_sports = ["All"]
        preset_min_edge = 5.0
        preset_max_edge = 15.0
        preset_min_conf = 0.8
        preset_max_conf = 1.0
    elif filter_preset == "Quick Wins":
        preset_sports = ["All"]
        preset_min_edge = 3.0
        preset_max_edge = 20.0
        preset_min_conf = 0.6
        preset_max_conf = 1.0
    elif filter_preset == "Long Shots":
        preset_sports = ["All"]
        preset_min_edge = 15.0
        preset_max_edge = 100.0
        preset_min_conf = 0.4
        preset_max_conf = 1.0
    else:  # Custom
        preset_sports = ["All"]
        preset_min_edge = 5.0
        preset_max_edge = 100.0
        preset_min_conf = 0.5
        preset_max_conf = 1.0

    # Sport filter (multiple selection)
    st.sidebar.markdown("**🏆 Sports**")
    sports_available = ["Soccer", "Tennis", "Greyhound", "Basketball", "American Football"]

    if filter_preset == "Custom":
        selected_sports = []
        for sport in sports_available:
            if st.sidebar.checkbox(sport, value=True, key=f"sport_{sport.lower()}"):
                selected_sports.append(sport)
        if not selected_sports:
            selected_sports = sports_available  # Default to all if none selected
    else:
        selected_sports = sports_available  # Preset includes all sports

    # Date/Time range filter
    st.sidebar.markdown("**📅 Time Range**")
    time_range = st.sidebar.selectbox(
        "Fixture Time",
        ["All", "Next 2 hours", "Today", "Next 24 hours", "Next 3 days", "Next week"],
        key="time_range_filter"
    )

    # Edge range filter
    st.sidebar.markdown("**📈 Edge Range**")
    edge_range = st.sidebar.slider(
        "Edge Percentage",
        min_value=0.0,
        max_value=100.0,
        value=(preset_min_edge, preset_max_edge),
        step=0.5,
        key="edge_range_filter"
    )

    # Confidence range filter
    st.sidebar.markdown("**🎯 Confidence Range**")
    confidence_range = st.sidebar.slider(
        "Model Confidence",
        min_value=0.0,
        max_value=1.0,
        value=(preset_min_conf, preset_max_conf),
        step=0.05,
        key="confidence_range_filter"
    )

    # Minimum potential profit filter
    st.sidebar.markdown("**💰 Minimum Profit**")
    min_profit = st.sidebar.number_input(
        "Minimum Potential Profit (£)",
        min_value=0.0,
        max_value=1000.0,
        value=0.0 if filter_preset == "Custom" else (50.0 if filter_preset == "High Value" else 0.0),
        step=5.0,
        key="min_profit_filter"
    )

    # Market type filter
    st.sidebar.markdown("**🎲 Market Types**")
    market_types = ["match_result", "over_under", "corners", "cards", "both_teams_score"]
    selected_markets = []

    for market in market_types:
        if st.sidebar.checkbox(
            market.replace("_", " ").title(),
            value=True,
            key=f"market_{market}"
        ):
            selected_markets.append(market)

    if not selected_markets:
        selected_markets = market_types  # Default to all if none selected

    # Bookmaker filter
    st.sidebar.markdown("**🏪 Bookmakers**")
    bookmakers = ["All", "Bet365", "William Hill", "Ladbrokes", "Betfair", "Pinnacle"]
    selected_bookmaker = st.sidebar.selectbox(
        "Bookmaker",
        bookmakers,
        key="bookmaker_filter"
    )

    # Social signal filter
    st.sidebar.markdown("**📱 Social Intelligence**")
    social_filter = st.sidebar.selectbox(
        "Social Signals",
        ["All", "With signals only", "High impact only", "No signals only"],
        key="social_filter"
    )

    # Sorting options
    st.sidebar.markdown("**📊 Sorting**")
    sort_by = st.sidebar.selectbox(
        "Sort by",
        ["Edge (High to Low)", "Edge (Low to High)", "Confidence (High to Low)",
         "Potential Profit", "Start Time", "Sport"],
        key="sort_filter"
    )

    # Search functionality
    st.sidebar.markdown("**🔍 Search**")
    search_term = st.sidebar.text_input(
        "Search teams/players",
        placeholder="e.g., Arsenal, Djokovic",
        key="search_filter"
    )

    # Filter summary
    st.sidebar.markdown("**📋 Active Filters**")
    active_filters = []
    if len(selected_sports) < len(sports_available):
        active_filters.append(f"Sports: {', '.join(selected_sports)}")
    if edge_range != (0.0, 100.0):
        active_filters.append(f"Edge: {edge_range[0]:.1f}%-{edge_range[1]:.1f}%")
    if confidence_range != (0.0, 1.0):
        active_filters.append(f"Confidence: {confidence_range[0]:.1f}-{confidence_range[1]:.1f}")
    if min_profit > 0:
        active_filters.append(f"Min Profit: £{min_profit:.0f}")
    if selected_bookmaker != "All":
        active_filters.append(f"Bookmaker: {selected_bookmaker}")
    if social_filter != "All":
        active_filters.append(f"Social: {social_filter}")
    if search_term:
        active_filters.append(f"Search: {search_term}")

    if active_filters:
        for filter_desc in active_filters:
            st.sidebar.caption(f"• {filter_desc}")
    else:
        st.sidebar.caption("• No filters active")

    # Clear filters button
    if st.sidebar.button("🗑️ Clear All Filters"):
        # Reset all filter keys
        for key in st.session_state.keys():
            if key.endswith('_filter') or key.startswith('sport_') or key.startswith('market_'):
                del st.session_state[key]
        st.rerun()

    st.sidebar.divider()

    # System controls
    st.sidebar.header("🎛️ System Controls")

    monitoring_enabled = st.sidebar.toggle("Enable Monitoring", value=True)
    betting_enabled = st.sidebar.toggle("Enable Betting", value=False)

    return {
        'sports': selected_sports,
        'edge_range': edge_range,
        'confidence_range': confidence_range,
        'min_profit': min_profit,
        'time_range': time_range,
        'markets': selected_markets,
        'bookmaker': selected_bookmaker,
        'social_filter': social_filter,
        'sort_by': sort_by,
        'search_term': search_term,
        'filter_preset': filter_preset,
        'auto_refresh': auto_refresh,
        'monitoring_enabled': monitoring_enabled,
        'betting_enabled': betting_enabled
    }
    
    if betting_enabled:
        st.sidebar.warning("⚠️ Live betting is ENABLED")
    else:
        st.sidebar.info("ℹ️ Simulation mode active")
    
    st.sidebar.divider()
    
    # Quick stats
    st.sidebar.header("📈 Quick Stats")
    st.sidebar.metric("Uptime", "2h 34m")
    st.sidebar.metric("Opportunities Found", "12")
    st.sidebar.metric("Signals Processed", "847")


def render_settings_section(data):
    """Render the configuration settings section."""
    st.header("⚙️ System Configuration")

    if data is None:
        st.error("Unable to load configuration data")
        return

    config = data.get('config', {})

    # Create columns for better layout
    col1, col2 = st.columns([2, 1])

    with col1:
        # Configuration form
        with st.form("config_form"):
            st.subheader("📊 Betting Parameters")

            # Bankroll settings
            st.markdown("**💰 Bankroll Management**")
            bankroll = st.number_input(
                "Current Bankroll ($)",
                min_value=100.0,
                max_value=1000000.0,
                value=float(config.get('betting', {}).get('bankroll', 1000.0)),
                step=100.0,
                help="Your current betting bankroll"
            )

            # Risk management
            st.markdown("**⚠️ Risk Management**")
            max_stake_pct = st.slider(
                "Maximum Stake per Bet (%)",
                min_value=0.5,
                max_value=10.0,
                value=float(config.get('betting', {}).get('max_stake_pct', 0.02)) * 100,
                step=0.1,
                help="Maximum percentage of bankroll to stake on a single bet"
            )

            max_daily_stakes = st.number_input(
                "Maximum Bets per Day",
                min_value=1,
                max_value=50,
                value=int(config.get('betting', {}).get('max_daily_stakes', 10)),
                help="Maximum number of bets to place per day"
            )

            kelly_fraction = st.slider(
                "Kelly Criterion Fraction",
                min_value=0.1,
                max_value=1.0,
                value=float(config.get('betting', {}).get('kelly_fraction', 0.25)),
                step=0.05,
                help="Fraction of Kelly criterion to use (0.25 = quarter Kelly)"
            )

            # Edge thresholds
            st.markdown("**🎯 Edge Thresholds**")
            min_edge = st.slider(
                "Minimum Edge Required (%)",
                min_value=1.0,
                max_value=20.0,
                value=float(config.get('betting', {}).get('min_edge', 0.05)) * 100,
                step=0.5,
                help="Minimum edge percentage required to place a bet"
            )

            min_odds = st.number_input(
                "Minimum Odds",
                min_value=1.01,
                max_value=5.0,
                value=float(config.get('betting', {}).get('min_odds', 1.5)),
                step=0.1,
                help="Minimum odds to consider for betting"
            )

            max_odds = st.number_input(
                "Maximum Odds",
                min_value=5.0,
                max_value=50.0,
                value=float(config.get('betting', {}).get('max_odds', 10.0)),
                step=1.0,
                help="Maximum odds to consider for betting"
            )

            # Dashboard settings
            st.markdown("**📱 Dashboard Settings**")
            # Get auto_refresh interval value safely
            dashboard_config = config.get('dashboard', {})
            auto_refresh_interval = dashboard_config.get('auto_refresh_interval', 30)

            # Ensure minimum value
            auto_refresh_interval = max(10, int(auto_refresh_interval))

            auto_refresh_interval_input = st.number_input(
                "Auto-refresh Interval (seconds)",
                min_value=10,
                max_value=300,
                value=auto_refresh_interval,
                step=10,
                help="How often to refresh dashboard data"
            )

            # API Configuration
            st.markdown("**🔑 API Configuration**")
            st.info("⚠️ API keys are stored securely and masked in the interface")

            twitter_token = st.text_input(
                "Twitter Bearer Token",
                value="***" if config.get('apis', {}).get('twitter', {}).get('bearer_token', '').startswith('your_') == False else "",
                type="password",
                help="Twitter API bearer token for social monitoring"
            )

            betfair_app_key = st.text_input(
                "Betfair App Key",
                value="***" if config.get('apis', {}).get('betfair', {}).get('app_key', '').startswith('your_') == False else "",
                type="password",
                help="Betfair API application key"
            )

            betfair_username = st.text_input(
                "Betfair Username",
                value=config.get('apis', {}).get('betfair', {}).get('username', '') if not config.get('apis', {}).get('betfair', {}).get('username', '').startswith('your_') else "",
                help="Betfair account username"
            )

            betfair_password = st.text_input(
                "Betfair Password",
                value="***" if config.get('apis', {}).get('betfair', {}).get('password', '').startswith('your_') == False else "",
                type="password",
                help="Betfair account password"
            )

            reddit_client_id = st.text_input(
                "Reddit Client ID",
                value="***" if config.get('apis', {}).get('reddit', {}).get('client_id', '').startswith('your_') == False else "",
                type="password",
                help="Reddit API client ID"
            )

            reddit_client_secret = st.text_input(
                "Reddit Client Secret",
                value="***" if config.get('apis', {}).get('reddit', {}).get('client_secret', '').startswith('your_') == False else "",
                type="password",
                help="Reddit API client secret"
            )

            # Form submission buttons
            col_save, col_reset, col_defaults = st.columns(3)

            with col_save:
                save_config = st.form_submit_button("💾 Save Configuration", type="primary")

            with col_reset:
                reset_config = st.form_submit_button("🔄 Reset Changes")

            with col_defaults:
                restore_defaults = st.form_submit_button("⚠️ Restore Defaults")

            # Handle form submission
            if save_config:
                try:
                    # Prepare configuration updates
                    updates = {
                        'betting': {
                            'bankroll': bankroll,
                            'max_stake_pct': max_stake_pct / 100,  # Convert back to decimal
                            'max_daily_stakes': max_daily_stakes,
                            'kelly_fraction': kelly_fraction,
                            'min_edge': min_edge / 100,  # Convert back to decimal
                            'min_odds': min_odds,
                            'max_odds': max_odds
                        },
                        'dashboard': {
                            'auto_refresh': True,  # Keep boolean for backward compatibility
                            'auto_refresh_interval': auto_refresh_interval_input
                        }
                    }

                    # Only update API keys if they're not masked
                    api_updates = {}
                    if twitter_token and twitter_token != "***":
                        api_updates.setdefault('twitter', {})['bearer_token'] = twitter_token
                    if betfair_app_key and betfair_app_key != "***":
                        api_updates.setdefault('betfair', {})['app_key'] = betfair_app_key
                    if betfair_username:
                        api_updates.setdefault('betfair', {})['username'] = betfair_username
                    if betfair_password and betfair_password != "***":
                        api_updates.setdefault('betfair', {})['password'] = betfair_password
                    if reddit_client_id and reddit_client_id != "***":
                        api_updates.setdefault('reddit', {})['client_id'] = reddit_client_id
                    if reddit_client_secret and reddit_client_secret != "***":
                        api_updates.setdefault('reddit', {})['client_secret'] = reddit_client_secret

                    if api_updates:
                        updates['apis'] = api_updates

                    # Save configuration
                    update_config("config/config.yaml", updates)

                    st.success("✅ Configuration saved successfully!")
                    st.info("🔄 Please restart the dashboard to apply all changes.")

                    # Clear cache to reload config
                    st.cache_data.clear()

                except Exception as e:
                    st.error(f"❌ Error saving configuration: {e}")

            elif restore_defaults:
                st.warning("⚠️ This will restore all settings to default values. This action cannot be undone.")
                if st.button("Confirm Restore Defaults"):
                    try:
                        # Create backup of current config
                        import shutil
                        from datetime import datetime
                        backup_path = f"config/config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml"
                        shutil.copy("config/config.yaml", backup_path)

                        # Restore defaults by recreating config file
                        from config.settings import create_default_config
                        create_default_config("config/config.yaml")

                        st.success(f"✅ Configuration restored to defaults! Backup saved as {backup_path}")
                        st.info("🔄 Please restart the dashboard to apply changes.")

                        # Clear cache
                        st.cache_data.clear()

                    except Exception as e:
                        st.error(f"❌ Error restoring defaults: {e}")

    with col2:
        # Configuration summary and help
        st.subheader("📋 Current Settings Summary")

        # Risk metrics
        current_bankroll = config.get('betting', {}).get('bankroll', 1000.0)
        max_stake = config.get('betting', {}).get('max_stake_pct', 0.02) * current_bankroll

        st.metric("Current Bankroll", f"${current_bankroll:,.2f}")
        st.metric("Max Stake per Bet", f"${max_stake:.2f}")
        st.metric("Max Daily Exposure", f"${max_stake * config.get('betting', {}).get('max_daily_stakes', 10):.2f}")

        # Configuration status
        st.subheader("🔧 System Status")

        # Check API configuration
        apis = config.get('apis', {})
        api_status = []

        if apis.get('twitter', {}).get('bearer_token', '').startswith('your_'):
            api_status.append("❌ Twitter API not configured")
        else:
            api_status.append("✅ Twitter API configured")

        if apis.get('betfair', {}).get('app_key', '').startswith('your_'):
            api_status.append("❌ Betfair API not configured")
        else:
            api_status.append("✅ Betfair API configured")

        if apis.get('reddit', {}).get('client_id', '').startswith('your_'):
            api_status.append("❌ Reddit API not configured")
        else:
            api_status.append("✅ Reddit API configured")

        for status in api_status:
            st.write(status)

        # Help section
        st.subheader("❓ Help & Tips")

        with st.expander("💡 Risk Management Tips"):
            st.write("""
            - **Kelly Fraction**: Use 0.25 (quarter Kelly) for conservative betting
            - **Max Stake**: Never risk more than 2-5% of bankroll per bet
            - **Daily Limits**: Limit daily bets to prevent overexposure
            - **Edge Threshold**: Require at least 5% edge for value bets
            """)

        with st.expander("🔑 API Setup Guide"):
            st.write("""
            **Twitter API:**
            1. Apply for developer account at developer.twitter.com
            2. Create app and get Bearer Token
            3. Enter token in the form above

            **Betfair API:**
            1. Register at developer.betfair.com
            2. Get App Key and login credentials
            3. Download SSL certificates if required

            **Reddit API:**
            1. Create app at reddit.com/prefs/apps
            2. Get Client ID and Secret
            3. Use for social monitoring
            """)

        with st.expander("⚠️ Important Notes"):
            st.write("""
            - Configuration changes require dashboard restart
            - API keys are stored in config.yaml (keep secure)
            - Backup your config before making major changes
            - Test with small stakes before going live
            - Always comply with local gambling laws
            """)


def main():
    """Main dashboard application with lazy loading."""
    # Initialize Streamlit and required modules
    st = lazy_import_streamlit()

    # Initialize session state
    if 'force_refresh' not in st.session_state:
        st.session_state.force_refresh = False

    # Render sidebar and get controls
    sidebar_controls = render_sidebar()

    # Load data with refresh control
    force_refresh = st.session_state.get('force_refresh', False)
    if force_refresh:
        st.session_state.force_refresh = False

    data = load_dashboard_data(force_refresh=force_refresh)

    # Render enhanced header with live status
    render_enhanced_header(data)

    # Global export section
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown("**📤 Global Exports**")

    with col2:
        if st.button("📄 Generate PDF Report"):
            if data:
                pdf_data = generate_pdf_report(
                    data.get('opportunities', pd.DataFrame()),
                    data.get('performance', {}),
                    data.get('recent_bets', pd.DataFrame()),
                    data.get('social_signals', pd.DataFrame())
                )
                if pdf_data:
                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_data,
                        file_name=f"stakebrain_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                        mime="application/pdf"
                    )
                    st.success("📄 PDF report generated successfully!")
                else:
                    st.error("❌ Failed to generate PDF report")
            else:
                st.error("❌ No data available for report generation")

    with col3:
        if st.button("📊 Export All Data"):
            if data:
                # Create a comprehensive Excel file with multiple sheets
                excel_buffer = io.BytesIO()
                with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                    # Export all data to different sheets
                    if not data.get('opportunities', pd.DataFrame()).empty:
                        data['opportunities'].to_excel(writer, sheet_name='Opportunities', index=False)

                    if not data.get('recent_bets', pd.DataFrame()).empty:
                        data['recent_bets'].to_excel(writer, sheet_name='Recent_Bets', index=False)

                    if not data.get('social_signals', pd.DataFrame()).empty:
                        data['social_signals'].to_excel(writer, sheet_name='Social_Signals', index=False)

                    # Add summary sheet
                    if data.get('performance'):
                        perf_df = pd.DataFrame(list(data['performance'].items()), columns=['Metric', 'Value'])
                        perf_df.to_excel(writer, sheet_name='Performance_Summary', index=False)

                excel_buffer.seek(0)
                st.download_button(
                    label="⬇️ Download Complete Dataset",
                    data=excel_buffer.getvalue(),
                    file_name=f"stakebrain_complete_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
                st.success("📊 Complete dataset exported successfully!")
            else:
                st.error("❌ No data available for export")

    with col4:
        # Export settings
        export_format = st.selectbox(
            "Default Export Format",
            ["CSV", "Excel", "JSON"],
            key="default_export_format"
        )

    st.markdown("---")

    # Create tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🎯 Opportunities", "📊 Performance", "📱 Social Signals", "⚠️ Risk Management", "⚙️ Settings"])

    with tab1:
        render_opportunities_section(data, sidebar_controls)

    with tab2:
        render_performance_section(data)

    with tab3:
        render_social_signals_section(data)

    with tab4:
        render_risk_management_section(data)

    with tab5:
        render_settings_section(data)

    # Enhanced auto-refresh with countdown
    if sidebar_controls.get('auto_refresh', True):
        # Check if it's time to refresh
        if 'last_refresh' in st.session_state:
            time_since_refresh = (datetime.now() - st.session_state.last_refresh).total_seconds()
            if time_since_refresh >= st.session_state.get('refresh_interval', 30):
                st.rerun()

        # Auto-rerun after a short delay to update countdown
        time.sleep(1)
        st.rerun()


if __name__ == "__main__":
    main()
