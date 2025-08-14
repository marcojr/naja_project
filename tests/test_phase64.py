#!/usr/bin/env python3
"""
Testador dedicado para Fase 6.4 - Advanced Analytics
====================================================

Script para testar automaticamente todos os endpoints e funcionalidades
da Fase 6.4 sem precisar fazer múltiplos comandos manuais.
"""

import requests
import time
import json
from datetime import datetime
import sys
import subprocess
import os

class Phase64Tester:
    def __init__(self, base_url="http://localhost:8080"):
        self.base_url = base_url
        self.results = []
        
    def log(self, message, status="INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {status}: {message}")
        
    def test_endpoint(self, endpoint, expected_status=200, test_name=None):
        """Testa um endpoint específico"""
        if test_name is None:
            test_name = endpoint
            
        try:
            self.log(f"Testando {test_name}...")
            response = requests.get(f"{self.base_url}{endpoint}", timeout=10)
            
            result = {
                "test": test_name,
                "endpoint": endpoint,
                "status_code": response.status_code,
                "expected": expected_status,
                "success": response.status_code == expected_status,
                "response_size": len(response.content),
                "content_type": response.headers.get('content-type', 'unknown')
            }
            
            if result["success"]:
                self.log(f"✅ {test_name} - OK ({response.status_code})", "PASS")
            else:
                self.log(f"❌ {test_name} - FAIL ({response.status_code}, esperado {expected_status})", "FAIL")
                
            # Se for HTML e der erro, mostra um preview
            if response.status_code >= 400 and 'html' in response.headers.get('content-type', ''):
                preview = response.text[:200].replace('\n', ' ').strip()
                self.log(f"   Preview: {preview}...", "DEBUG")
                
            self.results.append(result)
            return result
            
        except requests.exceptions.RequestException as e:
            self.log(f"❌ {test_name} - ERRO DE CONEXÃO: {e}", "ERROR")
            result = {
                "test": test_name,
                "endpoint": endpoint,
                "status_code": 0,
                "expected": expected_status,
                "success": False,
                "error": str(e)
            }
            self.results.append(result)
            return result
    
    def check_server_running(self):
        """Verifica se o servidor está rodando"""
        self.log("Verificando se servidor está rodando...")
        try:
            response = requests.get(f"{self.base_url}/api/health", timeout=5)
            self.log(f"✅ Servidor rodando (porta 8080)", "OK")
            return True
        except:
            self.log(f"❌ Servidor não encontrado na porta 8080", "ERROR")
            return False
    
    def test_all_phase64_endpoints(self):
        """Testa todos os endpoints da Fase 6.4"""
        self.log("=" * 60)
        self.log("INICIANDO TESTES DA FASE 6.4 - ADVANCED ANALYTICS")
        self.log("=" * 60)
        
        if not self.check_server_running():
            self.log("Servidor não está rodando. Impossível continuar.", "FATAL")
            return False
        
        # Lista de testes
        tests = [
            # Endpoints básicos
            ("/", 200, "Homepage"),
            ("/api/health", 200, "Health Check"),
            
            # Endpoints de API
            ("/api/metrics/realtime", 200, "Real-time Metrics API"),
            
            # Páginas da Fase 6.4
            ("/analytics/advanced", 200, "🎯 Advanced Analytics Page"),
            ("/api/analytics/executive-report", 200, "Executive Report API"),
            ("/api/analytics/cost-forecast", 200, "Cost Forecast API"),
            
            # Outras páginas para comparação
            ("/analytics", 200, "Basic Analytics Page"),
        ]
        
        self.log(f"Executando {len(tests)} testes...")
        self.log("")
        
        for endpoint, expected_status, name in tests:
            self.test_endpoint(endpoint, expected_status, name)
            time.sleep(0.5)  # Pequena pausa entre testes
        
        self.show_summary()
        
    def show_summary(self):
        """Mostra resumo dos testes"""
        self.log("")
        self.log("=" * 60)
        self.log("RESUMO DOS TESTES")
        self.log("=" * 60)
        
        passed = sum(1 for r in self.results if r.get("success", False))
        total = len(self.results)
        
        self.log(f"Total de testes: {total}")
        self.log(f"Passou: {passed}")
        self.log(f"Falhou: {total - passed}")
        self.log(f"Taxa de sucesso: {passed/total*100:.1f}%")
        self.log("")
        
        # Detalhes dos testes falhados
        failed_tests = [r for r in self.results if not r.get("success", False)]
        if failed_tests:
            self.log("TESTES FALHADOS:")
            for test in failed_tests:
                error_msg = test.get('error', f'Status {test.get("status_code", "unknown")}')
                self.log(f"  ❌ {test['test']}: {error_msg}")
        
        # Destaque especial para o endpoint principal da Fase 6.4
        analytics_test = next((r for r in self.results if "Advanced Analytics" in r["test"]), None)
        if analytics_test:
            self.log("")
            self.log("🎯 RESULTADO PRINCIPAL - FASE 6.4:")
            if analytics_test["success"]:
                self.log("   ✅ Advanced Analytics Page está FUNCIONANDO!")
                self.log("   🎉 FASE 6.4 IMPLEMENTADA COM SUCESSO!")
            else:
                self.log("   ❌ Advanced Analytics Page está com PROBLEMAS")
                self.log("   🔧 FASE 6.4 PRECISA DE CORREÇÕES")
        
        self.log("=" * 60)

def main():
    """Função principal"""
    print("🚀 Testador da Fase 6.4 - Advanced Analytics")
    print("=" * 50)
    
    tester = Phase64Tester()
    
    # Verifica argumentos
    if len(sys.argv) > 1:
        if sys.argv[1] == "--quick":
            # Teste rápido só do endpoint principal
            tester.log("Modo RÁPIDO - testando só o endpoint principal")
            tester.check_server_running()
            tester.test_endpoint("/analytics/advanced", 200, "🎯 Advanced Analytics Page")
            tester.show_summary()
        elif sys.argv[1] == "--help":
            print("Uso:")
            print("  python test_phase64.py           # Teste completo")
            print("  python test_phase64.py --quick   # Teste rápido")
            print("  python test_phase64.py --help    # Esta ajuda")
            return
    else:
        # Teste completo
        tester.test_all_phase64_endpoints()

if __name__ == "__main__":
    main()
