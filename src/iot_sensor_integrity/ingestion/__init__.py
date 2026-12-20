"""Data ingestion and validation contracts."""
from .data_validator import ValidationReport, validate_measurements

__all__ = ["ValidationReport", "validate_measurements"]
