#!/usr/bin/env python3
"""
Analisador de arquivos Python vazios/placeholders no projeto NAJA
"""

import os
import re
from pathlib import Path

def analyze_python_files():
    """Analisa todos os arquivos Python do projeto."""
    
    project_root = Path(".")
    
    # Patterns para ignorar
    ignore_patterns = [
        r"\.venv",
        r"naja_env", 
        r"__pycache__",
        r"\.git",
        r"\.pytest_cache"
    ]
    
    empty_files = []
    comment_only_files = []
    small_files = []
    placeholder_files = []
    
    print("🔍 AUDITORIA COMPLETA DE ARQUIVOS PYTHON")
    print("=" * 50)
    print()
    
    # Buscar todos os arquivos .py
    for py_file in project_root.rglob("*.py"):
        # Ignorar diretórios específicos
        if any(re.search(pattern, str(py_file)) for pattern in ignore_patterns):
            continue
            
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.splitlines()
                
            # Arquivo completamente vazio
            if not content.strip():
                empty_files.append(py_file)
                continue
                
            # Contar linhas de código real (sem comentários/docstrings)
            code_lines = []
            in_multiline_string = False
            quote_char = None
            
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                    
                # Skip comments
                if line.startswith('#'):
                    continue
                    
                # Handle multiline strings
                if '"""' in line or "'''" in line:
                    if not in_multiline_string:
                        in_multiline_string = True
                        quote_char = '"""' if '"""' in line else "'''"
                    elif quote_char in line:
                        in_multiline_string = False
                        quote_char = None
                    continue
                    
                if in_multiline_string:
                    continue
                    
                # Esta é uma linha de código real
                code_lines.append(line)
            
            total_lines = len(lines)
            code_line_count = len(code_lines)
            
            # Categorizar arquivo
            if code_line_count == 0:
                comment_only_files.append({
                    'path': py_file,
                    'total_lines': total_lines,
                    'content': content[:200] + "..." if len(content) > 200 else content
                })
            elif code_line_count <= 2 and total_lines <= 10:
                small_files.append({
                    'path': py_file,
                    'total_lines': total_lines,
                    'code_lines': code_line_count,
                    'content': content
                })
            
            # Detectar placeholders comuns
            if any(phrase in content.lower() for phrase in [
                "todo", "placeholder", "not implemented", 
                "pass", "coming soon", "under construction"
            ]) and code_line_count <= 5:
                placeholder_files.append({
                    'path': py_file,
                    'total_lines': total_lines,
                    'code_lines': code_line_count,
                    'content': content
                })
                
        except Exception as e:
            print(f"❌ Erro ao ler {py_file}: {e}")
    
    # Relatório
    print(f"📊 RESUMO DA AUDITORIA:")
    print(f"   📁 Arquivos completamente vazios: {len(empty_files)}")
    print(f"   💬 Arquivos só com comentários: {len(comment_only_files)}")
    print(f"   📝 Arquivos muito pequenos: {len(small_files)}")
    print(f"   🚧 Placeholders detectados: {len(placeholder_files)}")
    print()
    
    # Detalhes dos arquivos vazios
    if empty_files:
        print("📁 ARQUIVOS COMPLETAMENTE VAZIOS:")
        for file in empty_files:
            print(f"   ❌ {file}")
        print()
    
    # Detalhes dos arquivos só com comentários
    if comment_only_files:
        print("💬 ARQUIVOS SÓ COM COMENTÁRIOS/DOCSTRINGS:")
        for file_info in comment_only_files:
            print(f"   ⚠️  {file_info['path']} ({file_info['total_lines']} linhas)")
            if len(file_info['content']) < 200:
                print(f"      Conteúdo: {file_info['content']!r}")
        print()
    
    # Detalhes dos arquivos pequenos
    if small_files:
        print("📝 ARQUIVOS MUITO PEQUENOS:")
        for file_info in small_files:
            print(f"   📄 {file_info['path']}")
            print(f"      Total: {file_info['total_lines']} linhas, Código: {file_info['code_lines']} linhas")
            print(f"      Conteúdo: {file_info['content']!r}")
            print()
    
    # Detalhes dos placeholders
    if placeholder_files:
        print("🚧 PLACEHOLDERS DETECTADOS:")
        for file_info in placeholder_files:
            print(f"   🔧 {file_info['path']}")
            print(f"      Código: {file_info['code_lines']} linhas")
            print(f"      Conteúdo: {file_info['content']!r}")
            print()
    
    return {
        'empty': empty_files,
        'comment_only': comment_only_files,
        'small': small_files,
        'placeholders': placeholder_files
    }

if __name__ == "__main__":
    results = analyze_python_files()
    
    print("🎯 RECOMENDAÇÕES:")
    print("================")
    
    total_removable = len(results['empty']) + len(results['comment_only'])
    
    if total_removable > 0:
        print(f"🗑️  Considere remover {total_removable} arquivos desnecessários")
    
    if results['placeholders']:
        print(f"🚧 {len(results['placeholders'])} placeholders precisam ser implementados ou removidos")
    
    if not any(results.values()):
        print("✅ Todos os arquivos Python têm conteúdo útil!")
