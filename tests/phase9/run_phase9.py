"""
FASE 9 - Script para executar e testar o sistema completo
========================================================

Este script inicializa a API e executa todos os testes da Fase 9
"""

import subprocess
import time
import sys
import threading
import logging
from pathlib import Path
import json
import requests

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Phase9SystemRunner:
    """Gerenciador para executar o sistema completo da Fase 9"""
    
    def __init__(self):
        self.api_process = None
        self.base_url = "http://localhost:8000"
        self.api_ready = False
        
    def start_api_server(self):
        """Inicia o servidor da API em background"""
        logger.info("🚀 Iniciando servidor da API...")
        
        try:
            # Comando para iniciar a API simplificada da Fase 9
            cmd = [sys.executable, "api_phase9.py"]
            
            # Iniciar processo em background
            self.api_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            logger.info(f"✅ Processo da API iniciado (PID: {self.api_process.pid})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao iniciar API: {e}")
            return False
    
    def wait_for_api_ready(self, timeout=60):
        """Aguarda a API ficar pronta"""
        logger.info("⏳ Aguardando API ficar pronta...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                response = requests.get(f"{self.base_url}/health", timeout=5)
                if response.status_code == 200:
                    self.api_ready = True
                    logger.info("✅ API está pronta!")
                    return True
            except:
                pass
            
            time.sleep(2)
        
        logger.error("❌ Timeout aguardando API ficar pronta")
        return False
    
    def stop_api_server(self):
        """Para o servidor da API"""
        if self.api_process:
            logger.info("🛑 Parando servidor da API...")
            self.api_process.terminate()
            self.api_process.wait()
            logger.info("✅ Servidor da API parado")
    
    def run_integration_tests(self):
        """Executa os testes de integração da Fase 9"""
        logger.info("🧪 Executando testes de integração...")
        
        try:
            from test_phase9_integration import run_phase9_tests
            results = run_phase9_tests()
            
            # Salvar resultados
            results_file = Path("phase9_integration_results.json")
            with open(results_file, "w") as f:
                json.dump(results, f, indent=2, default=str)
            
            logger.info(f"✅ Testes de integração concluídos. Resultados em: {results_file}")
            return results
            
        except Exception as e:
            logger.error(f"❌ Erro nos testes de integração: {e}")
            return None
    
    def run_performance_tests(self):
        """Executa os testes de performance da Fase 9"""
        logger.info("⚡ Executando testes de performance...")
        
        try:
            from test_phase9_performance import run_phase9_performance_tests
            results = run_phase9_performance_tests()
            
            # Salvar resultados
            results_file = Path("phase9_performance_results.json")
            with open(results_file, "w") as f:
                json.dump(results, f, indent=2, default=str)
            
            logger.info(f"✅ Testes de performance concluídos. Resultados em: {results_file}")
            return results
            
        except Exception as e:
            logger.error(f"❌ Erro nos testes de performance: {e}")
            return None
    
    def generate_final_report(self, integration_results, performance_results):
        """Gera relatório final da Fase 9"""
        logger.info("📊 Gerando relatório final da Fase 9...")
        
        report = {
            "phase": 9,
            "timestamp": time.time(),
            "summary": {
                "integration_tests": "completed" if integration_results else "failed",
                "performance_tests": "completed" if performance_results else "failed",
                "overall_status": "success" if (integration_results and performance_results) else "partial"
            },
            "integration_results": integration_results,
            "performance_results": performance_results,
            "recommendations": []
        }
        
        # Adicionar recomendações baseadas nos resultados
        if performance_results and 'response_time_distribution' in performance_results:
            rt_stats = performance_results['response_time_distribution']
            if 'mean' in rt_stats and rt_stats['mean'] > 1.0:
                report['recommendations'].append("Consider optimizing response times (avg > 1s)")
        
        if performance_results and 'memory_patterns' in performance_results:
            memory_info = performance_results['memory_patterns']
            if memory_info.get('memory_stability') == 'growing':
                report['recommendations'].append("Monitor memory usage - potential memory leak detected")
        
        if integration_results and 'tests' in integration_results:
            failed_tests = []
            for test_name, test_result in integration_results['tests'].items():
                if isinstance(test_result, dict):
                    if 'success_rate' in test_result and test_result['success_rate'] < 80:
                        failed_tests.append(test_name)
                    elif 'monitoring_active' in test_result and not test_result['monitoring_active']:
                        failed_tests.append(test_name)
            
            if failed_tests:
                report['recommendations'].append(f"Review failed/low-performance tests: {', '.join(failed_tests)}")
        
        if not report['recommendations']:
            report['recommendations'].append("System performing well - ready for production")
        
        # Salvar relatório
        report_file = Path("phase9_final_report.json")
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2, default=str)
        
        # Exibir resumo
        logger.info("\n" + "=" * 60)
        logger.info("📋 RELATÓRIO FINAL DA FASE 9")
        logger.info("=" * 60)
        logger.info(f"Status Geral: {report['summary']['overall_status'].upper()}")
        logger.info(f"Testes de Integração: {report['summary']['integration_tests'].upper()}")
        logger.info(f"Testes de Performance: {report['summary']['performance_tests'].upper()}")
        logger.info("\n📝 Recomendações:")
        for rec in report['recommendations']:
            logger.info(f"   • {rec}")
        logger.info(f"\n📁 Relatório completo salvo em: {report_file}")
        logger.info("=" * 60)
        
        return report
    
    def run_complete_phase9(self):
        """Executa a Fase 9 completa"""
        logger.info("🎯 INICIANDO FASE 9 COMPLETA - VALIDAÇÃO FINAL DO SISTEMA")
        logger.info("=" * 70)
        
        integration_results = None
        performance_results = None
        
        try:
            # Passo 1: Iniciar API
            if not self.start_api_server():
                logger.error("❌ Falha ao iniciar API - abortando testes")
                return None
            
            # Passo 2: Aguardar API ficar pronta
            if not self.wait_for_api_ready():
                logger.error("❌ API não ficou pronta - abortando testes")
                return None
            
            # Passo 3: Executar testes de integração
            integration_results = self.run_integration_tests()
            
            # Passo 4: Executar testes de performance
            performance_results = self.run_performance_tests()
            
            # Passo 5: Gerar relatório final
            final_report = self.generate_final_report(integration_results, performance_results)
            
            logger.info("🎉 FASE 9 CONCLUÍDA COM SUCESSO!")
            return final_report
            
        except KeyboardInterrupt:
            logger.info("⚠️ Testes interrompidos pelo usuário")
            return None
        except Exception as e:
            logger.error(f"❌ Erro durante execução da Fase 9: {e}")
            return None
        finally:
            # Sempre parar a API
            self.stop_api_server()


def main():
    """Função principal"""
    runner = Phase9SystemRunner()
    
    try:
        report = runner.run_complete_phase9()
        
        if report:
            print("\n✅ Fase 9 executada com sucesso!")
            print(f"📊 Status: {report['summary']['overall_status']}")
        else:
            print("\n❌ Fase 9 não foi concluída com sucesso")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n⚠️ Execução interrompida pelo usuário")
        runner.stop_api_server()
        sys.exit(1)


if __name__ == "__main__":
    main()
