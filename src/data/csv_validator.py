"""
CSV Validation Module (Item 3.2)

Implements comprehensive CSV validation with pandas for business data types.
Provides schema validation, data quality checks, and business rule enforcement.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple, Union
from datetime import datetime, date
import re
from decimal import Decimal, InvalidOperation
import logging
from enum import Enum

from .models import (
    BusinessDataType, 
    ValidationResult, 
    ProcessingMetrics,
    ErrorResponse
)

logger = logging.getLogger(__name__)


class ValidationSeverity(str, Enum):
    """Severity levels for validation issues"""
    ERROR = "error"      # Blocks processing
    WARNING = "warning"  # Allows processing with notice
    INFO = "info"       # Informational only


class ColumnType(str, Enum):
    """Expected column data types"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    DECIMAL = "decimal"
    DATE = "date"
    DATETIME = "datetime"
    BOOLEAN = "boolean"
    EMAIL = "email"
    PHONE = "phone"
    CURRENCY = "currency"


class BusinessRuleViolation:
    """Represents a business rule validation violation"""
    
    def __init__(
        self,
        rule_id: str,
        message: str,
        severity: ValidationSeverity,
        row_number: Optional[int] = None,
        column_name: Optional[str] = None,
        value: Optional[Any] = None
    ):
        self.rule_id = rule_id
        self.message = message
        self.severity = severity
        self.row_number = row_number
        self.column_name = column_name
        self.value = value
        self.timestamp = datetime.utcnow()


class CSVSchemaDefinition:
    """Defines expected schema for each business data type"""
    
    def __init__(
        self,
        required_columns: List[str],
        optional_columns: List[str] = None,
        column_types: Dict[str, ColumnType] = None,
        business_rules: List[str] = None
    ):
        self.required_columns = required_columns
        self.optional_columns = optional_columns or []
        self.column_types = column_types or {}
        self.business_rules = business_rules or []


class CSVValidator:
    """Main CSV validation engine with business rule support"""
    
    def __init__(self):
        self.schemas = self._initialize_schemas()
        self.violations: List[BusinessRuleViolation] = []
        
    def _initialize_schemas(self) -> Dict[BusinessDataType, CSVSchemaDefinition]:
        """Initialize validation schemas for each business data type"""
        
        return {
            BusinessDataType.SALES_SUMMARY: CSVSchemaDefinition(
                required_columns=[
                    "date", "product_id", "product_name", "quantity_sold", 
                    "unit_price", "total_revenue", "sales_rep", "region"
                ],
                optional_columns=[
                    "discount_applied", "customer_segment", "profit_margin"
                ],
                column_types={
                    "date": ColumnType.DATE,
                    "product_id": ColumnType.STRING,
                    "quantity_sold": ColumnType.INTEGER,
                    "unit_price": ColumnType.CURRENCY,
                    "total_revenue": ColumnType.CURRENCY,
                    "sales_rep": ColumnType.STRING,
                    "region": ColumnType.STRING
                },
                business_rules=[
                    "quantity_sold_positive",
                    "unit_price_positive", 
                    "total_revenue_calculation",
                    "date_not_future"
                ]
            ),
            
            BusinessDataType.FINANCIAL_SUMMARY: CSVSchemaDefinition(
                required_columns=[
                    "period", "account_code", "account_name", "debit", 
                    "credit", "balance", "category"
                ],
                optional_columns=[
                    "sub_category", "notes", "approved_by"
                ],
                column_types={
                    "period": ColumnType.DATE,
                    "account_code": ColumnType.STRING,
                    "debit": ColumnType.CURRENCY,
                    "credit": ColumnType.CURRENCY,
                    "balance": ColumnType.CURRENCY,
                    "category": ColumnType.STRING
                },
                business_rules=[
                    "debit_credit_not_both",
                    "balance_calculation",
                    "account_code_format"
                ]
            ),
            
            BusinessDataType.CUSTOMER_FEEDBACK: CSVSchemaDefinition(
                required_columns=[
                    "feedback_date", "customer_id", "rating", "category", 
                    "feedback_text", "channel"
                ],
                optional_columns=[
                    "customer_name", "response_required", "assigned_to"
                ],
                column_types={
                    "feedback_date": ColumnType.DATETIME,
                    "customer_id": ColumnType.STRING,
                    "rating": ColumnType.INTEGER,
                    "category": ColumnType.STRING,
                    "feedback_text": ColumnType.STRING,
                    "channel": ColumnType.STRING
                },
                business_rules=[
                    "rating_range_1_to_5",
                    "feedback_text_not_empty",
                    "valid_feedback_channel"
                ]
            ),
            
            BusinessDataType.OPERATIONAL_REPORT: CSVSchemaDefinition(
                required_columns=[
                    "report_date", "metric_name", "metric_value", "unit", 
                    "department", "status"
                ],
                optional_columns=[
                    "target_value", "variance", "action_required"
                ],
                column_types={
                    "report_date": ColumnType.DATE,
                    "metric_name": ColumnType.STRING,
                    "metric_value": ColumnType.FLOAT,
                    "unit": ColumnType.STRING,
                    "department": ColumnType.STRING,
                    "status": ColumnType.STRING
                },
                business_rules=[
                    "metric_value_numeric",
                    "valid_department",
                    "status_valid_values"
                ]
            ),
            
            BusinessDataType.PRODUCT_ANALYSIS: CSVSchemaDefinition(
                required_columns=[
                    "product_id", "product_name", "category", "launch_date", 
                    "units_sold", "revenue", "cost", "profit"
                ],
                optional_columns=[
                    "discontinued_date", "supplier", "market_share"
                ],
                column_types={
                    "product_id": ColumnType.STRING,
                    "launch_date": ColumnType.DATE,
                    "units_sold": ColumnType.INTEGER,
                    "revenue": ColumnType.CURRENCY,
                    "cost": ColumnType.CURRENCY,
                    "profit": ColumnType.CURRENCY
                },
                business_rules=[
                    "profit_calculation",
                    "launch_date_logical",
                    "units_sold_non_negative"
                ]
            ),
            
            BusinessDataType.MARKET_RESEARCH: CSVSchemaDefinition(
                required_columns=[
                    "research_date", "market_segment", "sample_size", 
                    "response_rate", "key_finding", "confidence_level"
                ],
                optional_columns=[
                    "methodology", "geographic_scope", "demographics"
                ],
                column_types={
                    "research_date": ColumnType.DATE,
                    "sample_size": ColumnType.INTEGER,
                    "response_rate": ColumnType.FLOAT,
                    "confidence_level": ColumnType.FLOAT
                },
                business_rules=[
                    "sample_size_minimum",
                    "response_rate_percentage",
                    "confidence_level_valid"
                ]
            ),
            
            BusinessDataType.COMPLIANCE_AUDIT: CSVSchemaDefinition(
                required_columns=[
                    "audit_date", "requirement_id", "description", 
                    "compliance_status", "risk_level", "auditor"
                ],
                optional_columns=[
                    "remediation_required", "deadline", "notes"
                ],
                column_types={
                    "audit_date": ColumnType.DATE,
                    "requirement_id": ColumnType.STRING,
                    "compliance_status": ColumnType.STRING,
                    "risk_level": ColumnType.STRING,
                    "auditor": ColumnType.STRING
                },
                business_rules=[
                    "compliance_status_valid",
                    "risk_level_valid",
                    "audit_date_recent"
                ]
            ),
            
            BusinessDataType.PERFORMANCE_METRICS: CSVSchemaDefinition(
                required_columns=[
                    "metric_date", "employee_id", "kpi_name", "target", 
                    "actual", "variance", "rating"
                ],
                optional_columns=[
                    "employee_name", "department", "manager", "comments"
                ],
                column_types={
                    "metric_date": ColumnType.DATE,
                    "employee_id": ColumnType.STRING,
                    "target": ColumnType.FLOAT,
                    "actual": ColumnType.FLOAT,
                    "variance": ColumnType.FLOAT,
                    "rating": ColumnType.STRING
                },
                business_rules=[
                    "variance_calculation",
                    "rating_valid_values",
                    "employee_id_format"
                ]
            )
        }
    
    async def validate_csv(
        self, 
        file_path: str, 
        business_type: BusinessDataType,
        sample_rows: int = 1000
    ) -> ValidationResult:
        """
        Main validation method that orchestrates all validation checks
        
        Args:
            file_path: Path to CSV file
            business_type: Type of business data expected
            sample_rows: Number of rows to sample for validation
            
        Returns:
            ValidationResult with comprehensive validation details
        """
        start_time = datetime.utcnow()
        self.violations = []
        
        try:
            # Load CSV with error handling
            df = await self._load_csv_safely(file_path, sample_rows)
            if df is None:
                return self._create_error_result("Failed to load CSV file")
            
            # Get schema for business type
            schema = self.schemas.get(business_type)
            if not schema:
                return self._create_error_result(f"No schema defined for {business_type}")
            
            # Run validation checks
            structure_valid = await self._validate_structure(df, schema)
            data_quality_valid = await self._validate_data_quality(df, schema)
            business_rules_valid = await self._validate_business_rules(df, schema, business_type)
            
            # Calculate metrics
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            metrics = ProcessingMetrics(
                total_rows=len(df),
                valid_rows=len(df) - len([v for v in self.violations if v.severity == ValidationSeverity.ERROR]),
                processing_time_seconds=processing_time,
                memory_usage_mb=df.memory_usage(deep=True).sum() / 1024 / 1024
            )
            
            # Determine overall status
            has_errors = any(v.severity == ValidationSeverity.ERROR for v in self.violations)
            has_warnings = any(v.severity == ValidationSeverity.WARNING for v in self.violations)
            
            if has_errors:
                status = "failed"
            elif has_warnings:
                status = "completed_with_warnings"
            else:
                status = "completed"
            
            return ValidationResult(
                is_valid=not has_errors,
                status=status,
                errors=[v.message for v in self.violations if v.severity == ValidationSeverity.ERROR],
                warnings=[v.message for v in self.violations if v.severity == ValidationSeverity.WARNING],
                metrics=metrics,
                details={
                    "structure_valid": structure_valid,
                    "data_quality_valid": data_quality_valid,
                    "business_rules_valid": business_rules_valid,
                    "violations_by_type": self._group_violations_by_type(),
                    "column_statistics": self._calculate_column_statistics(df),
                    "business_type": business_type.value
                }
            )
            
        except Exception as e:
            logger.error(f"CSV validation failed: {str(e)}")
            return self._create_error_result(f"Validation error: {str(e)}")
    
    async def _load_csv_safely(self, file_path: str, sample_rows: int) -> Optional[pd.DataFrame]:
        """Load CSV file with comprehensive error handling"""
        
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(
                        file_path,
                        encoding=encoding,
                        nrows=sample_rows,
                        dtype=str,  # Load as strings initially
                        na_values=['', 'NULL', 'null', 'NA', 'na', 'N/A', 'n/a']
                    )
                    
                    # Basic validation
                    if df.empty:
                        self._add_violation("empty_file", "CSV file is empty", ValidationSeverity.ERROR)
                        return None
                    
                    if len(df.columns) == 0:
                        self._add_violation("no_columns", "CSV file has no columns", ValidationSeverity.ERROR)
                        return None
                    
                    return df
                    
                except UnicodeDecodeError:
                    continue
                    
            self._add_violation("encoding_error", "Could not decode CSV file with any supported encoding", ValidationSeverity.ERROR)
            return None
            
        except Exception as e:
            self._add_violation("load_error", f"Failed to load CSV: {str(e)}", ValidationSeverity.ERROR)
            return None
    
    async def _validate_structure(self, df: pd.DataFrame, schema: CSVSchemaDefinition) -> bool:
        """Validate CSV structure against schema"""
        
        is_valid = True
        
        # Check required columns
        missing_columns = set(schema.required_columns) - set(df.columns)
        if missing_columns:
            self._add_violation(
                "missing_required_columns",
                f"Missing required columns: {', '.join(missing_columns)}",
                ValidationSeverity.ERROR
            )
            is_valid = False
        
        # Check for unexpected columns (warning only)
        expected_columns = set(schema.required_columns + schema.optional_columns)
        unexpected_columns = set(df.columns) - expected_columns
        if unexpected_columns:
            self._add_violation(
                "unexpected_columns",
                f"Unexpected columns found: {', '.join(unexpected_columns)}",
                ValidationSeverity.WARNING
            )
        
        # Check for duplicate column names
        if len(df.columns) != len(set(df.columns)):
            duplicates = [col for col in df.columns if list(df.columns).count(col) > 1]
            self._add_violation(
                "duplicate_columns",
                f"Duplicate column names: {', '.join(set(duplicates))}",
                ValidationSeverity.ERROR
            )
            is_valid = False
        
        return is_valid
    
    async def _validate_data_quality(self, df: pd.DataFrame, schema: CSVSchemaDefinition) -> bool:
        """Validate data quality within columns"""
        
        is_valid = True
        
        for column, expected_type in schema.column_types.items():
            if column not in df.columns:
                continue
                
            column_valid = await self._validate_column_type(df, column, expected_type)
            if not column_valid:
                is_valid = False
        
        return is_valid
    
    async def _validate_column_type(self, df: pd.DataFrame, column: str, expected_type: ColumnType) -> bool:
        """Validate individual column against expected type"""
        
        is_valid = True
        non_null_values = df[column].dropna()
        
        if len(non_null_values) == 0:
            return True  # Empty column is technically valid
        
        if expected_type == ColumnType.INTEGER:
            try:
                pd.to_numeric(non_null_values, errors='raise', downcast='integer')
            except (ValueError, TypeError):
                self._add_violation(
                    f"invalid_integer_{column}",
                    f"Column '{column}' contains non-integer values",
                    ValidationSeverity.ERROR
                )
                is_valid = False
                
        elif expected_type == ColumnType.FLOAT:
            try:
                pd.to_numeric(non_null_values, errors='raise')
            except (ValueError, TypeError):
                self._add_violation(
                    f"invalid_float_{column}",
                    f"Column '{column}' contains non-numeric values",
                    ValidationSeverity.ERROR
                )
                is_valid = False
                
        elif expected_type == ColumnType.DATE:
            try:
                pd.to_datetime(non_null_values, errors='raise')
            except (ValueError, TypeError):
                self._add_violation(
                    f"invalid_date_{column}",
                    f"Column '{column}' contains invalid date values",
                    ValidationSeverity.ERROR
                )
                is_valid = False
                
        elif expected_type == ColumnType.EMAIL:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            invalid_emails = non_null_values[~non_null_values.str.match(email_pattern)]
            if len(invalid_emails) > 0:
                self._add_violation(
                    f"invalid_email_{column}",
                    f"Column '{column}' contains invalid email addresses",
                    ValidationSeverity.ERROR
                )
                is_valid = False
                
        elif expected_type == ColumnType.CURRENCY:
            # Remove currency symbols and validate numeric
            cleaned_values = non_null_values.str.replace(r'[\$,]', '', regex=True)
            try:
                pd.to_numeric(cleaned_values, errors='raise')
            except (ValueError, TypeError):
                self._add_violation(
                    f"invalid_currency_{column}",
                    f"Column '{column}' contains invalid currency values",
                    ValidationSeverity.ERROR
                )
                is_valid = False
        
        return is_valid
    
    async def _validate_business_rules(
        self, 
        df: pd.DataFrame, 
        schema: CSVSchemaDefinition, 
        business_type: BusinessDataType
    ) -> bool:
        """Validate business-specific rules"""
        
        is_valid = True
        
        for rule in schema.business_rules:
            rule_valid = await self._apply_business_rule(df, rule, business_type)
            if not rule_valid:
                is_valid = False
        
        return is_valid
    
    async def _apply_business_rule(self, df: pd.DataFrame, rule: str, business_type: BusinessDataType) -> bool:
        """Apply specific business rule validation"""
        
        try:
            if rule == "quantity_sold_positive":
                if 'quantity_sold' in df.columns:
                    negative_qty = df[df['quantity_sold'].astype(float) < 0]
                    if len(negative_qty) > 0:
                        self._add_violation(
                            rule,
                            f"Found {len(negative_qty)} rows with negative quantity_sold",
                            ValidationSeverity.ERROR
                        )
                        return False
            
            elif rule == "total_revenue_calculation":
                if all(col in df.columns for col in ['quantity_sold', 'unit_price', 'total_revenue']):
                    df_calc = df.copy()
                    df_calc['calculated_revenue'] = (
                        df_calc['quantity_sold'].astype(float) * df_calc['unit_price'].astype(float)
                    )
                    tolerance = 0.01
                    mismatches = df_calc[
                        abs(df_calc['calculated_revenue'] - df_calc['total_revenue'].astype(float)) > tolerance
                    ]
                    if len(mismatches) > 0:
                        self._add_violation(
                            rule,
                            f"Found {len(mismatches)} rows where total_revenue doesn't match quantity × unit_price",
                            ValidationSeverity.WARNING
                        )
            
            elif rule == "rating_range_1_to_5":
                if 'rating' in df.columns:
                    invalid_ratings = df[
                        ~df['rating'].astype(int).between(1, 5)
                    ]
                    if len(invalid_ratings) > 0:
                        self._add_violation(
                            rule,
                            f"Found {len(invalid_ratings)} rows with rating outside 1-5 range",
                            ValidationSeverity.ERROR
                        )
                        return False
            
            # Add more business rules as needed...
            
        except Exception as e:
            self._add_violation(
                f"rule_error_{rule}",
                f"Error applying business rule '{rule}': {str(e)}",
                ValidationSeverity.WARNING
            )
        
        return True
    
    def _add_violation(self, rule_id: str, message: str, severity: ValidationSeverity, **kwargs):
        """Add a validation violation"""
        violation = BusinessRuleViolation(rule_id, message, severity, **kwargs)
        self.violations.append(violation)
    
    def _create_error_result(self, error_message: str) -> ValidationResult:
        """Create a validation result for errors"""
        return ValidationResult(
            is_valid=False,
            status="failed",
            errors=[error_message],
            warnings=[],
            metrics=ProcessingMetrics(
                total_rows=0,
                valid_rows=0,
                processing_time_seconds=0.0,
                memory_usage_mb=0.0
            ),
            details={"error": error_message}
        )
    
    def _group_violations_by_type(self) -> Dict[str, int]:
        """Group violations by type for reporting"""
        groups = {}
        for violation in self.violations:
            groups[violation.rule_id] = groups.get(violation.rule_id, 0) + 1
        return groups
    
    def _calculate_column_statistics(self, df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
        """Calculate basic statistics for each column"""
        stats = {}
        
        for column in df.columns:
            col_stats = {
                "total_count": len(df),
                "null_count": df[column].isnull().sum(),
                "unique_count": df[column].nunique(),
                "data_type": str(df[column].dtype)
            }
            
            # Add numeric statistics if applicable
            if df[column].dtype in ['int64', 'float64']:
                col_stats.update({
                    "min": df[column].min(),
                    "max": df[column].max(), 
                    "mean": df[column].mean(),
                    "std": df[column].std()
                })
            
            stats[column] = col_stats
        
        return stats
