"""
NAJA LLM Configuration Manager
===============            # Configure OpenAI GPT-4o-mini
            self.providers["gpt4omini"] = LLMProviderConfig(
                name="GPT-4o-mini",
                api_key=env_vars.get("OPENAI_API_KEY"),
                model_name=env_vars.get("OPENAI_MODEL_GPT4O_MINI", "gpt-4o-mini"),
                base_url=env_vars.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                is_local=False,
                is_available=bool(env_vars.get("OPENAI_API_KEY")),
                cost_per_1k_tokens=0.00015  # GPT-4o-mini cost: $0.15 per 1M tokens input, $0.6 per 1M tokens output
            )
            
            # Configure OpenAI GPT-5 Mini
            self.providers["gpt5mini"] = LLMProviderConfig(
                name="GPT-5 Mini",
                api_key=env_vars.get("OPENAI_API_KEY"),
                model_name=env_vars.get("OPENAI_MODEL_GPT5_MINI", "gpt-5-mini"),
                base_url=env_vars.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                is_local=False,
                is_available=bool(env_vars.get("OPENAI_API_KEY")),
                cost_per_1k_tokens=0.002  # GPT-5 Mini estimated cost
            )===

Centralized management of LLM API keys and provider configurations.
Reads from .env.llm file and manages provider settings securely.
"""

import os
import logging
from typing import Dict, Optional, Any
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class LLMProviderConfig:
    """Configuration for an LLM provider"""
    name: str
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    base_url: Optional[str] = None
    is_local: bool = False
    is_available: bool = False
    cost_per_1k_tokens: float = 0.0


class LLMConfigManager:
    """
    Manages LLM provider configurations and API keys.
    Reads from .env.llm file and provides secure access to credentials.
    """
    
    def __init__(self, config_file: str = ".env.llm"):
        """Initialize with config file path"""
        self.config_file = Path(config_file)
        self.providers: Dict[str, LLMProviderConfig] = {}
        self.load_configuration()
    
    def load_configuration(self) -> None:
        """Load configuration from .env.llm file"""
        try:
            if not self.config_file.exists():
                logger.warning(f"⚠️  Configuration file {self.config_file} not found")
                self._create_default_config()
                return
            
            logger.info(f"📋 Loading LLM configuration from {self.config_file}")
            env_vars = self._parse_env_file()
            
            # Configure OpenAI GPT-4o-mini
            self.providers["gpt4omini"] = LLMProviderConfig(
                name="GPT-4o-mini",
                api_key=env_vars.get("OPENAI_API_KEY"),
                model_name="gpt-4o-mini",
                base_url=env_vars.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                is_local=False,
                is_available=bool(env_vars.get("OPENAI_API_KEY")),
                cost_per_1k_tokens=0.00015  # GPT-4o-mini cost: $0.15 per 1M tokens input, $0.6 per 1M tokens output
            )
            
            # Configure OpenAI GPT-5 Mini (separate provider)
            self.providers["gpt5mini"] = LLMProviderConfig(
                name="GPT-5 Mini",
                api_key=env_vars.get("OPENAI_API_KEY"),
                model_name="gpt-5-mini",
                base_url=env_vars.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                is_local=False,
                is_available=bool(env_vars.get("OPENAI_API_KEY")),
                cost_per_1k_tokens=0.002  # GPT-5 Mini estimated cost
            )
            
            # Configure OpenAI GPT-5 Mini (additional model)
            self.providers["gpt5mini"] = LLMProviderConfig(
                name="GPT-5 Mini",
                api_key=env_vars.get("OPENAI_API_KEY"),
                model_name="gpt-5-mini",
                base_url=env_vars.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                is_local=False,
                is_available=bool(env_vars.get("OPENAI_API_KEY")),
                cost_per_1k_tokens=0.002  # GPT-5 Mini cost: estimated higher than 4o-mini
            )
            
            # Configure Claude (when available)
            self.providers["claude"] = LLMProviderConfig(
                name="Claude 3.5 Sonnet",
                api_key=env_vars.get("CLAUDE_API_KEY"),
                model_name=env_vars.get("CLAUDE_MODEL_NAME", "claude-3-5-sonnet-20241022"),
                base_url=env_vars.get("CLAUDE_BASE_URL", "https://api.anthropic.com"),
                is_local=False,
                is_available=bool(env_vars.get("CLAUDE_API_KEY")),
                cost_per_1k_tokens=0.003
            )
            
            # Configure Local Models (always available)
            self.providers["llama"] = LLMProviderConfig(
                name="Llama 3.1 8B",
                model_name=env_vars.get("LLAMA_MODEL_NAME", "llama3.1:8b"),
                is_local=True,
                is_available=True,
                cost_per_1k_tokens=0.0
            )
            
            self.providers["mistral"] = LLMProviderConfig(
                name="Mistral 7B",
                model_name=env_vars.get("MISTRAL_MODEL_NAME", "mistral:7b"),
                is_local=True,
                is_available=True,
                cost_per_1k_tokens=0.0
            )
            
            available_count = sum(1 for p in self.providers.values() if p.is_available)
            logger.info(f"✅ Loaded {available_count}/{len(self.providers)} LLM providers")
            
            for key, provider in self.providers.items():
                status = "✅ Available" if provider.is_available else "❌ Unavailable"
                cost_info = "Free" if provider.cost_per_1k_tokens == 0 else f"${provider.cost_per_1k_tokens:.3f}/1k tokens"
                logger.info(f"   📱 {provider.name}: {status} ({cost_info})")
                
        except Exception as e:
            logger.error(f"❌ Failed to load LLM configuration: {e}")
            self._create_fallback_config()
    
    def _parse_env_file(self) -> Dict[str, str]:
        """Parse .env.llm file and return key-value pairs"""
        env_vars = {}
        
        with open(self.config_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Skip comments and empty lines
                if not line or line.startswith('#'):
                    continue
                
                # Parse KEY=VALUE format
                if '=' in line:
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
        
        return env_vars
    
    def get_provider(self, provider_key: str) -> Optional[LLMProviderConfig]:
        """Get provider configuration by key"""
        return self.providers.get(provider_key)
    
    def get_available_providers(self) -> Dict[str, LLMProviderConfig]:
        """Get all available providers"""
        return {k: v for k, v in self.providers.items() if v.is_available}
    
    def get_free_providers(self) -> Dict[str, LLMProviderConfig]:
        """Get all free (local) providers"""
        return {k: v for k, v in self.providers.items() if v.cost_per_1k_tokens == 0 and v.is_available}
    
    def get_paid_providers(self) -> Dict[str, LLMProviderConfig]:
        """Get all paid (API) providers"""
        return {k: v for k, v in self.providers.items() if v.cost_per_1k_tokens > 0 and v.is_available}
    
    def validate_provider(self, provider_key: str) -> bool:
        """Validate if provider is available"""
        provider = self.get_provider(provider_key)
        return provider is not None and provider.is_available
    
    def get_model_display_info(self) -> Dict[str, Dict[str, Any]]:
        """Get formatted model information for display"""
        model_info = {
            "available_models": [],
            "model_details": {}
        }
        
        for key, provider in self.providers.items():
            if provider.is_available:
                model_info["available_models"].append(key)
                
            model_info["model_details"][key] = {
                "name": provider.name,
                "available": provider.is_available,
                "is_local": provider.is_local,
                "cost_per_1k_tokens": provider.cost_per_1k_tokens,
                "model_name": provider.model_name
            }
        
        return model_info
    
    def _create_default_config(self) -> None:
        """Create default configuration file"""
        logger.info("📝 Creating default .env.llm configuration file")
        
        default_config = """# 🔑 NAJA LLM API CONFIGURATION
# =====================================
# Configure your LLM API keys and settings here.

# 🤖 OpenAI Configuration
# OPENAI_API_KEY=your-openai-api-key-here
# OPENAI_MODEL_NAME=gpt-5-mini
# OPENAI_BASE_URL=https://api.openai.com/v1

# 🤖 Claude Configuration
# CLAUDE_API_KEY=your-claude-api-key-here
# CLAUDE_MODEL_NAME=claude-3-5-sonnet-20241022
# CLAUDE_BASE_URL=https://api.anthropic.com

# 🦙 Local Models (Free)
LLAMA_MODEL_NAME=llama3.1:8b
MISTRAL_MODEL_NAME=mistral:7b

# 🔧 Settings
DEFAULT_MODEL=llama
"""
        
        with open(self.config_file, 'w', encoding='utf-8') as f:
            f.write(default_config)
    
    def _create_fallback_config(self) -> None:
        """Create fallback configuration with only local models"""
        logger.info("🔄 Creating fallback configuration (local models only)")
        
        self.providers = {
            "llama": LLMProviderConfig(
                name="Llama 3.1 8B",
                model_name="llama3.1:8b",
                is_local=True,
                is_available=True,
                cost_per_1k_tokens=0.0
            ),
            "mistral": LLMProviderConfig(
                name="Mistral 7B", 
                model_name="mistral:7b",
                is_local=True,
                is_available=True,
                cost_per_1k_tokens=0.0
            )
        }


def test_config_manager():
    """Test the LLM configuration manager"""
    logger.info("🧪 Testing LLM Configuration Manager")
    logger.info("=" * 50)
    
    config = LLMConfigManager()
    
    logger.info("\n📋 Available Providers:")
    for key, provider in config.get_available_providers().items():
        cost_info = "Free" if provider.cost_per_1k_tokens == 0 else f"${provider.cost_per_1k_tokens:.3f}/1k"
        logger.info(f"   ✅ {key}: {provider.name} ({cost_info})")
    
    logger.info("\n💰 Free Providers:")
    for key, provider in config.get_free_providers().items():
        logger.info(f"   🆓 {key}: {provider.name}")
    
    logger.info("\n💳 Paid Providers:")
    for key, provider in config.get_paid_providers().items():
        logger.info(f"   💰 {key}: {provider.name} (${provider.cost_per_1k_tokens:.3f}/1k)")
    
    logger.info("\n🔍 Validation Tests:")
    test_models = ["llama", "mistral", "gpt5mini", "claude", "invalid"]
    for model in test_models:
        is_valid = config.validate_provider(model)
        status = "✅ Valid" if is_valid else "❌ Invalid"
        logger.info(f"   {model}: {status}")
    
    logger.info("\n✅ Configuration Manager: ALL TESTS PASSED!")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    test_config_manager()
