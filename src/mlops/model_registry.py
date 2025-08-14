"""
PHASE 8.1 - Model Versioning with Tags + Registry
==================================================

Complete model versioning system with tags and centralized registry.
Supports model lifecycle management, version control, and deployment tracking.
"""

import logging
import json
import hashlib
import sqlite3
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
import shutil
import pickle
import threading
from contextlib import contextmanager
import uuid

logger = logging.getLogger(__name__)

class ModelStatus(Enum):
    """Model lifecycle status"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"

class ModelType(Enum):
    """Model types supported"""
    LLM_FINE_TUNED = "llm_fine_tuned"
    SUMMARIZATION = "summarization"
    CLASSIFICATION = "classification"
    EMBEDDING = "embedding"
    CUSTOM = "custom"

@dataclass
class ModelVersion:
    """Model version metadata"""
    model_id: str
    version: str
    name: str
    model_type: ModelType
    status: ModelStatus
    created_at: datetime
    created_by: str
    description: str = ""
    tags: List[str] = field(default_factory=list)
    parent_version: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, float] = field(default_factory=dict)
    artifacts: Dict[str, str] = field(default_factory=dict)  # filename -> path
    file_hash: str = ""
    size_bytes: int = 0
    deployment_count: int = 0
    last_deployed: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ModelDeployment:
    """Model deployment record"""
    deployment_id: str
    model_id: str
    version: str
    environment: str
    deployed_at: datetime
    deployed_by: str
    status: str = "active"
    endpoint_url: Optional[str] = None
    config: Dict[str, Any] = field(default_factory=dict)
    performance_metrics: Dict[str, float] = field(default_factory=dict)

class ModelRegistry:
    """Centralized model registry with versioning and lifecycle management"""
    
    def __init__(self, registry_path: str = "data/model_registry"):
        self.registry_path = Path(registry_path)
        self.registry_path.mkdir(parents=True, exist_ok=True)
        
        self.db_path = self.registry_path / "registry.db"
        self.models_path = self.registry_path / "models"
        self.models_path.mkdir(exist_ok=True)
        
        self._lock = threading.Lock()
        self._initialize_database()
        
        logger.info(f"✅ Model Registry initialized at {self.registry_path}")
    
    def _initialize_database(self):
        """Initialize registry database"""
        with self._get_connection() as conn:
            # Models table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS models (
                    model_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    model_type TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    latest_version TEXT,
                    total_versions INTEGER DEFAULT 0,
                    status TEXT DEFAULT 'development',
                    description TEXT DEFAULT '',
                    tags TEXT DEFAULT '[]'
                )
            """)
            
            # Model versions table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS model_versions (
                    version_id TEXT PRIMARY KEY,
                    model_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    name TEXT NOT NULL,
                    model_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    created_by TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    tags TEXT DEFAULT '[]',
                    parent_version TEXT,
                    config TEXT DEFAULT '{}',
                    metrics TEXT DEFAULT '{}',
                    artifacts TEXT DEFAULT '{}',
                    file_hash TEXT DEFAULT '',
                    size_bytes INTEGER DEFAULT 0,
                    deployment_count INTEGER DEFAULT 0,
                    last_deployed TEXT,
                    metadata TEXT DEFAULT '{}',
                    FOREIGN KEY (model_id) REFERENCES models (model_id),
                    UNIQUE(model_id, version)
                )
            """)
            
            # Deployments table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS deployments (
                    deployment_id TEXT PRIMARY KEY,
                    model_id TEXT NOT NULL,
                    version TEXT NOT NULL,
                    environment TEXT NOT NULL,
                    deployed_at TEXT NOT NULL,
                    deployed_by TEXT NOT NULL,
                    status TEXT DEFAULT 'active',
                    endpoint_url TEXT,
                    config TEXT DEFAULT '{}',
                    performance_metrics TEXT DEFAULT '{}',
                    FOREIGN KEY (model_id) REFERENCES models (model_id)
                )
            """)
            
            # Create indexes
            conn.execute("CREATE INDEX IF NOT EXISTS idx_models_type ON models(model_type)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_models_status ON models(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_versions_model ON model_versions(model_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_versions_status ON model_versions(status)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_deployments_model ON deployments(model_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_deployments_env ON deployments(environment)")
            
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
    
    def register_model(self,
                      name: str,
                      model_type: ModelType,
                      created_by: str,
                      description: str = "",
                      tags: List[str] = None) -> str:
        """Register a new model in the registry"""
        model_id = str(uuid.uuid4())
        tags = tags or []
        
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO models (
                        model_id, name, model_type, created_at, created_by,
                        description, tags
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    model_id, name, model_type.value, datetime.now().isoformat(),
                    created_by, description, json.dumps(tags)
                ))
                conn.commit()
        
        logger.info(f"📝 Registered new model {name} with ID {model_id}")
        return model_id
    
    def add_version(self,
                   model_id: str,
                   version: str,
                   name: str,
                   created_by: str,
                   model_file_path: Optional[str] = None,
                   description: str = "",
                   tags: List[str] = None,
                   parent_version: str = None,
                   config: Dict[str, Any] = None,
                   metrics: Dict[str, float] = None,
                   metadata: Dict[str, Any] = None) -> str:
        """Add a new version to an existing model"""
        tags = tags or []
        config = config or {}
        metrics = metrics or {}
        metadata = metadata or {}
        
        # Get model info
        model_info = self.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model {model_id} not found")
        
        version_id = f"{model_id}:{version}"
        model_type = ModelType(model_info['model_type'])
        
        # Handle model file if provided
        artifacts = {}
        file_hash = ""
        size_bytes = 0
        
        if model_file_path and Path(model_file_path).exists():
            # Create version directory
            version_dir = self.models_path / model_id / version
            version_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy model file
            source_path = Path(model_file_path)
            dest_path = version_dir / source_path.name
            shutil.copy2(source_path, dest_path)
            
            # Calculate hash and size
            with open(dest_path, 'rb') as f:
                content = f.read()
                file_hash = hashlib.sha256(content).hexdigest()
                size_bytes = len(content)
            
            artifacts['model_file'] = str(dest_path)
        
        # Create version record
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO model_versions (
                        version_id, model_id, version, name, model_type, status,
                        created_at, created_by, description, tags, parent_version,
                        config, metrics, artifacts, file_hash, size_bytes, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    version_id, model_id, version, name, model_type.value,
                    ModelStatus.DEVELOPMENT.value, datetime.now().isoformat(),
                    created_by, description, json.dumps(tags), parent_version,
                    json.dumps(config), json.dumps(metrics), json.dumps(artifacts),
                    file_hash, size_bytes, json.dumps(metadata)
                ))
                
                # Update model's latest version and total count
                conn.execute("""
                    UPDATE models SET 
                        latest_version = ?,
                        total_versions = total_versions + 1
                    WHERE model_id = ?
                """, (version, model_id))
                
                conn.commit()
        
        logger.info(f"📦 Added version {version} to model {model_id}")
        return version_id
    
    def get_model(self, model_id: str) -> Optional[Dict[str, Any]]:
        """Get model information"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM models WHERE model_id = ?
            """, (model_id,))
            
            row = cursor.fetchone()
            if row:
                return {
                    "model_id": row["model_id"],
                    "name": row["name"],
                    "model_type": row["model_type"],
                    "created_at": row["created_at"],
                    "created_by": row["created_by"],
                    "latest_version": row["latest_version"],
                    "total_versions": row["total_versions"],
                    "status": row["status"],
                    "description": row["description"],
                    "tags": json.loads(row["tags"])
                }
        return None
    
    def get_version(self, model_id: str, version: str) -> Optional[ModelVersion]:
        """Get specific version information"""
        version_id = f"{model_id}:{version}"
        
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM model_versions WHERE version_id = ?
            """, (version_id,))
            
            row = cursor.fetchone()
            if row:
                return ModelVersion(
                    model_id=row["model_id"],
                    version=row["version"],
                    name=row["name"],
                    model_type=ModelType(row["model_type"]),
                    status=ModelStatus(row["status"]),
                    created_at=datetime.fromisoformat(row["created_at"]),
                    created_by=row["created_by"],
                    description=row["description"],
                    tags=json.loads(row["tags"]),
                    parent_version=row["parent_version"],
                    config=json.loads(row["config"]),
                    metrics=json.loads(row["metrics"]),
                    artifacts=json.loads(row["artifacts"]),
                    file_hash=row["file_hash"],
                    size_bytes=row["size_bytes"],
                    deployment_count=row["deployment_count"],
                    last_deployed=datetime.fromisoformat(row["last_deployed"]) if row["last_deployed"] else None,
                    metadata=json.loads(row["metadata"])
                )
        return None
    
    def list_models(self,
                   model_type: Optional[ModelType] = None,
                   status: Optional[ModelStatus] = None,
                   tags: List[str] = None) -> List[Dict[str, Any]]:
        """List models with optional filters"""
        query = "SELECT * FROM models WHERE 1=1"
        params = []
        
        if model_type:
            query += " AND model_type = ?"
            params.append(model_type.value)
        
        if status:
            query += " AND status = ?"
            params.append(status.value)
        
        query += " ORDER BY created_at DESC"
        
        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            models = []
            
            for row in cursor.fetchall():
                model_data = {
                    "model_id": row["model_id"],
                    "name": row["name"],
                    "model_type": row["model_type"],
                    "created_at": row["created_at"],
                    "created_by": row["created_by"],
                    "latest_version": row["latest_version"],
                    "total_versions": row["total_versions"],
                    "status": row["status"],
                    "description": row["description"],
                    "tags": json.loads(row["tags"])
                }
                
                # Filter by tags if specified
                if tags:
                    model_tags = model_data["tags"]
                    if not any(tag in model_tags for tag in tags):
                        continue
                
                models.append(model_data)
            
            return models
    
    def list_versions(self, model_id: str) -> List[Dict[str, Any]]:
        """List all versions of a model"""
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT * FROM model_versions 
                WHERE model_id = ? 
                ORDER BY created_at DESC
            """, (model_id,))
            
            versions = []
            for row in cursor.fetchall():
                versions.append({
                    "version_id": row["version_id"],
                    "model_id": row["model_id"],
                    "version": row["version"],
                    "name": row["name"],
                    "model_type": row["model_type"],
                    "status": row["status"],
                    "created_at": row["created_at"],
                    "created_by": row["created_by"],
                    "description": row["description"],
                    "tags": json.loads(row["tags"]),
                    "parent_version": row["parent_version"],
                    "metrics": json.loads(row["metrics"]),
                    "file_hash": row["file_hash"],
                    "size_bytes": row["size_bytes"],
                    "deployment_count": row["deployment_count"],
                    "last_deployed": row["last_deployed"]
                })
            
            return versions
    
    def update_version_status(self, model_id: str, version: str, status: ModelStatus) -> bool:
        """Update version status"""
        version_id = f"{model_id}:{version}"
        
        with self._lock:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    UPDATE model_versions SET status = ? WHERE version_id = ?
                """, (status.value, version_id))
                
                if cursor.rowcount > 0:
                    conn.commit()
                    logger.info(f"🔄 Updated version {version_id} status to {status.value}")
                    return True
                
        return False
    
    def add_tags(self, model_id: str, version: str, tags: List[str]) -> bool:
        """Add tags to a model version"""
        version_data = self.get_version(model_id, version)
        if not version_data:
            return False
        
        current_tags = set(version_data.tags)
        current_tags.update(tags)
        new_tags = list(current_tags)
        
        version_id = f"{model_id}:{version}"
        
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    UPDATE model_versions SET tags = ? WHERE version_id = ?
                """, (json.dumps(new_tags), version_id))
                conn.commit()
        
        logger.info(f"🏷️ Added tags {tags} to version {version_id}")
        return True
    
    def remove_tags(self, model_id: str, version: str, tags: List[str]) -> bool:
        """Remove tags from a model version"""
        version_data = self.get_version(model_id, version)
        if not version_data:
            return False
        
        current_tags = set(version_data.tags)
        current_tags.difference_update(tags)
        new_tags = list(current_tags)
        
        version_id = f"{model_id}:{version}"
        
        with self._lock:
            with self._get_connection() as conn:
                conn.execute("""
                    UPDATE model_versions SET tags = ? WHERE version_id = ?
                """, (json.dumps(new_tags), version_id))
                conn.commit()
        
        logger.info(f"🗑️ Removed tags {tags} from version {version_id}")
        return True
    
    def record_deployment(self,
                         model_id: str,
                         version: str,
                         environment: str,
                         deployed_by: str,
                         endpoint_url: str = None,
                         config: Dict[str, Any] = None) -> str:
        """Record a model deployment"""
        deployment_id = str(uuid.uuid4())
        config = config or {}
        
        with self._lock:
            with self._get_connection() as conn:
                # Insert deployment record
                conn.execute("""
                    INSERT INTO deployments (
                        deployment_id, model_id, version, environment,
                        deployed_at, deployed_by, endpoint_url, config
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    deployment_id, model_id, version, environment,
                    datetime.now().isoformat(), deployed_by, endpoint_url,
                    json.dumps(config)
                ))
                
                # Update version deployment count and last deployed
                version_id = f"{model_id}:{version}"
                conn.execute("""
                    UPDATE model_versions SET 
                        deployment_count = deployment_count + 1,
                        last_deployed = ?
                    WHERE version_id = ?
                """, (datetime.now().isoformat(), version_id))
                
                conn.commit()
        
        logger.info(f"🚀 Recorded deployment {deployment_id} for version {model_id}:{version}")
        return deployment_id
    
    def get_deployments(self, model_id: str, version: str = None) -> List[ModelDeployment]:
        """Get deployment history for a model/version"""
        query = "SELECT * FROM deployments WHERE model_id = ?"
        params = [model_id]
        
        if version:
            query += " AND version = ?"
            params.append(version)
        
        query += " ORDER BY deployed_at DESC"
        
        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            deployments = []
            
            for row in cursor.fetchall():
                deployments.append(ModelDeployment(
                    deployment_id=row["deployment_id"],
                    model_id=row["model_id"],
                    version=row["version"],
                    environment=row["environment"],
                    deployed_at=datetime.fromisoformat(row["deployed_at"]),
                    deployed_by=row["deployed_by"],
                    status=row["status"],
                    endpoint_url=row["endpoint_url"],
                    config=json.loads(row["config"]),
                    performance_metrics=json.loads(row["performance_metrics"])
                ))
            
            return deployments
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """Get registry statistics"""
        with self._get_connection() as conn:
            # Model counts by type
            cursor = conn.execute("""
                SELECT model_type, COUNT(*) as count
                FROM models
                GROUP BY model_type
            """)
            models_by_type = {row["model_type"]: row["count"] for row in cursor.fetchall()}
            
            # Version counts by status
            cursor = conn.execute("""
                SELECT status, COUNT(*) as count
                FROM model_versions
                GROUP BY status
            """)
            versions_by_status = {row["status"]: row["count"] for row in cursor.fetchall()}
            
            # Total storage size
            cursor = conn.execute("SELECT SUM(size_bytes) as total_size FROM model_versions")
            total_size = cursor.fetchone()["total_size"] or 0
            
            # Total deployments
            cursor = conn.execute("SELECT COUNT(*) as total_deployments FROM deployments")
            total_deployments = cursor.fetchone()["total_deployments"]
            
            # Active deployments
            cursor = conn.execute("""
                SELECT COUNT(*) as active_deployments 
                FROM deployments 
                WHERE status = 'active'
            """)
            active_deployments = cursor.fetchone()["active_deployments"]
            
            return {
                "total_models": sum(models_by_type.values()),
                "total_versions": sum(versions_by_status.values()),
                "total_deployments": total_deployments,
                "active_deployments": active_deployments,
                "total_storage_mb": round(total_size / (1024 * 1024), 2),
                "models_by_type": models_by_type,
                "versions_by_status": versions_by_status,
                "generated_at": datetime.now().isoformat()
            }

# Global registry instance
model_registry = ModelRegistry()
