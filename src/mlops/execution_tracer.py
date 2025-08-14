"""
PHASE 8.3 - Logging and Flyte Execution Traceability
====================================================

Comprehensive logging and traceability system for Flyte workflows and model executions.
Provides detailed execution tracking, performance monitoring, and audit trails.
"""

import logging
import json
import sqlite3
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
import threading
from contextlib import contextmanager
import uuid
import traceback
import sys
import os

logger = logging.getLogger(__name__)

class LogLevel(Enum):
    """Log severity levels"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class ExecutionStatus(Enum):
    """Execution status tracking"""
    STARTED = "started"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"

class ComponentType(Enum):
    """Component types for traceability"""
    FLYTE_WORKFLOW = "flyte_workflow"
    FLYTE_TASK = "flyte_task"
    MODEL_TRAINING = "model_training"
    MODEL_INFERENCE = "model_inference"
    DATA_PROCESSING = "data_processing"
    API_ENDPOINT = "api_endpoint"
    DEPLOYMENT = "deployment"
    SYSTEM = "system"

@dataclass
class LogEntry:
    """Individual log entry"""
    log_id: str
    timestamp: datetime
    level: LogLevel
    component: ComponentType
    component_id: str
    execution_id: Optional[str]
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    stack_trace: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None

@dataclass
class ExecutionTrace:
    """Execution trace for workflows and operations"""
    trace_id: str
    execution_id: str
    component: ComponentType
    component_name: str
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    parent_execution_id: Optional[str] = None
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)
    error_message: Optional[str] = None
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class FlyteworkflowExecution:
    """Flyte-specific workflow execution tracking"""
    workflow_id: str
    execution_name: str
    workflow_version: str
    domain: str
    project: str
    status: ExecutionStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    node_executions: List[str] = field(default_factory=list)
    task_executions: List[str] = field(default_factory=list)
    input_uri: Optional[str] = None
    output_uri: Optional[str] = None
    error_details: Optional[Dict[str, Any]] = None

class ExecutionTracer:
    """Centralized execution tracing and logging system"""
    
    def __init__(self, db_path: str = "data/execution_traces.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self._lock = threading.Lock()
        self._active_executions: Dict[str, ExecutionTrace] = {}
        self._initialize_database()
        
        # Setup custom logger
        self._setup_tracer_logger()
        
        logger.info("🔍 Execution Tracer initialized")
    
    def _initialize_database(self):
        """Initialize tracing database"""
        with self._get_connection() as conn:
            # Log entries table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS log_entries (
                    log_id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL,
                    component TEXT NOT NULL,
                    component_id TEXT NOT NULL,
                    execution_id TEXT,
                    message TEXT NOT NULL,
                    details TEXT DEFAULT '{}',
                    stack_trace TEXT,
                    user_id TEXT,
                    session_id TEXT
                )
            """)
            
            # Execution traces table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS execution_traces (
                    trace_id TEXT PRIMARY KEY,
                    execution_id TEXT NOT NULL,
                    component TEXT NOT NULL,
                    component_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    duration_seconds REAL,
                    parent_execution_id TEXT,
                    inputs TEXT DEFAULT '{}',
                    outputs TEXT DEFAULT '{}',
                    metrics TEXT DEFAULT '{}',
                    error_message TEXT,
                    retry_count INTEGER DEFAULT 0,
                    metadata TEXT DEFAULT '{}'
                )
            """)
            
            # Flyte workflow executions table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS flyte_executions (
                    workflow_id TEXT PRIMARY KEY,
                    execution_name TEXT NOT NULL,
                    workflow_version TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    project TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    node_executions TEXT DEFAULT '[]',
                    task_executions TEXT DEFAULT '[]',
                    input_uri TEXT,
                    output_uri TEXT,
                    error_details TEXT DEFAULT '{}'
                )
            """)
            
            # Create indexes for performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON log_entries(timestamp)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_component ON log_entries(component)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_execution ON log_entries(execution_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_execution ON execution_traces(execution_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_component ON execution_traces(component)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_traces_status ON execution_traces(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_flyte_status ON flyte_executions(status)")
            
            conn.commit()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _setup_tracer_logger(self):
        """Setup custom logger for tracing"""
        # Create custom handler that captures all logs
        class TracingHandler(logging.Handler):
            def __init__(self, tracer):
                super().__init__()
                self.tracer = tracer
            
            def emit(self, record):
                try:
                    self.tracer._capture_log_record(record)
                except Exception:
                    pass  # Don't let logging errors break the application
        
        # Add handler to root logger
        tracing_handler = TracingHandler(self)
        tracing_handler.setLevel(logging.DEBUG)
        
        # Get the root logger and add our handler
        root_logger = logging.getLogger()
        root_logger.addHandler(tracing_handler)
    
    def _capture_log_record(self, record: logging.LogRecord):
        """Capture log record from Python logging"""
        try:
            # Map logging levels to our enum
            level_map = {
                logging.DEBUG: LogLevel.DEBUG,
                logging.INFO: LogLevel.INFO,
                logging.WARNING: LogLevel.WARNING,
                logging.ERROR: LogLevel.ERROR,
                logging.CRITICAL: LogLevel.CRITICAL
            }
            
            level = level_map.get(record.levelno, LogLevel.INFO)
            
            # Determine component type from logger name
            component = ComponentType.SYSTEM
            if "flyte" in record.name.lower():
                component = ComponentType.FLYTE_WORKFLOW
            elif "model" in record.name.lower():
                component = ComponentType.MODEL_INFERENCE
            elif "api" in record.name.lower():
                component = ComponentType.API_ENDPOINT
            
            # Extract details from record
            details = {}
            if hasattr(record, 'extra'):
                details.update(record.extra)
            
            # Get stack trace if it's an error
            stack_trace = None
            if record.exc_info:
                stack_trace = ''.join(traceback.format_exception(*record.exc_info))
            
            # Create log entry
            log_entry = LogEntry(
                log_id=str(uuid.uuid4()),
                timestamp=datetime.fromtimestamp(record.created),
                level=level,
                component=component,
                component_id=record.name,
                execution_id=getattr(record, 'execution_id', None),
                message=record.getMessage(),
                details=details,
                stack_trace=stack_trace,
                user_id=getattr(record, 'user_id', None),
                session_id=getattr(record, 'session_id', None)
            )
            
            self._store_log_entry(log_entry)
            
        except Exception as e:
            # Avoid recursive logging errors
            print(f"Failed to capture log record: {e}")
    
    def log(self, 
           level: LogLevel,
           component: ComponentType,
           component_id: str,
           message: str,
           execution_id: str = None,
           details: Dict[str, Any] = None,
           user_id: str = None,
           session_id: str = None):
        """Log a message with traceability"""
        log_entry = LogEntry(
            log_id=str(uuid.uuid4()),
            timestamp=datetime.now(),
            level=level,
            component=component,
            component_id=component_id,
            execution_id=execution_id,
            message=message,
            details=details or {},
            user_id=user_id,
            session_id=session_id
        )
        
        self._store_log_entry(log_entry)
    
    def _store_log_entry(self, log_entry: LogEntry):
        """Store log entry in database"""
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO log_entries (
                        log_id, timestamp, level, component, component_id,
                        execution_id, message, details, stack_trace, user_id, session_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    log_entry.log_id,
                    log_entry.timestamp.isoformat(),
                    log_entry.level.value,
                    log_entry.component.value,
                    log_entry.component_id,
                    log_entry.execution_id,
                    log_entry.message,
                    json.dumps(log_entry.details),
                    log_entry.stack_trace,
                    log_entry.user_id,
                    log_entry.session_id
                ))
                conn.commit()
    
    def start_execution(self,
                       execution_id: str,
                       component: ComponentType,
                       component_name: str,
                       inputs: Dict[str, Any] = None,
                       parent_execution_id: str = None,
                       metadata: Dict[str, Any] = None) -> str:
        """Start tracking an execution"""
        trace_id = str(uuid.uuid4())
        
        execution_trace = ExecutionTrace(
            trace_id=trace_id,
            execution_id=execution_id,
            component=component,
            component_name=component_name,
            status=ExecutionStatus.STARTED,
            started_at=datetime.now(),
            parent_execution_id=parent_execution_id,
            inputs=inputs or {},
            metadata=metadata or {}
        )
        
        with self._lock:
            self._active_executions[execution_id] = execution_trace
        
        self._store_execution_trace(execution_trace)
        
        self.log(
            LogLevel.INFO,
            component,
            component_name,
            f"Started execution {execution_id}",
            execution_id=execution_id,
            details={"trace_id": trace_id, "inputs": inputs}
        )
        
        return trace_id
    
    def update_execution_status(self,
                              execution_id: str,
                              status: ExecutionStatus,
                              metrics: Dict[str, float] = None,
                              error_message: str = None):
        """Update execution status"""
        with self._lock:
            if execution_id in self._active_executions:
                execution = self._active_executions[execution_id]
                execution.status = status
                
                if metrics:
                    execution.metrics.update(metrics)
                
                if error_message:
                    execution.error_message = error_message
                
                if status in [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED, 
                             ExecutionStatus.TIMEOUT, ExecutionStatus.CANCELLED]:
                    execution.completed_at = datetime.now()
                    execution.duration_seconds = (
                        execution.completed_at - execution.started_at
                    ).total_seconds()
                
                self._store_execution_trace(execution)
                
                self.log(
                    LogLevel.INFO if status == ExecutionStatus.COMPLETED else LogLevel.ERROR,
                    execution.component,
                    execution.component_name,
                    f"Execution {execution_id} status: {status.value}",
                    execution_id=execution_id,
                    details={
                        "status": status.value,
                        "duration": execution.duration_seconds,
                        "metrics": metrics
                    }
                )
    
    def complete_execution(self,
                          execution_id: str,
                          outputs: Dict[str, Any] = None,
                          metrics: Dict[str, float] = None):
        """Complete an execution successfully"""
        with self._lock:
            if execution_id in self._active_executions:
                execution = self._active_executions[execution_id]
                execution.status = ExecutionStatus.COMPLETED
                execution.completed_at = datetime.now()
                execution.duration_seconds = (
                    execution.completed_at - execution.started_at
                ).total_seconds()
                
                if outputs:
                    execution.outputs.update(outputs)
                
                if metrics:
                    execution.metrics.update(metrics)
                
                self._store_execution_trace(execution)
                del self._active_executions[execution_id]
                
                self.log(
                    LogLevel.INFO,
                    execution.component,
                    execution.component_name,
                    f"Completed execution {execution_id}",
                    execution_id=execution_id,
                    details={
                        "duration": execution.duration_seconds,
                        "outputs": outputs,
                        "metrics": metrics
                    }
                )
    
    def fail_execution(self,
                      execution_id: str,
                      error_message: str,
                      stack_trace: str = None):
        """Mark execution as failed"""
        with self._lock:
            if execution_id in self._active_executions:
                execution = self._active_executions[execution_id]
                execution.status = ExecutionStatus.FAILED
                execution.completed_at = datetime.now()
                execution.duration_seconds = (
                    execution.completed_at - execution.started_at
                ).total_seconds()
                execution.error_message = error_message
                
                self._store_execution_trace(execution)
                del self._active_executions[execution_id]
                
                self.log(
                    LogLevel.ERROR,
                    execution.component,
                    execution.component_name,
                    f"Failed execution {execution_id}: {error_message}",
                    execution_id=execution_id,
                    details={
                        "duration": execution.duration_seconds,
                        "error": error_message,
                        "stack_trace": stack_trace
                    }
                )
    
    def _store_execution_trace(self, execution: ExecutionTrace):
        """Store execution trace in database"""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO execution_traces (
                    trace_id, execution_id, component, component_name, status,
                    started_at, completed_at, duration_seconds, parent_execution_id,
                    inputs, outputs, metrics, error_message, retry_count, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                execution.trace_id,
                execution.execution_id,
                execution.component.value,
                execution.component_name,
                execution.status.value,
                execution.started_at.isoformat(),
                execution.completed_at.isoformat() if execution.completed_at else None,
                execution.duration_seconds,
                execution.parent_execution_id,
                json.dumps(execution.inputs),
                json.dumps(execution.outputs),
                json.dumps(execution.metrics),
                execution.error_message,
                execution.retry_count,
                json.dumps(execution.metadata)
            ))
            conn.commit()
    
    def track_flyte_workflow(self,
                           workflow_id: str,
                           execution_name: str,
                           workflow_version: str,
                           domain: str,
                           project: str) -> str:
        """Start tracking a Flyte workflow execution"""
        execution_id = f"flyte-{workflow_id}-{int(datetime.now().timestamp())}"
        
        # Start general execution tracking
        trace_id = self.start_execution(
            execution_id=execution_id,
            component=ComponentType.FLYTE_WORKFLOW,
            component_name=execution_name,
            metadata={
                "workflow_id": workflow_id,
                "workflow_version": workflow_version,
                "domain": domain,
                "project": project
            }
        )
        
        # Create Flyte-specific record
        flyte_execution = FlyteworkflowExecution(
            workflow_id=workflow_id,
            execution_name=execution_name,
            workflow_version=workflow_version,
            domain=domain,
            project=project,
            status=ExecutionStatus.STARTED,
            started_at=datetime.now()
        )
        
        self._store_flyte_execution(flyte_execution)
        
        return execution_id
    
    def _store_flyte_execution(self, execution: FlyteworkflowExecution):
        """Store Flyte workflow execution"""
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO flyte_executions (
                    workflow_id, execution_name, workflow_version, domain, project,
                    status, started_at, completed_at, node_executions, task_executions,
                    input_uri, output_uri, error_details
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                execution.workflow_id,
                execution.execution_name,
                execution.workflow_version,
                execution.domain,
                execution.project,
                execution.status.value,
                execution.started_at.isoformat(),
                execution.completed_at.isoformat() if execution.completed_at else None,
                json.dumps(execution.node_executions),
                json.dumps(execution.task_executions),
                execution.input_uri,
                execution.output_uri,
                json.dumps(execution.error_details) if execution.error_details else '{}'
            ))
            conn.commit()
    
    def get_execution_trace(self, execution_id: str) -> Optional[ExecutionTrace]:
        """Get execution trace by ID"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM execution_traces WHERE execution_id = ?
            """, (execution_id,))
            
            row = cursor.fetchone()
            if row:
                return ExecutionTrace(
                    trace_id=row["trace_id"],
                    execution_id=row["execution_id"],
                    component=ComponentType(row["component"]),
                    component_name=row["component_name"],
                    status=ExecutionStatus(row["status"]),
                    started_at=datetime.fromisoformat(row["started_at"]),
                    completed_at=datetime.fromisoformat(row["completed_at"]) if row["completed_at"] else None,
                    duration_seconds=row["duration_seconds"],
                    parent_execution_id=row["parent_execution_id"],
                    inputs=json.loads(row["inputs"]),
                    outputs=json.loads(row["outputs"]),
                    metrics=json.loads(row["metrics"]),
                    error_message=row["error_message"],
                    retry_count=row["retry_count"],
                    metadata=json.loads(row["metadata"])
                )
        return None
    
    def get_logs(self,
                execution_id: str = None,
                component: ComponentType = None,
                level: LogLevel = None,
                start_time: datetime = None,
                end_time: datetime = None,
                limit: int = 100) -> List[LogEntry]:
        """Query logs with filters"""
        query = "SELECT * FROM log_entries WHERE 1=1"
        params = []
        
        if execution_id:
            query += " AND execution_id = ?"
            params.append(execution_id)
        
        if component:
            query += " AND component = ?"
            params.append(component.value)
        
        if level:
            query += " AND level = ?"
            params.append(level.value)
        
        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time.isoformat())
        
        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time.isoformat())
        
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)
        
        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            logs = []
            
            for row in cursor.fetchall():
                logs.append(LogEntry(
                    log_id=row["log_id"],
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    level=LogLevel(row["level"]),
                    component=ComponentType(row["component"]),
                    component_id=row["component_id"],
                    execution_id=row["execution_id"],
                    message=row["message"],
                    details=json.loads(row["details"]),
                    stack_trace=row["stack_trace"],
                    user_id=row["user_id"],
                    session_id=row["session_id"]
                ))
            
            return logs
    
    def get_execution_statistics(self) -> Dict[str, Any]:
        """Get execution statistics"""
        with self._get_connection() as conn:
            # Execution counts by status
            cursor = conn.execute("""
                SELECT status, COUNT(*) as count
                FROM execution_traces
                GROUP BY status
            """)
            status_counts = {row["status"]: row["count"] for row in cursor.fetchall()}
            
            # Execution counts by component
            cursor = conn.execute("""
                SELECT component, COUNT(*) as count
                FROM execution_traces
                GROUP BY component
            """)
            component_counts = {row["component"]: row["count"] for row in cursor.fetchall()}
            
            # Average execution time by component
            cursor = conn.execute("""
                SELECT component, AVG(duration_seconds) as avg_duration
                FROM execution_traces
                WHERE duration_seconds IS NOT NULL
                GROUP BY component
            """)
            avg_durations = {row["component"]: row["avg_duration"] for row in cursor.fetchall()}
            
            # Error rate
            cursor = conn.execute("""
                SELECT 
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as error_rate
                FROM execution_traces
            """)
            error_rate = cursor.fetchone()["error_rate"] or 0
            
            return {
                "total_executions": sum(status_counts.values()),
                "status_distribution": status_counts,
                "component_distribution": component_counts,
                "average_durations": avg_durations,
                "error_rate_percent": round(error_rate, 2),
                "active_executions": len(self._active_executions),
                "generated_at": datetime.now().isoformat()
            }

# Global execution tracer instance
execution_tracer = ExecutionTracer()
