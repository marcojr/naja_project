"""
PHASE 8.4 - Basic Monitoring (Error Logs, Fallback)
===================================================

Basic monitoring system with error detection, alerting, and automatic fallback mechanisms.
Provides health checks, performance monitoring, and system resilience.
"""

import logging
import asyncio
import json
import smtplib
from typing import Dict, List, Optional, Any, Callable, Tuple
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field
from pathlib import Path
import threading
import time
import psutil
import requests
import smtplib
try:
    from email.mime.text import MIMEText as MimeText
    from email.mime.multipart import MIMEMultipart as MimeMultipart
except ImportError:
    # Fallback for older Python versions
    MimeText = None
    MimeMultipart = None

from .execution_tracer import execution_tracer, LogLevel, ComponentType

logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class MonitoringStatus(Enum):
    """System monitoring status"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    DOWN = "down"

class FallbackStrategy(Enum):
    """Fallback strategies"""
    RETRY = "retry"
    FAILOVER = "failover"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    CIRCUIT_BREAKER = "circuit_breaker"

@dataclass
class HealthCheck:
    """Health check configuration"""
    name: str
    check_function: Callable[[], Tuple[bool, str]]
    interval_seconds: int = 60
    timeout_seconds: int = 10
    failure_threshold: int = 3
    success_threshold: int = 2
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    last_check_time: Optional[datetime] = None
    consecutive_failures: int = 0
    consecutive_successes: int = 0

@dataclass
class Alert:
    """System alert"""
    alert_id: str
    severity: AlertSeverity
    component: str
    message: str
    timestamp: datetime
    details: Dict[str, Any] = field(default_factory=dict)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None

@dataclass
class FallbackConfig:
    """Fallback configuration"""
    component: str
    strategy: FallbackStrategy
    enabled: bool = True
    max_retries: int = 3
    retry_delay_seconds: int = 5
    timeout_seconds: int = 30
    fallback_endpoint: Optional[str] = None
    fallback_model: Optional[str] = None
    circuit_breaker_threshold: int = 5
    circuit_breaker_window_seconds: int = 300

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_io: Dict[str, int]
    active_connections: int
    response_time_ms: float
    error_rate: float
    throughput_rps: float

class BasicMonitor:
    """Basic monitoring system with error detection and fallback"""
    
    def __init__(self, 
                 alert_email: str = None,
                 smtp_config: Dict[str, Any] = None):
        self.alert_email = alert_email
        self.smtp_config = smtp_config or {}
        
        self.health_checks: Dict[str, HealthCheck] = {}
        self.alerts: List[Alert] = []
        self.fallback_configs: Dict[str, FallbackConfig] = {}
        self.system_metrics: List[SystemMetrics] = []
        
        self._monitoring_active = False
        self._monitor_thread = None
        self._lock = threading.Lock()
        
        # Circuit breaker states
        self._circuit_breakers: Dict[str, Dict[str, Any]] = {}
        
        # Performance tracking
        self._request_times: List[float] = []
        self._error_counts: Dict[str, int] = {}
        
        self._setup_default_health_checks()
        self._setup_default_fallbacks()
        
        logger.info("🔍 Basic Monitor initialized")
    
    def _setup_default_health_checks(self):
        """Setup default system health checks"""
        
        def check_cpu_usage() -> Tuple[bool, str]:
            """Check CPU usage"""
            cpu_percent = psutil.cpu_percent(interval=1)
            if cpu_percent > 90:
                return False, f"High CPU usage: {cpu_percent:.1f}%"
            elif cpu_percent > 80:
                return True, f"CPU usage warning: {cpu_percent:.1f}%"
            return True, f"CPU usage normal: {cpu_percent:.1f}%"
        
        def check_memory_usage() -> Tuple[bool, str]:
            """Check memory usage"""
            memory = psutil.virtual_memory()
            if memory.percent > 90:
                return False, f"High memory usage: {memory.percent:.1f}%"
            elif memory.percent > 80:
                return True, f"Memory usage warning: {memory.percent:.1f}%"
            return True, f"Memory usage normal: {memory.percent:.1f}%"
        
        def check_disk_space() -> Tuple[bool, str]:
            """Check disk space"""
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            if disk_percent > 90:
                return False, f"Low disk space: {disk_percent:.1f}% used"
            elif disk_percent > 80:
                return True, f"Disk space warning: {disk_percent:.1f}% used"
            return True, f"Disk space normal: {disk_percent:.1f}% used"
        
        def check_api_health() -> Tuple[bool, str]:
            """Check API health"""
            try:
                # Tentar diferentes endpoints de API
                api_urls = [
                    "http://localhost:8000/health",  # Simple API
                    "http://localhost:8000/",        # Root endpoint
                    "http://localhost:8080/api/v1/health"  # Original endpoint
                ]
                
                for url in api_urls:
                    try:
                        response = requests.get(url, timeout=2)
                        if response.status_code == 200:
                            return True, f"API responding normally at {url}"
                    except:
                        continue
                
                return False, "No API endpoints responding"
            except Exception as e:
                return False, f"API check failed: {str(e)}"
        
        # Register default health checks
        self.register_health_check("cpu_usage", check_cpu_usage, interval_seconds=30)
        self.register_health_check("memory_usage", check_memory_usage, interval_seconds=30)
        self.register_health_check("disk_space", check_disk_space, interval_seconds=300)  # 5 minutes
        self.register_health_check("api_health", check_api_health, interval_seconds=60)
    
    def _setup_default_fallbacks(self):
        """Setup default fallback configurations"""
        # API endpoint fallback
        self.register_fallback(
            component="api_endpoints",
            strategy=FallbackStrategy.RETRY,
            max_retries=3,
            retry_delay_seconds=2
        )
        
        # Model inference fallback
        self.register_fallback(
            component="model_inference",
            strategy=FallbackStrategy.GRACEFUL_DEGRADATION,
            max_retries=2,
            fallback_model="simple_summarizer"
        )
        
        # Database connection fallback
        self.register_fallback(
            component="database",
            strategy=FallbackStrategy.CIRCUIT_BREAKER,
            circuit_breaker_threshold=5,
            circuit_breaker_window_seconds=300
        )
    
    def register_health_check(self,
                            name: str,
                            check_function: Callable[[], Tuple[bool, str]],
                            interval_seconds: int = 60,
                            failure_threshold: int = 3,
                            **kwargs):
        """Register a new health check"""
        health_check = HealthCheck(
            name=name,
            check_function=check_function,
            interval_seconds=interval_seconds,
            failure_threshold=failure_threshold,
            **kwargs
        )
        
        with self._lock:
            self.health_checks[name] = health_check
        
        logger.info(f"📋 Registered health check: {name}")
    
    def register_fallback(self,
                         component: str,
                         strategy: FallbackStrategy,
                         **kwargs):
        """Register fallback configuration for a component"""
        fallback_config = FallbackConfig(
            component=component,
            strategy=strategy,
            **kwargs
        )
        
        with self._lock:
            self.fallback_configs[component] = fallback_config
            # Initialize circuit breaker state
            self._circuit_breakers[component] = {
                "state": "closed",  # closed, open, half_open
                "failure_count": 0,
                "last_failure_time": None,
                "next_attempt_time": None
            }
        
        logger.info(f"🔄 Registered fallback for {component}: {strategy.value}")
    
    def start_monitoring(self):
        """Start the monitoring system"""
        if self._monitoring_active:
            logger.warning("Monitoring already active")
            return
        
        self._monitoring_active = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        
        logger.info("🔍 Monitoring started")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self._monitoring_active = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        
        logger.info("⏹️ Monitoring stopped")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        last_check_times = {}
        
        while self._monitoring_active:
            try:
                current_time = time.time()
                
                # Run health checks
                for name, health_check in self.health_checks.items():
                    if not health_check.enabled:
                        continue
                    
                    last_check = last_check_times.get(name, 0)
                    if current_time - last_check >= health_check.interval_seconds:
                        self._run_health_check(health_check)
                        last_check_times[name] = current_time
                
                # Collect system metrics
                self._collect_system_metrics()
                
                # Check for error patterns
                self._analyze_error_patterns()
                
                time.sleep(10)  # Base monitoring interval
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(30)  # Longer wait on error
    
    def _run_health_check(self, health_check: HealthCheck):
        """Run a single health check"""
        try:
            start_time = time.time()
            is_healthy, message = health_check.check_function()
            check_duration = time.time() - start_time
            
            if check_duration > health_check.timeout_seconds:
                self._create_alert(
                    AlertSeverity.MEDIUM,
                    health_check.name,
                    f"Health check timeout: {check_duration:.1f}s > {health_check.timeout_seconds}s"
                )
            
            if not is_healthy:
                self._handle_health_check_failure(health_check, message)
            else:
                self._handle_health_check_success(health_check, message)
                
        except Exception as e:
            self._handle_health_check_failure(
                health_check, 
                f"Health check exception: {str(e)}"
            )
    
    def _handle_health_check_failure(self, health_check: HealthCheck, message: str):
        """Handle health check failure"""
        # Increment failure count (simplified)
        failure_count = getattr(health_check, '_failure_count', 0) + 1
        health_check._failure_count = failure_count
        
        if failure_count >= health_check.failure_threshold:
            severity = AlertSeverity.HIGH if "critical" in health_check.name.lower() else AlertSeverity.MEDIUM
            self._create_alert(severity, health_check.name, message)
            
            # Trigger fallback if configured
            if health_check.name in self.fallback_configs:
                self._trigger_fallback(health_check.name, message)
        
        execution_tracer.log(
            LogLevel.WARNING,
            ComponentType.SYSTEM,
            health_check.name,
            f"Health check failed: {message}",
            details={"failure_count": failure_count}
        )
    
    def _handle_health_check_success(self, health_check: HealthCheck, message: str):
        """Handle health check success"""
        # Reset failure count
        health_check._failure_count = 0
        
        execution_tracer.log(
            LogLevel.DEBUG,
            ComponentType.SYSTEM,
            health_check.name,
            f"Health check passed: {message}"
        )
    
    def _collect_system_metrics(self):
        """Collect system performance metrics"""
        try:
            # CPU and memory
            cpu_percent = psutil.cpu_percent(interval=None)
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # Network I/O
            network = psutil.net_io_counters()
            network_io = {
                "bytes_sent": network.bytes_sent,
                "bytes_recv": network.bytes_recv
            }
            
            # Calculate response time and error rate
            avg_response_time = sum(self._request_times[-100:]) / len(self._request_times[-100:]) if self._request_times else 0
            total_errors = sum(self._error_counts.values())
            error_rate = (total_errors / max(len(self._request_times), 1)) * 100
            
            metrics = SystemMetrics(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                disk_percent=disk_percent,
                network_io=network_io,
                active_connections=len(psutil.net_connections()),
                response_time_ms=avg_response_time * 1000,
                error_rate=error_rate,
                throughput_rps=len(self._request_times[-60:])  # Requests in last minute
            )
            
            with self._lock:
                self.system_metrics.append(metrics)
                # Keep only last 1000 metrics
                if len(self.system_metrics) > 1000:
                    self.system_metrics = self.system_metrics[-1000:]
        
        except Exception as e:
            logger.error(f"Failed to collect system metrics: {e}")
    
    def _analyze_error_patterns(self):
        """Analyze error patterns and create alerts"""
        # Check error rate
        if self.system_metrics:
            latest_metrics = self.system_metrics[-1]
            
            if latest_metrics.error_rate > 10:  # 10% error rate
                self._create_alert(
                    AlertSeverity.HIGH,
                    "error_rate",
                    f"High error rate: {latest_metrics.error_rate:.1f}%"
                )
            
            if latest_metrics.response_time_ms > 5000:  # 5 second response time
                self._create_alert(
                    AlertSeverity.MEDIUM,
                    "response_time",
                    f"Slow response time: {latest_metrics.response_time_ms:.0f}ms"
                )
    
    def _create_alert(self, 
                     severity: AlertSeverity,
                     component: str,
                     message: str,
                     details: Dict[str, Any] = None):
        """Create and process an alert"""
        alert = Alert(
            alert_id=f"alert-{int(time.time())}-{component}",
            severity=severity,
            component=component,
            message=message,
            timestamp=datetime.now(),
            details=details or {}
        )
        
        with self._lock:
            self.alerts.append(alert)
            # Keep only last 1000 alerts
            if len(self.alerts) > 1000:
                self.alerts = self.alerts[-1000:]
        
        # Send notification
        self._send_alert_notification(alert)
        
        # Log alert
        execution_tracer.log(
            LogLevel.ERROR if severity in [AlertSeverity.HIGH, AlertSeverity.CRITICAL] else LogLevel.WARNING,
            ComponentType.SYSTEM,
            component,
            f"ALERT [{severity.value.upper()}]: {message}",
            details=details
        )
        
        logger.warning(f"🚨 ALERT [{severity.value.upper()}] {component}: {message}")
    
    def _send_alert_notification(self, alert: Alert):
        """Send alert notification via email"""
        if not self.alert_email or not self.smtp_config:
            return
        
        try:
            subject = f"NAJA Alert [{alert.severity.value.upper()}]: {alert.component}"
            
            body = f"""
            Alert Details:
            
            Severity: {alert.severity.value.upper()}
            Component: {alert.component}
            Message: {alert.message}
            Timestamp: {alert.timestamp}
            
            Details: {json.dumps(alert.details, indent=2)}
            
            Alert ID: {alert.alert_id}
            """
            
            msg = MimeMultipart()
            msg['From'] = self.smtp_config.get('from_email', 'naja@system.local')
            msg['To'] = self.alert_email
            msg['Subject'] = subject
            
            if MimeText:
                msg.attach(MimeText(body, 'plain'))
            else:
                logger.warning("MimeText not available, email body may be incomplete")
            
            server = smtplib.SMTP(
                self.smtp_config.get('host', 'localhost'),
                self.smtp_config.get('port', 587)
            )
            
            if self.smtp_config.get('use_tls', True):
                server.starttls()
            
            if 'username' in self.smtp_config:
                server.login(
                    self.smtp_config['username'],
                    self.smtp_config['password']
                )
            
            server.send_message(msg)
            server.quit()
            
            logger.info(f"📧 Alert notification sent for {alert.alert_id}")
            
        except Exception as e:
            logger.error(f"Failed to send alert notification: {e}")
    
    def _trigger_fallback(self, component: str, error_message: str):
        """Trigger fallback mechanism for a component"""
        if component not in self.fallback_configs:
            return
        
        config = self.fallback_configs[component]
        if not config.enabled:
            return
        
        strategy = config.strategy
        
        execution_tracer.log(
            LogLevel.WARNING,
            ComponentType.SYSTEM,
            component,
            f"Triggering fallback strategy: {strategy.value}",
            details={"error": error_message}
        )
        
        if strategy == FallbackStrategy.CIRCUIT_BREAKER:
            self._handle_circuit_breaker(component, config)
        elif strategy == FallbackStrategy.RETRY:
            self._handle_retry_fallback(component, config)
        elif strategy == FallbackStrategy.GRACEFUL_DEGRADATION:
            self._handle_graceful_degradation(component, config)
        elif strategy == FallbackStrategy.FAILOVER:
            self._handle_failover(component, config)
    
    def _handle_circuit_breaker(self, component: str, config: FallbackConfig):
        """Handle circuit breaker fallback"""
        breaker = self._circuit_breakers[component]
        current_time = time.time()
        
        breaker["failure_count"] += 1
        breaker["last_failure_time"] = current_time
        
        if breaker["failure_count"] >= config.circuit_breaker_threshold:
            if breaker["state"] != "open":
                breaker["state"] = "open"
                breaker["next_attempt_time"] = current_time + config.circuit_breaker_window_seconds
                
                self._create_alert(
                    AlertSeverity.HIGH,
                    component,
                    f"Circuit breaker opened for {component}"
                )
        
        logger.warning(f"🔌 Circuit breaker for {component}: {breaker['state']} (failures: {breaker['failure_count']})")
    
    def _handle_retry_fallback(self, component: str, config: FallbackConfig):
        """Handle retry fallback strategy"""
        logger.info(f"🔄 Retry fallback triggered for {component}")
        # Implementation would depend on specific component
        pass
    
    def _handle_graceful_degradation(self, component: str, config: FallbackConfig):
        """Handle graceful degradation fallback"""
        logger.info(f"⬇️ Graceful degradation triggered for {component}")
        if config.fallback_model:
            logger.info(f"Switching to fallback model: {config.fallback_model}")
        # Implementation would switch to simpler/cached responses
    
    def _handle_failover(self, component: str, config: FallbackConfig):
        """Handle failover fallback strategy"""
        logger.info(f"🔀 Failover triggered for {component}")
        if config.fallback_endpoint:
            logger.info(f"Switching to fallback endpoint: {config.fallback_endpoint}")
        # Implementation would redirect traffic to backup systems
    
    def record_request(self, response_time_seconds: float, error: bool = False, component: str = "api"):
        """Record request metrics for monitoring"""
        with self._lock:
            self._request_times.append(response_time_seconds)
            # Keep only last 1000 requests
            if len(self._request_times) > 1000:
                self._request_times = self._request_times[-1000:]
            
            if error:
                self._error_counts[component] = self._error_counts.get(component, 0) + 1
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get overall system health status"""
        status = MonitoringStatus.HEALTHY
        issues = []
        
        # Check recent alerts
        recent_alerts = [
            alert for alert in self.alerts[-10:]
            if not alert.resolved and alert.timestamp > datetime.now() - timedelta(minutes=30)
        ]
        
        critical_alerts = [a for a in recent_alerts if a.severity == AlertSeverity.CRITICAL]
        high_alerts = [a for a in recent_alerts if a.severity == AlertSeverity.HIGH]
        
        if critical_alerts:
            status = MonitoringStatus.DOWN
            issues.extend([f"CRITICAL: {a.message}" for a in critical_alerts])
        elif high_alerts:
            status = MonitoringStatus.CRITICAL
            issues.extend([f"HIGH: {a.message}" for a in high_alerts])
        elif recent_alerts:
            status = MonitoringStatus.WARNING
            issues.extend([f"WARNING: {a.message}" for a in recent_alerts])
        
        # Get latest metrics
        latest_metrics = self.system_metrics[-1] if self.system_metrics else None
        
        return {
            "status": status.value,
            "timestamp": datetime.now().isoformat(),
            "issues": issues,
            "recent_alerts": len(recent_alerts),
            "active_health_checks": len([hc for hc in self.health_checks.values() if hc.enabled]),
            "circuit_breakers": {
                component: breaker["state"] 
                for component, breaker in self._circuit_breakers.items()
            },
            "system_metrics": {
                "cpu_percent": latest_metrics.cpu_percent if latest_metrics else None,
                "memory_percent": latest_metrics.memory_percent if latest_metrics else None,
                "error_rate": latest_metrics.error_rate if latest_metrics else None,
                "response_time_ms": latest_metrics.response_time_ms if latest_metrics else None
            } if latest_metrics else {}
        }
    
    def get_alerts(self, 
                  resolved: bool = None,
                  severity: AlertSeverity = None,
                  component: str = None,
                  limit: int = 50) -> List[Alert]:
        """Get alerts with filters"""
        filtered_alerts = self.alerts
        
        if resolved is not None:
            filtered_alerts = [a for a in filtered_alerts if a.resolved == resolved]
        
        if severity:
            filtered_alerts = [a for a in filtered_alerts if a.severity == severity]
        
        if component:
            filtered_alerts = [a for a in filtered_alerts if a.component == component]
        
        return filtered_alerts[-limit:]
    
    def resolve_alert(self, alert_id: str, resolved_by: str = "system") -> bool:
        """Mark an alert as resolved"""
        for alert in self.alerts:
            if alert.alert_id == alert_id and not alert.resolved:
                alert.resolved = True
                alert.resolved_at = datetime.now()
                logger.info(f"✅ Resolved alert {alert_id}")
                return True
        return False
    
    def health_check(self) -> Dict[str, Any]:
        """Executa health check do sistema e retorna status"""
        try:
            status = {
                "overall_status": "healthy",
                "checks": {},
                "timestamp": datetime.now().isoformat(),
                "alerts_count": len([a for a in self.alerts if not a.resolved])
            }
            
            # Executar health checks registrados
            for name, health_check in self.health_checks.items():
                try:
                    is_healthy, message = health_check.check_function()
                    status["checks"][name] = {
                        "healthy": is_healthy,
                        "message": message,
                        "last_check": health_check.last_check_time.isoformat() if health_check.last_check_time else None
                    }
                    
                    if not is_healthy:
                        status["overall_status"] = "warning"
                        
                except Exception as e:
                    status["checks"][name] = {
                        "healthy": False,
                        "message": f"Health check failed: {e}",
                        "error": True
                    }
                    status["overall_status"] = "critical"
            
            return status
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "overall_status": "critical",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

# Global monitor instance
basic_monitor = BasicMonitor()
