#!/usr/bin/env python3
"""TAOS Educação · gerador das aulas em PDF.

Cada aula é um arquivo .aula em fonte-pdf/aulas/ (texto simples, fácil de editar).
Uso:
    python3 fonte-pdf/gerar.py                      # gera todas as aulas
    python3 fonte-pdf/gerar.py ped-lc840-1-provimento-e2   # gera só uma

O PDF sai direto na pasta do curso (qg/cursos/<curso>/<id>.pdf), pronto para publicar.
Precisa do Google Chrome instalado (ele imprime o HTML em PDF).

FORMATO DO .aula
  Cabeçalho entre linhas '---' (chave: valor): id, curso, cargo, materia, assunto, etapa, total,
  titulo, tempo, objetivos (separados por ' ; ').
  # Título da seção | subtítulo        -> nova seção numerada
  ## Subtítulo                          -> subtítulo dentro da seção
  Parágrafos, **negrito**, *itálico*, listas com '- ' ou '1. ', tabelas com '|'.
  Blocos:  :::doc Título (texto de lei) / :::atencao / :::pegadinha / :::exemplo / :::sala / :::juris / :::macete  ...  :::
  Questões no meio do texto ficam em quadro; na seção 'Exercícios' ficam numeradas em lista.
  Exercício:   :::cp ce   (certo ou errado)   ou   :::cp me   (múltipla escolha)
               enunciado; alternativas 'a) ...'; última linha '= C | explicação'  ... :::
"""
import html, os, re, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
CHROME_EXTRA = os.environ.get('CHROME_ARGS', '').split()  # ex.: --no-sandbox no Linux
PASTA_CURSO = {'ped': 'seedf-pedagogia', 'ana': 'seedf-analista', 'mon': 'seedf-monitor', 'pmo': 'pmerj-oficiais', 'pmd': 'pmdf'}

# ---------------------------------------------------------------- texto em linha
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<i>\1</i>', t)
    t = re.sub(r'==(.+?)==', r'<mark>\1</mark>', t)
    return t

def _li(x):
    if '<ul>' in x:
        cab, resto = x.split('<ul>', 1)
        return inline(cab) + '<ul>' + resto
    return inline(x)

# ---------------------------------------------------------------- blocos de texto
def corpo(linhas):
    """Converte linhas soltas (parágrafos, listas, tabelas, subtítulos) em HTML."""
    out, i = [], 0
    while i < len(linhas):
        l = linhas[i].rstrip()
        if not l.strip():
            i += 1; continue
        if l.startswith('## '):
            out.append('<h3>' + inline(l[3:]) + '</h3>'); i += 1; continue
        if l.lstrip().startswith('|'):
            rows = []
            while i < len(linhas) and linhas[i].lstrip().startswith('|'):
                rows.append([c.strip() for c in linhas[i].strip().strip('|').split('|')]); i += 1
            rows = [r for r in rows if not all(re.fullmatch(r':?-{2,}:?', c) for c in r)]
            h = '<table><thead><tr>' + ''.join('<th>' + inline(c) + '</th>' for c in rows[0]) + '</tr></thead><tbody>'
            h += ''.join('<tr>' + ''.join('<td>' + inline(c) + '</td>' for c in r) + '</tr>' for r in rows[1:])
            out.append(h + '</tbody></table>'); continue
        m = re.match(r'(\s*)(- |\d+\. )', l)
        if m:
            tag = 'ol' if m.group(2)[0].isdigit() else 'ul'
            itens = []
            while i < len(linhas) and re.match(r'\s*(- |\d+\. )', linhas[i]):
                if re.match(r'\s{2,}- ', linhas[i]) and itens:
                    subs = []
                    while i < len(linhas) and re.match(r'\s{2,}- ', linhas[i]):
                        subs.append(linhas[i].strip()[2:]); i += 1
                    itens[-1] += '<ul>' + ''.join('<li>' + inline(x) + '</li>' for x in subs) + '</ul>'
                    continue
                itens.append(re.sub(r'^\s*(- |\d+\. )', '', linhas[i].rstrip())); i += 1
                while i < len(linhas) and linhas[i].startswith('  ') and linhas[i].strip() and not re.match(r'\s*(- |\d+\. )', linhas[i]):
                    itens[-1] += ' ' + linhas[i].strip(); i += 1
            out.append('<%s>%s</%s>' % (tag, ''.join('<li>' + _li(x) + '</li>' for x in itens), tag)); continue
        par = [l.strip()]; i += 1
        while i < len(linhas) and linhas[i].strip() and not re.match(r'\s*(- |\d+\. |\||## )', linhas[i]):
            par.append(linhas[i].strip()); i += 1
        out.append('<p>' + inline(' '.join(par)) + '</p>')
    return '\n'.join(out)

CAIXAS = {'doc': '', 'atencao': 'Atenção', 'exemplo': 'Exemplo', 'sala': 'Na escola', 'pegadinha': 'Pegadinha da banca', 'juris': 'Jurisprudência', 'macete': 'Para memorizar'}

def ler(caminho):
    txt = open(caminho, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n(.*)', txt, re.S)
    meta = {}
    for l in m.group(1).splitlines():
        if ':' in l:
            k, v = l.split(':', 1); meta[k.strip()] = v.strip()
    return meta, m.group(2)

def montar(meta, texto, cps=None, grupo=None):
    secoes, atual = [], None
    cps = [] if cps is None else cps
    linhas, i = texto.splitlines(), 0
    buf = []
    def fecha_buf():
        if buf and atual is not None:
            atual['html'].append(corpo(buf))
        buf.clear()
    while i < len(linhas):
        l = linhas[i]
        if l.startswith('# '):
            fecha_buf()
            t, _, s = l[2:].partition('|')
            atual = {'t': t.strip(), 's': s.strip(), 'html': []}; secoes.append(atual); i += 1; continue
        if l.startswith(':::'):
            fecha_buf()
            tipo, _, tit = l[3:].strip().partition(' ')
            j = i + 1; dentro = []
            while j < len(linhas) and linhas[j].strip() != ':::':
                dentro.append(linhas[j]); j += 1
            i = j + 1
            if tipo == 'cp':
                fmt = tit.strip() or 'ce'
                gab = [x for x in dentro if x.startswith('= ')][-1][2:]
                letra, _, porque = gab.partition('|')
                enun = [x for x in dentro if not x.startswith('= ') and not re.match(r'[a-e]\) ', x)]
                alts = [x for x in dentro if re.match(r'[a-e]\) ', x)]
                n = len(cps) + 1
                cps.append((n, letra.strip(), porque.strip(), grupo))
                enun_html = corpo(enun)
                final = re.search(r'xerc|treino|simulado|bateria', atual['t'], re.I)
                if final:
                    enun_html = enun_html.replace('<p>', '<p><span class="cp-n">%d.</span>' % n, 1)
                    h = '<div class="cp"><div class="cp-b">' + enun_html
                else:
                    rot = meta.get('estilo_questao') or ('Certo ou errado' if fmt == 'ce' else 'Múltipla escolha')
                    rot_n = 'Questão %d' % n
                    h = '<div class="cp cp-meio"><div class="cp-h">%s <span>%s</span></div><div class="cp-b">' % (rot_n, rot) + enun_html
                if fmt != 'ce':
                    h += '<ol class="alts">' + ''.join('<li>%s) %s</li>' % (a[0], inline(a[3:])) for a in alts) + '</ol>'
                atual['html'].append(h + '</div></div>')
            else:
                cab = CAIXAS[tipo] + (' · ' + tit if tit and CAIXAS[tipo] else tit)
                atual['html'].append('<div class="box-%s caixa">%s%s</div>' % (
                    tipo, '<div class="cx-h">%s</div>' % inline(cab) if cab else '', corpo(dentro)))
            continue
        buf.append(l); i += 1
    fecha_buf()
    return secoes, cps

CSS = open(os.path.join(AQUI, 'aula.css'), encoding='utf-8').read()

def html_gabarito(cps):
    if not cps:
        return ''
    linhas, grupo = [], object()
    for n, l, p, g in cps:
        if g is not None and g != grupo:
            linhas.append(f'<tr class="gab-g"><td colspan="2">{html.escape(g)}</td></tr>')
        grupo = g
        linhas.append(f'<tr><td>{n}. {html.escape(l)}</td><td>{inline(p)}</td></tr>')
    return '<section class="sec gab"><h2>Gabarito comentado</h2><table class="gab-t"><tbody>' + ''.join(linhas) + '</tbody></table></section>'

def html_secoes(secoes):
    e = html.escape
    out, k = [], 0
    for s in secoes:
        if s.get('cap'):
            k = 0
            out.append(f'<section class="cap"><div class="kicker">{e(s["kicker"])}</div><h1>{e(s["t"])}</h1></section>')
            continue
        k += 1
        cls = 'sec gab' if s['t'].lower().startswith('padrão de resposta') else 'sec'
        out.append(f'<section class="{cls}"><h2><span class="n">{k}.</span>{e(s["t"])}</h2>{"".join(s["html"])}</section>')
    return ''.join(out)

def pagina(meta, titulo_doc, cabeca, topo, corpo_html, gab):
    e = html.escape
    rodape = 'Material de uso individual do aluno · %s' % meta.get('rodape', 'Professor SEEDF · Pedagogia')
    css = CSS.replace('__CABECA__', cabeca.replace('"', '\\"')).replace('__RODAPE__', rodape)
    if meta.get('tema') == 'militar':
        css += open(os.path.join(AQUI, 'aula-militar.css'), encoding='utf-8').read()
        css = css.replace('"TAOS EDUCAÇÃO"', '"TAOS MILITAR"')
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>{e(titulo_doc)} · TAOS {'Militar' if meta.get('tema') == 'militar' else 'Educação'}</title>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&family=Inter:wght@400;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400&family=Source+Sans+3:wght@400;600;700&display=block" rel="stylesheet">
<style>{css}</style></head><body>{topo}{corpo_html}{gab}</body></html>'''

def marca(meta):
    e = html.escape
    return f'''<div class="marca"><span class="logo">{LOGO}<span class="logo-t"><b>TAOS</b><i>{'MILITAR' if meta.get('tema') == 'militar' else 'EDUCAÇÃO'}</i></span></span><span class="marca-d">{e(meta['cargo'])}<b>{e(meta['curso'])}</b></span></div>'''

def html_aula(meta, secoes, cps):
    e = html.escape
    materia_curta = meta.get('materia_curta', meta['materia'])
    cabeca = '%s · %s · Etapa %s' % (materia_curta, meta['assunto'], meta['etapa'])
    topo = marca(meta) + f'''
<div class="topo"><div class="kicker">{e(meta['assunto'])} · Etapa {e(meta['etapa'])} de {e(meta['total'])}</div><h1>{e(meta['titulo'])}</h1><div class="sub">{e(meta['materia'])}</div></div>'''
    gab = html_gabarito(cps)
    if meta.get('tema') == 'militar':
        topo += sumario_aula(meta, secoes, cps)
    return pagina(meta, meta['titulo'], cabeca, topo, html_secoes(secoes), gab)


def sumario_aula(meta, secoes, cps):
    e = html.escape
    itens = ''.join('<li><span class="sn">%d</span>%s</li>' % (k, e(s['t'])) for k, s in enumerate(secoes, 1))
    nq = len(cps)
    obj = [x.strip() for x in meta.get('objetivos', '').split(';') if x.strip()]
    ob = ('<div class="obj"><b>Ao terminar esta aula você vai saber</b><ul>' + ''.join('<li>' + inline(x) + '</li>' for x in obj) + '</ul></div>') if obj else ''
    return f'<div class="sumario-a"><div class="sum-l"><b>Sumário</b><ol>{itens}</ol></div>{ob}<p class="sum-p">{nq} questões no estilo {e(meta.get("banca", "da banca"))}, no meio do texto e na bateria final. O gabarito comentado de todas está no fim da aula, para você resolver antes de conferir. Tempo sugerido: {e(meta.get("tempo", "90"))} minutos.</p></div>'


LOGO = '<svg viewBox="0 0 90 90" fill="currentColor" aria-hidden="true"><rect width="90" height="14"/><rect x="24" y="22" width="10" height="68"/><rect x="40" y="22" width="10" height="68"/><rect x="56" y="22" width="10" height="68"/></svg>'

def etapa_de(nome):
    m = re.search(r'-e(\d+)$', nome)
    return int(m.group(1)) if m else 999

def html_apostila(prefixo):
    pasta = os.path.join(AQUI, 'aulas')
    nomes = sorted([f[:-5] for f in os.listdir(pasta) if f.endswith('.aula') and re.fullmatch(re.escape(prefixo) + r'-(e\d+|ex)', f[:-5])], key=etapa_de)
    if not nomes:
        raise SystemExit('nenhuma aula para ' + prefixo)
    e = html.escape
    cps, secoes, lista, meta0 = [], [], [], None
    for nome in nomes:
        meta, texto = ler(os.path.join(pasta, nome + '.aula'))
        meta0 = meta0 or meta
        rotulo = 'Etapa %s · %s' % (meta['etapa'], meta['titulo'])
        lista.append(rotulo)
        secoes.append({'cap': True, 'kicker': 'Etapa %s de %s' % (meta['etapa'], meta['total']), 't': meta['titulo']})
        s2, _ = montar(meta, texto, cps, rotulo)
        secoes.extend(s2)
    meta = dict(meta0)
    titulo = meta.get('apostila', meta['assunto'])
    cabeca = '%s · %s · Apostila completa' % (meta.get('materia_curta', meta['materia']), meta['assunto'])
    topo = marca(meta) + f'''
<div class="topo"><div class="kicker">Apostila completa · {len(nomes)} etapas</div><h1>{e(titulo)}</h1><div class="sub">{e(meta['materia'])}</div></div>
<div class="sumario"><b>O que tem nesta apostila</b><ol>{''.join('<li>' + e(x) + '</li>' for x in lista)}</ol><p>São {len(cps)} questões ao longo do material. O gabarito comentado de todas está no fim.</p></div>'''
    return meta, pagina(meta, titulo, cabeca, topo, html_secoes(secoes), html_gabarito(cps)), len(cps)

def gerar_apostila(prefixo):
    meta, doc, ncps = html_apostila(prefixo)
    pasta = os.path.join(RAIZ, 'qg', 'cursos', PASTA_CURSO[prefixo.split('-')[0]])
    destino = os.path.join(pasta, prefixo + '.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        h = os.path.join(tmp, prefixo + '.html')
        open(h, 'w', encoding='utf-8').write(doc)
        subprocess.run([CHROME] + CHROME_EXTRA + ['--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=20000',
                        '--print-to-pdf=' + destino, 'file://' + h], check=True, capture_output=True)
    print('%-45s %2d páginas  %2d questões (apostila)' % (prefixo, paginas(destino), ncps))

def paginas(pdf):
    return len(re.findall(rb'/Type\s*/Page[^s]', open(pdf, 'rb').read()))

def gerar(caminho):
    meta, texto = ler(caminho)
    secoes, cps = montar(meta, texto)
    pasta = os.path.join(RAIZ, 'qg', 'cursos', PASTA_CURSO[meta['id'].split('-')[0]])
    destino = os.path.join(pasta, meta['id'] + '.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        h = os.path.join(tmp, meta['id'] + '.html')
        open(h, 'w', encoding='utf-8').write(html_aula(meta, secoes, cps))
        if os.environ.get('SO_HTML'):
            import shutil; shutil.copy(h, os.environ['SO_HTML']); print('HTML em', os.environ['SO_HTML']); return
        subprocess.run([CHROME] + CHROME_EXTRA + ['--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=15000',
                        '--print-to-pdf=' + destino, 'file://' + h], check=True, capture_output=True)
    print('%-45s %2d páginas  %2d checkpoints' % (meta['id'], paginas(destino), len(cps)))

def atualizar_materiais_pmerj():
    """Refaz qg/cursos/pmerj-oficiais/materiais.js com um PDF por etapa (botão "Abrir PDF" de cada aula)."""
    import json
    pasta = os.path.join(AQUI, 'aulas')
    curso = os.path.join(RAIZ, 'qg', 'cursos', 'pmerj-oficiais')
    lista = {}
    for f in sorted(os.listdir(pasta)):
        m = re.fullmatch(r'pmo-(\w+-\d+)-(e\d+|ex)\.aula', f)
        if not m or not os.path.exists(os.path.join(curso, f[:-5] + '.pdf')):
            continue
        meta, _ = ler(os.path.join(pasta, f))
        n = etapa_de(f[:-5])
        n = int(meta['total']) if n == 999 else n
        lista.setdefault(m.group(1), []).append({'n': 'Aula em PDF · ' + meta['titulo'], 'f': f[:-5] + '.pdf', 'a': [n]})
    for v in lista.values():
        v.sort(key=lambda x: x['a'][0])
    with open(os.path.join(curso, 'materiais.js'), 'w', encoding='utf-8') as out:
        out.write('/* PDFs da PMERJ Oficiais: um por etapa do plano (a = número da etapa no assunto).\n'
                  '   Gerado por fonte-pdf/gerar.py a partir de fonte-pdf/aulas/pmo-*.aula. Não edite à mão. */\n')
        out.write('window.TATICO_PDF = ' + json.dumps(lista, ensure_ascii=False, indent=1) + ';\n')
    print('materiais.js da PMERJ: %d PDFs' % sum(len(v) for v in lista.values()))

# PDFs antigos da LODF (aulas 1 a 9), mantidos até as aulas novas da LODF ficarem prontas
LODF_ANTIGOS = [
    ('Aula 1 · Introdução: o que é a LODF, preâmbulo e emendas', 1),
    ('Aula 2 · Autonomia do DF (art. 1º)', 2),
    ('Aula 3 · Valores fundamentais (art. 2º)', 3),
    ('Aula 4 · Objetivos prioritários (art. 3º)', 4),
    ('Aula 5 · Direito de petição e representação (art. 4º)', 5),
    ('Aula 6 · Soberania popular (art. 5º)', 6),
    ('Aula 7 · Organização do DF: Brasília, símbolos, território (arts. 6º a 9º)', 7),
    ('Aula 8 · Regiões Administrativas e Administrador Regional (arts. 10 e 11)', 8),
    ('Aula 9 · Regiões Administrativas II: conselhos, criação e extinção (arts. 12 e 13)', 9),
]

def numeros(t):
    """'1-3,7' -> [1, 2, 3, 7]"""
    out = []
    for p in t.split(','):
        a, _, b = p.strip().partition('-')
        out += range(int(a), int(b or a) + 1)
    return out

def atualizar_materiais_pmdf():
    """Refaz qg/cursos/pmdf/materiais.js. Cada aula pmd-*.aula diz no cabeçalho o que cobre:
    'cobre: 975-7:1-6 ; 975-8:1-3' = assunto 975-7, videoaulas 1 a 6, e assunto 975-8, videoaulas 1 a 3."""
    import json
    pasta = os.path.join(AQUI, 'aulas')
    curso = os.path.join(RAIZ, 'qg', 'cursos', 'pmdf')
    lista = {'15962-1': [{'n': n, 'f': 'lodf-aula-%02d.pdf' % a, 'a': [a]} for n, a in LODF_ANTIGOS]}
    ordem = lambda f: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', f)]
    for f in sorted((x for x in os.listdir(pasta) if x.startswith('pmd-') and x.endswith('.aula')), key=ordem):
        if not os.path.exists(os.path.join(curso, f[:-5] + '.pdf')):
            continue
        meta, _ = ler(os.path.join(pasta, f))
        so_exercicios = re.search(r'^# Exercícios', open(os.path.join(pasta, f), encoding='utf-8').read(), re.M)
        for c in meta['cobre'].split(';'):
            un, nums = c.strip().split(':')
            # Lista de exercícios: o botão aparece só na última videoaula do assunto, para não repetir em todas.
            a = numeros(nums)[-1:] if so_exercicios else numeros(nums)
            lista.setdefault(un, []).append({'n': meta['titulo'], 'f': f[:-5] + '.pdf', 'a': a})
    with open(os.path.join(curso, 'materiais.js'), 'w', encoding='utf-8') as out:
        out.write('/* PDFs da PMDF por assunto (a = números das videoaulas do Gran cobertas pelo PDF).\n'
                  '   Gerado por fonte-pdf/gerar.py a partir de fonte-pdf/aulas/pmd-*.aula. Não edite à mão. */\n')
        out.write('window.TATICO_PDF = ' + json.dumps(lista, ensure_ascii=False) .replace('}, {', '},\n  {').replace('], "', '],\n "') + ';\n')
    print('materiais.js da PMDF: %d assuntos, %d PDFs' % (len(lista), len({p['f'] for v in lista.values() for p in v})))

if __name__ == '__main__':
    pasta = os.path.join(AQUI, 'aulas')
    args = sys.argv[1:]
    if args and args[0] == '--apostila':
        for p in args[1:]:
            gerar_apostila(p)
        raise SystemExit
    alvos = args or [f[:-5] for f in sorted(os.listdir(pasta)) if f.endswith('.aula')]
    for a in alvos:
        gerar(os.path.join(pasta, a + '.aula'))
    if any(a.startswith('pmo-') for a in alvos):
        atualizar_materiais_pmerj()
    if any(a.startswith('pmd-') for a in alvos):
        atualizar_materiais_pmdf()
