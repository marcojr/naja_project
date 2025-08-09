#!/usr/bin/env python3
"""
🎯 LLM Knowledge Summarizer - AI-Powered Data Generator
======================================================

This script generates realistic synthetic data using AI models for testing the system.
Produces CSVs and JSONs that simulate real business data using Hugging Face models.

Author: LLM Knowledge Summarizer Team
Date: 2025-08-06
"""

import os
import sys
import logging
import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

from generators.sales_generator import AISalesDataGenerator
from generators.kpi_generator import AIKPIDataGenerator
from generators.financial_generator import AIFinancialDataGenerator
from generators.customer_generator import AICustomerDataGenerator
from generators.executive_generator import AIExecutiveSummaryGenerator

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AIDataGeneratorOrchestrator:
    """Main orchestrator for generating all types of data using AI models."""
    
    def __init__(self, output_dir: str = "generated_data"):
        self.output_dir = Path(__file__).parent / output_dir
        self.output_dir.mkdir(exist_ok=True)
        
        logger.info("🤖 Initializing AI data generators...")
        
        # Initialize AI generators
        try:
            self.sales_gen = AISalesDataGenerator()
            self.kpi_gen = AIKPIDataGenerator()
            self.financial_gen = AIFinancialDataGenerator()
            self.customer_gen = AICustomerDataGenerator()
            self.executive_gen = AIExecutiveSummaryGenerator()
            
            logger.info("✅ All AI generators initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing generators: {e}")
            raise
    
    def generate_all_data(self, 
                         sales_records: int = 1000,
                         kpi_months: int = 12,
                         financial_months: int = 24,
                         customer_records: int = 500,
                         executive_months: int = 6,
                         verbose: bool = True) -> Dict[str, Any]:
        """
        Generate all types of synthetic data using AI.
        
        Args:
            sales_records: Number of sales records to generate
            kpi_months: Number of months of KPI data
            financial_months: Number of months of financial data
            customer_records: Number of customer records
            executive_months: Number of months of executive summaries
            verbose: Whether to print detailed progress
            
        Returns:
            Dictionary with generation summary
        """
        logger.info("🚀 Starting comprehensive data generation with AI...")
        start_time = datetime.now()
        
        results = {}
        
        try:
            # 1. Generate Sales Data
            if verbose:
                print("\n💼 Generating sales data...")
            sales_data = self.sales_gen.generate_data(sales_records)
            self._save_dataframe(sales_data, "sales_data.csv")
            results["sales"] = {"records": len(sales_data), "status": "success"}
            
            # 2. Generate KPI Data
            if verbose:
                print("\n📊 Generating KPI data...")
            kpi_data = self.kpi_gen.generate_data(kpi_months)
            self._save_dataframe(kpi_data, "kpi_data.csv")
            results["kpi"] = {"records": len(kpi_data), "status": "success"}
            
            # 3. Generate Financial Data
            if verbose:
                print("\n💰 Generating financial data...")
            financial_datasets = self.financial_gen.generate_data(financial_months)
            for name, df in financial_datasets.items():
                if hasattr(df, 'to_csv'):  # It's a DataFrame
                    self._save_dataframe(df, f"financial_{name}.csv")
            results["financial"] = {"datasets": len(financial_datasets), "status": "success"}
            
            # 4. Generate Customer Data
            if verbose:
                print("\n👥 Generating customer data...")
            customer_data, support_tickets = self.customer_gen.generate_data(customer_records)
            self._save_dataframe(customer_data, "customer_data.csv")
            self._save_dataframe(support_tickets, "support_tickets.csv")
            results["customer"] = {"customers": len(customer_data), "tickets": len(support_tickets), "status": "success"}
            
            # 5. Generate Executive Summaries
            if verbose:
                print("\n🎯 Generating executive summaries...")
            executive_datasets = self.executive_gen.generate_data(executive_months)
            for name, data in executive_datasets.items():
                if hasattr(data, 'to_csv'):  # It's a DataFrame
                    self._save_dataframe(data, f"executive_{name}.csv")
                else:  # It's a dictionary (dashboard)
                    self._save_json(data, f"executive_{name}.json")
            results["executive"] = {"datasets": len(executive_datasets), "status": "success"}
            
            # Generate comprehensive summary
            generation_summary = self._create_generation_summary(results, start_time)
            self._save_json(generation_summary, "generation_summary.json")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.info(f"✅ Data generation completed successfully in {duration:.1f} seconds")
            
            if verbose:
                self._print_summary(results, duration)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error during data generation: {e}")
            raise
    
    def generate_sample_data(self, verbose: bool = True) -> Dict[str, Any]:
        """Generate smaller sample datasets for testing."""
        logger.info("🔬 Generating sample data for testing...")
        
        return self.generate_all_data(
            sales_records=10,  # Much smaller for testing
            kpi_months=2,      # Reduced
            financial_months=3, # Reduced  
            customer_records=5,  # Much smaller
            executive_months=1,  # Reduced
            verbose=verbose
        )
    
    def generate_large_data(self, verbose: bool = True) -> Dict[str, Any]:
        """Generate larger datasets for comprehensive testing."""
        logger.info("📈 Generating large datasets for comprehensive testing...")
        
        return self.generate_all_data(
            sales_records=5000,
            kpi_months=24,
            financial_months=36,
            customer_records=2000,
            executive_months=12,
            verbose=verbose
        )
    
    def _save_dataframe(self, df, filename: str):
        """Save DataFrame to CSV file."""
        filepath = self.output_dir / filename
        df.to_csv(filepath, index=False)
        logger.info(f"💾 Saved {filename}: {len(df)} records")
    
    def _save_json(self, data: Dict, filename: str):
        """Save dictionary to JSON file."""
        filepath = self.output_dir / filename
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        logger.info(f"💾 Saved {filename}")
    
    def _create_generation_summary(self, results: Dict[str, Any], start_time: datetime) -> Dict[str, Any]:
        """Create comprehensive generation summary."""
        return {
            "generation_timestamp": datetime.now().isoformat(),
            "generation_duration_seconds": (datetime.now() - start_time).total_seconds(),
            "ai_models_used": {
                "sales": self.sales_gen.model_name,
                "kpi": self.kpi_gen.model_name,
                "financial": self.financial_gen.model_name,
                "customer": self.customer_gen.model_name,
                "executive": self.executive_gen.model_name
            },
            "device_used": self.sales_gen.device,
            "results": results,
            "output_directory": str(self.output_dir),
            "total_files_generated": sum([
                1 if isinstance(v, dict) and "records" in v else len(v) if isinstance(v, dict) else 1
                for v in results.values()
            ])
        }
    
    def _print_summary(self, results: Dict[str, Any], duration: float):
        """Print generation summary."""
        print(f"\n🎉 Data Generation Complete!")
        print(f"⏱️  Total time: {duration:.1f} seconds")
        print(f"📁 Output directory: {self.output_dir}")
        print(f"\n📊 Generated Data Summary:")
        
        for category, info in results.items():
            if category == "sales":
                print(f"  💼 Sales: {info['records']} records")
            elif category == "kpi":
                print(f"  📊 KPI: {info['records']} records")
            elif category == "financial":
                print(f"  💰 Financial: {info['datasets']} datasets")
            elif category == "customer":
                print(f"  👥 Customer: {info['customers']} customers, {info['tickets']} support tickets")
            elif category == "executive":
                print(f"  🎯 Executive: {info['datasets']} datasets")
        
        print(f"\n🤖 AI Models Used:")
        print(f"  • Sales: {self.sales_gen.model_name}")
        print(f"  • KPI: {self.kpi_gen.model_name}")
        print(f"  • Financial: {self.financial_gen.model_name}")
        print(f"  • Customer: {self.customer_gen.model_name}")
        print(f"  • Executive: {self.executive_gen.model_name}")
        print(f"  • Device: {self.sales_gen.device}")


def main():
    """Main function to run data generation."""
    import argparse
    
    parser = argparse.ArgumentParser(description="AI-Powered Synthetic Data Generator")
    parser.add_argument("size", choices=["small", "medium", "large"], 
                       help="Dataset size to generate")
    parser.add_argument("--output-dir", default="generated_data",
                       help="Output directory for generated files")
    parser.add_argument("--quiet", action="store_true",
                       help="Suppress verbose output")
    
    args = parser.parse_args()
    
    try:
        # Initialize orchestrator
        orchestrator = AIDataGeneratorOrchestrator(args.output_dir)
        
        # Generate data based on size
        if args.size == "small":
            results = orchestrator.generate_sample_data(verbose=not args.quiet)
        elif args.size == "medium":
            results = orchestrator.generate_all_data(verbose=not args.quiet)
        elif args.size == "large":
            results = orchestrator.generate_large_data(verbose=not args.quiet)
        
        print(f"\n✅ Successfully generated {args.size} dataset!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
