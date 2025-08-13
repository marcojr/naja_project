"""
NAJA Phase 6.2: Intelligent Fallback & Response Cache System
Handles model failures gracefully and reduces API costs through smart caching
"""
import json
import hashlib
import time
import asyncio
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

@dataclass
class CachedResponse:
    """Cached LLM response with metadata"""
    content: str
    model_key: str
    model_name: str
    quality_score: float
    cost: float
    timestamp: float
    prompt_hash: str
    validation_results: Dict[str, Any]

@dataclass
class FallbackAttempt:
    """Record of fallback attempt"""
    original_model: str
    fallback_model: str
    reason: str
    timestamp: float
    success: bool

class IntelligentFallbackSystem:
    """
    Smart fallback system that tries alternative models when primary fails
    Includes response caching to reduce costs and improve performance
    """
    
    def __init__(self, cache_dir: str = "cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.response_cache: Dict[str, CachedResponse] = {}
        self.fallback_history: List[FallbackAttempt] = []
        self.cost_savings = 0.0
        
        # Load existing cache
        self._load_cache()
        
        # Fallback chains by priority
        self.fallback_chains = {
            "gpt4omini": ["gpt5mini", "claude", "mistral", "llama"],
            "gpt5mini": ["gpt4omini", "claude", "mistral", "llama"],
            "claude": ["gpt4omini", "gpt5mini", "mistral", "llama"],
            "mistral": ["gpt4omini", "gpt5mini", "claude", "llama"],
            "llama": ["mistral", "gpt4omini", "gpt5mini", "claude"]
        }
        
        # Model reliability scores (updated based on recent performance)
        self.reliability_scores = {
            "gpt4omini": 0.98,  # Very reliable
            "gpt5mini": 0.95,   # Good, some temp issues
            "claude": 0.85,     # Unknown - no API key yet
            "mistral": 0.90,    # Good for free model
            "llama": 0.85       # Prone to verbose output
        }
    
    def _generate_prompt_hash(self, prompt: str, model_key: str) -> str:
        """Generate unique hash for prompt+model combination"""
        combined = f"{model_key}:{prompt}"
        return hashlib.md5(combined.encode()).hexdigest()
    
    def _load_cache(self):
        """Load cached responses from disk"""
        cache_file = self.cache_dir / "response_cache.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                
                for hash_key, data in cache_data.items():
                    self.response_cache[hash_key] = CachedResponse(**data)
                
                logger.info(f"📦 Loaded {len(self.response_cache)} cached responses")
            except Exception as e:
                logger.warning(f"⚠️ Failed to load cache: {e}")
    
    def _save_cache(self):
        """Save cache to disk"""
        cache_file = self.cache_dir / "response_cache.json"
        try:
            cache_data = {
                hash_key: asdict(response) 
                for hash_key, response in self.response_cache.items()
            }
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
            
            logger.debug(f"💾 Saved cache with {len(self.response_cache)} entries")
        except Exception as e:
            logger.error(f"❌ Failed to save cache: {e}")
    
    def check_cache(self, prompt: str, model_key: str, max_age_hours: int = 24) -> Optional[CachedResponse]:
        """Check if response is cached and still valid"""
        prompt_hash = self._generate_prompt_hash(prompt, model_key)
        
        if prompt_hash in self.response_cache:
            cached = self.response_cache[prompt_hash]
            age_hours = (time.time() - cached.timestamp) / 3600
            
            if age_hours <= max_age_hours:
                logger.info(f"🎯 Cache HIT for {model_key} (age: {age_hours:.1f}h)")
                self.cost_savings += cached.cost
                return cached
            else:
                logger.debug(f"⏰ Cache EXPIRED for {model_key} (age: {age_hours:.1f}h)")
                del self.response_cache[prompt_hash]
        
        logger.debug(f"🔍 Cache MISS for {model_key}")
        return None
    
    def cache_response(self, prompt: str, model_key: str, response_data: Dict[str, Any]):
        """Cache a successful response"""
        prompt_hash = self._generate_prompt_hash(prompt, model_key)
        
        cached_response = CachedResponse(
            content=response_data['content'],
            model_key=model_key,
            model_name=response_data['model_name'],
            quality_score=response_data['quality_score'],
            cost=response_data['cost'],
            timestamp=time.time(),
            prompt_hash=prompt_hash,
            validation_results=response_data.get('validation_results', {})
        )
        
        self.response_cache[prompt_hash] = cached_response
        self._save_cache()
        
        logger.debug(f"💾 Cached response for {model_key}")
    
    async def attempt_with_fallback(self, multi_llm_interface, prompt: str, 
                                   primary_model: str, available_models: List[str],
                                   use_cache: bool = True) -> Tuple[Dict[str, Any], List[FallbackAttempt]]:
        """
        Attempt generation with intelligent fallback system
        Returns (final_response, fallback_attempts)
        """
        attempts = []
        
        # Check cache first
        if use_cache:
            cached = self.check_cache(prompt, primary_model)
            if cached:
                return {
                    'content': cached.content,
                    'model_name': cached.model_name,
                    'quality_score': cached.quality_score,
                    'cost': 0.0,  # No new cost
                    'generation_time': 0.0,
                    'cached': True,
                    'validation_results': cached.validation_results
                }, []
        
        # Try primary model
        try:
            logger.info(f"🎯 Attempting primary model: {primary_model}")
            response = await multi_llm_interface.generate_response(prompt, primary_model)
            
            if response.error is None and self._is_acceptable_response(response, primary_model):
                # Success! Cache and return
                response_data = {
                    'content': response.content,
                    'model_name': response.model_name,
                    'quality_score': response.quality_score,
                    'cost': response.cost,
                    'generation_time': response.generation_time,
                    'cached': False
                }
                
                if use_cache:
                    self.cache_response(prompt, primary_model, response_data)
                
                return response_data, attempts
            
            # Primary failed - start fallback
            reason = response.error or f"Quality too low: {response.quality_score:.1f}"
            logger.warning(f"⚠️ Primary model {primary_model} failed: {reason}")
            
        except Exception as e:
            reason = f"Exception: {str(e)}"
            logger.error(f"❌ Primary model {primary_model} failed: {reason}")
        
        # Try fallback models
        fallback_models = self._get_fallback_order(primary_model, available_models)
        
        for fallback_model in fallback_models:
            if fallback_model not in available_models:
                continue
                
            try:
                logger.info(f"🔄 Trying fallback: {fallback_model}")
                
                # Check cache for fallback too
                if use_cache:
                    cached = self.check_cache(prompt, fallback_model)
                    if cached:
                        attempt = FallbackAttempt(
                            original_model=primary_model,
                            fallback_model=fallback_model,
                            reason="Using cached fallback",
                            timestamp=time.time(),
                            success=True
                        )
                        attempts.append(attempt)
                        
                        return {
                            'content': cached.content,
                            'model_name': cached.model_name,
                            'quality_score': cached.quality_score,
                            'cost': 0.0,
                            'generation_time': 0.0,
                            'cached': True,
                            'fallback_from': primary_model,
                            'validation_results': cached.validation_results
                        }, attempts
                
                response = await multi_llm_interface.generate_response(prompt, fallback_model)
                
                attempt = FallbackAttempt(
                    original_model=primary_model,
                    fallback_model=fallback_model,
                    reason=reason,
                    timestamp=time.time(),
                    success=response.error is None
                )
                attempts.append(attempt)
                
                if response.error is None:
                    logger.info(f"✅ Fallback successful: {fallback_model}")
                    
                    response_data = {
                        'content': response.content,
                        'model_name': response.model_name,
                        'quality_score': response.quality_score,
                        'cost': response.cost,
                        'generation_time': response.generation_time,
                        'cached': False,
                        'fallback_from': primary_model
                    }
                    
                    if use_cache:
                        self.cache_response(prompt, fallback_model, response_data)
                    
                    return response_data, attempts
                
                logger.warning(f"⚠️ Fallback {fallback_model} also failed: {response.error}")
                
            except Exception as e:
                logger.error(f"❌ Fallback {fallback_model} failed: {e}")
                attempt = FallbackAttempt(
                    original_model=primary_model,
                    fallback_model=fallback_model,
                    reason=f"Exception: {str(e)}",
                    timestamp=time.time(),
                    success=False
                )
                attempts.append(attempt)
        
        # All models failed
        logger.error(f"💥 ALL models failed for prompt")
        return {
            'content': "Error: All models failed to generate response",
            'model_name': "None",
            'quality_score': 0.0,
            'cost': 0.0,
            'generation_time': 0.0,
            'cached': False,
            'error': "All fallback attempts failed"
        }, attempts
    
    def _get_fallback_order(self, primary_model: str, available_models: List[str]) -> List[str]:
        """Get ordered list of fallback models based on reliability and performance"""
        if primary_model not in self.fallback_chains:
            # Default fallback order
            fallbacks = ["gpt4omini", "gpt5mini", "mistral", "llama", "claude"]
        else:
            fallbacks = self.fallback_chains[primary_model].copy()
        
        # Filter by availability and sort by reliability
        available_fallbacks = [model for model in fallbacks if model in available_models]
        available_fallbacks.sort(key=lambda x: self.reliability_scores.get(x, 0.5), reverse=True)
        
        return available_fallbacks
    
    def _is_acceptable_response(self, response, model_key: str) -> bool:
        """Check if response meets minimum quality standards"""
        if response.error:
            return False
        
        # Model-specific quality thresholds
        min_scores = {
            "gpt4omini": 8.0,
            "gpt5mini": 7.5,
            "claude": 7.0,
            "mistral": 6.0,
            "llama": 5.0
        }
        
        min_score = min_scores.get(model_key, 5.0)
        return response.quality_score >= min_score
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics"""
        total_entries = len(self.response_cache)
        
        if total_entries == 0:
            return {
                'total_entries': 0,
                'cost_savings': 0.0,
                'cache_hit_rate': 0.0,
                'models_cached': []
            }
        
        # Count by model
        model_counts = {}
        total_cost_cached = 0.0
        
        for cached in self.response_cache.values():
            model_counts[cached.model_key] = model_counts.get(cached.model_key, 0) + 1
            total_cost_cached += cached.cost
        
        return {
            'total_entries': total_entries,
            'cost_savings': self.cost_savings,
            'potential_cost_saved': total_cost_cached,
            'models_cached': model_counts,
            'fallback_attempts': len(self.fallback_history)
        }
    
    def clear_cache(self, older_than_hours: int = 24):
        """Clear cache entries older than specified hours"""
        current_time = time.time()
        cutoff_time = current_time - (older_than_hours * 3600)
        
        old_entries = [
            hash_key for hash_key, cached in self.response_cache.items()
            if cached.timestamp < cutoff_time
        ]
        
        for hash_key in old_entries:
            del self.response_cache[hash_key]
        
        if old_entries:
            self._save_cache()
            logger.info(f"🧹 Cleared {len(old_entries)} old cache entries")
        
        return len(old_entries)
    
    def get_fallback_statistics(self) -> Dict[str, Any]:
        """Get fallback usage statistics"""
        if not self.fallback_history:
            return {'total_fallbacks': 0, 'success_rate': 0.0, 'common_reasons': []}
        
        total = len(self.fallback_history)
        successful = sum(1 for attempt in self.fallback_history if attempt.success)
        
        # Count reasons
        reason_counts = {}
        for attempt in self.fallback_history:
            reason_counts[attempt.reason] = reason_counts.get(attempt.reason, 0) + 1
        
        common_reasons = sorted(reason_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            'total_fallbacks': total,
            'success_rate': successful / total if total > 0 else 0.0,
            'common_reasons': common_reasons,
            'most_reliable_fallback': self._get_most_reliable_fallback()
        }
    
    def _get_most_reliable_fallback(self) -> str:
        """Identify most reliable fallback model"""
        fallback_success = {}
        
        for attempt in self.fallback_history:
            model = attempt.fallback_model
            if model not in fallback_success:
                fallback_success[model] = {'total': 0, 'success': 0}
            
            fallback_success[model]['total'] += 1
            if attempt.success:
                fallback_success[model]['success'] += 1
        
        best_model = "gpt4omini"  # Default
        best_rate = 0.0
        
        for model, stats in fallback_success.items():
            if stats['total'] >= 3:  # Need meaningful sample size
                rate = stats['success'] / stats['total']
                if rate > best_rate:
                    best_rate = rate
                    best_model = model
        
        return best_model
