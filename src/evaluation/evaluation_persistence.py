"""
PHASE 6.5 - Result Persistence for Reuse and Analysis
Persistence system for storing and reusing evaluation results
"""

import logging
import json
import sqlite3
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from pathlib import Path
import threading
from contextlib import contextmanager

from .business_criteria import ComprehensiveEvaluation, EvaluationResult
from .model_comparison import ComparisonResult, ModelPerformanceMetrics

logger = logging.getLogger(__name__)

class EvaluationPersistenceStore:
    """Persistence system for evaluations and comparisons"""
    
    def __init__(self, db_path: str = "data/evaluations.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._initialize_database()
        logger.info(f"✅ Evaluation persistence store initialized: {self.db_path}")
    
    def _initialize_database(self):
        """Inicializa o banco de dados com as tabelas necessárias"""
        with self._get_connection() as conn:
            # Evaluations table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    summary_id TEXT NOT NULL,
                    model_name TEXT,
                    timestamp TEXT NOT NULL,
                    overall_score REAL NOT NULL,
                    percentage REAL NOT NULL,
                    grade TEXT NOT NULL,
                    business_readiness BOOLEAN NOT NULL,
                    strengths TEXT,  -- JSON array
                    weaknesses TEXT,  -- JSON array
                    recommendations TEXT,  -- JSON array
                    individual_results TEXT,  -- JSON array
                    created_at TEXT NOT NULL,
                    UNIQUE(summary_id, timestamp)
                )
            """)
            
            # Model comparison table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS model_comparisons (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    comparison_id TEXT UNIQUE NOT NULL,
                    timestamp TEXT NOT NULL,
                    models_compared TEXT NOT NULL,  -- JSON array
                    winner TEXT NOT NULL,
                    winner_score REAL NOT NULL,
                    detailed_metrics TEXT,  -- JSON object
                    recommendations TEXT,  -- JSON array
                    rankings TEXT,  -- JSON object
                    created_at TEXT NOT NULL
                )
            """)
            
            # Aggregated metrics table by model
            conn.execute("""
                CREATE TABLE IF NOT EXISTS model_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_name TEXT NOT NULL,
                    date TEXT NOT NULL,
                    avg_score REAL NOT NULL,
                    total_evaluations INTEGER NOT NULL,
                    business_readiness_rate REAL NOT NULL,
                    success_rate REAL NOT NULL,
                    avg_generation_time REAL,
                    avg_cost REAL,
                    strengths TEXT,  -- JSON array
                    weaknesses TEXT,  -- JSON array
                    updated_at TEXT NOT NULL,
                    UNIQUE(model_name, date)
                )
            """)
            
            # Performance indexes
            conn.execute("CREATE INDEX IF NOT EXISTS idx_evaluations_model ON evaluations(model_name)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_evaluations_timestamp ON evaluations(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_evaluations_score ON evaluations(overall_score)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_model_metrics_name ON model_metrics(model_name)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_model_metrics_date ON model_metrics(date)")
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            conn.row_factory = sqlite3.Row  # Permite acesso por nome de coluna
            try:
                yield conn
            finally:
                conn.close()
    
    def save_evaluation(self, evaluation: ComprehensiveEvaluation, model_name: str = None):
        """Save an evaluation to the database"""
        try:
            with self._get_connection() as conn:
                # Convert lists and objects to JSON
                individual_results_json = json.dumps([
                    {
                        "criterion_name": result.criterion_name,
                        "score": result.score,
                        "max_possible": result.max_possible,
                        "percentage": result.percentage,
                        "details": result.details,
                        "suggestions": result.suggestions,
                        "found_keywords": result.found_keywords,
                        "matched_patterns": result.matched_patterns
                    }
                    for result in evaluation.individual_results
                ])
                
                conn.execute("""
                    INSERT OR REPLACE INTO evaluations (
                        summary_id, model_name, timestamp, overall_score, percentage, 
                        grade, business_readiness, strengths, weaknesses, 
                        recommendations, individual_results, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    evaluation.summary_id,
                    model_name,
                    evaluation.timestamp.isoformat(),
                    evaluation.overall_score,
                    evaluation.percentage,
                    evaluation.grade,
                    evaluation.business_readiness,
                    json.dumps(evaluation.strengths),
                    json.dumps(evaluation.weaknesses),
                    json.dumps(evaluation.recommendations),
                    individual_results_json,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                
                # Update aggregated metrics if model specified
                if model_name:
                    self._update_model_metrics(conn, model_name)
                
                logger.info(f"💾 Saved evaluation for {evaluation.summary_id}")
                
        except Exception as e:
            logger.error(f"❌ Failed to save evaluation: {e}")
            raise
    
    def save_comparison(self, comparison: ComparisonResult):
        """Save a model comparison to the database"""
        try:
            with self._get_connection() as conn:
                # Convert complex objects to JSON
                detailed_metrics_json = json.dumps({
                    model_name: {
                        "model_name": metrics.model_name,
                        "avg_score": metrics.avg_score,
                        "avg_generation_time": metrics.avg_generation_time,
                        "avg_cost": metrics.avg_cost,
                        "total_evaluations": metrics.total_evaluations,
                        "success_rate": metrics.success_rate,
                        "business_readiness_rate": metrics.business_readiness_rate,
                        "strengths": metrics.strengths,
                        "weaknesses": metrics.weaknesses,
                        "typical_use_cases": metrics.typical_use_cases
                    }
                    for model_name, metrics in comparison.detailed_metrics.items()
                })
                
                rankings_json = json.dumps({
                    "quality": comparison.quality_ranking,
                    "speed": comparison.speed_ranking,
                    "cost_efficiency": comparison.cost_efficiency_ranking
                })
                
                conn.execute("""
                    INSERT OR REPLACE INTO model_comparisons (
                        comparison_id, timestamp, models_compared, winner, 
                        winner_score, detailed_metrics, recommendations, 
                        rankings, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    comparison.comparison_id,
                    comparison.timestamp.isoformat(),
                    json.dumps(comparison.models_compared),
                    comparison.winner,
                    comparison.winner_score,
                    detailed_metrics_json,
                    json.dumps(comparison.recommendations),
                    rankings_json,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                logger.info(f"💾 Saved comparison {comparison.comparison_id}")
                
        except Exception as e:
            logger.error(f"❌ Failed to save comparison: {e}")
            raise
    
    def get_evaluation(self, summary_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific evaluation"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT * FROM evaluations 
                    WHERE summary_id = ? 
                    ORDER BY timestamp DESC 
                    LIMIT 1
                """, (summary_id,))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                return {
                    "summary_id": row["summary_id"],
                    "model_name": row["model_name"],
                    "timestamp": row["timestamp"],
                    "overall_score": row["overall_score"],
                    "percentage": row["percentage"],
                    "grade": row["grade"],
                    "business_readiness": bool(row["business_readiness"]),
                    "strengths": json.loads(row["strengths"]),
                    "weaknesses": json.loads(row["weaknesses"]),
                    "recommendations": json.loads(row["recommendations"]),
                    "individual_results": json.loads(row["individual_results"])
                }
                
        except Exception as e:
            logger.error(f"❌ Failed to get evaluation {summary_id}: {e}")
            return None
    
    def get_model_evaluations(self, model_name: str, days_back: int = 30) -> List[Dict[str, Any]]:
        """Retrieve evaluations for a specific model"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT * FROM evaluations 
                    WHERE model_name = ? AND timestamp >= ?
                    ORDER BY timestamp DESC
                """, (model_name, cutoff_date))
                
                evaluations = []
                for row in cursor.fetchall():
                    evaluations.append({
                        "summary_id": row["summary_id"],
                        "timestamp": row["timestamp"],
                        "overall_score": row["overall_score"],
                        "percentage": row["percentage"],
                        "grade": row["grade"],
                        "business_readiness": bool(row["business_readiness"])
                    })
                
                return evaluations
                
        except Exception as e:
            logger.error(f"❌ Failed to get evaluations for {model_name}: {e}")
            return []
    
    def get_comparison(self, comparison_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific comparison"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT * FROM model_comparisons 
                    WHERE comparison_id = ?
                """, (comparison_id,))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                return {
                    "comparison_id": row["comparison_id"],
                    "timestamp": row["timestamp"],
                    "models_compared": json.loads(row["models_compared"]),
                    "winner": row["winner"],
                    "winner_score": row["winner_score"],
                    "detailed_metrics": json.loads(row["detailed_metrics"]),
                    "recommendations": json.loads(row["recommendations"]),
                    "rankings": json.loads(row["rankings"])
                }
                
        except Exception as e:
            logger.error(f"❌ Failed to get comparison {comparison_id}: {e}")
            return None
    
    def get_model_statistics(self, model_name: str, days_back: int = 30) -> Optional[Dict[str, Any]]:
        """Get aggregated statistics for a model"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_back)).date().isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT * FROM model_metrics 
                    WHERE model_name = ? AND date >= ?
                    ORDER BY date DESC
                    LIMIT 1
                """, (model_name, cutoff_date))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                return {
                    "model_name": row["model_name"],
                    "date": row["date"],
                    "avg_score": row["avg_score"],
                    "total_evaluations": row["total_evaluations"],
                    "business_readiness_rate": row["business_readiness_rate"],
                    "success_rate": row["success_rate"],
                    "avg_generation_time": row["avg_generation_time"],
                    "avg_cost": row["avg_cost"],
                    "strengths": json.loads(row["strengths"]) if row["strengths"] else [],
                    "weaknesses": json.loads(row["weaknesses"]) if row["weaknesses"] else []
                }
                
        except Exception as e:
            logger.error(f"❌ Failed to get statistics for {model_name}: {e}")
            return None
    
    def _update_model_metrics(self, conn, model_name: str):
        """Update aggregated metrics for a model"""
        try:
            today = datetime.now().date().isoformat()
            cutoff_date = (datetime.now() - timedelta(days=1)).isoformat()
            
            # Calculate daily metrics
            cursor = conn.execute("""
                SELECT 
                    AVG(overall_score) as avg_score,
                    COUNT(*) as total_evaluations,
                    AVG(CASE WHEN business_readiness THEN 100.0 ELSE 0.0 END) as business_readiness_rate,
                    100.0 as success_rate  -- Assumindo 100% de sucesso se chegou até aqui
                FROM evaluations 
                WHERE model_name = ? AND timestamp >= ?
            """, (model_name, cutoff_date))
            
            row = cursor.fetchone()
            if row and row["total_evaluations"] > 0:
                conn.execute("""
                    INSERT OR REPLACE INTO model_metrics (
                        model_name, date, avg_score, total_evaluations, 
                        business_readiness_rate, success_rate, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    model_name,
                    today,
                    row["avg_score"],
                    row["total_evaluations"],
                    row["business_readiness_rate"],
                    row["success_rate"],
                    datetime.now().isoformat()
                ))
                
        except Exception as e:
            logger.warning(f"⚠️ Failed to update metrics for {model_name}: {e}")
    
    def search_evaluations(self, filters: Dict[str, Any] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """Search evaluations with filters"""
        try:
            where_clauses = []
            params = []
            
            if filters:
                if "model_name" in filters:
                    where_clauses.append("model_name = ?")
                    params.append(filters["model_name"])
                
                if "min_score" in filters:
                    where_clauses.append("overall_score >= ?")
                    params.append(filters["min_score"])
                
                if "grade" in filters:
                    where_clauses.append("grade = ?")
                    params.append(filters["grade"])
                
                if "business_ready" in filters:
                    where_clauses.append("business_readiness = ?")
                    params.append(filters["business_ready"])
                
                if "days_back" in filters:
                    cutoff_date = (datetime.now() - timedelta(days=filters["days_back"])).isoformat()
                    where_clauses.append("timestamp >= ?")
                    params.append(cutoff_date)
            
            where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"
            
            with self._get_connection() as conn:
                cursor = conn.execute(f"""
                    SELECT summary_id, model_name, timestamp, overall_score, 
                           percentage, grade, business_readiness
                    FROM evaluations 
                    WHERE {where_clause}
                    ORDER BY timestamp DESC 
                    LIMIT ?
                """, params + [limit])
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"❌ Failed to search evaluations: {e}")
            return []
    
    def get_top_summaries(self, limit: int = 10, days_back: int = 30) -> List[Dict[str, Any]]:
        """Get the best summaries based on score"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()
            
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT summary_id, model_name, timestamp, overall_score, 
                           percentage, grade, business_readiness
                    FROM evaluations 
                    WHERE timestamp >= ?
                    ORDER BY overall_score DESC, percentage DESC
                    LIMIT ?
                """, (cutoff_date, limit))
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            logger.error(f"❌ Failed to get top summaries: {e}")
            return []
    
    def count_evaluations(self) -> int:
        """Count total stored evaluations"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) as count FROM evaluations")
                return cursor.fetchone()["count"]
        except Exception as e:
            logger.error(f"❌ Failed to count evaluations: {e}")
            return 0
    
    def cleanup_old_data(self, days_to_keep: int = 90):
        """Remove old data to keep database optimized"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).isoformat()
            
            with self._get_connection() as conn:
                # Remove old evaluations
                cursor = conn.execute("DELETE FROM evaluations WHERE timestamp < ?", (cutoff_date,))
                evaluations_deleted = cursor.rowcount
                
                # Remove old comparisons
                cursor = conn.execute("DELETE FROM model_comparisons WHERE timestamp < ?", (cutoff_date,))
                comparisons_deleted = cursor.rowcount
                
                # Remove old metrics
                cutoff_date_metrics = (datetime.now() - timedelta(days=days_to_keep)).date().isoformat()
                cursor = conn.execute("DELETE FROM model_metrics WHERE date < ?", (cutoff_date_metrics,))
                metrics_deleted = cursor.rowcount
                
                conn.commit()
                
                logger.info(f"🧹 Cleanup complete: {evaluations_deleted} evaluations, {comparisons_deleted} comparisons, {metrics_deleted} metrics deleted")
                
        except Exception as e:
            logger.error(f"❌ Failed to cleanup old data: {e}")
    
    def health_check(self) -> bool:
        """Check if persistence system is working"""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM evaluations")
                cursor.fetchone()
                return True
        except Exception as e:
            logger.error(f"❌ Persistence health check failed: {e}")
            return False
    
    def export_data(self, output_path: str, days_back: int = 30) -> bool:
        """Export data to JSON file"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()
            
            export_data = {
                "export_timestamp": datetime.now().isoformat(),
                "days_back": days_back,
                "evaluations": [],
                "comparisons": []
            }
            
            with self._get_connection() as conn:
                # Export evaluations
                cursor = conn.execute("""
                    SELECT * FROM evaluations WHERE timestamp >= ?
                """, (cutoff_date,))
                
                for row in cursor.fetchall():
                    export_data["evaluations"].append(dict(row))
                
                # Export comparisons
                cursor = conn.execute("""
                    SELECT * FROM model_comparisons WHERE timestamp >= ?
                """, (cutoff_date,))
                
                for row in cursor.fetchall():
                    export_data["comparisons"].append(dict(row))
            
            # Save file
            with open(output_path, 'w') as f:
                json.dump(export_data, f, indent=2, default=str)
            
            logger.info(f"📤 Data exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to export data: {e}")
            return False

# Instância global
evaluation_store = EvaluationPersistenceStore()
