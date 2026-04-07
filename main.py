#!/usr/bin/env python3
"""
StakeBrain - Pro Sports Betting Value Engine
Main entry point for the betting system with optimized dependency loading.

Usage:
    python main.py --mode live          # Live betting mode
    python main.py --mode backtest      # Backtesting mode
    python main.py --mode dashboard     # Launch dashboard
    python main.py --mode collect       # Data collection only
    python main.py --check-deps         # Check dependencies
    python main.py --install-deps       # Install missing dependencies
"""

import argparse
import sys
import logging
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import only essential modules at startup
from stakebrain_init import initialize_stakebrain


def run_dependency_check():
    """Run dependency checker."""
    from check_dependencies import main as check_deps
    check_deps()

def run_dependency_install():
    """Run dependency installer."""
    from check_dependencies import DependencyChecker
    checker = DependencyChecker()
    results = checker.check_all_dependencies()
    checker.interactive_install(results)

def main():
    """Main entry point with optimized loading."""
    parser = argparse.ArgumentParser(description='StakeBrain - Sports Betting Value Engine')
    parser.add_argument('--mode', choices=['live', 'backtest', 'dashboard', 'collect'],
                       default='live', help='Operation mode')
    parser.add_argument('--config', default='config/config.yaml',
                       help='Configuration file path')
    parser.add_argument('--sport', choices=['soccer', 'tennis', 'greyhound', 'all'],
                       default='all', help='Sport to focus on')
    parser.add_argument('--dry-run', action='store_true',
                       help='Simulate without placing actual bets')
    parser.add_argument('--check-deps', action='store_true',
                       help='Check dependencies and exit')
    parser.add_argument('--install-deps', action='store_true',
                       help='Install missing dependencies')
    parser.add_argument('--minimal', action='store_true',
                       help='Minimal initialization (core only)')
    parser.add_argument('--verbose', action='store_true',
                       help='Verbose initialization output')

    args = parser.parse_args()

    # Handle dependency management
    if args.check_deps:
        run_dependency_check()
        return

    if args.install_deps:
        run_dependency_install()
        return

    # Determine initialization mode
    if args.minimal:
        init_mode = "minimal"
    elif args.mode == 'dashboard':
        init_mode = "dashboard"
    elif args.mode in ['live', 'backtest', 'collect']:
        init_mode = "core"
    else:
        init_mode = "full"

    print(f"🚀 Starting StakeBrain in {args.mode} mode...")
    if args.verbose:
        print(f"   Initialization mode: {init_mode}")

    try:
        # Initialize StakeBrain with staged loading
        components = initialize_stakebrain(mode=init_mode, verbose=args.verbose)

        # Get initialized components
        config = components['initialized'].get('config')
        database = components['initialized'].get('database')

        if not config:
            print("❌ Failed to load configuration")
            sys.exit(1)

        # Setup logging
        logger = logging.getLogger(__name__)
        logger.info(f"StakeBrain initialized in {args.mode} mode")

        # Run the requested mode with lazy loading
        if args.mode == 'live':
            # Lazy load engine components
            from engine.core import StakeBrainEngine
            engine = StakeBrainEngine(config, sport=args.sport, dry_run=args.dry_run)
            engine.run_live()

        elif args.mode == 'backtest':
            # Lazy load backtest engine
            from simulation.backtest import BacktestEngine
            backtest_engine = BacktestEngine(config, sport=args.sport)
            backtest_engine.run()

        elif args.mode == 'dashboard':
            # Dashboard components should already be loaded
            if 'dashboard' in components['lazy']:
                components['lazy']['dashboard']()  # Trigger lazy load

            # Launch dashboard
            import subprocess
            subprocess.run([sys.executable, '-m', 'streamlit', 'run', 'dashboard/main.py'])

        elif args.mode == 'collect':
            # Lazy load engine for data collection only
            from engine.core import StakeBrainEngine
            engine = StakeBrainEngine(config, sport=args.sport)
            engine.collect_data_only()

    except KeyboardInterrupt:
        print("\n🛑 Shutting down StakeBrain...")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
