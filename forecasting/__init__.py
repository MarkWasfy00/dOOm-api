"""
Forecasting Package for Doomsday API

This package contains modules for time-series forecasting with production-grade
confidence scoring and stock market correlation analysis.

Modules:
    - confidence: Meta-scoring system for forecast quality assessment
    - engine: Statistical forecasting models (SMA, Exponential Smoothing, Linear Regression, ARIMA)
    - signals: Stock market context signals (not validators)
    - explainer: Forecast reasoning and transparency layer
"""

from .confidence import ConfidenceScorer, ConfidenceScores

__version__ = "1.0.0"
__all__ = ["ConfidenceScorer", "ConfidenceScores"]
