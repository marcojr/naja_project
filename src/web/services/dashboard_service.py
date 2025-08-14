"""
NAJA Dashboard Service
=====================

Service layer for dashboard operations, analytics, and data management.
Handles business logic for the executive dashboard.
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

class DashboardService:
    """Service for dashboard operations and analytics"""
    
    def __init__(self):
        self.summaries_db = []  # In-memory storage for demo
        self.analytics_cache = {}
        self.cache_ttl = 300  # 5 minutes
        
    async def initialize(self):
        """Initialize the dashboard service"""
        logger.info("🔧 Initializing Dashboard Service...")
        
        # Clear everything and start fresh
        self.analytics_cache.clear()
        self.summaries_db.clear()
        
        await self._load_sample_data()
        logger.info("✅ Dashboard Service ready")
        
    async def cleanup(self):
        """Cleanup resources"""
        logger.info("🔒 Cleaning up Dashboard Service")
        
    async def _load_sample_data(self):
        """Load sample data for demo"""
        # Sample summaries for demonstration
        sample_summaries = [
            {
                "id": str(uuid.uuid4()),
                "title": "Q3 2024 Financial Review",
                "content": "Q3 results demonstrate exceptional growth with revenue increasing 22% YoY to $15.2M. Key drivers include strong customer acquisition (+380 net new) and improved retention (churn down to 4.2%). EBITDA margin expanded to 21% driven by operational efficiencies...",
                "summary_type": "financial",
                "target_audience": "board",
                "quality_score": 8.7,
                "word_count": 287,
                "created_at": datetime.now() - timedelta(hours=2),
                "focus_areas": ["financial_performance", "customer_metrics"],
                "metadata": {
                    "generation_time": 2.3,
                    "context_used": 8,
                    "model_used": "GPT-4"
                }
            },
            {
                "id": str(uuid.uuid4()),
                "title": "Operational Excellence Report",
                "content": "Operational metrics show significant improvement across all KPIs. Customer satisfaction reached all-time high with NPS of 67 (+12 points QoQ). Support efficiency improved 30% while handling 15% more volume due to automation initiatives...",
                "summary_type": "operational",
                "target_audience": "executives",
                "quality_score": 9.1,
                "word_count": 245,
                "created_at": datetime.now() - timedelta(hours=6),
                "focus_areas": ["operational_efficiency", "customer_metrics"],
                "metadata": {
                    "generation_time": 1.8,
                    "context_used": 6,
                    "model_used": "Claude-3.5"
                }
            },
            {
                "id": str(uuid.uuid4()),
                "title": "Strategic Market Analysis",
                "content": "Market expansion initiatives show promising early results. Entry into APAC markets generated $2.1M in pipeline with conversion rates 15% above projections. Competitive positioning strengthened through product differentiation...",
                "summary_type": "strategic",
                "target_audience": "investors",
                "quality_score": 8.3,
                "word_count": 312,
                "created_at": datetime.now() - timedelta(days=1),
                "focus_areas": ["market_expansion", "competitive_analysis"],
                "metadata": {
                    "generation_time": 3.1,
                    "context_used": 12,
                    "model_used": "GPT-4"
                }
            }
        ]
        
        self.summaries_db.extend(sample_summaries)
        
    async def get_analytics(self) -> Dict[str, Any]:
        """Get main dashboard analytics"""
        logger.info(f"📊 Getting analytics for {len(self.summaries_db)} summaries")
        
        # Simple calculation without cache complications
        total_summaries = len(self.summaries_db)
        if total_summaries == 0:
            logger.warning("⚠️  No summaries found, returning default analytics")
            return self._get_default_analytics()
            
        # Calculate averages safely
        avg_quality = sum(s.get("quality_score", 7.0) for s in self.summaries_db) / total_summaries
        
        # Generate analytics with realistic mock data
        analytics = {
            "total_summaries": total_summaries,
            "growth_rate": 15,
            "average_quality_score": round(avg_quality, 1),
            "quality_trend": 0.3,
            "average_generation_time": 2.1,
            "time_improvement": 12,
            "active_users": 8,
            "user_growth": 2,
            "summaries_this_month": total_summaries,
            "summaries_today": min(total_summaries, 5),
            "top_category": "financial",
            "category_distribution": {
                "financial": 45,
                "operational": 32,
                "strategic": 23
            },
            "daily_trend": {
                "Monday": 12,
                "Tuesday": 18,
                "Wednesday": 15,
                "Thursday": 22,
                "Friday": 28,
                "Saturday": 8,
                "Sunday": 5
            },
            "summary_types": {
                "Financial": 45,
                "Operational": 32,
                "Strategic": 18,
                "Technical": 5
            }
        }
        
        logger.info(f"✅ Analytics calculated: {analytics['total_summaries']} summaries, quality {analytics['average_quality_score']}")
        return analytics
    
    def _get_default_analytics(self) -> Dict[str, Any]:
        """Return default analytics when no data is available"""
        return {
            "total_summaries": 0,
            "growth_rate": 0,
            "average_quality_score": 0.0,
            "quality_trend": 0.0,
            "average_generation_time": 0.0,
            "time_improvement": 0,
            "active_users": 0,
            "user_growth": 0,
            "summaries_this_month": 0,
            "summaries_today": 0,
            "top_category": "none",
            "category_distribution": {},
            "daily_trend": {},
            "summary_types": {}
        }
        
    async def get_recent_summaries(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent summaries for dashboard"""
        # Sort by creation date and limit
        recent = sorted(
            self.summaries_db, 
            key=lambda x: x["created_at"], 
            reverse=True
        )[:limit]
        
        # Add display formatting
        for summary in recent:
            summary["created_at_display"] = summary["created_at"].strftime("%d/%m/%Y %H:%M")
            summary["content_preview"] = summary["content"][:150] + "..." if len(summary["content"]) > 150 else summary["content"]
            summary["quality_color"] = self._get_quality_color(summary["quality_score"])
            
        return recent
        
    async def get_detailed_analytics(self) -> Dict[str, Any]:
        """Get comprehensive analytics for analytics page"""
        cache_key = "detailed_analytics"
        
        if self._is_cache_valid(cache_key):
            return self.analytics_cache[cache_key]["data"]
            
        # Detailed analytics calculation
        analytics = {
            "summary_stats": {
                "total": len(self.summaries_db),
                "this_week": len([s for s in self.summaries_db if s["created_at"] > datetime.now() - timedelta(days=7)]),
                "this_month": len([s for s in self.summaries_db if s["created_at"] > datetime.now() - timedelta(days=30)]),
                "avg_per_day": round(len(self.summaries_db) / 7, 1)  # Assuming 1 week of data
            },
            "quality_metrics": {
                "overall_avg": round(sum(s["quality_score"] for s in self.summaries_db) / len(self.summaries_db), 2),
                "excellent": len([s for s in self.summaries_db if s["quality_score"] >= 9.0]),
                "good": len([s for s in self.summaries_db if 7.0 <= s["quality_score"] < 9.0]),
                "needs_improvement": len([s for s in self.summaries_db if s["quality_score"] < 7.0])
            },
            "performance_metrics": {
                "avg_generation_time": round(sum(s["metadata"]["generation_time"] for s in self.summaries_db) / len(self.summaries_db), 2),
                "fastest": min(s["metadata"]["generation_time"] for s in self.summaries_db),
                "slowest": max(s["metadata"]["generation_time"] for s in self.summaries_db)
            },
            "usage_patterns": {
                "peak_hours": ["10:00", "14:00", "16:00"],
                "popular_types": ["financial", "operational", "strategic"],
                "avg_length": round(sum(s["word_count"] for s in self.summaries_db) / len(self.summaries_db))
            }
        }
        
        self._cache_data(cache_key, analytics)
        return analytics
        
    async def get_usage_statistics(self) -> Dict[str, Any]:
        """Get usage statistics over time"""
        # Mock time series data for charts
        return {
            "daily_summaries": [
                {"date": "2024-08-07", "count": 5},
                {"date": "2024-08-08", "count": 8},
                {"date": "2024-08-09", "count": 12},
                {"date": "2024-08-10", "count": 7},
                {"date": "2024-08-11", "count": 15},
                {"date": "2024-08-12", "count": 9},
                {"date": "2024-08-13", "count": 11}
            ],
            "type_distribution": [
                {"type": "Financial", "count": 45, "percentage": 45},
                {"type": "Operational", "count": 32, "percentage": 32},
                {"type": "Strategic", "count": 23, "percentage": 23}
            ],
            "quality_trend": [
                {"date": "Week 1", "quality": 8.2},
                {"date": "Week 2", "quality": 8.5},
                {"date": "Week 3", "quality": 8.7},
                {"date": "Week 4", "quality": 8.9}
            ]
        }
        
    async def get_quality_trends(self) -> Dict[str, Any]:
        """Get quality trends and insights"""
        return {
            "trend_direction": "improving",
            "improvement_rate": 3.5,  # 3.5% improvement
            "best_performing_type": "operational",
            "insights": [
                "Financial summaries perform 15% better with quarterly data",
                "Operational summaries benefit from team metrics context",
                "Strategic summaries need market data for optimal quality"
            ],
            "recommendations": [
                "Include more context for financial summaries",
                "Consider automated data integration",
                "Implement quality feedback loop"
            ]
        }
        
    async def save_summary(self, summary_result: Dict[str, Any], request_data: Dict[str, Any]) -> str:
        """Save generated summary to database"""
        summary_id = str(uuid.uuid4())
        
        summary_record = {
            "id": summary_id,
            "title": f"{request_data['summary_type'].title()} Summary",
            "content": summary_result["summary"],
            "summary_type": request_data["summary_type"],
            "target_audience": request_data["target_audience"],
            "quality_score": summary_result["metadata"].get("quality_score", 8.5),
            "word_count": summary_result["metadata"]["word_count"],
            "created_at": datetime.now(),
            "focus_areas": request_data["focus_areas"],
            "metadata": summary_result["metadata"]
        }
        
        self.summaries_db.append(summary_record)
        
        # Clear analytics cache
        self.analytics_cache.clear()
        
        logger.info(f"✅ Summary {summary_id} saved successfully")
        return summary_id
        
    async def get_summary_by_id(self, summary_id: str) -> Optional[Dict[str, Any]]:
        """Get summary by ID"""
        for summary in self.summaries_db:
            if summary["id"] == summary_id:
                # Add display formatting
                summary["created_at_display"] = summary["created_at"].strftime("%d/%m/%Y %H:%M")
                summary["quality_color"] = self._get_quality_color(summary["quality_score"])
                return summary
        return None
        
    async def get_summaries_paginated(self, page: int, limit: int) -> List[Dict[str, Any]]:
        """Get paginated summaries"""
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        
        # Sort by creation date (newest first)
        sorted_summaries = sorted(
            self.summaries_db,
            key=lambda x: x["created_at"],
            reverse=True
        )
        
        summaries = sorted_summaries[start_idx:end_idx]
        
        # Add display formatting
        for summary in summaries:
            summary["created_at_display"] = summary["created_at"].strftime("%d/%m/%Y %H:%M")
            summary["content_preview"] = summary["content"][:200] + "..." if len(summary["content"]) > 200 else summary["content"]
            summary["quality_color"] = self._get_quality_color(summary["quality_score"])
            
        return summaries
        
    async def get_summaries_count(self) -> int:
        """Get total count of summaries"""
        return len(self.summaries_db)
        
    async def get_summary_templates(self) -> List[Dict[str, Any]]:
        """Get available summary templates"""
        return [
            {
                "name": "Financial Quarterly Review",
                "type": "financial",
                "description": "Template for quarterly financial performance summaries",
                "sample_data": "Q3 Revenue: $15.2M (+22% YoY)\nGross Margin: 71%\nEBITDA: $3.2M (21% margin)"
            },
            {
                "name": "Operational Dashboard",
                "type": "operational",
                "description": "Template for operational metrics and KPI summaries",
                "sample_data": "Customer NPS: 67 (+12 pts)\nSupport Resolution: 4.2h\nTeam Size: 152 (+18)"
            },
            {
                "name": "Strategic Overview",
                "type": "strategic",
                "description": "Template for strategic initiatives and market analysis",
                "sample_data": "Market Share: 12% (+2pp)\nNew Markets: 3 launched\nProduct Pipeline: 5 initiatives"
            }
        ]
        
    async def export_summary_pdf(self, summary_id: str) -> bytes:
        """Export summary as PDF"""
        summary = await self.get_summary_by_id(summary_id)
        if not summary:
            raise ValueError(f"Summary {summary_id} not found")
            
        # Mock PDF generation (in real implementation, use reportlab or similar)
        pdf_content = f"""
EXECUTIVE SUMMARY - {summary['title']}
Generated: {summary['created_at_display']}
Quality Score: {summary['quality_score']}/10

{summary['content']}

---
Generated by NAJA AI Executive Summary System
""".encode('utf-8')
        
        return pdf_content
        
    async def export_summary_pptx(self, summary_id: str) -> bytes:
        """Export summary as PowerPoint"""
        summary = await self.get_summary_by_id(summary_id)
        if not summary:
            raise ValueError(f"Summary {summary_id} not found")
            
        # Mock PPTX generation (in real implementation, use python-pptx)
        pptx_content = f"PowerPoint export for summary {summary_id}".encode('utf-8')
        
        return pptx_content
        
    async def get_realtime_stats(self) -> Dict[str, Any]:
        """Get real-time statistics for API"""
        return {
            "total_summaries": len(self.summaries_db),
            "summaries_today": len([s for s in self.summaries_db if s["created_at"].date() == datetime.now().date()]),
            "avg_quality": round(sum(s["quality_score"] for s in self.summaries_db) / max(len(self.summaries_db), 1), 2),
            "system_status": "operational",
            "last_updated": datetime.now().isoformat()
        }
        
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cached data is still valid"""
        if key not in self.analytics_cache:
            return False
            
        cache_time = self.analytics_cache[key]["timestamp"]
        return (datetime.now() - cache_time).total_seconds() < self.cache_ttl
        
    def _cache_data(self, key: str, data: Any):
        """Cache data with timestamp"""
        self.analytics_cache[key] = {
            "data": data,
            "timestamp": datetime.now()
        }
        
    def _get_quality_color(self, score: float) -> str:
        """Get color class based on quality score"""
        if score >= 9.0:
            return "green"
        elif score >= 7.0:
            return "yellow"
        else:
            return "red"
            
    async def export_summary_docx(self, summary_id: str) -> bytes:
        """Export summary as Word document"""
        summary = await self.get_summary_by_id(summary_id)
        if not summary:
            raise ValueError(f"Summary {summary_id} not found")
            
        # Mock DOCX generation (in real implementation, use python-docx)
        docx_content = f"""
EXECUTIVE SUMMARY - {summary['title']}
Generated: {summary['created_at_display']}
Quality Score: {summary['quality_score']}/10

{summary['content']}

---
Metadata:
- Type: {summary['summary_type']}
- Word Count: {summary['word_count']}
- Generation Time: {summary['generation_time']}min
""".encode('utf-8')
        
        return docx_content
        
    async def export_analytics_pdf(self) -> bytes:
        """Export analytics dashboard as PDF"""
        analytics = await self.get_analytics()
        
        # Mock PDF export for analytics
        pdf_content = f"""
NAJA ANALYTICS REPORT
Generated: {datetime.now().strftime('%d/%m/%Y %H:%M')}

SUMMARY METRICS:
- Total Summaries: {analytics['total_summaries']}
- Average Quality: {analytics['average_quality_score']:.1f}/10
- Today's Count: {analytics['summaries_today']}
- Average Time: {analytics['average_generation_time']:.1f}min

DISTRIBUTION BY TYPE:
""".encode('utf-8')
        
        return pdf_content
        
    async def export_analytics_pptx(self) -> bytes:
        """Export analytics dashboard as PowerPoint"""
        analytics = await self.get_analytics()
        
        # Mock PPTX export for analytics
        pptx_content = f"""
NAJA ANALYTICS PRESENTATION
Generated: {datetime.now().strftime('%d/%m/%Y %H:%M')}

Slide 1: Overview
- Total Summaries Generated: {analytics['total_summaries']}
- Average Quality Score: {analytics['average_quality_score']:.1f}/10

Slide 2: Performance
- Today's Generation Count: {analytics['summaries_today']}
- Average Generation Time: {analytics['average_generation_time']:.1f} minutes

Slide 3: Insights
- System is performing optimally
- Quality scores consistently high
- User engagement increasing
""".encode('utf-8')
        
        return pptx_content
