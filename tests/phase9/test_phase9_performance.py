"""
FASE 9 - Testes de Performance Avançados
========================================

Testes detalhados de performance para diferentes cenários de uso
"""

import asyncio
import time
import statistics
import threading
import psutil
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class Phase9PerformanceTester:
    """Tester especializado em performance para Fase 9"""
    
    def __init__(self):
        self.base_url = "http://localhost:8000"
        self.results = {}
        
    def measure_system_resources(self):
        """Mede recursos do sistema durante os testes"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'memory_used_mb': psutil.virtual_memory().used / 1024 / 1024,
            'disk_usage_percent': psutil.disk_usage('.').percent
        }
    
    def test_response_time_distribution(self):
        """Testa distribuição de tempos de resposta"""
        logger.info("📊 Testando distribuição de tempos de resposta...")
        
        import requests
        
        response_times = []
        num_requests = 50
        
        for i in range(num_requests):
            try:
                start_time = time.time()
                response = requests.post(
                    f"{self.base_url}/rag/search",
                    json={"query": f"test query {i}", "limit": 5},
                    timeout=10
                )
                end_time = time.time()
                
                if response.status_code == 200:
                    response_times.append(end_time - start_time)
                    
            except Exception as e:
                logger.warning(f"Request {i} failed: {e}")
        
        if response_times:
            stats = {
                'count': len(response_times),
                'mean': statistics.mean(response_times),
                'median': statistics.median(response_times),
                'min': min(response_times),
                'max': max(response_times),
                'std_dev': statistics.stdev(response_times) if len(response_times) > 1 else 0
            }
            
            # Calcular percentis
            sorted_times = sorted(response_times)
            stats['p50'] = sorted_times[int(0.5 * len(sorted_times))]
            stats['p90'] = sorted_times[int(0.9 * len(sorted_times))]
            stats['p95'] = sorted_times[int(0.95 * len(sorted_times))]
            stats['p99'] = sorted_times[int(0.99 * len(sorted_times))]
            
            logger.info(f"📈 Estatísticas de tempo de resposta:")
            logger.info(f"   Média: {stats['mean']:.3f}s")
            logger.info(f"   Mediana: {stats['median']:.3f}s")
            logger.info(f"   P95: {stats['p95']:.3f}s")
            logger.info(f"   P99: {stats['p99']:.3f}s")
            
            return stats
        
        return {'error': 'No successful requests'}
    
    def test_concurrent_load_scaling(self):
        """Testa como o sistema escala com carga concorrente"""
        logger.info("🚀 Testando escalabilidade de carga concorrente...")
        
        import requests
        
        def make_timed_request(request_id):
            try:
                start_time = time.time()
                response = requests.post(
                    f"{self.base_url}/rag/search",
                    json={"query": f"concurrent test {request_id}", "limit": 3},
                    timeout=15
                )
                end_time = time.time()
                
                return {
                    'request_id': request_id,
                    'success': response.status_code == 200,
                    'response_time': end_time - start_time,
                    'status_code': response.status_code
                }
            except Exception as e:
                return {
                    'request_id': request_id,
                    'success': False,
                    'error': str(e),
                    'response_time': None
                }
        
        scaling_results = {}
        concurrency_levels = [1, 5, 10, 20]
        
        for concurrency in concurrency_levels:
            logger.info(f"🔄 Testando com {concurrency} requisições concorrentes...")
            
            system_before = self.measure_system_resources()
            
            start_time = time.time()
            
            with ThreadPoolExecutor(max_workers=concurrency) as executor:
                futures = [
                    executor.submit(make_timed_request, i) 
                    for i in range(concurrency)
                ]
                results = [future.result() for future in futures]
            
            total_time = time.time() - start_time
            system_after = self.measure_system_resources()
            
            # Analisar resultados
            successful = [r for r in results if r['success']]
            response_times = [r['response_time'] for r in successful if r['response_time']]
            
            scaling_results[f'concurrency_{concurrency}'] = {
                'concurrency_level': concurrency,
                'total_requests': len(results),
                'successful_requests': len(successful),
                'success_rate': len(successful) / len(results) * 100,
                'total_time': total_time,
                'throughput': len(successful) / total_time if total_time > 0 else 0,
                'avg_response_time': statistics.mean(response_times) if response_times else 0,
                'max_response_time': max(response_times) if response_times else 0,
                'system_resources_before': system_before,
                'system_resources_after': system_after
            }
            
            logger.info(f"   ✅ Success rate: {scaling_results[f'concurrency_{concurrency}']['success_rate']:.1f}%")
            logger.info(f"   ⚡ Throughput: {scaling_results[f'concurrency_{concurrency}']['throughput']:.2f} req/s")
        
        return scaling_results
    
    def test_memory_usage_patterns(self):
        """Monitora padrões de uso de memória durante operações"""
        logger.info("🧠 Monitorando padrões de uso de memória...")
        
        import requests
        
        memory_snapshots = []
        
        # Snapshot inicial
        initial_memory = self.measure_system_resources()
        memory_snapshots.append({
            'timestamp': time.time(),
            'phase': 'initial',
            'memory_mb': initial_memory['memory_used_mb']
        })
        
        # Executar várias operações e monitorar memória
        operations = [
            ('simple_query', {"query": "test", "limit": 3}),
            ('complex_query', {"query": "complex analysis with multiple terms", "limit": 10}),
            ('large_limit', {"query": "test", "limit": 50}),
            ('repeated_query', {"query": "test", "limit": 5})
        ]
        
        for operation_name, payload in operations:
            try:
                # Snapshot antes da operação
                before_memory = self.measure_system_resources()
                memory_snapshots.append({
                    'timestamp': time.time(),
                    'phase': f'{operation_name}_before',
                    'memory_mb': before_memory['memory_used_mb']
                })
                
                # Executar operação múltiplas vezes
                for i in range(5):
                    response = requests.post(
                        f"{self.base_url}/rag/search",
                        json=payload,
                        timeout=10
                    )
                
                # Snapshot após a operação
                after_memory = self.measure_system_resources()
                memory_snapshots.append({
                    'timestamp': time.time(),
                    'phase': f'{operation_name}_after',
                    'memory_mb': after_memory['memory_used_mb']
                })
                
                time.sleep(1)  # Pausa entre operações
                
            except Exception as e:
                logger.warning(f"Memory test operation {operation_name} failed: {e}")
        
        # Snapshot final
        final_memory = self.measure_system_resources()
        memory_snapshots.append({
            'timestamp': time.time(),
            'phase': 'final',
            'memory_mb': final_memory['memory_used_mb']
        })
        
        # Analisar padrões
        memory_values = [s['memory_mb'] for s in memory_snapshots]
        memory_analysis = {
            'snapshots': memory_snapshots,
            'initial_memory_mb': memory_snapshots[0]['memory_mb'],
            'final_memory_mb': memory_snapshots[-1]['memory_mb'],
            'peak_memory_mb': max(memory_values),
            'memory_delta_mb': memory_snapshots[-1]['memory_mb'] - memory_snapshots[0]['memory_mb'],
            'memory_stability': 'stable' if abs(memory_snapshots[-1]['memory_mb'] - memory_snapshots[0]['memory_mb']) < 100 else 'growing'
        }
        
        logger.info(f"📊 Análise de memória:")
        logger.info(f"   Inicial: {memory_analysis['initial_memory_mb']:.1f} MB")
        logger.info(f"   Final: {memory_analysis['final_memory_mb']:.1f} MB")
        logger.info(f"   Pico: {memory_analysis['peak_memory_mb']:.1f} MB")
        logger.info(f"   Estabilidade: {memory_analysis['memory_stability']}")
        
        return memory_analysis
    
    def test_error_rate_under_stress(self):
        """Testa taxa de erro sob diferentes níveis de stress"""
        logger.info("⚠️ Testando taxa de erro sob stress...")
        
        import requests
        
        stress_scenarios = [
            {
                'name': 'normal_load',
                'concurrent_requests': 5,
                'total_requests': 20,
                'request_interval': 0.1
            },
            {
                'name': 'medium_stress',
                'concurrent_requests': 15,
                'total_requests': 50,
                'request_interval': 0.05
            },
            {
                'name': 'high_stress',
                'concurrent_requests': 30,
                'total_requests': 100,
                'request_interval': 0.01
            }
        ]
        
        stress_results = {}
        
        for scenario in stress_scenarios:
            logger.info(f"🔥 Executando cenário: {scenario['name']}")
            
            def stress_request(request_id):
                try:
                    response = requests.post(
                        f"{self.base_url}/rag/search",
                        json={"query": f"stress test {request_id}", "limit": 5},
                        timeout=20
                    )
                    return {
                        'success': response.status_code == 200,
                        'status_code': response.status_code,
                        'response_time': response.elapsed.total_seconds()
                    }
                except requests.exceptions.Timeout:
                    return {'success': False, 'error': 'timeout'}
                except Exception as e:
                    return {'success': False, 'error': str(e)}
            
            start_time = time.time()
            
            with ThreadPoolExecutor(max_workers=scenario['concurrent_requests']) as executor:
                futures = []
                for i in range(scenario['total_requests']):
                    futures.append(executor.submit(stress_request, i))
                    time.sleep(scenario['request_interval'])
                
                results = [future.result() for future in as_completed(futures)]
            
            total_time = time.time() - start_time
            
            # Análise de resultados
            successful = [r for r in results if r.get('success', False)]
            timeouts = [r for r in results if r.get('error') == 'timeout']
            other_errors = [r for r in results if not r.get('success', False) and r.get('error') != 'timeout']
            
            stress_results[scenario['name']] = {
                'total_requests': len(results),
                'successful_requests': len(successful),
                'timeout_errors': len(timeouts),
                'other_errors': len(other_errors),
                'success_rate': len(successful) / len(results) * 100,
                'timeout_rate': len(timeouts) / len(results) * 100,
                'error_rate': (len(timeouts) + len(other_errors)) / len(results) * 100,
                'throughput': len(successful) / total_time,
                'total_time': total_time
            }
            
            logger.info(f"   📊 Success: {stress_results[scenario['name']]['success_rate']:.1f}%")
            logger.info(f"   ⚠️ Error: {stress_results[scenario['name']]['error_rate']:.1f}%")
        
        return stress_results
    
    def run_performance_suite(self):
        """Executa toda a suíte de testes de performance"""
        logger.info("⚡ INICIANDO TESTES DE PERFORMANCE DA FASE 9")
        logger.info("=" * 50)
        
        performance_results = {
            'test_timestamp': time.time(),
            'system_info': {
                'cpu_count': psutil.cpu_count(),
                'memory_total_gb': psutil.virtual_memory().total / 1024 / 1024 / 1024,
                'initial_resources': self.measure_system_resources()
            }
        }
        
        # Teste 1: Distribuição de tempos de resposta
        logger.info("\n1️⃣ Testando distribuição de tempos de resposta...")
        performance_results['response_time_distribution'] = self.test_response_time_distribution()
        
        # Teste 2: Escalabilidade de carga
        logger.info("\n2️⃣ Testando escalabilidade de carga...")
        performance_results['load_scaling'] = self.test_concurrent_load_scaling()
        
        # Teste 3: Padrões de memória
        logger.info("\n3️⃣ Testando padrões de memória...")
        performance_results['memory_patterns'] = self.test_memory_usage_patterns()
        
        # Teste 4: Taxa de erro sob stress
        logger.info("\n4️⃣ Testando taxa de erro sob stress...")
        performance_results['stress_error_rates'] = self.test_error_rate_under_stress()
        
        # Resumo final
        logger.info("\n" + "=" * 50)
        logger.info("📋 RESUMO DOS TESTES DE PERFORMANCE:")
        
        # Análise do response time
        if 'response_time_distribution' in performance_results:
            rt_stats = performance_results['response_time_distribution']
            if 'mean' in rt_stats:
                logger.info(f"   ⏱️ Tempo médio de resposta: {rt_stats['mean']:.3f}s")
                logger.info(f"   📊 P95: {rt_stats.get('p95', 'N/A'):.3f}s")
        
        # Análise de throughput
        if 'load_scaling' in performance_results:
            best_throughput = max([
                v.get('throughput', 0) 
                for v in performance_results['load_scaling'].values()
                if isinstance(v, dict)
            ])
            logger.info(f"   🚀 Melhor throughput: {best_throughput:.2f} req/s")
        
        # Análise de memória
        if 'memory_patterns' in performance_results:
            memory_stability = performance_results['memory_patterns'].get('memory_stability', 'unknown')
            logger.info(f"   🧠 Estabilidade de memória: {memory_stability}")
        
        logger.info("=" * 50)
        logger.info("✅ TESTES DE PERFORMANCE CONCLUÍDOS!")
        
        return performance_results


def run_phase9_performance_tests():
    """Executa todos os testes de performance da Fase 9"""
    tester = Phase9PerformanceTester()
    return tester.run_performance_suite()


if __name__ == "__main__":
    # Configurar logging
    logging.basicConfig(level=logging.INFO)
    
    # Executar testes
    results = run_phase9_performance_tests()
    
    # Salvar resultados
    results_file = Path("phase9_performance_results.json")
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n📁 Resultados de performance salvos em: {results_file}")
