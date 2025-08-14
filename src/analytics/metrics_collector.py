"""
NAJA Phase 6.4: Advanced Metrics Collection System
Comprehensive tracking of LLM usage, performance, quality, and business metrics
"""
import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import logging
import sqlite3
from collections import defaultdict, deque
import threading
from contextlib import contextmanager

logger = logging.getLogger(__name__)

@dataclass
class LLMMetric:
    """Individual LLM operation metric"""
    timestamp: float
    model_name: str
    model_key: str
    operation_type: str  # 'summary_generation', 'context_retrieval', 'fallback'
    
    # Performance metrics
    latency_ms: float
    tokens_input: int
    tokens_output: int
    cost_usd: float
    
    # Quality metrics
    quality_score: float
    validation_passed: bool
    cache_hit: bool
    fallback_used: bool
    fallback_from: Optional[str] = None
    
    # Business context
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    content_type: Optional[str] = None
    business_unit: Optional[str] = None
    
    # Error tracking
    error_type: Optional[str] = None
    error_message: Optional[str] = None

@dataclass
class SystemMetric:
    """System-wide performance metric"""
    timestamp: float
    metric_type: str  # 'throughput', 'availability', 'resource_usage'
    
    # System performance
    cpu_usage_percent: float
    memory_usage_mb: float
    disk_usage_percent: float
    network_latency_ms: float
    
    # Application metrics
    active_sessions: int
    request_queue_size: int
    cache_hit_rate: float
    error_rate: float
    
    # Business metrics
    summaries_generated_hour: int
    unique_users_hour: int
    avg_quality_score: float
    total_cost_hour: float

class MetricsCollector:
    """Advanced metrics collection and aggregation system"""
    
    def __init__(self, db_path: str = "metrics.db", buffer_size: int = 1000):
        self.db_path = Path(db_path)
        self.buffer_size = buffer_size
        
        # In-memory buffers for real-time metrics
        self.llm_metrics_buffer = deque(maxlen=buffer_size)
        self.system_metrics_buffer = deque(maxlen=buffer_size)
        
        # Real-time aggregations
        self.hourly_stats = defaultdict(dict)
        self.daily_stats = defaultdict(dict)
        
        # Thread safety
        self.lock = threading.RLock()
        
        # Initialize database
        self._init_database()
        
        # Start background aggregation
        self._start_background_tasks()
        
    def _init_database(self):
        """Initialize SQLite database for persistent metrics storage"""
        with sqlite3.connect(self.db_path) as conn:
            # LLM metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS llm_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    model_name TEXT NOT NULL,
                    model_key TEXT NOT NULL,
                    operation_type TEXT NOT NULL,
                    latency_ms REAL NOT NULL,
                    tokens_input INTEGER NOT NULL,
                    tokens_output INTEGER NOT NULL,
                    cost_usd REAL NOT NULL,
                    quality_score REAL NOT NULL,
                    validation_passed BOOLEAN NOT NULL,
                    cache_hit BOOLEAN NOT NULL,
                    fallback_used BOOLEAN NOT NULL,
                    fallback_from TEXT,
                    user_id TEXT,
                    session_id TEXT,
                    content_type TEXT,
                    business_unit TEXT,
                    error_type TEXT,
                    error_message TEXT
                )
            """)
            
            # System metrics table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    metric_type TEXT NOT NULL,
                    cpu_usage_percent REAL NOT NULL,
                    memory_usage_mb REAL NOT NULL,
                    disk_usage_percent REAL NOT NULL,
                    network_latency_ms REAL NOT NULL,
                    active_sessions INTEGER NOT NULL,
                    request_queue_size INTEGER NOT NULL,
                    cache_hit_rate REAL NOT NULL,
                    error_rate REAL NOT NULL,
                    summaries_generated_hour INTEGER NOT NULL,
                    unique_users_hour INTEGER NOT NULL,
                    avg_quality_score REAL NOT NULL,
                    total_cost_hour REAL NOT NULL
                )
            """)
            
            # Create indexes for performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_llm_timestamp ON llm_metrics(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_llm_model ON llm_metrics(model_name)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_system_timestamp ON system_metrics(timestamp)")
            
            conn.commit()
            
    def _start_background_tasks(self):
        """Start background tasks for metrics aggregation"""
        def background_worker():
            while True:
                try:
                    self._aggregate_metrics()
                    self._cleanup_old_metrics()
                    time.sleep(60)  # Run every minute
                except Exception as e:
                    logger.error(f"Background metrics task failed: {e}")
                    time.sleep(30)
                    
        thread = threading.Thread(target=background_worker, daemon=True)
        thread.start()
        
    def record_llm_metric(self, metric: LLMMetric):
        """Record an LLM operation metric"""
        with self.lock:
            # Add to buffer
            self.llm_metrics_buffer.append(metric)
            
            # Persist to database (async)
            self._persist_llm_metric(metric)
            
            # Update real-time stats
            self._update_realtime_stats(metric)
            
    def record_system_metric(self, metric: SystemMetric):
        """Record a system-wide metric"""
        with self.lock:
            # Add to buffer
            self.system_metrics_buffer.append(metric)
            
            # Persist to database (async)
            self._persist_system_metric(metric)
            
    def _persist_llm_metric(self, metric: LLMMetric):
        """Persist LLM metric to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO llm_metrics (
                        timestamp, model_name, model_key, operation_type,
                        latency_ms, tokens_input, tokens_output, cost_usd,
                        quality_score, validation_passed, cache_hit, fallback_used,
                        fallback_from, user_id, session_id, content_type,
                        business_unit, error_type, error_message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    metric.timestamp, metric.model_name, metric.model_key, metric.operation_type,
                    metric.latency_ms, metric.tokens_input, metric.tokens_output, metric.cost_usd,
                    metric.quality_score, metric.validation_passed, metric.cache_hit, metric.fallback_used,
                    metric.fallback_from, metric.user_id, metric.session_id, metric.content_type,
                    metric.business_unit, metric.error_type, metric.error_message
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to persist LLM metric: {e}")
            
    def _persist_system_metric(self, metric: SystemMetric):
        """Persist system metric to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    INSERT INTO system_metrics (
                        timestamp, metric_type, cpu_usage_percent, memory_usage_mb,
                        disk_usage_percent, network_latency_ms, active_sessions,
                        request_queue_size, cache_hit_rate, error_rate,
                        summaries_generated_hour, unique_users_hour,
                        avg_quality_score, total_cost_hour
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    metric.timestamp, metric.metric_type, metric.cpu_usage_percent,
                    metric.memory_usage_mb, metric.disk_usage_percent, metric.network_latency_ms,
                    metric.active_sessions, metric.request_queue_size, metric.cache_hit_rate,
                    metric.error_rate, metric.summaries_generated_hour, metric.unique_users_hour,
                    metric.avg_quality_score, metric.total_cost_hour
                ))
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to persist system metric: {e}")
            
    def _update_realtime_stats(self, metric: LLMMetric):
        """Update real-time statistics"""
        now = datetime.fromtimestamp(metric.timestamp)
        hour_key = now.replace(minute=0, second=0, microsecond=0)
        day_key = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Hourly stats
        if hour_key not in self.hourly_stats:
            self.hourly_stats[hour_key] = {
                'total_requests': 0,
                'total_cost': 0.0,
                'total_latency': 0.0,
                'quality_scores': [],
                'model_usage': defaultdict(int),
                'error_count': 0,
                'cache_hits': 0
            }
            
        stats = self.hourly_stats[hour_key]
        stats['total_requests'] += 1
        stats['total_cost'] += metric.cost_usd
        stats['total_latency'] += metric.latency_ms
        stats['quality_scores'].append(metric.quality_score)
        stats['model_usage'][metric.model_name] += 1
        
        if metric.error_type:
            stats['error_count'] += 1
        if metric.cache_hit:
            stats['cache_hits'] += 1
            
        # Daily stats (similar aggregation)
        if day_key not in self.daily_stats:
            self.daily_stats[day_key] = {
                'total_requests': 0,
                'total_cost': 0.0,
                'unique_models': set(),
                'avg_quality': 0.0
            }
            
        daily = self.daily_stats[day_key]
        daily['total_requests'] += 1
        daily['total_cost'] += metric.cost_usd
        daily['unique_models'].add(metric.model_name)
        
    def get_realtime_dashboard_data(self) -> Dict[str, Any]:
        """Get real-time dashboard data"""
        with self.lock:
            now = datetime.now()
            current_hour = now.replace(minute=0, second=0, microsecond=0)
            
            # Current hour stats
            current_stats = self.hourly_stats.get(current_hour, {
                'total_requests': 0,
                'total_cost': 0.0,
                'total_latency': 0.0,
                'quality_scores': [],
                'model_usage': defaultdict(int),
                'error_count': 0,
                'cache_hits': 0
            })
            
            # Calculate derived metrics
            avg_latency = (current_stats['total_latency'] / max(current_stats['total_requests'], 1))
            avg_quality = (sum(current_stats['quality_scores']) / max(len(current_stats['quality_scores']), 1))
            error_rate = (current_stats['error_count'] / max(current_stats['total_requests'], 1)) * 100
            cache_hit_rate = (current_stats['cache_hits'] / max(current_stats['total_requests'], 1)) * 100
            
            return {
                'timestamp': now.isoformat(),
                'current_hour': {
                    'requests': current_stats['total_requests'],
                    'cost_usd': round(current_stats['total_cost'], 4),
                    'avg_latency_ms': round(avg_latency, 2),
                    'avg_quality': round(avg_quality, 2),
                    'error_rate_percent': round(error_rate, 2),
                    'cache_hit_rate_percent': round(cache_hit_rate, 2),
                    'model_usage': dict(current_stats['model_usage'])
                },
                'last_24h': self._get_24h_summary(),
                'model_performance': self._get_model_performance_summary(),
                'quality_trends': self._get_quality_trends()
            }
            
    def _get_24h_summary(self) -> Dict[str, Any]:
        """Get 24-hour summary statistics"""
        now = datetime.now()
        start_time = now - timedelta(hours=24)
        
        total_requests = 0
        total_cost = 0.0
        all_quality_scores = []
        
        for hour_key, stats in self.hourly_stats.items():
            if hour_key >= start_time:
                total_requests += stats['total_requests']
                total_cost += stats['total_cost']
                all_quality_scores.extend(stats['quality_scores'])
                
        avg_quality = sum(all_quality_scores) / max(len(all_quality_scores), 1)
        
        return {
            'total_requests': total_requests,
            'total_cost_usd': round(total_cost, 4),
            'avg_quality': round(avg_quality, 2),
            'requests_per_hour': round(total_requests / 24, 1)
        }
        
    def _get_model_performance_summary(self) -> Dict[str, Any]:
        """Get model-specific performance summary"""
        model_stats = defaultdict(lambda: {
            'requests': 0,
            'total_cost': 0.0,
            'total_latency': 0.0,
            'quality_scores': [],
            'error_count': 0
        })
        
        # Aggregate from recent metrics
        for metric in list(self.llm_metrics_buffer)[-100:]:  # Last 100 operations
            stats = model_stats[metric.model_name]
            stats['requests'] += 1
            stats['total_cost'] += metric.cost_usd
            stats['total_latency'] += metric.latency_ms
            stats['quality_scores'].append(metric.quality_score)
            if metric.error_type:
                stats['error_count'] += 1
                
        # Calculate derived metrics
        result = {}
        for model, stats in model_stats.items():
            if stats['requests'] > 0:
                result[model] = {
                    'requests': stats['requests'],
                    'avg_cost_usd': round(stats['total_cost'] / stats['requests'], 6),
                    'avg_latency_ms': round(stats['total_latency'] / stats['requests'], 2),
                    'avg_quality': round(sum(stats['quality_scores']) / len(stats['quality_scores']), 2),
                    'error_rate_percent': round((stats['error_count'] / stats['requests']) * 100, 2)
                }
                
        return result
        
    def _get_quality_trends(self) -> List[Dict[str, Any]]:
        """Get quality trends over time"""
        trends = []
        recent_metrics = list(self.llm_metrics_buffer)[-50:]  # Last 50 operations
        
        # Group by 10-minute intervals
        intervals = defaultdict(list)
        for metric in recent_metrics:
            interval = int(metric.timestamp // 600) * 600  # 10-minute intervals
            intervals[interval].append(metric.quality_score)
            
        for interval, scores in sorted(intervals.items()):
            trends.append({
                'timestamp': interval,
                'avg_quality': round(sum(scores) / len(scores), 2),
                'sample_count': len(scores)
            })
            
        return trends
        
    def _aggregate_metrics(self):
        """Aggregate metrics for reporting"""
        # This would implement more sophisticated aggregations
        # for reporting and historical analysis
        pass
        
    def _cleanup_old_metrics(self):
        """Clean up old metrics to prevent database bloat"""
        cutoff_time = time.time() - (30 * 24 * 3600)  # 30 days
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM llm_metrics WHERE timestamp < ?", (cutoff_time,))
                conn.execute("DELETE FROM system_metrics WHERE timestamp < ?", (cutoff_time,))
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to cleanup old metrics: {e}")
            
    def export_metrics_report(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """Export comprehensive metrics report for given time range"""
        start_ts = start_time.timestamp()
        end_ts = end_time.timestamp()
        
        report = {
            'period': {
                'start': start_time.isoformat(),
                'end': end_time.isoformat(),
                'duration_hours': (end_ts - start_ts) / 3600
            },
            'summary': {},
            'model_breakdown': {},
            'quality_analysis': {},
            'cost_analysis': {},
            'performance_analysis': {}
        }
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                # Summary statistics
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_requests,
                        AVG(latency_ms) as avg_latency,
                        SUM(cost_usd) as total_cost,
                        AVG(quality_score) as avg_quality,
                        SUM(CASE WHEN cache_hit = 1 THEN 1 ELSE 0 END) as cache_hits,
                        SUM(CASE WHEN error_type IS NOT NULL THEN 1 ELSE 0 END) as errors
                    FROM llm_metrics 
                    WHERE timestamp BETWEEN ? AND ?
                """, (start_ts, end_ts))
                
                row = cursor.fetchone()
                if row and row[0] > 0:
                    report['summary'] = {
                        'total_requests': row[0],
                        'avg_latency_ms': round(row[1], 2),
                        'total_cost_usd': round(row[2], 4),
                        'avg_quality': round(row[3], 2),
                        'cache_hit_rate_percent': round((row[4] / row[0]) * 100, 2),
                        'error_rate_percent': round((row[5] / row[0]) * 100, 2)
                    }
                    
                # Model breakdown
                cursor = conn.execute("""
                    SELECT 
                        model_name,
                        COUNT(*) as requests,
                        AVG(latency_ms) as avg_latency,
                        SUM(cost_usd) as total_cost,
                        AVG(quality_score) as avg_quality
                    FROM llm_metrics 
                    WHERE timestamp BETWEEN ? AND ?
                    GROUP BY model_name
                    ORDER BY requests DESC
                """, (start_ts, end_ts))
                
                for row in cursor.fetchall():
                    report['model_breakdown'][row[0]] = {
                        'requests': row[1],
                        'avg_latency_ms': round(row[2], 2),
                        'total_cost_usd': round(row[3], 4),
                        'avg_quality': round(row[4], 2)
                    }
                    
        except Exception as e:
            logger.error(f"Failed to generate metrics report: {e}")
            
        return report

# Global metrics collector instance
_metrics_collector = None

def get_metrics_collector() -> MetricsCollector:
    """Get global metrics collector instance"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector

# Convenience functions for easy metric recording
def record_llm_operation(
    model_name: str,
    model_key: str,
    latency_ms: float,
    tokens_input: int,
    tokens_output: int,
    cost_usd: float,
    quality_score: float,
    validation_passed: bool,
    cache_hit: bool = False,
    fallback_used: bool = False,
    fallback_from: Optional[str] = None,
    error_type: Optional[str] = None,
    error_message: Optional[str] = None,
    user_id: Optional[str] = None,
    session_id: Optional[str] = None
):
    """Record an LLM operation metric (convenience function)"""
    metric = LLMMetric(
        timestamp=time.time(),
        model_name=model_name,
        model_key=model_key,
        operation_type='summary_generation',
        latency_ms=latency_ms,
        tokens_input=tokens_input,
        tokens_output=tokens_output,
        cost_usd=cost_usd,
        quality_score=quality_score,
        validation_passed=validation_passed,
        cache_hit=cache_hit,
        fallback_used=fallback_used,
        fallback_from=fallback_from,
        user_id=user_id,
        session_id=session_id,
        error_type=error_type,
        error_message=error_message
    )
    
    get_metrics_collector().record_llm_metric(metric)

def get_realtime_dashboard_data() -> Dict[str, Any]:
    """Get real-time dashboard data (convenience function)"""
    return get_metrics_collector().get_realtime_dashboard_data()
