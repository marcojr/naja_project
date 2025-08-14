"""
PHASE 7.1-7.3 - Job Management System
Asynchronous job execution and tracking for summarization tasks
"""

import logging
import asyncio
import uuid
import time
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
import json
import sqlite3
from pathlib import Path
import threading
from contextlib import contextmanager

logger = logging.getLogger(__name__)

class JobStatus(Enum):
    """Job execution status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobPriority(Enum):
    """Job priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4

@dataclass
class JobProgress:
    """Job progress tracking"""
    current_step: int = 0
    total_steps: int = 0
    step_name: str = ""
    percentage: float = 0.0
    estimated_completion: Optional[datetime] = None
    details: str = ""

@dataclass
class JobResult:
    """Job execution result"""
    job_id: str
    status: JobStatus
    result_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    output_files: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class SummarizationJob:
    """Complete summarization job definition"""
    job_id: str
    input_data: Dict[str, Any]
    job_type: str
    priority: JobPriority
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: JobStatus = JobStatus.PENDING
    progress: JobProgress = field(default_factory=JobProgress)
    result: Optional[JobResult] = None
    retry_count: int = 0
    max_retries: int = 3
    timeout_seconds: int = 3600  # 1 hour default
    tags: List[str] = field(default_factory=list)
    user_id: Optional[str] = None

class JobManager:
    """Manages asynchronous job execution and tracking"""
    
    def __init__(self, db_path: str = "data/jobs.db", max_concurrent_jobs: int = 5):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_concurrent_jobs = max_concurrent_jobs
        self.running_jobs: Dict[str, SummarizationJob] = {}
        self.job_queue: List[SummarizationJob] = []
        self._lock = threading.Lock()
        self._shutdown = False
        
        self._initialize_database()
        self._start_job_processor()
        logger.info(f"✅ Job Manager initialized with max {max_concurrent_jobs} concurrent jobs")
    
    def _initialize_database(self):
        """Initialize job storage database"""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    input_data TEXT NOT NULL,
                    job_type TEXT NOT NULL,
                    priority INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    progress_data TEXT,
                    result_data TEXT,
                    retry_count INTEGER DEFAULT 0,
                    max_retries INTEGER DEFAULT 3,
                    timeout_seconds INTEGER DEFAULT 3600,
                    tags TEXT,
                    user_id TEXT,
                    error_message TEXT
                )
            """)
            
            # Index for performance
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_user ON jobs(user_id)")
            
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
    
    def create_job(self, 
                   input_data: Dict[str, Any],
                   job_type: str = "summarization",
                   priority: JobPriority = JobPriority.NORMAL,
                   timeout_seconds: int = 3600,
                   tags: List[str] = None,
                   user_id: str = None) -> str:
        """Create a new summarization job"""
        job_id = str(uuid.uuid4())
        
        job = SummarizationJob(
            job_id=job_id,
            input_data=input_data,
            job_type=job_type,
            priority=priority,
            created_at=datetime.now(),
            timeout_seconds=timeout_seconds,
            tags=tags or [],
            user_id=user_id
        )
        
        # Save to database
        self._save_job(job)
        
        # Add to queue
        with self._lock:
            self.job_queue.append(job)
            self.job_queue.sort(key=lambda j: j.priority.value, reverse=True)
        
        logger.info(f"📝 Created job {job_id} with priority {priority.name}")
        return job_id
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get current job status and progress"""
        # Check running jobs first
        with self._lock:
            if job_id in self.running_jobs:
                job = self.running_jobs[job_id]
                return self._job_to_status_dict(job)
        
        # Check database
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM jobs WHERE job_id = ?
            """, (job_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    "job_id": row["job_id"],
                    "status": row["status"],
                    "job_type": row["job_type"],
                    "created_at": row["created_at"],
                    "started_at": row["started_at"],
                    "completed_at": row["completed_at"],
                    "progress": json.loads(row["progress_data"]) if row["progress_data"] else None,
                    "retry_count": row["retry_count"],
                    "tags": json.loads(row["tags"]) if row["tags"] else [],
                    "error_message": row["error_message"]
                }
        
        return None
    
    def get_job_result(self, job_id: str) -> Optional[JobResult]:
        """Get job execution result"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM jobs WHERE job_id = ? AND status IN ('completed', 'failed')
            """, (job_id,))
            
            row = cursor.fetchone()
            if row:
                result_data = json.loads(row["result_data"]) if row["result_data"] else None
                
                return JobResult(
                    job_id=job_id,
                    status=JobStatus(row["status"]),
                    result_data=result_data,
                    error_message=row["error_message"],
                    output_files=result_data.get("output_files", []) if result_data else [],
                    metadata=result_data.get("metadata", {}) if result_data else {}
                )
        
        return None
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a pending or running job"""
        with self._lock:
            # Cancel if running
            if job_id in self.running_jobs:
                job = self.running_jobs[job_id]
                job.status = JobStatus.CANCELLED
                job.completed_at = datetime.now()
                self._save_job(job)
                del self.running_jobs[job_id]
                logger.info(f"🚫 Cancelled running job {job_id}")
                return True
            
            # Cancel if in queue
            for i, job in enumerate(self.job_queue):
                if job.job_id == job_id:
                    job.status = JobStatus.CANCELLED
                    job.completed_at = datetime.now()
                    self._save_job(job)
                    self.job_queue.pop(i)
                    logger.info(f"🚫 Cancelled queued job {job_id}")
                    return True
        
        # Cancel if in database
        with self._get_connection() as conn:
            cursor = conn.execute("""
                UPDATE jobs SET status = 'cancelled', completed_at = ?
                WHERE job_id = ? AND status IN ('pending', 'running')
            """, (datetime.now().isoformat(), job_id))
            
            if cursor.rowcount > 0:
                conn.commit()
                logger.info(f"🚫 Cancelled job {job_id} in database")
                return True
        
        return False
    
    def list_jobs(self, 
                  status: Optional[JobStatus] = None,
                  user_id: Optional[str] = None,
                  limit: int = 50) -> List[Dict[str, Any]]:
        """List jobs with optional filters"""
        query = "SELECT * FROM jobs WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status.value)
        
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        
        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            jobs = []
            
            for row in cursor.fetchall():
                jobs.append({
                    "job_id": row["job_id"],
                    "job_type": row["job_type"],
                    "status": row["status"],
                    "priority": row["priority"],
                    "created_at": row["created_at"],
                    "started_at": row["started_at"],
                    "completed_at": row["completed_at"],
                    "retry_count": row["retry_count"],
                    "tags": json.loads(row["tags"]) if row["tags"] else [],
                    "user_id": row["user_id"]
                })
            
            return jobs
    
    def _start_job_processor(self):
        """Start background job processing"""
        def process_jobs():
            while not self._shutdown:
                try:
                    self._process_next_job()
                except Exception as e:
                    logger.error(f"❌ Error in job processor: {e}")
                
                time.sleep(1)  # Check for jobs every second
        
        # Start processor in background thread
        processor_thread = threading.Thread(target=process_jobs, daemon=True)
        processor_thread.start()
        logger.info("🔄 Job processor started")
    
    def _process_next_job(self):
        """Process the next job in queue"""
        with self._lock:
            if len(self.running_jobs) >= self.max_concurrent_jobs:
                return
            
            if not self.job_queue:
                return
            
            job = self.job_queue.pop(0)
            self.running_jobs[job.job_id] = job
        
        # Execute job in new thread
        execution_thread = threading.Thread(
            target=lambda: asyncio.run(self._execute_job(job)),
            daemon=True
        )
        execution_thread.start()
    
    async def _execute_job(self, job: SummarizationJob):
        """Execute a summarization job"""
        try:
            job.status = JobStatus.RUNNING
            job.started_at = datetime.now()
            self._save_job(job)
            
            logger.info(f"🚀 Starting job {job.job_id}")
            
            # Update progress
            job.progress.step_name = "Initializing"
            job.progress.current_step = 1
            job.progress.total_steps = 5
            job.progress.percentage = 20.0
            self._save_job(job)
            
            # Simulate job execution (replace with real implementation)
            await self._simulate_summarization_job(job)
            
            # Complete job
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.now()
            job.progress.percentage = 100.0
            job.progress.step_name = "Completed"
            
            # Create result
            job.result = JobResult(
                job_id=job.job_id,
                status=JobStatus.COMPLETED,
                result_data={
                    "summary": "Generated executive summary",
                    "metadata": {
                        "processing_time": (job.completed_at - job.started_at).total_seconds(),
                        "input_size": len(str(job.input_data))
                    }
                }
            )
            
            self._save_job(job)
            logger.info(f"✅ Completed job {job.job_id}")
            
        except asyncio.TimeoutError:
            job.status = JobStatus.FAILED
            job.completed_at = datetime.now()
            job.result = JobResult(
                job_id=job.job_id,
                status=JobStatus.FAILED,
                error_message="Job timed out"
            )
            self._save_job(job)
            logger.error(f"⏰ Job {job.job_id} timed out")
            
        except Exception as e:
            job.status = JobStatus.FAILED
            job.completed_at = datetime.now()
            job.result = JobResult(
                job_id=job.job_id,
                status=JobStatus.FAILED,
                error_message=str(e)
            )
            self._save_job(job)
            logger.error(f"❌ Job {job.job_id} failed: {e}")
            
            # Retry if possible
            if job.retry_count < job.max_retries:
                job.retry_count += 1
                job.status = JobStatus.PENDING
                job.started_at = None
                job.completed_at = None
                self._save_job(job)
                
                with self._lock:
                    self.job_queue.append(job)
                    self.job_queue.sort(key=lambda j: j.priority.value, reverse=True)
                
                logger.info(f"🔄 Retrying job {job.job_id} (attempt {job.retry_count})")
        
        finally:
            with self._lock:
                if job.job_id in self.running_jobs:
                    del self.running_jobs[job.job_id]
    
    async def _simulate_summarization_job(self, job: SummarizationJob):
        """Simulate summarization job execution (replace with real implementation)"""
        steps = [
            ("Data validation", 2),
            ("Text preprocessing", 3),
            ("LLM summarization", 8),
            ("Post-processing", 2),
            ("Quality check", 1)
        ]
        
        for i, (step_name, duration) in enumerate(steps):
            job.progress.step_name = step_name
            job.progress.current_step = i + 1
            job.progress.percentage = ((i + 1) / len(steps)) * 100
            
            estimated_remaining = sum(d for _, d in steps[i+1:])
            job.progress.estimated_completion = datetime.now() + timedelta(seconds=estimated_remaining)
            
            self._save_job(job)
            
            await asyncio.sleep(duration)  # Simulate work
    
    def _save_job(self, job: SummarizationJob):
        """Save job to database"""
        progress_data = json.dumps({
            "current_step": job.progress.current_step,
            "total_steps": job.progress.total_steps,
            "step_name": job.progress.step_name,
            "percentage": job.progress.percentage,
            "estimated_completion": job.progress.estimated_completion.isoformat() if job.progress.estimated_completion else None,
            "details": job.progress.details
        })
        
        result_data = None
        error_message = None
        if job.result:
            result_data = json.dumps(job.result.result_data) if job.result.result_data else None
            error_message = job.result.error_message
        
        with self._get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO jobs (
                    job_id, input_data, job_type, priority, status,
                    created_at, started_at, completed_at, progress_data,
                    result_data, retry_count, max_retries, timeout_seconds,
                    tags, user_id, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                job.job_id,
                json.dumps(job.input_data),
                job.job_type,
                job.priority.value,
                job.status.value,
                job.created_at.isoformat(),
                job.started_at.isoformat() if job.started_at else None,
                job.completed_at.isoformat() if job.completed_at else None,
                progress_data,
                result_data,
                job.retry_count,
                job.max_retries,
                job.timeout_seconds,
                json.dumps(job.tags),
                job.user_id,
                error_message
            ))
            conn.commit()
    
    def _job_to_status_dict(self, job: SummarizationJob) -> Dict[str, Any]:
        """Convert job to status dictionary"""
        return {
            "job_id": job.job_id,
            "status": job.status.value,
            "job_type": job.job_type,
            "priority": job.priority.name,
            "created_at": job.created_at.isoformat(),
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "progress": {
                "current_step": job.progress.current_step,
                "total_steps": job.progress.total_steps,
                "step_name": job.progress.step_name,
                "percentage": job.progress.percentage,
                "estimated_completion": job.progress.estimated_completion.isoformat() if job.progress.estimated_completion else None,
                "details": job.progress.details
            },
            "retry_count": job.retry_count,
            "max_retries": job.max_retries,
            "tags": job.tags,
            "user_id": job.user_id
        }
    
    def shutdown(self):
        """Shutdown job manager"""
        self._shutdown = True
        logger.info("🛑 Job Manager shutdown initiated")

# Global job manager instance
job_manager = JobManager()
