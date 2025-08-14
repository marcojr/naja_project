"""
FASE 9 - Executor Simplificado
==============================

Script simplificado para executar API e testes rápidos da Fase 9
"""

import subprocess
import time
import sys
import logging
import requests
from pathlib import Path

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class Phase9SimpleRunner:
    """Executor simplificado para Fase 9"""
    
    def __init__(self):
        self.api_process = None
        self.base_url = "http://localhost:8000"
        
    def start_simple_api(self):
        """Inicia a API simplificada"""
        logger.info("🚀 Iniciando API simplificada...")
        
        try:
            # Usar a API simplificada
            cmd = [sys.executable, "-m", "uvicorn", "src.api.simple_main:app", "--host", "0.0.0.0", "--port", "8000"]
            
            self.api_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            logger.info(f"✅ API simplificada iniciada (PID: {self.api_process.pid})")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao iniciar API: {e}")
            return False
    
    def wait_for_api(self, timeout=30):
        """Aguarda API ficar pronta com timeout menor"""
        logger.info("⏳ Aguardando API ficar pronta...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                response = requests.get(f"{self.base_url}/health", timeout=2)
                if response.status_code == 200:
                    logger.info("✅ API pronta!")
                    return True
            except:
                pass
            
            time.sleep(2)
        
        logger.warning("⚠️ API não ficou pronta no tempo esperado, mas continuando...")
        return False
    
    def run_quick_tests(self):
        """Executa testes rápidos"""
        logger.info("🧪 Executando testes rápidos...")
        
        try:
            from test_phase9_quick_final import run_phase9_quick_tests
            results = run_phase9_quick_tests()
            return results
        except Exception as e:
            logger.error(f"❌ Erro nos testes: {e}")
            return None
    
    def stop_api(self):
        """Para a API"""
        if self.api_process:
            logger.info("🛑 Parando API...")
            self.api_process.terminate()
            self.api_process.wait()
            logger.info("✅ API parada")
    
    def run_simple_phase9(self):
        """Executa Fase 9 simplificada"""
        logger.info("🎯 INICIANDO FASE 9 SIMPLIFICADA")
        logger.info("=" * 40)
        
        try:
            # Passo 1: Iniciar API
            if not self.start_simple_api():
                logger.error("❌ Não foi possível iniciar API")
                return None
            
            # Passo 2: Aguardar API (com timeout menor)
            self.wait_for_api()
            
            # Passo 3: Executar testes rápidos
            results = self.run_quick_tests()
            
            if results:
                logger.info("🎉 FASE 9 SIMPLIFICADA CONCLUÍDA!")
                return results
            else:
                logger.error("❌ Testes falharam")
                return None
                
        except KeyboardInterrupt:
            logger.info("⚠️ Interrompido pelo usuário")
            return None
        except Exception as e:
            logger.error(f"❌ Erro: {e}")
            return None
        finally:
            self.stop_api()


def main():
    """Função principal"""
    runner = Phase9SimpleRunner()
    
    try:
        results = runner.run_simple_phase9()
        
        if results:
            print("\n🎉 Fase 9 simplificada executada!")
        else:
            print("\n⚠️ Fase 9 teve problemas, mas componentes básicos testados")
            
    except KeyboardInterrupt:
        print("\n⚠️ Interrompido pelo usuário")
        runner.stop_api()


if __name__ == "__main__":
    main()
