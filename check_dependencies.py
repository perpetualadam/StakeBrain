#!/usr/bin/env python3
"""
StakeBrain Dependency Checker and Auto-Installer
Validates required dependencies and offers automatic installation.
"""

import sys
import subprocess
import importlib
import importlib.util
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import json
import time

class DependencyChecker:
    """Checks and manages StakeBrain dependencies."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.missing_packages = []
        self.installed_packages = []
        self.failed_packages = []
        
        # Define dependency stages and their requirements
        self.dependency_stages = {
            'core': {
                'file': 'requirements-core.txt',
                'description': 'Core system dependencies (essential)',
                'packages': [
                    'yaml', 'dotenv', 'pytz', 'dateutil', 'requests', 
                    'bs4', 'lxml', 'pydantic', 'pandas', 'numpy', 
                    'sqlalchemy', 'apscheduler', 'sklearn', 'scipy'
                ]
            },
            'dashboard': {
                'file': 'requirements-dashboard.txt', 
                'description': 'Web dashboard and visualization',
                'packages': ['streamlit', 'plotly', 'reportlab']
            },
            'scraping': {
                'file': 'requirements-scraping.txt',
                'description': 'Data collection and web scraping', 
                'packages': ['selenium', 'fake_useragent', 'tweepy', 'praw', 'httpx']
            },
            'nlp': {
                'file': 'requirements-nlp.txt',
                'description': 'Natural language processing',
                'packages': ['spacy', 'textblob', 'nltk']
            },
            'optional': {
                'file': 'requirements-optional.txt',
                'description': 'Optional advanced features',
                'packages': ['xgboost', 'numba', 'joblib', 'cryptography']
            }
        }
        
        # Package name mappings (import name -> pip name)
        self.package_mappings = {
            'yaml': 'PyYAML',
            'dotenv': 'python-dotenv',
            'dateutil': 'python-dateutil',
            'bs4': 'beautifulsoup4',
            'sklearn': 'scikit-learn',
            'apscheduler': 'APScheduler',
            'fake_useragent': 'fake-useragent',
            'praw': 'praw',
            'httpx': 'httpx'
        }
    
    def check_package(self, package_name: str) -> bool:
        """Check if a package is installed and importable."""
        try:
            importlib.import_module(package_name)
            return True
        except ImportError:
            return False
    
    def get_pip_name(self, import_name: str) -> str:
        """Get the pip package name from import name."""
        return self.package_mappings.get(import_name, import_name)
    
    def check_stage_dependencies(self, stage: str) -> Tuple[List[str], List[str]]:
        """Check dependencies for a specific stage."""
        if stage not in self.dependency_stages:
            return [], []
        
        stage_info = self.dependency_stages[stage]
        missing = []
        installed = []
        
        for package in stage_info['packages']:
            if self.check_package(package):
                installed.append(package)
            else:
                missing.append(package)
        
        return missing, installed
    
    def install_package(self, package_name: str) -> bool:
        """Install a package using pip."""
        pip_name = self.get_pip_name(package_name)
        
        try:
            print(f"   Installing {pip_name}...")
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', pip_name],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                print(f"   ✅ Successfully installed {pip_name}")
                return True
            else:
                print(f"   ❌ Failed to install {pip_name}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"   ⏰ Timeout installing {pip_name}")
            return False
        except Exception as e:
            print(f"   ❌ Error installing {pip_name}: {e}")
            return False
    
    def install_requirements_file(self, requirements_file: str) -> bool:
        """Install packages from a requirements file."""
        file_path = self.project_root / requirements_file
        
        if not file_path.exists():
            print(f"   ❌ Requirements file not found: {requirements_file}")
            return False
        
        try:
            print(f"   Installing from {requirements_file}...")
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '-r', str(file_path)],
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            if result.returncode == 0:
                print(f"   ✅ Successfully installed from {requirements_file}")
                return True
            else:
                print(f"   ❌ Failed to install from {requirements_file}: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print(f"   ⏰ Timeout installing from {requirements_file}")
            return False
        except Exception as e:
            print(f"   ❌ Error installing from {requirements_file}: {e}")
            return False
    
    def check_all_dependencies(self) -> Dict[str, Dict[str, List[str]]]:
        """Check all dependency stages."""
        results = {}
        
        for stage, stage_info in self.dependency_stages.items():
            missing, installed = self.check_stage_dependencies(stage)
            results[stage] = {
                'missing': missing,
                'installed': installed,
                'description': stage_info['description'],
                'file': stage_info['file']
            }
        
        return results
    
    def interactive_install(self, results: Dict[str, Dict[str, List[str]]]) -> None:
        """Interactive installation of missing dependencies."""
        print("\n🔧 DEPENDENCY INSTALLATION")
        print("=" * 50)
        
        for stage, stage_results in results.items():
            missing = stage_results['missing']
            if not missing:
                continue
            
            print(f"\n📦 {stage.upper()} STAGE: {stage_results['description']}")
            print(f"Missing packages: {', '.join(missing)}")
            
            # Ask user if they want to install this stage
            response = input(f"Install {stage} dependencies? (y/n/s for skip): ").lower().strip()
            
            if response == 'y':
                # Option 1: Install from requirements file (recommended)
                print(f"\n   Option 1: Install from {stage_results['file']} (recommended)")
                print(f"   Option 2: Install individual packages")
                
                install_method = input("   Choose installation method (1/2): ").strip()
                
                if install_method == '1':
                    success = self.install_requirements_file(stage_results['file'])
                    if success:
                        # Re-check packages
                        missing_after, _ = self.check_stage_dependencies(stage)
                        if not missing_after:
                            print(f"   ✅ All {stage} dependencies installed successfully!")
                        else:
                            print(f"   ⚠️ Some packages still missing: {', '.join(missing_after)}")
                else:
                    # Install individual packages
                    for package in missing:
                        install_success = self.install_package(package)
                        if install_success:
                            self.installed_packages.append(package)
                        else:
                            self.failed_packages.append(package)
            
            elif response == 's':
                print(f"   ⏭️ Skipping {stage} dependencies")
            else:
                print(f"   ❌ Not installing {stage} dependencies")
    
    def generate_installation_report(self) -> None:
        """Generate a summary report of the installation process."""
        print("\n📊 INSTALLATION SUMMARY")
        print("=" * 50)
        
        if self.installed_packages:
            print(f"✅ Successfully installed: {', '.join(self.installed_packages)}")
        
        if self.failed_packages:
            print(f"❌ Failed to install: {', '.join(self.failed_packages)}")
        
        if not self.installed_packages and not self.failed_packages:
            print("ℹ️ No packages were installed")
        
        # Save report
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'installed': self.installed_packages,
            'failed': self.failed_packages
        }
        
        report_file = self.project_root / 'dependency_install_report.json'
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📄 Installation report saved to: {report_file}")

def main():
    """Main dependency checking and installation process."""
    print("🔍 STAKEBRAIN DEPENDENCY CHECKER")
    print("=" * 50)
    print("Checking StakeBrain dependencies and offering auto-installation...")
    
    checker = DependencyChecker()
    
    # Check all dependencies
    results = checker.check_all_dependencies()
    
    # Display results
    total_missing = 0
    total_installed = 0
    
    for stage, stage_results in results.items():
        missing_count = len(stage_results['missing'])
        installed_count = len(stage_results['installed'])
        total_missing += missing_count
        total_installed += installed_count
        
        status = "✅" if missing_count == 0 else "⚠️"
        print(f"{status} {stage.upper()}: {installed_count} installed, {missing_count} missing")
        
        if stage_results['missing']:
            print(f"   Missing: {', '.join(stage_results['missing'])}")
    
    print(f"\n📊 SUMMARY: {total_installed} installed, {total_missing} missing")
    
    if total_missing == 0:
        print("\n🎉 All dependencies are satisfied! StakeBrain is ready to run.")
        return
    
    # Offer installation
    print(f"\n⚠️ {total_missing} dependencies are missing.")
    install_choice = input("Would you like to install missing dependencies? (y/n): ").lower().strip()
    
    if install_choice == 'y':
        checker.interactive_install(results)
        checker.generate_installation_report()
        
        # Final check
        print("\n🔄 Re-checking dependencies...")
        final_results = checker.check_all_dependencies()
        final_missing = sum(len(r['missing']) for r in final_results.values())
        
        if final_missing == 0:
            print("🎉 All dependencies are now satisfied! StakeBrain is ready to run.")
        else:
            print(f"⚠️ {final_missing} dependencies still missing. Check the installation report for details.")
    else:
        print("ℹ️ Skipping installation. Some StakeBrain features may not work without required dependencies.")

if __name__ == "__main__":
    main()
