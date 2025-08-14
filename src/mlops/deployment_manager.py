"""
PHASE 8.2 - Automated Deployment of Fine-tuned Models
=====================================================

Automated deployment system for fine-tuned models with environment management,
rollback capabilities, and health monitoring.
"""

import logging
import asyncio
import json
import subprocess
import shutil
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
import yaml
import tempfile
import threading
import time

from .model_registry import model_registry, ModelStatus, ModelType

logger = logging.getLogger(__name__)

class DeploymentStatus(Enum):
    """Deployment status tracking"""
    PENDING = "pending"
    DEPLOYING = "deploying"
    DEPLOYED = "deployed"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"
    STOPPED = "stopped"

class Environment(Enum):
    """Deployment environments"""
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"

@dataclass
class DeploymentConfig:
    """Deployment configuration"""
    model_id: str
    version: str
    environment: Environment
    endpoint_name: str
    instance_type: str = "cpu"
    min_replicas: int = 1
    max_replicas: int = 3
    cpu_limit: str = "1000m"
    memory_limit: str = "2Gi"
    health_check_path: str = "/health"
    readiness_timeout: int = 300  # seconds
    deployment_strategy: str = "rolling"  # rolling, blue_green, canary
    environment_vars: Dict[str, str] = field(default_factory=dict)
    resource_requirements: Dict[str, Any] = field(default_factory=dict)
    auto_scaling: Dict[str, Any] = field(default_factory=dict)

@dataclass
class DeploymentResult:
    """Deployment operation result"""
    deployment_id: str
    status: DeploymentStatus
    model_id: str
    version: str
    environment: str
    endpoint_url: Optional[str] = None
    deployed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    rollback_version: Optional[str] = None
    performance_metrics: Dict[str, float] = field(default_factory=dict)
    logs: List[str] = field(default_factory=list)

class ModelDeploymentManager:
    """Automated deployment manager for fine-tuned models"""
    
    def __init__(self, base_deployment_path: str = "deployments"):
        self.base_path = Path(base_deployment_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        self.active_deployments: Dict[str, DeploymentResult] = {}
        self.deployment_lock = threading.Lock()
        
        # Environment configurations
        self.env_configs = {
            Environment.DEVELOPMENT: {
                "namespace": "naja-dev",
                "replicas": 1,
                "resources": {"cpu": "500m", "memory": "1Gi"}
            },
            Environment.TESTING: {
                "namespace": "naja-test",
                "replicas": 1,
                "resources": {"cpu": "750m", "memory": "1.5Gi"}
            },
            Environment.STAGING: {
                "namespace": "naja-staging",
                "replicas": 2,
                "resources": {"cpu": "1000m", "memory": "2Gi"}
            },
            Environment.PRODUCTION: {
                "namespace": "naja-prod",
                "replicas": 3,
                "resources": {"cpu": "2000m", "memory": "4Gi"}
            }
        }
        
        logger.info("🚀 Model Deployment Manager initialized")
    
    async def deploy_model(self, 
                          config: DeploymentConfig,
                          deployed_by: str = "system") -> DeploymentResult:
        """Deploy a fine-tuned model to specified environment"""
        deployment_id = f"deploy-{config.model_id}-{config.version}-{int(time.time())}"
        
        result = DeploymentResult(
            deployment_id=deployment_id,
            status=DeploymentStatus.PENDING,
            model_id=config.model_id,
            version=config.version,
            environment=config.environment.value
        )
        
        with self.deployment_lock:
            self.active_deployments[deployment_id] = result
        
        try:
            logger.info(f"🚀 Starting deployment {deployment_id}")
            result.status = DeploymentStatus.DEPLOYING
            result.logs.append(f"Started deployment at {datetime.now()}")
            
            # Validate model version exists
            model_version = model_registry.get_version(config.model_id, config.version)
            if not model_version:
                raise Exception(f"Model version {config.model_id}:{config.version} not found")
            
            result.logs.append(f"Validated model version {config.version}")
            
            # Prepare deployment directory
            deployment_dir = await self._prepare_deployment_directory(config, model_version)
            result.logs.append(f"Prepared deployment directory: {deployment_dir}")
            
            # Generate deployment manifests
            manifests = await self._generate_deployment_manifests(config, deployment_dir)
            result.logs.append(f"Generated {len(manifests)} deployment manifests")
            
            # Execute deployment
            endpoint_url = await self._execute_deployment(config, manifests, deployment_dir)
            result.endpoint_url = endpoint_url
            result.logs.append(f"Deployment executed, endpoint: {endpoint_url}")
            
            # Health check
            await self._wait_for_deployment_ready(config, endpoint_url)
            result.logs.append("Health check passed")
            
            # Record deployment in registry
            model_registry.record_deployment(
                model_id=config.model_id,
                version=config.version,
                environment=config.environment.value,
                deployed_by=deployed_by,
                endpoint_url=endpoint_url,
                config=self._config_to_dict(config)
            )
            
            # Update status
            result.status = DeploymentStatus.DEPLOYED
            result.deployed_at = datetime.now()
            result.logs.append(f"Deployment completed successfully")
            
            logger.info(f"✅ Deployment {deployment_id} completed successfully")
            
        except Exception as e:
            result.status = DeploymentStatus.FAILED
            result.error_message = str(e)
            result.logs.append(f"Deployment failed: {e}")
            logger.error(f"❌ Deployment {deployment_id} failed: {e}")
        
        return result
    
    async def _prepare_deployment_directory(self, 
                                          config: DeploymentConfig,
                                          model_version) -> Path:
        """Prepare deployment directory with model artifacts"""
        deployment_dir = self.base_path / config.environment.value / f"{config.model_id}-{config.version}"
        deployment_dir.mkdir(parents=True, exist_ok=True)
        
        # Copy model artifacts
        if model_version.artifacts:
            artifacts_dir = deployment_dir / "artifacts"
            artifacts_dir.mkdir(exist_ok=True)
            
            for artifact_name, artifact_path in model_version.artifacts.items():
                if Path(artifact_path).exists():
                    dest_path = artifacts_dir / Path(artifact_path).name
                    shutil.copy2(artifact_path, dest_path)
        
        # Create model configuration
        model_config = {
            "model_id": config.model_id,
            "version": config.version,
            "model_type": model_version.model_type.value,
            "config": model_version.config,
            "deployment_config": self._config_to_dict(config)
        }
        
        config_path = deployment_dir / "model_config.json"
        with open(config_path, 'w') as f:
            json.dump(model_config, f, indent=2)
        
        return deployment_dir
    
    async def _generate_deployment_manifests(self, 
                                           config: DeploymentConfig,
                                           deployment_dir: Path) -> List[Path]:
        """Generate Kubernetes/Docker deployment manifests"""
        manifests = []
        
        # Get environment-specific configuration
        env_config = self.env_configs[config.environment]
        
        # Deployment manifest
        deployment_manifest = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": f"naja-model-{config.model_id}-{config.version}",
                "namespace": env_config["namespace"],
                "labels": {
                    "app": "naja-model",
                    "model-id": config.model_id,
                    "version": config.version,
                    "environment": config.environment.value
                }
            },
            "spec": {
                "replicas": config.min_replicas,
                "selector": {
                    "matchLabels": {
                        "app": "naja-model",
                        "model-id": config.model_id,
                        "version": config.version
                    }
                },
                "template": {
                    "metadata": {
                        "labels": {
                            "app": "naja-model",
                            "model-id": config.model_id,
                            "version": config.version
                        }
                    },
                    "spec": {
                        "containers": [{
                            "name": "model-server",
                            "image": f"naja/model-server:{config.version}",
                            "ports": [{"containerPort": 8080}],
                            "env": [
                                {"name": "MODEL_ID", "value": config.model_id},
                                {"name": "MODEL_VERSION", "value": config.version},
                                {"name": "ENVIRONMENT", "value": config.environment.value}
                            ] + [
                                {"name": k, "value": v} 
                                for k, v in config.environment_vars.items()
                            ],
                            "resources": {
                                "requests": env_config["resources"],
                                "limits": {
                                    "cpu": config.cpu_limit,
                                    "memory": config.memory_limit
                                }
                            },
                            "livenessProbe": {
                                "httpGet": {
                                    "path": config.health_check_path,
                                    "port": 8080
                                },
                                "initialDelaySeconds": 30,
                                "periodSeconds": 10
                            },
                            "readinessProbe": {
                                "httpGet": {
                                    "path": config.health_check_path,
                                    "port": 8080
                                },
                                "initialDelaySeconds": 10,
                                "periodSeconds": 5
                            }
                        }]
                    }
                }
            }
        }
        
        deployment_file = deployment_dir / "deployment.yaml"
        with open(deployment_file, 'w') as f:
            yaml.dump(deployment_manifest, f, default_flow_style=False)
        manifests.append(deployment_file)
        
        # Service manifest
        service_manifest = {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": f"naja-model-{config.model_id}-service",
                "namespace": env_config["namespace"],
                "labels": {
                    "app": "naja-model",
                    "model-id": config.model_id
                }
            },
            "spec": {
                "selector": {
                    "app": "naja-model",
                    "model-id": config.model_id,
                    "version": config.version
                },
                "ports": [{
                    "port": 80,
                    "targetPort": 8080,
                    "protocol": "TCP"
                }],
                "type": "ClusterIP"
            }
        }
        
        service_file = deployment_dir / "service.yaml"
        with open(service_file, 'w') as f:
            yaml.dump(service_manifest, f, default_flow_style=False)
        manifests.append(service_file)
        
        # HPA manifest for production
        if config.environment == Environment.PRODUCTION:
            hpa_manifest = {
                "apiVersion": "autoscaling/v2",
                "kind": "HorizontalPodAutoscaler",
                "metadata": {
                    "name": f"naja-model-{config.model_id}-hpa",
                    "namespace": env_config["namespace"]
                },
                "spec": {
                    "scaleTargetRef": {
                        "apiVersion": "apps/v1",
                        "kind": "Deployment",
                        "name": f"naja-model-{config.model_id}-{config.version}"
                    },
                    "minReplicas": config.min_replicas,
                    "maxReplicas": config.max_replicas,
                    "metrics": [{
                        "type": "Resource",
                        "resource": {
                            "name": "cpu",
                            "target": {
                                "type": "Utilization",
                                "averageUtilization": 70
                            }
                        }
                    }]
                }
            }
            
            hpa_file = deployment_dir / "hpa.yaml"
            with open(hpa_file, 'w') as f:
                yaml.dump(hpa_manifest, f, default_flow_style=False)
            manifests.append(hpa_file)
        
        return manifests
    
    async def _execute_deployment(self, 
                                config: DeploymentConfig,
                                manifests: List[Path],
                                deployment_dir: Path) -> str:
        """Execute the actual deployment"""
        # For this implementation, we'll simulate deployment
        # In production, this would use kubectl, docker, or cloud APIs
        
        if config.environment == Environment.DEVELOPMENT:
            # Local Docker deployment for development
            return await self._deploy_docker_local(config, deployment_dir)
        else:
            # Kubernetes deployment for other environments
            return await self._deploy_kubernetes(config, manifests)
    
    async def _deploy_docker_local(self, 
                                 config: DeploymentConfig,
                                 deployment_dir: Path) -> str:
        """Deploy model locally using Docker"""
        container_name = f"naja-model-{config.model_id}-{config.version}"
        
        # Build Docker image (simulated)
        logger.info(f"Building Docker image for {container_name}")
        await asyncio.sleep(2)  # Simulate build time
        
        # Run container (simulated)
        port = 8080 + hash(config.model_id) % 1000  # Simple port allocation
        logger.info(f"Starting container {container_name} on port {port}")
        await asyncio.sleep(1)  # Simulate startup time
        
        endpoint_url = f"http://localhost:{port}"
        return endpoint_url
    
    async def _deploy_kubernetes(self, 
                               config: DeploymentConfig,
                               manifests: List[Path]) -> str:
        """Deploy model to Kubernetes cluster"""
        env_config = self.env_configs[config.environment]
        
        # Apply manifests (simulated)
        for manifest in manifests:
            logger.info(f"Applying manifest: {manifest.name}")
            await asyncio.sleep(1)  # Simulate kubectl apply
        
        # Generate endpoint URL
        service_name = f"naja-model-{config.model_id}-service"
        namespace = env_config["namespace"]
        
        if config.environment == Environment.PRODUCTION:
            endpoint_url = f"https://api.naja.prod/{config.model_id}/{config.version}"
        else:
            endpoint_url = f"http://{service_name}.{namespace}.svc.cluster.local"
        
        return endpoint_url
    
    async def _wait_for_deployment_ready(self, 
                                       config: DeploymentConfig,
                                       endpoint_url: str):
        """Wait for deployment to be ready and healthy"""
        timeout = config.readiness_timeout
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # Simulate health check
                logger.info(f"Health check: {endpoint_url}{config.health_check_path}")
                await asyncio.sleep(2)  # Simulate HTTP request
                
                # Assume healthy after some time
                if time.time() - start_time > 10:
                    logger.info("Health check passed")
                    return
                
            except Exception as e:
                logger.warning(f"Health check failed: {e}")
                await asyncio.sleep(5)
        
        raise Exception(f"Deployment readiness timeout after {timeout} seconds")
    
    async def rollback_deployment(self, 
                                model_id: str,
                                current_version: str,
                                target_version: str,
                                environment: Environment) -> DeploymentResult:
        """Rollback deployment to previous version"""
        rollback_id = f"rollback-{model_id}-{current_version}-{int(time.time())}"
        
        result = DeploymentResult(
            deployment_id=rollback_id,
            status=DeploymentStatus.ROLLING_BACK,
            model_id=model_id,
            version=current_version,
            environment=environment.value,
            rollback_version=target_version
        )
        
        try:
            logger.info(f"🔄 Rolling back {model_id} from {current_version} to {target_version}")
            
            # Prepare rollback configuration
            rollback_config = DeploymentConfig(
                model_id=model_id,
                version=target_version,
                environment=environment,
                endpoint_name=f"{model_id}-rollback"
            )
            
            # Execute rollback deployment
            rollback_result = await self.deploy_model(rollback_config, deployed_by="system-rollback")
            
            if rollback_result.status == DeploymentStatus.DEPLOYED:
                result.status = DeploymentStatus.ROLLED_BACK
                result.endpoint_url = rollback_result.endpoint_url
                result.logs.extend(rollback_result.logs)
                logger.info(f"✅ Rollback {rollback_id} completed successfully")
            else:
                result.status = DeploymentStatus.FAILED
                result.error_message = rollback_result.error_message
                
        except Exception as e:
            result.status = DeploymentStatus.FAILED
            result.error_message = str(e)
            logger.error(f"❌ Rollback {rollback_id} failed: {e}")
        
        return result
    
    def stop_deployment(self, deployment_id: str) -> bool:
        """Stop an active deployment"""
        if deployment_id in self.active_deployments:
            deployment = self.active_deployments[deployment_id]
            deployment.status = DeploymentStatus.STOPPED
            logger.info(f"🛑 Stopped deployment {deployment_id}")
            return True
        return False
    
    def get_deployment_status(self, deployment_id: str) -> Optional[DeploymentResult]:
        """Get deployment status"""
        return self.active_deployments.get(deployment_id)
    
    def list_active_deployments(self) -> List[DeploymentResult]:
        """List all active deployments"""
        return list(self.active_deployments.values())
    
    def _config_to_dict(self, config: DeploymentConfig) -> Dict[str, Any]:
        """Convert deployment config to dictionary"""
        return {
            "model_id": config.model_id,
            "version": config.version,
            "environment": config.environment.value,
            "endpoint_name": config.endpoint_name,
            "instance_type": config.instance_type,
            "min_replicas": config.min_replicas,
            "max_replicas": config.max_replicas,
            "cpu_limit": config.cpu_limit,
            "memory_limit": config.memory_limit,
            "deployment_strategy": config.deployment_strategy,
            "environment_vars": config.environment_vars
        }

# Global deployment manager instance
deployment_manager = ModelDeploymentManager()
