# NAJA Test Suite

Esta é a estrutura organizada de testes do projeto NAJA.

## 📁 Estrutura de Testes

```
tests/
├── __init__.py              # Test suite documentation
├── conftest.py              # Pytest configuration & fixtures
├── unit/                    # Unit tests for individual components
│   ├── __init__.py
│   └── test_*.py           # Component-specific unit tests
├── integration/             # Integration tests for service interactions
│   ├── __init__.py
│   ├── test_weaviate_setup.py
│   └── test_*.py           # Service integration tests
├── rag/                     # RAG system and vectorization tests
│   ├── __init__.py
│   ├── test_comprehensive_rag_system.py
│   ├── test_vectorization.py
│   └── test_*.py           # RAG-specific tests
├── phase_tests/             # Phase-specific development tests
│   ├── __init__.py
│   ├── test_phase_5_3.py
│   ├── test_phase_5_3_final.py
│   ├── test_phase_5_4.py
│   ├── test_phase_5_4_final.py
│   └── test_*.py           # Phase milestone tests
└── experimental/            # Quick tests and experimental features
    ├── __init__.py
    ├── test_quick_search.py
    └── test_*.py           # Experimental feature tests
```

## 🚀 Executando Testes

### Todos os testes
```bash
python -m pytest tests/ -v
```

### Por categoria
```bash
# Unit tests
python -m pytest tests/unit/ -v

# Integration tests  
python -m pytest tests/integration/ -v

# RAG tests
python -m pytest tests/rag/ -v

# Phase tests
python -m pytest tests/phase_tests/ -v

# Experimental tests
python -m pytest tests/experimental/ -v
```

### Teste específico
```bash
python -m pytest tests/rag/test_comprehensive_rag_system.py -v
```

## 📋 Categorias de Teste

- **Unit**: Testes unitários para componentes individuais
- **Integration**: Testes de integração entre serviços
- **RAG**: Testes específicos do sistema RAG e vetorização
- **Phase Tests**: Testes de marcos específicos de desenvolvimento
- **Experimental**: Testes rápidos e recursos experimentais

## ✅ Cobertura

Para verificar cobertura de testes:
```bash
python -m pytest tests/ --cov=src --cov-report=html
```
