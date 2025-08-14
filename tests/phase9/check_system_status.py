"""
FASE 9 - Status do Sistema
==========================

Script para verificar rapidamente o status de todos os componentes
"""

import logging
from datetime import datetime
import json

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_system_status():
    """Verifica status de todos os componentes"""
    
    print("🔍 VERIFICAÇÃO DE STATUS DO SISTEMA - FASE 9")
    print("=" * 55)
    print(f"📅 Data/Hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print()
    
    status_report = {
        "timestamp": datetime.now().isoformat(),
        "components": {}
    }
    
    # Verificar MLOps Components
    print("🔧 COMPONENTES MLOPS:")
    
    components_to_test = [
        ("Model Registry", "src.mlops.model_registry", "ModelRegistry"),
        ("Basic Monitor", "src.mlops.basic_monitor", "BasicMonitor"),
        ("Execution Tracer", "src.mlops.execution_tracer", "ExecutionTracer"),
        ("Maintenance Manager", "src.mlops.maintenance_manager", "MaintenanceManager"),
        ("Deployment Manager", "src.mlops.model_deployment_manager", "ModelDeploymentManager")
    ]
    
    for name, module_path, class_name in components_to_test:
        try:
            module = __import__(module_path, fromlist=[class_name])
            component_class = getattr(module, class_name)
            instance = component_class()
            
            status_report["components"][name.lower().replace(" ", "_")] = {
                "status": "operational",
                "module": module_path,
                "class": class_name
            }
            
            print(f"   ✅ {name}: OPERACIONAL")
            
        except Exception as e:
            status_report["components"][name.lower().replace(" ", "_")] = {
                "status": "error",
                "error": str(e),
                "module": module_path
            }
            print(f"   ❌ {name}: ERRO - {e}")
    
    print()
    
    # Verificar RAG System
    print("🤖 SISTEMA RAG:")
    try:
        from src.rag.enhanced_rag_system import EnhancedRAGSystem
        rag = EnhancedRAGSystem()
        
        status_report["components"]["rag_system"] = {
            "status": "operational",
            "module": "src.rag.enhanced_rag_system"
        }
        print("   ✅ Enhanced RAG System: OPERACIONAL")
        
    except Exception as e:
        status_report["components"]["rag_system"] = {
            "status": "error",
            "error": str(e)
        }
        print(f"   ❌ Enhanced RAG System: ERRO - {e}")
    
    print()
    
    # Verificar API (importação apenas)
    print("🌐 API SYSTEM:")
    try:
        from src.api.main import app
        status_report["components"]["main_api"] = {
            "status": "importable",
            "note": "Import successful but runtime not tested"
        }
        print("   ⚠️ Main API: IMPORTÁVEL (runtime não testado)")
    except Exception as e:
        status_report["components"]["main_api"] = {
            "status": "import_error",
            "error": str(e)
        }
        print(f"   ❌ Main API: ERRO DE IMPORTAÇÃO - {e}")
    
    try:
        from src.api.simple_main import app as simple_app
        status_report["components"]["simple_api"] = {
            "status": "available",
            "note": "Simplified API for testing"
        }
        print("   ✅ Simple API: DISPONÍVEL")
    except Exception as e:
        print(f"   ❌ Simple API: ERRO - {e}")
    
    print()
    
    # Verificar Health Checks
    print("🏥 HEALTH CHECKS:")
    try:
        from src.mlops.basic_monitor import BasicMonitor
        monitor = BasicMonitor()
        health_status = monitor.health_check()
        
        overall_status = health_status.get('overall_status', 'unknown')
        checks_count = len(health_status.get('checks', {}))
        
        status_report["health_checks"] = {
            "overall_status": overall_status,
            "checks_configured": checks_count,
            "details": health_status
        }
        
        print(f"   📊 Status Geral: {overall_status.upper()}")
        print(f"   🔍 Health Checks Configurados: {checks_count}")
        
        # Mostrar detalhes dos checks
        for check_name, check_result in health_status.get('checks', {}).items():
            status_icon = "✅" if check_result.get('healthy', False) else "⚠️"
            print(f"   {status_icon} {check_name}: {check_result.get('message', 'No message')}")
        
    except Exception as e:
        print(f"   ❌ Health Checks: ERRO - {e}")
    
    print()
    
    # Resumo Final
    print("📋 RESUMO FINAL:")
    
    operational_count = sum(1 for comp in status_report["components"].values() 
                          if comp.get("status") in ["operational", "available"])
    total_components = len(status_report["components"])
    
    success_rate = (operational_count / total_components * 100) if total_components > 0 else 0
    
    print(f"   🔧 Componentes Operacionais: {operational_count}/{total_components}")
    print(f"   📊 Taxa de Sucesso: {success_rate:.1f}%")
    
    if success_rate >= 80:
        overall_status = "🎉 SISTEMA SAUDÁVEL"
    elif success_rate >= 60:
        overall_status = "✅ SISTEMA FUNCIONAL"
    elif success_rate >= 40:
        overall_status = "⚠️ SISTEMA COM PROBLEMAS"
    else:
        overall_status = "❌ SISTEMA CRÍTICO"
    
    print(f"   🎯 Status Geral: {overall_status}")
    
    print()
    print("=" * 55)
    print("📁 Para detalhes completos, veja: PHASE9_FINAL_REPORT.md")
    print("🚀 Para executar testes: python run_phase9_simple.py")
    print("=" * 55)
    
    # Salvar relatório JSON
    with open("system_status.json", "w") as f:
        json.dump(status_report, f, indent=2, default=str)
    
    return status_report

if __name__ == "__main__":
    check_system_status()
