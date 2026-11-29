#!/usr/bin/env python3
"""Publica os PDFs das matérias comuns da SEEDF nos três cargos.

Os PDFs ficam na pasta da Pedagogia (qg/cursos/seedf-pedagogia). As matérias comuns
(Português, Realidade do DF, LODF, LC 840, Direitos das Mulheres, Primeiros Socorros e
Legislação Educacional) têm os mesmos assuntos nos três cargos, então o Analista e o
Monitor apontam para os mesmos arquivos. Este script copia essas entradas do
materiais.js da Pedagogia para o materiais.js dos outros cargos, preservando as
entradas próprias de cada cargo.

Uso:  python3 fonte-pdf/publicar.py
"""
import os, re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURSOS = os.path.join(RAIZ, 'qg', 'cursos')
COMUNS = ('por', 'df', 'lodf', 'lc840', 'mul', 'ps', 'leg')
OUTROS = ('seedf-analista', 'seedf-monitor')

def blocos(txt):
    """Devolve {id_do_assunto: texto_do_bloco} de um materiais.js."""
    return {m.group(1): m.group(0) for m in re.finditer(r"^  '([a-z0-9]+-\d+)': \[\n.*?\n  \]", txt, re.M | re.S)}

ped = open(os.path.join(CURSOS, 'seedf-pedagogia', 'materiais.js'), encoding='utf-8').read()
comuns = {k: v for k, v in blocos(ped).items() if k.split('-')[0] in COMUNS}

for cid in OUTROS:
    caminho = os.path.join(CURSOS, cid, 'materiais.js')
    atual = blocos(open(caminho, encoding='utf-8').read()) if os.path.exists(caminho) else {}
    proprios = {k: v for k, v in atual.items() if k.split('-')[0] not in COMUNS}
    saida = {}
    for k, v in comuns.items():
        saida[k] = v.replace("f: 'ped-", "f: '../seedf-pedagogia/ped-")
    saida.update(proprios)
    with open(caminho, 'w', encoding='utf-8') as f:
        f.write('/* PDFs TAOS Educação · %s. As matérias comuns apontam para os PDFs da pasta seedf-pedagogia.\n' % cid)
        f.write('   Gerado por fonte-pdf/publicar.py. Não edite à mão. */\n')
        f.write('window.TATICO_PDF = {\n' + ',\n'.join(saida.values()) + '\n};\n')
    print('%-16s %2d assuntos com PDF (%d comuns, %d próprios)' % (cid, len(saida), len(comuns), len(proprios)))
