# Temporary simplified version without pandas
class BusinessIntelligence:
    def __init__(self):
        pass
    
    def get_insights(self):
        return {
            'trend': 'Positive growth trend',
            'recommendation': 'Continue current strategy',
            'key_metrics': ['Quality improving', 'Response time stable']
        }
    
    def get_forecasts(self):
        return {
            'next_month': {'summaries': 150, 'quality': 8.8},
            'growth_rate': '12%'
        }
    
    def generate_executive_report(self, days_back=7, days=None):
        """Generate mock executive report"""
        from datetime import datetime, timedelta
        
        # Support both parameter names
        if days is not None:
            days_back = days
        
        return {
            'period_start': datetime.now() - timedelta(days=days_back),
            'period_end': datetime.now(),
            'total_summaries': 142,
            'total_cost_usd': 12.45,
            'avg_quality_score': 8.7,
            'best_performing_model': 'gpt-4',
            'insights': [
                {
                    'title': 'Performance Optimization',
                    'description': 'GPT-4 shows 15% better quality scores compared to other models',
                    'impact_level': 'high',
                    'confidence_score': 0.85
                }
            ],
            'recommendations': [
                'Consider increasing GPT-4 usage for critical tasks',
                'Monitor cost-performance ratio for optimal efficiency'
            ]
        }
    
    def generate_model_comparison_report(self):
        """Generate mock model comparison"""
        return {
            'gpt-4': {'quality': 8.9, 'speed': 1200, 'cost': 0.03},
            'gpt-3.5-turbo': {'quality': 7.8, 'speed': 800, 'cost': 0.01},
            'claude-3': {'quality': 8.5, 'speed': 1000, 'cost': 0.02}
        }
    
    def get_cost_forecast(self, days_ahead=30):
        """Generate mock cost forecast"""
        return {
            'forecast_period': days_ahead,
            'estimated_cost': 45.60,
            'trend': 'increasing',
            'confidence': 0.78
        }

