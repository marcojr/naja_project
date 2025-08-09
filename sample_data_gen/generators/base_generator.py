#!/usr/bin/env python3
"""
🤖 AI-Powered Data Generator Base
=================================

Base class for generating synthetic business data using Hugging Face models.
Uses generative AI instead of faker libraries for more realistic data.

Author: LLM Knowledge Summarizer Team
Date: 2025-08-06
"""

import json
import logging
import random
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Union
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

import torch
from transformers import (
    AutoTokenizer, AutoModelForCausalLM, 
    pipeline, set_seed
)
from datasets import Dataset

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIDataGenerator(ABC):
    """Base class for AI-powered data generation."""
    
    def __init__(self, 
                 model_name: str = "microsoft/DialoGPT-small",
                 device: str = "auto",
                 seed: int = 42):
        """
        Initialize the AI data generator.
        
        Args:
            model_name: Hugging Face model to use for generation
            device: Device to run model on ('cpu', 'cuda', 'auto')
            seed: Random seed for reproducibility
        """
        self.model_name = model_name
        self.device = self._get_device(device)
        self.seed = seed
        
        # Set seeds for reproducibility
        set_seed(seed)
        random.seed(seed)
        np.random.seed(seed)
        
        # Initialize model and tokenizer
        self._load_model()
        
        # Business context data
        self._load_business_context()
        
    def _get_device(self, device: str) -> str:
        """Determine the best device to use."""
        if device == "auto":
            if torch.cuda.is_available():
                return "cuda"
            elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                return "mps"
            else:
                return "cpu"
        return device
    
    def _load_model(self):
        """Load the Hugging Face model and tokenizer."""
        try:
            logger.info(f"Loading model: {self.model_name} on {self.device}")
            
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            # Load model with proper device configuration
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            
            # Move model to device
            self.model = self.model.to(self.device)
            
            # Add padding token if not present
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Create text generation pipeline
            self.generator = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if self.device == "cuda" else -1,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            
            logger.info("Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            # Fallback to a smaller model only if not already using gpt2
            if self.model_name != "gpt2":
                self.model_name = "gpt2"
                logger.info(f"Falling back to: {self.model_name}")
                self._load_model()
            else:
                # If gpt2 also fails, force CPU mode
                if self.device == "cuda":
                    logger.warning("GPU failed, falling back to CPU")
                    self.device = "cpu"
                    self._load_model()
                else:
                    raise Exception(f"Could not load any model: {e}")
    
    def _load_business_context(self):
        """Load business context data for generation."""
        self.business_context = {
            "industries": [
                "Technology", "Healthcare", "Finance", "Education", "Retail",
                "Manufacturing", "Government", "Telecommunications", "Energy",
                "Transportation", "Real Estate", "Media", "Hospitality"
            ],
            "company_sizes": ["Startup", "SMB", "Mid-Market", "Enterprise"],
            "regions": [
                "North America", "South America", "Europe", "Asia Pacific",
                "Middle East", "Africa"
            ],
            "currencies": ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "BRL"],
            "business_functions": [
                "Sales", "Marketing", "Customer Success", "Support",
                "Engineering", "Product", "Finance", "HR", "Operations"
            ]
        }
    
    def generate_prompt(self, context: Dict[str, Any], template: str) -> str:
        """
        Generate a prompt for the AI model.
        
        Args:
            context: Context variables for the prompt
            template: Template string with placeholders
            
        Returns:
            Formatted prompt string
        """
        return template.format(**context)
    
    def generate_text(self, 
                     prompt: str, 
                     max_length: int = 100,
                     num_return_sequences: int = 1,
                     temperature: float = 0.8,
                     do_sample: bool = True) -> List[str]:
        """
        Generate text using the AI model.
        
        Args:
            prompt: Input prompt
            max_length: Maximum length of generated text
            num_return_sequences: Number of sequences to generate
            temperature: Sampling temperature
            do_sample: Whether to use sampling
            
        Returns:
            List of generated text sequences
        """
        try:
            results = self.generator(
                prompt,
                max_length=50,  # Reduced for faster generation
                num_return_sequences=num_return_sequences,
                temperature=0.7,  # Lower temperature for more focused output
                do_sample=do_sample,
                pad_token_id=self.tokenizer.eos_token_id,
                truncation=True,
                top_k=20,  # Reduced for faster sampling
                top_p=0.8,  # Reduced for faster sampling
                repetition_penalty=1.1  # Prevent repetition
            )
            
            generated_texts = []
            for result in results:
                text = result['generated_text']
                # Remove the original prompt from the result
                if text.startswith(prompt):
                    text = text[len(prompt):].strip()
                generated_texts.append(text)
            
            return generated_texts
            
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            return ["Generated content not available"]
    
    def generate_business_name(self) -> str:
        """Generate a realistic business name using AI."""
        industry = random.choice(self.business_context["industries"])
        prompt = f"Generate a professional company name for a {industry.lower()} business:"
        
        generated = self.generate_text(prompt, max_length=50, temperature=0.9)
        
        # Clean up the generated name
        name = generated[0].split('\n')[0].strip()
        # Remove quotes and extra characters
        name = name.replace('"', '').replace("'", "").split('.')[0].strip()
        
        if len(name) < 3 or len(name) > 50:
            # Fallback to template-based generation
            prefixes = ["Tech", "Global", "Premier", "Advanced", "Integrated", "Dynamic"]
            suffixes = ["Solutions", "Systems", "Corp", "Inc", "Group", "Enterprises"]
            name = f"{random.choice(prefixes)} {random.choice(suffixes)}"
        
        return name
    
    def generate_person_name(self) -> str:
        """Generate a realistic person name using AI."""
        prompt = "Generate a professional business contact name:"
        
        generated = self.generate_text(prompt, max_length=30, temperature=0.7)
        
        # Clean up the generated name
        name = generated[0].split('\n')[0].strip()
        name = name.replace('"', '').replace("'", "").split('.')[0].strip()
        
        # Basic validation
        if len(name.split()) < 2 or len(name) > 30:
            # Fallback names
            first_names = ["John", "Sarah", "Michael", "Emma", "David", "Lisa", "Robert", "Maria"]
            last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis"]
            name = f"{random.choice(first_names)} {random.choice(last_names)}"
        
        return name
    
    def generate_email(self, name: str, company: str) -> str:
        """Generate email based on name and company."""
        # Clean inputs
        name_clean = name.lower().replace(' ', '.').replace("'", "")
        company_clean = company.lower().replace(' ', '').replace("'", "")
        
        # Generate domain
        domains = [f"{company_clean}.com", f"{company_clean}.net", f"{company_clean}.org"]
        domain = random.choice(domains)
        
        return f"{name_clean}@{domain}"
    
    def generate_product_description(self, product_name: str, industry: str) -> str:
        """Generate product description using AI."""
        prompt = f"Write a brief professional description for {product_name}, a {industry.lower()} product:"
        
        generated = self.generate_text(prompt, max_length=150, temperature=0.7)
        description = generated[0].split('\n')[0].strip()
        
        return description[:200]  # Limit length
    
    def format_currency(self, amount: float, currency: str = "USD") -> str:
        """Format currency amount."""
        if currency == "USD":
            return f"${amount:,.2f}"
        elif currency == "EUR":
            return f"€{amount:,.2f}"
        elif currency == "GBP":
            return f"£{amount:,.2f}"
        elif currency == "BRL":
            return f"R${amount:,.2f}"
        else:
            return f"{amount:,.2f} {currency}"
    
    def generate_date_range(self, start_days_ago: int, end_days_ago: int = 0) -> datetime:
        """Generate random date within range."""
        start_date = datetime.now() - timedelta(days=start_days_ago)
        end_date = datetime.now() - timedelta(days=end_days_ago)
        
        time_between = end_date - start_date
        days_between = time_between.days
        
        if days_between <= 0:
            return start_date
        
        random_days = random.randrange(days_between)
        return start_date + timedelta(days=random_days)
    
    @abstractmethod
    def generate_data(self, num_records: int) -> pd.DataFrame:
        """
        Generate synthetic data. Must be implemented by subclasses.
        
        Args:
            num_records: Number of records to generate
            
        Returns:
            DataFrame with generated data
        """
        pass
    
    def save_data(self, df: pd.DataFrame, filename: str, output_dir: str = "generated_data"):
        """Save generated data to file."""
        import os
        
        os.makedirs(output_dir, exist_ok=True)
        filepath = os.path.join(output_dir, filename)
        
        if filename.endswith('.csv'):
            df.to_csv(filepath, index=False)
        elif filename.endswith('.json'):
            df.to_json(filepath, orient='records', indent=2)
        elif filename.endswith('.parquet'):
            df.to_parquet(filepath, index=False)
        
        logger.info(f"Data saved to: {filepath}")
        return filepath


class ModelManager:
    """Utility class for managing different models for different tasks."""
    
    @staticmethod
    def get_recommended_model(task_type: str) -> str:
        """Get recommended model for specific tasks."""
        models = {
            "sales": "microsoft/DialoGPT-small",  # Good for conversational data
            "financial": "gpt2",  # Good for structured text
            "customer": "microsoft/DialoGPT-small",  # Good for customer interactions
            "executive": "gpt2",  # Good for business summaries
            "kpi": "gpt2"  # Good for technical descriptions
        }
        return models.get(task_type, "gpt2")
    
    @staticmethod
    def check_model_availability(model_name: str) -> bool:
        """Check if a model is available."""
        try:
            from transformers import AutoTokenizer
            AutoTokenizer.from_pretrained(model_name)
            return True
        except:
            return False


def main():
    """Test the base AI data generator."""
    print("🤖 Testing AI Data Generator Base...")
    
    # This is an abstract class, so we'll test basic functionality
    class TestGenerator(AIDataGenerator):
        def generate_data(self, num_records: int) -> pd.DataFrame:
            data = []
            for i in range(num_records):
                company = self.generate_business_name()
                contact = self.generate_person_name()
                email = self.generate_email(contact, company)
                
                data.append({
                    "id": i + 1,
                    "company": company,
                    "contact": contact,
                    "email": email
                })
            
            return pd.DataFrame(data)
    
    # Test with small model
    generator = TestGenerator(model_name="gpt2")
    
    print("✅ Generator initialized")
    print(f"🖥️  Using device: {generator.device}")
    print(f"🤖 Model: {generator.model_name}")
    
    # Generate test data
    test_data = generator.generate_data(3)
    print(f"\n📊 Generated test data:")
    print(test_data)


if __name__ == "__main__":
    main()
