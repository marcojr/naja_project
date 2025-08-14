"""
NAJA MLOps Module
================

Machine Learning Operations (MLOps) components for model lifecycle management,
deployment automation, monitoring, and maintenance.

This module provides comprehensive MLOps capabilities including:
- Model versioning and registry management
- Automated deployment pipelines  
- Execution tracing and monitoring
- Basic system monitoring with alerting
- Automated maintenance and cleanup
"""

from .model_registry import ModelRegistry, ModelVersion, model_registry
from .deployment_manager import ModelDeploymentManager, deployment_manager
from .execution_tracer import ExecutionTracer, execution_tracer, LogLevel, ComponentType
from .basic_monitor import BasicMonitor, basic_monitor
from .maintenance_manager import MaintenanceManager, maintenance_manager, CleanupOperation, AuditType, ReprocessingReason

# Compatibility alias for old imports
ModelDeploymentManager = ModelDeploymentManager

# Compatibility alias
DeploymentManager = ModelDeploymentManager

__version__ = "1.0.0"
__author__ = "NAJA Project"

# Export main classes and instances
__all__ = [
    # Classes
    "ModelRegistry",
    "ModelVersion", 
    "ModelDeploymentManager",
    "DeploymentManager",  # Compatibility alias
    "ExecutionTracer",
    "BasicMonitor",
    "MaintenanceManager",
    
    # Global instances
    "model_registry",
    "deployment_manager", 
    "execution_tracer",
    "basic_monitor",
    "maintenance_manager",
    
    # Enums
    "LogLevel",
    "ComponentType",
    "CleanupOperation", 
    "AuditType",
    "ReprocessingReason"
]

def initialize_mlops(base_path: str = "data") -> dict:
    """
    Initialize all MLOps components with a common base path.
    
    Args:
        base_path: Base directory for MLOps data storage
        
    Returns:
        Dictionary with initialization status for each component
    """
    status = {}
    
    try:
        # Initialize model registry
        model_registry._ensure_db()
        status["model_registry"] = "✅ Initialized"
    except Exception as e:
        status["model_registry"] = f"❌ Failed: {e}"
    
    try:
        # Initialize deployment manager
        deployment_manager.get_environments()  # Triggers initialization
        status["deployment_manager"] = "✅ Initialized"
    except Exception as e:
        status["deployment_manager"] = f"❌ Failed: {e}"
    
    try:
        # Initialize execution tracer
        execution_tracer._ensure_db()
        status["execution_tracer"] = "✅ Initialized"
    except Exception as e:
        status["execution_tracer"] = f"❌ Failed: {e}"
    
    try:
        # Initialize basic monitor
        basic_monitor.start_monitoring()
        status["basic_monitor"] = "✅ Initialized"
    except Exception as e:
        status["basic_monitor"] = f"❌ Failed: {e}"
    
    try:
        # Initialize maintenance manager
        maintenance_manager.start_scheduler()
        status["maintenance_manager"] = "✅ Initialized"
    except Exception as e:
        status["maintenance_manager"] = f"❌ Failed: {e}"
    
    return status

def get_mlops_health() -> dict:
    """
    Get health status of all MLOps components.
    
    Returns:
        Dictionary with health status for each component
    """
    health = {}
    
    # Model registry health
    try:
        models = model_registry.list_models()
        health["model_registry"] = {
            "status": "healthy",
            "models_count": len(models),
            "last_check": model_registry._get_timestamp()
        }
    except Exception as e:
        health["model_registry"] = {
            "status": "unhealthy", 
            "error": str(e)
        }
    
    # Deployment manager health  
    try:
        envs = deployment_manager.get_environments()
        health["deployment_manager"] = {
            "status": "healthy",
            "environments": list(envs.keys()),
            "last_check": deployment_manager._get_timestamp()
        }
    except Exception as e:
        health["deployment_manager"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Execution tracer health
    try:
        recent_logs = execution_tracer.get_logs(limit=1)
        health["execution_tracer"] = {
            "status": "healthy",
            "recent_logs_count": len(recent_logs),
            "last_check": execution_tracer._get_timestamp()
        }
    except Exception as e:
        health["execution_tracer"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Basic monitor health
    try:
        monitor_health = basic_monitor.get_health_status()
        health["basic_monitor"] = {
            "status": "healthy" if monitor_health["overall_status"] == "healthy" else "degraded",
            "components": monitor_health["components"],
            "last_check": monitor_health["timestamp"]
        }
    except Exception as e:
        health["basic_monitor"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Maintenance manager health
    try:
        maintenance_report = maintenance_manager.get_maintenance_report()
        health["maintenance_manager"] = {
            "status": "healthy",
            "scheduler_running": maintenance_manager._scheduler_running,
            "recent_cleanups": maintenance_report["cleanup_summary"]["total_operations"],
            "last_check": maintenance_report["timestamp"]
        }
    except Exception as e:
        health["maintenance_manager"] = {
            "status": "unhealthy",
            "error": str(e)
        }
    
    # Overall health assessment
    unhealthy_components = [
        name for name, status in health.items() 
        if status.get("status") == "unhealthy"
    ]
    
    health["overall"] = {
        "status": "unhealthy" if unhealthy_components else "healthy",
        "unhealthy_components": unhealthy_components,
        "total_components": len(health) - 1  # Exclude overall
    }
    
    return health

def cleanup_mlops():
    """
    Gracefully shutdown all MLOps components.
    """
    try:
        basic_monitor.stop_monitoring()
    except:
        pass
    
    try:
        maintenance_manager.stop_scheduler()
    except:
        pass

# Module-level configuration
MLOPS_CONFIG = {
    "version": __version__,
    "components": [
        "model_registry",
        "deployment_manager", 
        "execution_tracer",
        "basic_monitor",
        "maintenance_manager"
    ],
    "auto_initialize": True,
    "default_base_path": "data"
}

# Auto-initialize if configured
if MLOPS_CONFIG.get("auto_initialize", False):
    try:
        initialize_mlops(MLOPS_CONFIG["default_base_path"])
    except Exception:
        # Silent fail during import - user can manually initialize
        pass
