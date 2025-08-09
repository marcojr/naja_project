"""
NAJA Phase 4.2: Phi-3.5-Mini Integration
=======================================

Integrates Phi-3.5-Mini with dynamic prompts for business summarization.
Optimized for RTX 3080 with production-ready inference pipeline.
"""

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
import time
import json
from typing import Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass
import logging

from .dynamic_prompts import DynamicPromptBuilder, BusinessDataType, SummaryStyle

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SummarizationResult:
    """Result container for business summarization"""
    summary: str
    confidence_score: float
    processing_time: float
    word_count: int
    model_used: str
    data_type: str
    summary_style: str
    timestamp: str
    metadata: Dict[str, Any]

class Phi35BusinessSummarizer:
    """
    Production-ready Phi-3.5-Mini summarizer for NAJA business intelligence.
    
    Features:
    - GPU-optimized inference (RTX 3080 compatible)
    - Dynamic business prompts integration
    - Confidence scoring
    - Performance monitoring
    - Error handling and fallbacks
    """
    
    def __init__(self, device: str = "cuda:0"):
        logger.info("🚀 Initializing NAJA Phi-3.5-Mini Business Summarizer...")
        
        # MANDATORY GPU validation - NO CPU FALLBACK ALLOWED
        if not torch.cuda.is_available():
            raise RuntimeError("❌ CUDA required for Phi-3.5-Mini. RTX 3080 not detected! CPU processing is NOT ALLOWED.")
        
        # Verify RTX 3080 specifically
        gpu_name = torch.cuda.get_device_name(0)
        if "RTX 3080" not in gpu_name and "GeForce RTX 3080" not in gpu_name:
            raise RuntimeError(f"❌ RTX 3080 required! Found: {gpu_name}. NAJA requires RTX 3080 for optimal performance.")
        
        # Force GPU device - never allow CPU
        if device != "cuda:0" and not device.startswith("cuda"):
            raise ValueError("❌ Only CUDA devices allowed. CPU processing is FORBIDDEN.")
        
        self.device = device
        
        # Verify GPU memory availability (RTX 3080 should have ~10GB)
        gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
        if gpu_memory < 8.0:  # Minimum 8GB for safety
            raise RuntimeError(f"❌ Insufficient GPU memory: {gpu_memory:.1f}GB. RTX 3080 with 10GB required.")
        self.model_name = "microsoft/Phi-3.5-mini-instruct"
        
        # Initialize prompt builder
        self.prompt_builder = DynamicPromptBuilder()
        
        # Load model and tokenizer
        self._load_model()
        
        # Performance tracking
        self.performance_stats = {
            "total_summaries": 0,
            "total_time": 0.0,
            "average_confidence": 0.0,
            "gpu_memory_usage": []
        }
        
        logger.info("✅ Phi-3.5-Mini Business Summarizer ready!")
    
    def _load_model(self):
        """Load Phi-3.5-Mini with RTX 3080 optimized settings - GPU MANDATORY"""
        logger.info("📦 Loading Phi-3.5-Mini model...")
        start_time = time.time()
        
        # FORCE GPU-only operation
        torch.cuda.set_device(0)  # Ensure we're using GPU 0
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name,
            trust_remote_code=True
        )
        
        # Ensure pad token exists
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        # Load model with MANDATORY GPU placement - NO CPU FALLBACK
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            trust_remote_code=True,
            torch_dtype=torch.float16,  # Memory optimization for RTX 3080
            device_map={"": 0},         # FORCE GPU 0 - NO AUTO PLACEMENT
            attn_implementation="eager", # Stability over speed
            use_cache=True,             # Balance memory/performance
            low_cpu_mem_usage=True,     # Efficient loading
            local_files_only=False      # Allow download if needed
        )
        
        # VERIFY model is on GPU - CRITICAL CHECK
        model_device = next(self.model.parameters()).device
        if model_device.type != "cuda":
            raise RuntimeError(f"❌ MODEL LOADED ON WRONG DEVICE: {model_device}. GPU REQUIRED!")
        
        # FORCE all model parameters to GPU
        self.model = self.model.to(self.device)
        
        load_time = time.time() - start_time
        memory_used = torch.cuda.memory_allocated() / 1024**3
        total_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
        
        logger.info(f"✅ Model loaded in {load_time:.1f}s on RTX 3080")
        logger.info(f"💾 GPU Memory: {memory_used:.1f}GB/{total_memory:.1f}GB")
        logger.info(f"🎯 Device: {next(self.model.parameters()).device}")
        logger.info(f"🔒 CPU FALLBACK DISABLED - GPU MANDATORY MODE ACTIVE")
    
    def summarize_business_data(self,
                              business_data: Dict[str, Any],
                              data_type: BusinessDataType,
                              style: SummaryStyle = SummaryStyle.EXECUTIVE,
                              max_words: int = 150,
                              temperature: float = 0.3) -> SummarizationResult:
        """
        Generate business summary using Phi-3.5-Mini with dynamic prompts.
        
        Args:
            business_data: Processed business data from Phase 3
            data_type: Type of business data (sales, financial, etc.)
            style: Target audience style (executive, technical, brief)
            max_words: Maximum words in summary
            temperature: AI creativity (0.1-1.0, lower = more focused)
            
        Returns:
            SummarizationResult with summary and metadata
        """
        start_time = time.time()
        
        try:
            logger.info(f"🎯 Summarizing {data_type.value} data in {style.value} style...")
            
            # 1. Build dynamic prompt using Phase 4.1 system
            prompt = self.prompt_builder.build_prompt(
                business_data=business_data,
                data_type=data_type,
                style=style,
                max_words=max_words
            )
            
            logger.info(f"📝 Generated prompt: {len(prompt)} characters")
            
            # 2. Tokenize and prepare for inference
            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=2048,  # Context window limit
                padding=True
            )
            
            # 3. MANDATORY GPU placement - NO CPU PROCESSING ALLOWED
            model_device = next(self.model.parameters()).device
            if model_device.type != "cuda":
                raise RuntimeError(f"❌ MODEL ON WRONG DEVICE: {model_device}. RTX 3080 GPU REQUIRED!")
            
            # FORCE all inputs to GPU
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # VERIFY inputs are on GPU
            for key, tensor in inputs.items():
                if tensor.device.type != "cuda":
                    raise RuntimeError(f"❌ INPUT {key} ON WRONG DEVICE: {tensor.device}. GPU REQUIRED!")
            
            # 4. Generate summary with Phi-3.5-Mini
            with torch.no_grad():
                memory_before = torch.cuda.memory_allocated()
                
                outputs = self.model.generate(
                    **inputs,
                    max_new_tokens=min(max_words * 2, 200),  # Conservative token limit
                    temperature=temperature,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                    repetition_penalty=1.1,
                    length_penalty=1.0,
                    use_cache=False  # Fix DynamicCache compatibility issue
                )
                
                memory_after = torch.cuda.memory_allocated()
            
            # 5. Decode and extract summary
            full_output = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            summary = full_output[len(prompt):].strip()
            
            # 6. Calculate metrics
            processing_time = time.time() - start_time
            confidence_score = self._calculate_confidence(summary, business_data, data_type)
            word_count = len(summary.split())
            
            # 7. Update performance stats
            self._update_stats(processing_time, confidence_score, memory_after/1024**3)
            
            # 8. Build result
            result = SummarizationResult(
                summary=summary,
                confidence_score=confidence_score,
                processing_time=processing_time,
                word_count=word_count,
                model_used=self.model_name,
                data_type=data_type.value,
                summary_style=style.value,
                timestamp=datetime.now().isoformat(),
                metadata={
                    "prompt_length": len(prompt),
                    "input_tokens": inputs["input_ids"].shape[1],
                    "output_tokens": outputs.shape[1] - inputs["input_ids"].shape[1],
                    "memory_used_gb": memory_after / 1024**3,
                    "memory_delta_mb": (memory_after - memory_before) / 1024**2,
                    "temperature": temperature
                }
            )
            
            logger.info(f"✅ Summary generated: {word_count} words in {processing_time:.2f}s")
            logger.info(f"🎯 Confidence: {confidence_score:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Summarization failed: {e}")
            
            # Return error result
            return SummarizationResult(
                summary=f"Error: Unable to generate summary - {str(e)}",
                confidence_score=0.0,
                processing_time=time.time() - start_time,
                word_count=0,
                model_used=self.model_name,
                data_type=data_type.value,
                summary_style=style.value,
                timestamp=datetime.now().isoformat(),
                metadata={"error": str(e)}
            )
    
    def _calculate_confidence(self, summary: str, business_data: Dict[str, Any], data_type: BusinessDataType) -> float:
        """Calculate confidence score for generated summary"""
        confidence = 0.5  # Base confidence
        
        # Length check (not too short or long)
        word_count = len(summary.split())
        if 20 <= word_count <= 200:
            confidence += 0.2
        elif word_count < 10:
            confidence -= 0.3
        
        # Business keywords presence
        business_keywords = {
            BusinessDataType.SALES_SUMMARY: ['receita', 'vendas', 'clientes', 'crescimento', 'performance'],
            BusinessDataType.FINANCIAL_SUMMARY: ['financeiro', 'lucro', 'margem', 'receita', 'despesas'],
            BusinessDataType.CUSTOMER_FEEDBACK: ['satisfação', 'clientes', 'feedback', 'nps', 'avaliação']
        }
        
        keywords = business_keywords.get(data_type, [])
        found_keywords = sum(1 for keyword in keywords if keyword.lower() in summary.lower())
        confidence += min(found_keywords * 0.1, 0.2)
        
        # Data value references
        summary_lower = summary.lower()
        data_references = 0
        for key, value in business_data.items():
            if isinstance(value, (int, float)) and str(value) in summary:
                data_references += 1
        
        if data_references > 0:
            confidence += 0.1
        
        # Quality indicators
        quality_indicators = ['insight', 'recomenda', 'estratég', 'oportun', 'risco']
        quality_count = sum(1 for indicator in quality_indicators if indicator in summary_lower)
        confidence += min(quality_count * 0.05, 0.15)
        
        return min(confidence, 1.0)
    
    def _update_stats(self, processing_time: float, confidence: float, memory_gb: float):
        """Update performance statistics"""
        self.performance_stats["total_summaries"] += 1
        self.performance_stats["total_time"] += processing_time
        
        # Update running average for confidence
        total = self.performance_stats["total_summaries"]
        current_avg = self.performance_stats["average_confidence"]
        self.performance_stats["average_confidence"] = (current_avg * (total - 1) + confidence) / total
        
        # Track memory usage
        self.performance_stats["gpu_memory_usage"].append(memory_gb)
        if len(self.performance_stats["gpu_memory_usage"]) > 100:
            self.performance_stats["gpu_memory_usage"] = self.performance_stats["gpu_memory_usage"][-50:]
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get current performance statistics"""
        if self.performance_stats["total_summaries"] == 0:
            return {"status": "No summaries generated yet"}
        
        return {
            "total_summaries": self.performance_stats["total_summaries"],
            "average_time_per_summary": self.performance_stats["total_time"] / self.performance_stats["total_summaries"],
            "average_confidence": self.performance_stats["average_confidence"],
            "current_memory_usage_gb": torch.cuda.memory_allocated() / 1024**3,
            "peak_memory_usage_gb": max(self.performance_stats["gpu_memory_usage"]) if self.performance_stats["gpu_memory_usage"] else 0,
            "summaries_per_hour": self.performance_stats["total_summaries"] / (self.performance_stats["total_time"] / 3600) if self.performance_stats["total_time"] > 0 else 0
        }
    
    def cleanup(self):
        """Clean up GPU memory"""
        if hasattr(self, 'model'):
            del self.model
        if hasattr(self, 'tokenizer'):
            del self.tokenizer
        torch.cuda.empty_cache()
        logger.info("🧹 GPU memory cleaned")

def test_phi35_integration():
    """Test Phi-3.5-Mini integration with dynamic prompts"""
    print("🧪 Testing NAJA Phase 4.2: Phi-3.5-Mini Integration")
    print("=" * 55)
    
    # Initialize summarizer
    summarizer = Phi35BusinessSummarizer()
    
    # Test scenarios from Phase 4.1
    test_scenarios = [
        {
            "name": "Q1 Sales Performance",
            "data_type": BusinessDataType.SALES_SUMMARY,
            "data": {
                "period": "Q1 2025",
                "total_revenue": 1250000.75,
                "growth_rate": 18.5,
                "new_customers": 150,
                "customer_retention": 94.2,
                "transaction_count": 2847,
                "avg_deal_size": 439.12,
                "top_products": ["Enterprise Software", "Cloud Services", "Analytics Platform"]
            }
        },
        {
            "name": "January Financial Results",
            "data_type": BusinessDataType.FINANCIAL_SUMMARY,
            "data": {
                "period": "Janeiro 2025",
                "revenue": 890000,
                "expenses": 654000,
                "profit": 236000,
                "margin": 26.5,
                "cash_flow": 189000,
                "operating_ratio": 73.5
            }
        },
        {
            "name": "Customer Satisfaction Survey",
            "data_type": BusinessDataType.CUSTOMER_FEEDBACK,
            "data": {
                "period": "Q1 2025",
                "rating": 4.3,
                "satisfaction_score": 86,
                "nps_score": 67,
                "response_count": 1247,
                "themes": ["Quality", "Support Response", "Feature Requests"],
                "issues": ["Response Time", "Documentation"]
            }
        }
    ]
    
    # Test different styles
    styles_to_test = [SummaryStyle.EXECUTIVE, SummaryStyle.BRIEF]
    
    results = []
    
    for scenario in test_scenarios:
        print(f"\n📊 Scenario: {scenario['name']}")
        print("-" * 40)
        
        for style in styles_to_test:
            print(f"\n🎯 Style: {style.value.upper()}")
            
            result = summarizer.summarize_business_data(
                business_data=scenario["data"],
                data_type=scenario["data_type"],
                style=style,
                max_words=120,
                temperature=0.3
            )
            
            results.append(result)
            
            # Display result
            print(f"✅ Generated Summary ({result.word_count} words, {result.processing_time:.2f}s):")
            print(f"   Confidence: {result.confidence_score:.2f}")
            print(f"📝 Summary:")
            print(f"   {result.summary[:200]}...")
            
    # Performance summary
    print(f"\n📈 Performance Summary:")
    stats = summarizer.get_performance_stats()
    print(f"   • Total summaries: {stats['total_summaries']}")
    print(f"   • Average time: {stats['average_time_per_summary']:.2f}s")
    print(f"   • Average confidence: {stats['average_confidence']:.2f}")
    print(f"   • Current GPU memory: {stats['current_memory_usage_gb']:.1f}GB")
    print(f"   • Throughput: {stats['summaries_per_hour']:.0f} summaries/hour")
    
    # Save results
    results_data = {
        "test_timestamp": datetime.now().isoformat(),
        "model_used": "microsoft/Phi-3.5-mini-instruct",
        "total_scenarios": len(results),
        "performance_stats": stats,
        "results": [
            {
                "summary": r.summary,
                "confidence": r.confidence_score,
                "processing_time": r.processing_time,
                "word_count": r.word_count,
                "data_type": r.data_type,
                "style": r.summary_style
            }
            for r in results
        ]
    }
    
    with open("phi35_integration_results.json", "w", encoding="utf-8") as f:
        json.dump(results_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Results saved to: phi35_integration_results.json")
    print(f"✅ Phase 4.2 Integration Test Complete!")
    print(f"🚀 Ready for Phase 4.3: Business Context Enhancement")
    
    # Cleanup
    summarizer.cleanup()

if __name__ == "__main__":
    test_phi35_integration()
