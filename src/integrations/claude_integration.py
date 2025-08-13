"""
NAJA Phase 6.2: Claude 3.5 Sonnet Integration
Adds Anthropic Claude support with flexible API configuration
"""
import os
import asyncio
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ClaudeConfig:
    """Claude API configuration"""
    api_key: str
    model_name: str = "claude-3-5-sonnet-20241022"
    max_tokens: int = 300
    temperature: float = 0.4
    base_url: Optional[str] = None

class ClaudeIntegration:
    """
    Claude 3.5 Sonnet integration for executive summaries
    Handles API calls, error management, and response formatting
    """
    
    def __init__(self, config: ClaudeConfig):
        self.config = config
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Claude client if API key is available"""
        if not self.config.api_key or self.config.api_key == "your_claude_api_key_here":
            logger.warning("🔑 Claude API key not configured - Claude will be unavailable")
            return
        
        try:
            # Try to import and initialize Anthropic client
            import anthropic
            
            client_kwargs = {"api_key": self.config.api_key}
            if self.config.base_url:
                client_kwargs["base_url"] = self.config.base_url
            
            self.client = anthropic.Anthropic(**client_kwargs)
            logger.info("✅ Claude 3.5 Sonnet client initialized successfully")
            
        except ImportError:
            logger.error("❌ anthropic package not installed. Run: pip install anthropic")
            self.client = None
        except Exception as e:
            logger.error(f"❌ Failed to initialize Claude client: {e}")
            self.client = None
    
    def is_available(self) -> bool:
        """Check if Claude is available for use"""
        return self.client is not None
    
    async def generate_response(self, prompt: str, system_prompt: str = None) -> str:
        """
        Generate response using Claude 3.5 Sonnet
        """
        if not self.is_available():
            raise Exception("Claude client not available - check API key and installation")
        
        try:
            # Prepare messages
            messages = [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            
            # Prepare API call parameters
            api_params = {
                "model": self.config.model_name,
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature,
                "messages": messages
            }
            
            # Add system prompt if provided
            if system_prompt:
                api_params["system"] = system_prompt
            
            logger.debug(f"📤 Sending request to Claude with {len(prompt)} chars")
            
            # Make API call
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self.client.messages.create(**api_params)
            )
            
            # Extract content
            if response.content and len(response.content) > 0:
                content = response.content[0].text
                logger.debug(f"📥 Received Claude response: {len(content)} chars")
                return content.strip()
            else:
                raise Exception("Empty response from Claude")
                
        except Exception as e:
            logger.error(f"❌ Claude API error: {e}")
            raise Exception(f"Claude generation failed: {e}")
    
    def estimate_cost(self, prompt: str, response: str = "") -> float:
        """
        Estimate cost for Claude API usage
        Claude 3.5 Sonnet pricing (as of 2024): $3.00 per 1M input tokens, $15.00 per 1M output tokens
        """
        # Rough token estimation (1 token ≈ 0.75 words)
        input_tokens = len(prompt.split()) * 1.33
        output_tokens = len(response.split()) * 1.33 if response else 100  # Estimate
        
        input_cost = (input_tokens / 1_000_000) * 3.00
        output_cost = (output_tokens / 1_000_000) * 15.00
        
        return input_cost + output_cost

class ClaudeConfigManager:
    """
    Manages Claude configuration from environment and files
    """
    
    @staticmethod
    def load_from_env() -> ClaudeConfig:
        """Load Claude configuration from environment variables"""
        api_key = os.getenv('CLAUDE_API_KEY', 'your_claude_api_key_here')
        model_name = os.getenv('CLAUDE_MODEL_NAME', 'claude-3-5-sonnet-20241022')
        max_tokens = int(os.getenv('CLAUDE_MAX_TOKENS', '300'))
        temperature = float(os.getenv('CLAUDE_TEMPERATURE', '0.4'))
        base_url = os.getenv('CLAUDE_BASE_URL')
        
        return ClaudeConfig(
            api_key=api_key,
            model_name=model_name,
            max_tokens=max_tokens,
            temperature=temperature,
            base_url=base_url
        )
    
    @staticmethod
    def load_from_env_file(file_path: str = ".env.llm") -> ClaudeConfig:
        """Load Claude configuration from .env.llm file"""
        config = ClaudeConfigManager.load_from_env()
        
        if not os.path.exists(file_path):
            logger.warning(f"⚠️ Environment file {file_path} not found, using defaults")
            return config
        
        try:
            with open(file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"\'')
                        
                        if key == 'CLAUDE_API_KEY':
                            config.api_key = value
                        elif key == 'CLAUDE_MODEL_NAME':
                            config.model_name = value
                        elif key == 'CLAUDE_MAX_TOKENS':
                            config.max_tokens = int(value)
                        elif key == 'CLAUDE_TEMPERATURE':
                            config.temperature = float(value)
                        elif key == 'CLAUDE_BASE_URL':
                            config.base_url = value
            
            logger.debug(f"📋 Loaded Claude config from {file_path}")
            
        except Exception as e:
            logger.error(f"❌ Failed to load Claude config from {file_path}: {e}")
        
        return config
    
    @staticmethod
    def create_env_template(file_path: str = ".env.llm.template"):
        """Create a template .env.llm file with Claude configuration"""
        template_content = """# Claude 3.5 Sonnet Configuration
CLAUDE_API_KEY=your_claude_api_key_here
CLAUDE_MODEL_NAME=claude-3-5-sonnet-20241022
CLAUDE_MAX_TOKENS=300
CLAUDE_TEMPERATURE=0.4
# CLAUDE_BASE_URL=https://api.anthropic.com  # Optional custom endpoint

# Instructions:
# 1. Get your API key from: https://console.anthropic.com/
# 2. Copy this file to .env.llm and update CLAUDE_API_KEY
# 3. Restart the application
"""
        
        try:
            with open(file_path, 'w') as f:
                f.write(template_content)
            logger.info(f"✅ Created Claude configuration template: {file_path}")
        except Exception as e:
            logger.error(f"❌ Failed to create template: {e}")

# Usage example and testing
async def test_claude_integration():
    """Test Claude integration with sample prompt"""
    print("🧪 Testing Claude 3.5 Sonnet Integration")
    print("=" * 50)
    
    # Load configuration
    config = ClaudeConfigManager.load_from_env_file()
    claude = ClaudeIntegration(config)
    
    if not claude.is_available():
        print("❌ Claude not available - check API key configuration")
        print("💡 Run ClaudeConfigManager.create_env_template() to create config template")
        return
    
    # Test prompt
    test_prompt = """Create a 100-word executive summary for Q3 results:
    Revenue: $18.5M (+22% YoY), EBITDA: $5.2M (28% margin), 
    Customers: +380 (+15% QoQ), Churn: 2.8% (-0.9pp vs Q2)"""
    
    system_prompt = "You are a professional CFO preparing board-ready executive summaries."
    
    try:
        print("🚀 Generating Claude response...")
        response = await claude.generate_response(test_prompt, system_prompt)
        
        print(f"\n📄 Claude 3.5 Sonnet Response:")
        print("-" * 40)
        print(response)
        
        cost = claude.estimate_cost(test_prompt, response)
        print(f"\n💰 Estimated cost: ${cost:.4f}")
        print("✅ Claude integration test successful!")
        
    except Exception as e:
        print(f"❌ Claude test failed: {e}")

if __name__ == "__main__":
    # Create configuration template
    ClaudeConfigManager.create_env_template()
    
    # Run test
    asyncio.run(test_claude_integration())
