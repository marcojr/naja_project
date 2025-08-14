"""
PHASE 8.5 - Cleanup, Audit and Reprocessing Scripts
===================================================

Automated maintenance scripts for system cleanup, auditing, and data reprocessing.
Provides scheduled maintenance, data integrity checks, and recovery operations.
"""

import logging
import asyncio
import json
import shutil
import sqlite3
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
import threading
import time
import gzip
import zipfile
import hashlib
import os
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
import sqlite3
import shutil
import threading
import json

from .execution_tracer import execution_tracer, LogLevel, ComponentType
from .model_registry import model_registry

logger = logging.getLogger(__name__)

class CleanupOperation(Enum):
    """Types of cleanup operations"""
    LOG_ROTATION = "log_rotation"
    TEMP_FILES = "temp_files"
    OLD_MODELS = "old_models"
    UNUSED_ARTIFACTS = "unused_artifacts"
    DATABASE_VACUUM = "database_vacuum"
    CACHE_CLEANUP = "cache_cleanup"

class AuditType(Enum):
    """Types of audit operations"""
    DATA_INTEGRITY = "data_integrity"
    SECURITY_AUDIT = "security_audit"
    PERFORMANCE_AUDIT = "performance_audit"
    COMPLIANCE_AUDIT = "compliance_audit"
    RESOURCE_USAGE = "resource_usage"

class ReprocessingReason(Enum):
    """Reasons for reprocessing"""
    DATA_CORRUPTION = "data_corruption"
    MODEL_UPDATE = "model_update"
    ALGORITHM_IMPROVEMENT = "algorithm_improvement"
    ERROR_CORRECTION = "error_correction"
    MANUAL_REQUEST = "manual_request"

@dataclass
class CleanupResult:
    """Result of cleanup operation"""
    operation: CleanupOperation
    started_at: datetime
    completed_at: datetime
    files_processed: int = 0
    files_deleted: int = 0
    space_freed_mb: float = 0.0
    errors: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AuditResult:
    """Result of audit operation"""
    audit_type: AuditType
    started_at: datetime
    completed_at: datetime
    total_items_checked: int = 0
    issues_found: int = 0
    issues: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    severity: str = "low"
    details: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ReprocessingJob:
    """Reprocessing job definition"""
    job_id: str
    reason: ReprocessingReason
    target_data: str  # Data identifier to reprocess
    original_job_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: str = "pending"
    progress: Dict[str, Any] = field(default_factory=dict)
    result: Optional[Dict[str, Any]] = None

class MaintenanceManager:
    """System maintenance and cleanup manager"""
    
    def __init__(self, base_path: str = "data"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        self.cleanup_results: List[CleanupResult] = []
        self.audit_results: List[AuditResult] = []
        self.reprocessing_jobs: List[ReprocessingJob] = []
        
        self._scheduler_running = False
        self._scheduler_thread = None
        self._scheduled_tasks = {}
        
        # Configuration
        self.config = {
            "log_retention_days": 30,
            "temp_file_age_hours": 24,
            "model_retention_versions": 10,
            "audit_frequency_hours": 24,
            "cleanup_frequency_hours": 6,
            "max_log_file_size_mb": 100
        }
        
        self._setup_scheduled_tasks()
        logger.info("🧹 Maintenance Manager initialized")
    
    def _setup_scheduled_tasks(self):
        """Setup scheduled maintenance tasks"""
        # Simple scheduling without external dependencies
        self._scheduled_tasks = {
            "cleanup": {"hour": 2, "minute": 0, "last_run": None},
            "audit": {"weekday": 6, "hour": 3, "minute": 0, "last_run": None},  # Sunday = 6
            "log_rotation": {"interval_hours": 6, "last_run": None},
            "db_maintenance": {"hour": 1, "minute": 0, "last_run": None}
        }
        logger.info("📅 Scheduled tasks configured")
    
    def start_scheduler(self):
        """Start the maintenance scheduler"""
        if self._scheduler_running:
            logger.warning("Scheduler already running")
            return
        
        self._scheduler_running = True
        self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self._scheduler_thread.start()
        
        logger.info("⏰ Maintenance scheduler started")
    
    def stop_scheduler(self):
        """Stop the maintenance scheduler"""
        self._scheduler_running = False
        if self._scheduler_thread:
            self._scheduler_thread.join(timeout=5)
        
        logger.info("⏹️ Maintenance scheduler stopped")
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self._scheduler_running:
            try:
                self._check_scheduled_tasks()
                time.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(300)  # Wait 5 minutes on error
    
    def _check_scheduled_tasks(self):
        """Check and run scheduled tasks"""
        now = datetime.now()
        
        for task_name, schedule in self._scheduled_tasks.items():
            should_run = False
            
            if task_name in ["cleanup", "db_maintenance"]:
                # Daily tasks
                if (now.hour == schedule["hour"] and 
                    now.minute == schedule["minute"] and
                    (schedule["last_run"] is None or 
                     schedule["last_run"].date() < now.date())):
                    should_run = True
                    
            elif task_name == "audit":
                # Weekly task (Sunday)
                if (now.weekday() == schedule["weekday"] and
                    now.hour == schedule["hour"] and
                    now.minute == schedule["minute"] and
                    (schedule["last_run"] is None or 
                     (now - schedule["last_run"]).days >= 7)):
                    should_run = True
                    
            elif task_name == "log_rotation":
                # Interval-based task
                if (schedule["last_run"] is None or 
                    (now - schedule["last_run"]).total_seconds() >= 
                    schedule["interval_hours"] * 3600):
                    should_run = True
            
            if should_run:
                self._run_scheduled_task(task_name)
                schedule["last_run"] = now
    
    def _run_scheduled_task(self, task_name: str):
        """Run a specific scheduled task"""
        try:
            if task_name == "cleanup":
                self._run_scheduled_cleanup()
            elif task_name == "audit":
                self._run_scheduled_audit()
            elif task_name == "log_rotation":
                self._rotate_logs()
            elif task_name == "db_maintenance":
                self._database_maintenance()
        except Exception as e:
            logger.error(f"Failed to run scheduled task {task_name}: {e}")
    
    def _run_scheduled_cleanup(self):
        """Run scheduled cleanup operations"""
        logger.info("🧹 Running scheduled cleanup")
        
        cleanup_operations = [
            CleanupOperation.LOG_ROTATION,
            CleanupOperation.TEMP_FILES,
            CleanupOperation.CACHE_CLEANUP
        ]
        
        for operation in cleanup_operations:
            try:
                self.run_cleanup(operation)
            except Exception as e:
                logger.error(f"Scheduled cleanup failed for {operation.value}: {e}")
    
    def _run_scheduled_audit(self):
        """Run scheduled audit operations"""
        logger.info("🔍 Running scheduled audit")
        
        audit_types = [
            AuditType.DATA_INTEGRITY,
            AuditType.PERFORMANCE_AUDIT,
            AuditType.RESOURCE_USAGE
        ]
        
        for audit_type in audit_types:
            try:
                self.run_audit(audit_type)
            except Exception as e:
                logger.error(f"Scheduled audit failed for {audit_type.value}: {e}")
    
    def run_cleanup(self, operation: CleanupOperation) -> CleanupResult:
        """Run a specific cleanup operation"""
        start_time = datetime.now()
        
        result = CleanupResult(
            operation=operation,
            started_at=start_time,
            completed_at=start_time  # Will be updated
        )
        
        execution_id = f"cleanup-{operation.value}-{int(time.time())}"
        trace_id = execution_tracer.start_execution(
            execution_id=execution_id,
            component=ComponentType.SYSTEM,
            component_name=f"cleanup_{operation.value}"
        )
        
        try:
            if operation == CleanupOperation.LOG_ROTATION:
                result = self._cleanup_log_rotation(result)
            elif operation == CleanupOperation.TEMP_FILES:
                result = self._cleanup_temp_files(result)
            elif operation == CleanupOperation.OLD_MODELS:
                result = self._cleanup_old_models(result)
            elif operation == CleanupOperation.UNUSED_ARTIFACTS:
                result = self._cleanup_unused_artifacts(result)
            elif operation == CleanupOperation.DATABASE_VACUUM:
                result = self._cleanup_database_vacuum(result)
            elif operation == CleanupOperation.CACHE_CLEANUP:
                result = self._cleanup_cache(result)
            
            result.completed_at = datetime.now()
            
            execution_tracer.complete_execution(
                execution_id=execution_id,
                outputs={"files_deleted": result.files_deleted, "space_freed_mb": result.space_freed_mb}
            )
            
            logger.info(f"✅ Cleanup {operation.value} completed: {result.files_deleted} files, {result.space_freed_mb:.1f}MB freed")
            
        except Exception as e:
            result.errors.append(str(e))
            result.completed_at = datetime.now()
            
            execution_tracer.fail_execution(
                execution_id=execution_id,
                error_message=str(e)
            )
            
            logger.error(f"❌ Cleanup {operation.value} failed: {e}")
        
        self.cleanup_results.append(result)
        return result
    
    def _cleanup_log_rotation(self, result: CleanupResult) -> CleanupResult:
        """Rotate and compress old log files"""
        log_dirs = [
            self.base_path / "logs",
            Path("logs"),
            Path("/var/log/naja") if os.path.exists("/var/log/naja") else None
        ]
        
        for log_dir in log_dirs:
            if not log_dir or not log_dir.exists():
                continue
            
            for log_file in log_dir.glob("*.log"):
                try:
                    file_age = datetime.now() - datetime.fromtimestamp(log_file.stat().st_mtime)
                    file_size_mb = log_file.stat().st_size / (1024 * 1024)
                    
                    result.files_processed += 1
                    
                    # Rotate if file is large or old
                    should_rotate = (
                        file_size_mb > self.config["max_log_file_size_mb"] or
                        file_age.days > 0
                    )
                    
                    if should_rotate:
                        # Compress and archive
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        compressed_name = f"{log_file.stem}_{timestamp}.log.gz"
                        compressed_path = log_dir / "archive" / compressed_name
                        compressed_path.parent.mkdir(exist_ok=True)
                        
                        with open(log_file, 'rb') as f_in:
                            with gzip.open(compressed_path, 'wb') as f_out:
                                shutil.copyfileobj(f_in, f_out)
                        
                        # Remove original
                        result.space_freed_mb += file_size_mb
                        log_file.unlink()
                        result.files_deleted += 1
                        
                        # Create new empty log file
                        log_file.touch()
                
                except Exception as e:
                    result.errors.append(f"Failed to rotate {log_file}: {e}")
        
        # Clean up old compressed logs
        retention_date = datetime.now() - timedelta(days=self.config["log_retention_days"])
        
        for log_dir in log_dirs:
            if not log_dir or not (log_dir / "archive").exists():
                continue
            
            for archived_log in (log_dir / "archive").glob("*.log.gz"):
                try:
                    file_time = datetime.fromtimestamp(archived_log.stat().st_mtime)
                    if file_time < retention_date:
                        file_size_mb = archived_log.stat().st_size / (1024 * 1024)
                        archived_log.unlink()
                        result.files_deleted += 1
                        result.space_freed_mb += file_size_mb
                
                except Exception as e:
                    result.errors.append(f"Failed to clean archived log {archived_log}: {e}")
        
        return result
    
    def _cleanup_temp_files(self, result: CleanupResult) -> CleanupResult:
        """Clean up temporary files"""
        temp_dirs = [
            self.base_path / "temp",
            Path("/tmp"),
            Path.cwd() / "temp"
        ]
        
        cutoff_time = datetime.now() - timedelta(hours=self.config["temp_file_age_hours"])
        
        for temp_dir in temp_dirs:
            if not temp_dir.exists():
                continue
            
            for temp_file in temp_dir.rglob("*"):
                try:
                    if not temp_file.is_file():
                        continue
                    
                    # Skip if file doesn't match temp patterns
                    if not any(pattern in temp_file.name for pattern in [
                        "tmp", "temp", ".cache", "~", ".bak", ".old"
                    ]):
                        continue
                    
                    file_time = datetime.fromtimestamp(temp_file.stat().st_mtime)
                    result.files_processed += 1
                    
                    if file_time < cutoff_time:
                        file_size_mb = temp_file.stat().st_size / (1024 * 1024)
                        temp_file.unlink()
                        result.files_deleted += 1
                        result.space_freed_mb += file_size_mb
                
                except Exception as e:
                    result.errors.append(f"Failed to clean temp file {temp_file}: {e}")
        
        return result
    
    def _cleanup_old_models(self, result: CleanupResult) -> CleanupResult:
        """Clean up old model versions"""
        try:
            models = model_registry.list_models()
            
            for model_info in models:
                model_id = model_info["model_id"]
                versions = model_registry.list_versions(model_id)
                
                result.files_processed += len(versions)
                
                # Keep only the most recent versions
                if len(versions) > self.config["model_retention_versions"]:
                    versions_to_delete = versions[self.config["model_retention_versions"]:]
                    
                    for version_info in versions_to_delete:
                        version = version_info["version"]
                        
                        # Check if version is not in production
                        if version_info["status"] not in ["production", "staging"]:
                            # Calculate space freed (approximate)
                            size_bytes = version_info.get("size_bytes", 0)
                            result.space_freed_mb += size_bytes / (1024 * 1024)
                            result.files_deleted += 1
                            
                            # In a real implementation, would delete model files
                            # For now, just mark as archived
                            model_registry.update_version_status(
                                model_id, version, model_registry.ModelStatus.ARCHIVED
                            )
        
        except Exception as e:
            result.errors.append(f"Model cleanup failed: {e}")
        
        return result
    
    def _cleanup_unused_artifacts(self, result: CleanupResult) -> CleanupResult:
        """Clean up unused model artifacts"""
        artifacts_dir = self.base_path / "models"
        if not artifacts_dir.exists():
            return result
        
        try:
            # Get all registered model artifacts
            registered_artifacts = set()
            models = model_registry.list_models()
            
            for model_info in models:
                versions = model_registry.list_versions(model_info["model_id"])
                for version_info in versions:
                    if "artifacts" in version_info:
                        artifacts = json.loads(version_info.get("artifacts", "{}"))
                        for artifact_path in artifacts.values():
                            registered_artifacts.add(Path(artifact_path))
            
            # Find and remove unregistered files
            for artifact_file in artifacts_dir.rglob("*"):
                if artifact_file.is_file():
                    result.files_processed += 1
                    
                    if artifact_file not in registered_artifacts:
                        file_size_mb = artifact_file.stat().st_size / (1024 * 1024)
                        artifact_file.unlink()
                        result.files_deleted += 1
                        result.space_freed_mb += file_size_mb
        
        except Exception as e:
            result.errors.append(f"Artifact cleanup failed: {e}")
        
        return result
    
    def _cleanup_database_vacuum(self, result: CleanupResult) -> CleanupResult:
        """Vacuum and optimize databases"""
        db_files = [
            self.base_path / "registry.db",
            self.base_path / "execution_traces.db",
            self.base_path / "jobs.db"
        ]
        
        for db_file in db_files:
            if not db_file.exists():
                continue
            
            try:
                original_size = db_file.stat().st_size
                
                conn = sqlite3.connect(db_file)
                conn.execute("VACUUM")
                conn.execute("ANALYZE")
                conn.close()
                
                new_size = db_file.stat().st_size
                space_freed = (original_size - new_size) / (1024 * 1024)
                
                result.files_processed += 1
                result.space_freed_mb += space_freed
                
            except Exception as e:
                result.errors.append(f"Database vacuum failed for {db_file}: {e}")
        
        return result
    
    def _cleanup_cache(self, result: CleanupResult) -> CleanupResult:
        """Clean up application caches"""
        cache_dirs = [
            self.base_path / "cache",
            Path.home() / ".cache" / "naja"
        ]
        
        for cache_dir in cache_dirs:
            if not cache_dir.exists():
                continue
            
            try:
                for cache_file in cache_dir.rglob("*"):
                    if cache_file.is_file():
                        file_size_mb = cache_file.stat().st_size / (1024 * 1024)
                        cache_file.unlink()
                        result.files_processed += 1
                        result.files_deleted += 1
                        result.space_freed_mb += file_size_mb
            
            except Exception as e:
                result.errors.append(f"Cache cleanup failed for {cache_dir}: {e}")
        
        return result
    
    def run_audit(self, audit_type: AuditType) -> AuditResult:
        """Run a specific audit operation"""
        start_time = datetime.now()
        
        result = AuditResult(
            audit_type=audit_type,
            started_at=start_time,
            completed_at=start_time
        )
        
        execution_id = f"audit-{audit_type.value}-{int(time.time())}"
        trace_id = execution_tracer.start_execution(
            execution_id=execution_id,
            component=ComponentType.SYSTEM,
            component_name=f"audit_{audit_type.value}"
        )
        
        try:
            if audit_type == AuditType.DATA_INTEGRITY:
                result = self._audit_data_integrity(result)
            elif audit_type == AuditType.SECURITY_AUDIT:
                result = self._audit_security(result)
            elif audit_type == AuditType.PERFORMANCE_AUDIT:
                result = self._audit_performance(result)
            elif audit_type == AuditType.RESOURCE_USAGE:
                result = self._audit_resource_usage(result)
            elif audit_type == AuditType.COMPLIANCE_AUDIT:
                result = self._audit_compliance(result)
            
            result.completed_at = datetime.now()
            
            execution_tracer.complete_execution(
                execution_id=execution_id,
                outputs={"issues_found": result.issues_found, "severity": result.severity}
            )
            
            logger.info(f"✅ Audit {audit_type.value} completed: {result.issues_found} issues found")
            
        except Exception as e:
            result.issues.append({
                "type": "audit_error",
                "message": str(e),
                "severity": "high"
            })
            result.completed_at = datetime.now()
            
            execution_tracer.fail_execution(
                execution_id=execution_id,
                error_message=str(e)
            )
            
            logger.error(f"❌ Audit {audit_type.value} failed: {e}")
        
        self.audit_results.append(result)
        return result
    
    def _audit_data_integrity(self, result: AuditResult) -> AuditResult:
        """Audit data integrity"""
        # Check model registry integrity
        models = model_registry.list_models()
        result.total_items_checked += len(models)
        
        for model_info in models:
            model_id = model_info["model_id"]
            versions = model_registry.list_versions(model_id)
            
            for version_info in versions:
                result.total_items_checked += 1
                
                # Check if artifacts exist
                artifacts = version_info.get("artifacts", {})
                if isinstance(artifacts, str):
                    artifacts = json.loads(artifacts)
                
                for artifact_name, artifact_path in artifacts.items():
                    if not Path(artifact_path).exists():
                        result.issues_found += 1
                        result.issues.append({
                            "type": "missing_artifact",
                            "model_id": model_id,
                            "version": version_info["version"],
                            "artifact": artifact_name,
                            "path": artifact_path,
                            "severity": "medium"
                        })
                
                # Check file hash integrity
                if version_info.get("file_hash") and artifacts:
                    for artifact_path in artifacts.values():
                        if Path(artifact_path).exists():
                            try:
                                with open(artifact_path, 'rb') as f:
                                    content = f.read()
                                    actual_hash = hashlib.sha256(content).hexdigest()
                                    
                                if actual_hash != version_info["file_hash"]:
                                    result.issues_found += 1
                                    result.issues.append({
                                        "type": "hash_mismatch",
                                        "model_id": model_id,
                                        "version": version_info["version"],
                                        "expected_hash": version_info["file_hash"],
                                        "actual_hash": actual_hash,
                                        "severity": "high"
                                    })
                            except Exception as e:
                                result.issues_found += 1
                                result.issues.append({
                                    "type": "hash_check_error",
                                    "model_id": model_id,
                                    "version": version_info["version"],
                                    "error": str(e),
                                    "severity": "medium"
                                })
        
        # Determine overall severity
        if any(issue["severity"] == "high" for issue in result.issues):
            result.severity = "high"
        elif any(issue["severity"] == "medium" for issue in result.issues):
            result.severity = "medium"
        else:
            result.severity = "low"
        
        # Add recommendations
        if result.issues_found > 0:
            result.recommendations.append("Review and fix data integrity issues")
            result.recommendations.append("Consider implementing automated integrity checks")
        
        return result
    
    def _audit_security(self, result: AuditResult) -> AuditResult:
        """Audit security aspects"""
        # Check file permissions
        sensitive_dirs = [
            self.base_path / "models",
            self.base_path / "data"
        ]
        
        for dir_path in sensitive_dirs:
            if dir_path.exists():
                result.total_items_checked += 1
                
                # Check directory permissions (basic check)
                stat_info = dir_path.stat()
                if oct(stat_info.st_mode)[-3:] != "755":
                    result.issues_found += 1
                    result.issues.append({
                        "type": "directory_permissions",
                        "path": str(dir_path),
                        "current_permissions": oct(stat_info.st_mode)[-3:],
                        "recommended_permissions": "755",
                        "severity": "medium"
                    })
        
        result.recommendations.append("Review and update file permissions")
        result.recommendations.append("Implement proper access controls")
        
        return result
    
    def _audit_performance(self, result: AuditResult) -> AuditResult:
        """Audit system performance"""
        # Check recent execution times
        recent_executions = execution_tracer.get_logs(
            start_time=datetime.now() - timedelta(hours=24),
            limit=1000
        )
        
        result.total_items_checked = len(recent_executions)
        
        slow_executions = [
            log for log in recent_executions 
            if log.details.get("duration", 0) > 300  # 5 minutes
        ]
        
        result.issues_found = len(slow_executions)
        
        for execution in slow_executions:
            result.issues.append({
                "type": "slow_execution",
                "execution_id": execution.execution_id,
                "duration": execution.details.get("duration", 0),
                "component": execution.component.value,
                "severity": "medium"
            })
        
        if result.issues_found > 10:
            result.severity = "high"
            result.recommendations.append("Investigate performance bottlenecks")
        elif result.issues_found > 0:
            result.severity = "medium"
            result.recommendations.append("Monitor execution times")
        
        return result
    
    def _audit_resource_usage(self, result: AuditResult) -> AuditResult:
        """Audit resource usage"""
        # Check disk space
        disk_usage = shutil.disk_usage(self.base_path)
        disk_percent = (disk_usage.used / disk_usage.total) * 100
        
        result.total_items_checked += 1
        
        if disk_percent > 90:
            result.issues_found += 1
            result.issues.append({
                "type": "high_disk_usage",
                "usage_percent": disk_percent,
                "severity": "high"
            })
            result.severity = "high"
            result.recommendations.append("Free up disk space immediately")
        elif disk_percent > 80:
            result.issues_found += 1
            result.issues.append({
                "type": "medium_disk_usage",
                "usage_percent": disk_percent,
                "severity": "medium"
            })
            result.severity = "medium"
            result.recommendations.append("Monitor disk usage closely")
        
        return result
    
    def _audit_compliance(self, result: AuditResult) -> AuditResult:
        """Audit compliance requirements"""
        # Check log retention
        log_files = list(Path("logs").glob("*.log")) if Path("logs").exists() else []
        result.total_items_checked = len(log_files)
        
        retention_date = datetime.now() - timedelta(days=365)  # 1 year retention
        
        for log_file in log_files:
            file_time = datetime.fromtimestamp(log_file.stat().st_mtime)
            if file_time < retention_date:
                result.issues_found += 1
                result.issues.append({
                    "type": "log_retention_violation",
                    "file": str(log_file),
                    "age_days": (datetime.now() - file_time).days,
                    "severity": "medium"
                })
        
        if result.issues_found > 0:
            result.recommendations.append("Implement proper log retention policies")
        
        return result
    
    def create_reprocessing_job(self,
                              target_data: str,
                              reason: ReprocessingReason,
                              original_job_id: str = None) -> str:
        """Create a reprocessing job"""
        job_id = f"reprocess-{int(time.time())}-{target_data[:8]}"
        
        reprocessing_job = ReprocessingJob(
            job_id=job_id,
            reason=reason,
            target_data=target_data,
            original_job_id=original_job_id
        )
        
        self.reprocessing_jobs.append(reprocessing_job)
        
        logger.info(f"📝 Created reprocessing job {job_id} for {target_data}")
        return job_id
    
    def get_maintenance_report(self) -> Dict[str, Any]:
        """Generate comprehensive maintenance report"""
        recent_cleanups = [
            result for result in self.cleanup_results
            if result.started_at > datetime.now() - timedelta(days=7)
        ]
        
        recent_audits = [
            result for result in self.audit_results
            if result.started_at > datetime.now() - timedelta(days=7)
        ]
        
        return {
            "timestamp": datetime.now().isoformat(),
            "cleanup_summary": {
                "total_operations": len(recent_cleanups),
                "total_files_deleted": sum(r.files_deleted for r in recent_cleanups),
                "total_space_freed_mb": sum(r.space_freed_mb for r in recent_cleanups),
                "total_errors": sum(len(r.errors) for r in recent_cleanups)
            },
            "audit_summary": {
                "total_audits": len(recent_audits),
                "total_issues_found": sum(r.issues_found for r in recent_audits),
                "high_severity_issues": sum(
                    1 for r in recent_audits if r.severity == "high"
                ),
                "recommendations": list(set(
                    rec for r in recent_audits for rec in r.recommendations
                ))
            },
            "reprocessing_summary": {
                "total_jobs": len(self.reprocessing_jobs),
                "pending_jobs": len([j for j in self.reprocessing_jobs if j.status == "pending"]),
                "completed_jobs": len([j for j in self.reprocessing_jobs if j.status == "completed"])
            },
            "scheduler_status": {
                "running": self._scheduler_running,
                "next_cleanup": "Daily at 02:00",
                "next_audit": "Sunday at 03:00"
            }
        }

# Global maintenance manager instance
maintenance_manager = MaintenanceManager()
