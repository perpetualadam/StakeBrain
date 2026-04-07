#!/usr/bin/env python3
"""
StakeBrain Setup Script
Professional sports betting analysis system with staged dependency management.
"""

from setuptools import setup, find_packages
from pathlib import Path
import sys

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

# Read version from __init__.py or set default
version = "1.0.0"

# Core dependencies (always required)
core_requirements = [
    "PyYAML>=6.0",
    "python-dotenv>=1.0.0",
    "pytz>=2023.3",
    "python-dateutil>=2.8.0",
    "requests>=2.31.0",
    "beautifulsoup4>=4.12.0",
    "lxml>=4.9.0",
    "pydantic>=2.4.0",
    "pandas>=2.0.0",
    "numpy>=1.24.0",
    "sqlalchemy>=2.0.0",
    "APScheduler>=3.10.0",
    "scikit-learn>=1.3.0",
    "scipy>=1.10.0",
]

# Optional dependencies for different features
dashboard_requirements = [
    "streamlit>=1.28.0",
    "plotly>=5.17.0",
    "reportlab>=4.0.0",
    "matplotlib>=3.7.0",
    "seaborn>=0.12.0",
]

scraping_requirements = [
    "selenium>=4.15.0",
    "fake-useragent>=1.4.0",
    "tweepy>=4.14.0",
    "praw>=7.7.0",
    "python-telegram-bot>=20.0",
    "httpx>=0.25.0",
    "aiohttp>=3.9.0",
]

nlp_requirements = [
    "spacy>=3.7.0",
    "textblob>=0.17.1",
    "nltk>=3.8.1",
]

advanced_requirements = [
    "xgboost>=1.7.0",
    "statsmodels>=0.14.0",
    "numba>=0.58.0",
    "joblib>=1.3.0",
    "psycopg2-binary>=2.9.0",
    "duckdb>=0.9.0",
    "openpyxl>=3.1.0",
    "xlsxwriter>=3.1.0",
    "cryptography>=41.0.0",
    "marshmallow>=3.20.0",
    "sympy>=1.12.0",
    "dash>=2.14.0",
    "loguru>=0.7.0",
    "schedule>=1.2.0",
]

dev_requirements = [
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
    "pytest-mock>=3.12.0",
    "black>=23.9.0",
    "flake8>=6.1.0",
    "mypy>=1.6.0",
    "pre-commit>=3.5.0",
    "jupyter>=1.0.0",
    "ipykernel>=6.25.0",
    "memory-profiler>=0.61.0",
    "line-profiler>=4.1.0",
]

setup(
    name="stakebrain",
    version=version,
    author="StakeBrain Development Team",
    author_email="dev@stakebrain.com",
    description="Professional sports betting analysis system with AI-powered predictions",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/stakebrain/stakebrain",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Office/Business :: Financial :: Investment",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=core_requirements,
    extras_require={
        "dashboard": dashboard_requirements,
        "scraping": scraping_requirements,
        "nlp": nlp_requirements,
        "advanced": advanced_requirements,
        "dev": dev_requirements,
        "full": (
            dashboard_requirements +
            scraping_requirements +
            nlp_requirements +
            advanced_requirements
        ),
    },
    entry_points={
        "console_scripts": [
            "stakebrain=main:main",
            "stakebrain-dashboard=dashboard.main:main",
            "stakebrain-check-deps=check_dependencies:main",
        ],
    },
    include_package_data=True,
    package_data={
        "stakebrain": [
            "config/*.yaml",
            "data/*.sql",
            "requirements*.txt",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/stakebrain/stakebrain/issues",
        "Source": "https://github.com/stakebrain/stakebrain",
        "Documentation": "https://stakebrain.readthedocs.io/",
    },
    keywords="betting sports analysis prediction machine-learning",
    zip_safe=False,
)
