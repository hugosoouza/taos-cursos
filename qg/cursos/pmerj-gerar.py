"""Gera o plano da PMERJ Oficiais (mesmo formato da SEEDF, do ENEM e da PMDF):
   cursos/pmerj-oficiais/dados.js

Base: Edital nº 001/2026 do concurso de admissão ao Curso de Formação de Oficiais da PMERJ
(Quadro de Oficiais do Estado-Maior, QOEM), banca Cesgranrio.
  - Prova objetiva (20/02/2027): 80 questões, 1 ponto cada. Direito Administrativo 15,
    Direito Constitucional 15, Direito Penal 15, Direito Processual Penal 15,
    Direito Penal Militar 10 e Direitos Humanos 10. Mínimo de 48 pontos e não zerar nenhuma.
  - Prova discursiva (21/02/2027): 4 questões de até 30 linhas (5 pontos cada) de
    Administrativo, Constitucional, Penal e Processual Penal. Mínimo de 40% em cada questão.
Os assuntos seguem o Anexo II (conteúdos programáticos). Se sair retificação, ajuste as listas e rode:
    python3 pmerj-gerar.py
"""
import json, os

CID = "pmerj-oficiais"
MIN_TEORIA = 40      # minutos por etapa de teoria
MIN_EXERC = 35       # minutos da etapa final de exercícios de cada assunto
MIN_DISC = 45        # minutos por etapa de treino discursivo

# (id, nome, peso 1-3, [(assunto, [subtemas]), ...])
# Peso 3 = 15 questões na objetiva e cobrado na discursiva; peso 2 = 10 questões.

ADMINISTRATIVO = ("adm", "Direito Administrativo", 3, [
    ("Fundamentos e organização administrativa", ["Princípios de Direito Administrativo", "Administração Pública: conceito, estrutura, poderes e deveres do administrador", "Administração direta e indireta"]),
    ("Terceiro setor e parcerias", ["Terceiro setor, reforma do Estado e terceirização", "OS e OSCIP (Leis nº 9.637/1998 e 9.790/1999) e parcerias com OSC (Lei nº 13.019/2014)", "PPPs (Lei nº 11.079/2004) e consórcios públicos (Lei nº 11.107/2005)"]),
    ("Poderes, atos e processo administrativo", ["Poderes administrativos", "Ato administrativo", "Processo administrativo"]),
    ("Licitações e contratos", ["Licitação: conceito, princípios, modalidades e procedimento", "Dispensa e inexigibilidade", "Contratos administrativos"]),
    ("Serviços públicos", ["Serviço público", "Concessão de obras e serviços públicos (Leis nº 8.987/1995 e 9.074/1995)"]),
    ("Agentes públicos", ["Agentes e servidores públicos: regime jurídico, categorias, direitos e deveres", "Cargo, emprego e função: provimento, vacância e concurso público", "Responsabilidades civil, administrativa e penal; processo administrativo disciplinar", "Regime previdenciário do servidor público"]),
    ("Legislação da Polícia Militar", ["Lei Orgânica Nacional das PMs e CBMs (Lei nº 14.751/2023)", "Estatuto da PMERJ (Lei nº 443/1981)"]),
    ("Bens públicos e intervenção na propriedade", ["Bens públicos: regime, classificação, formas de uso, desafetação e alienação", "Desapropriação: modalidades, indenização e desapropriação indireta", "Limitações administrativas e função social da propriedade"]),
    ("Responsabilidade do Estado e controle", ["Responsabilidade civil do Estado", "Controle da Administração", "Improbidade administrativa e Lei Anticorrupção (Lei nº 12.846/2013)"]),
    ("Sanções, LRF e acesso à informação", ["Infrações e sanções administrativas", "Infrações administrativas na Lei de Responsabilidade Fiscal", "Acesso à informação (Lei nº 12.527/2011) e LGPD (Lei nº 13.709/2018)"]),
])

CONSTITUCIONAL = ("const", "Direito Constitucional", 3, [
    ("Teoria da Constituição", ["Natureza, conceito e objeto; Constituição: conceito, teorias e elementos", "Interpretação constitucional: teorias e métodos", "Normas constitucionais: natureza, eficácia e aplicabilidade"]),
    ("Poder constituinte e Estado Democrático", ["Poder constituinte: reforma, revisão, limitações e emendas", "Estado Democrático de Direito e princípio republicano"]),
    ("Controle de constitucionalidade", ["Conceito e sistemas de controle", "Sistema brasileiro de controle", "ADI, ADC e ADPF", "Súmula vinculante (Lei nº 11.417/2006)"]),
    ("Direitos e garantias fundamentais", ["Teoria dos direitos fundamentais: história, natureza, eficácia e classificação", "Direitos e deveres individuais e coletivos (art. 5º)", "Direitos sociais e dos trabalhadores", "Nacionalidade", "Direitos políticos, plebiscito, referendo, inelegibilidades e partidos"]),
    ("Ações constitucionais", ["Habeas corpus e habeas data (Lei nº 9.507/1997)", "Mandado de segurança (Lei nº 12.016/2009) e mandado de injunção (Lei nº 13.300/2016)", "Ação popular (Lei nº 4.717/1965), ação civil pública e acesso à informação"]),
    ("Organização do Estado", ["Organização político-administrativa", "Repartição de competências", "Intervenção nos Estados e Municípios", "Administração Pública e servidores na Constituição"]),
    ("Organização dos Poderes", ["Poder Legislativo", "Poder Executivo", "Poder Judiciário e garantias da magistratura", "Ministério Público e funções essenciais à Justiça"]),
    ("Defesa do Estado e segurança pública", ["Defesa do Estado e das instituições democráticas", "Segurança pública (art. 144)"]),
    ("Ordem social", ["Seguridade social", "Educação, cultura, desporto, ciência e comunicação social", "Meio ambiente; família, criança, adolescente, jovem e idoso"]),
    ("Constituição do RJ e pessoa com deficiência", ["Constituição do Estado do Rio de Janeiro", "Convenção Internacional sobre os Direitos das Pessoas com Deficiência"]),
])

PENAL = ("pen", "Direito Penal", 3, [
    ("Fundamentos e aplicação da lei penal", ["Conceito, fontes e princípios do Direito Penal", "Lei penal: interpretação, integração, analogia e irretroatividade", "Lei penal no tempo e no espaço; extraterritorialidade e imunidades", "Conflito aparente de normas"]),
    ("Teoria do crime: fato típico", ["Classificação das infrações e conceito de crime", "Conduta, resultado, relação de causalidade e imputação objetiva", "Tipo: crime doloso, culposo e preterdoloso"]),
    ("Iter criminis", ["Consumação e tentativa", "Desistência voluntária, arrependimento eficaz e posterior; crime impossível"]),
    ("Ilicitude, culpabilidade e erro", ["Ilicitude e excludentes", "Culpabilidade e excludentes", "Erro de tipo, erro de proibição, erro na execução e resultado diverso"]),
    ("Concurso de pessoas e de crimes", ["Concurso de pessoas", "Concurso de crimes"]),
    ("Penas e punibilidade", ["Espécies de pena e medida de segurança", "Aplicação da pena", "Efeitos da condenação e reabilitação", "Ação penal e causas extintivas da punibilidade", "Prescrição"]),
    ("Crimes contra a pessoa e o patrimônio", ["Crimes contra a pessoa", "Crimes contra o patrimônio e a propriedade imaterial"]),
    ("Outros crimes do Código Penal", ["Crimes contra a dignidade sexual e contra a família", "Crimes contra a incolumidade, a paz e a fé pública", "Crimes contra o Estado Democrático de Direito"]),
    ("Crimes contra a Administração", ["Crimes contra a Administração Pública", "Crimes contra a Administração da Justiça"]),
    ("Legislação penal especial I", ["Racismo (Lei nº 7.716/1989), tortura (Lei nº 9.455/1997) e crimes hediondos (Lei nº 8.072/1990)", "Drogas (Lei nº 11.343/2006) e Estatuto do Desarmamento (Lei nº 10.826/2003)", "Abuso de autoridade (Lei nº 13.869/2019) e organizações criminosas (Lei nº 12.850/2013)", "Lavagem de dinheiro (Lei nº 9.613/1998)"]),
    ("Legislação penal especial II", ["Crimes no ECA, no Estatuto da Pessoa Idosa e no Estatuto da Pessoa com Deficiência", "Maria da Penha (Lei nº 11.340/2006) e Lei Henry Borel (Lei nº 14.344/2022)", "Crimes de trânsito, ambientais (Lei nº 9.605/1998) e contra o consumidor (Lei nº 8.078/1990)", "Pacote Anticrime, Pacto de São José e jurisprudência dos tribunais superiores"]),
])

PROCESSO_PENAL = ("ppen", "Direito Processual Penal", 3, [
    ("Fundamentos do processo penal", ["Princípios e sistemas processuais penais", "Lei processual no tempo, no espaço e em relação às pessoas; interpretação"]),
    ("Investigação criminal", ["Inquérito policial", "Arquivamento e desarquivamento", "Acordo de não persecução penal"]),
    ("Ação penal", ["Ação penal pública e privada", "Ação privada subsidiária da pública e regras de cada espécie"]),
    ("Competência e incidentes", ["Competência", "Conexão e continência", "Questões prejudiciais, exceções e incidentes de falsidade e de sanidade mental", "Medidas assecuratórias (Decreto-Lei nº 3.240/1941)"]),
    ("Provas", ["Teoria geral e admissibilidade da prova", "Meios de prova e provas em espécie", "Meios de obtenção de prova e interceptação telefônica (Lei nº 9.296/1996)"]),
    ("Sujeitos e atos processuais", ["Juiz, Ministério Público, acusado, defensor, assistentes e auxiliares", "Citação, notificação e intimação", "Sentença"]),
    ("Prisão e medidas cautelares", ["Prisão em flagrante e audiência de custódia", "Prisão preventiva e prisão temporária", "Liberdade provisória, fiança, prisão domiciliar e cautelares diversas"]),
    ("Procedimentos", ["Procedimento comum: ordinário, sumário e sumaríssimo", "Juizados Especiais Criminais (Lei nº 9.099/1995)", "Procedimentos da Lei Maria da Penha e da Lei Henry Borel", "Crimes de responsabilidade dos funcionários públicos"]),
    ("Recursos e ações autônomas", ["Teoria geral dos recursos e recursos em espécie", "Habeas corpus, mandado de segurança criminal e revisão criminal", "Nulidades"]),
    ("Execução penal e leis especiais", ["Execução penal", "Processo penal no ECA, na Lei do Crime Organizado e no Pacote Anticrime"]),
])

PENAL_MILITAR = ("dpm", "Direito Penal Militar", 2, [
    ("Parte geral do Código Penal Militar", ["Aplicação e especificidades da lei penal militar", "Crime militar, imputabilidade e concurso de agentes"]),
    ("Penas e punibilidade no CPM", ["Penas, aplicação da pena e penas acessórias", "Suspensão condicional, livramento condicional, efeitos da condenação e medidas de segurança", "Ação penal e extinção da punibilidade"]),
    ("Crimes militares", ["Crimes propriamente e impropriamente militares em tempo de paz", "Crimes contra a pessoa e contra o patrimônio", "Crimes contra a administração militar e crimes em tempo de guerra"]),
])

DIREITOS_HUMANOS = ("dh", "Direitos Humanos", 2, [
    ("Fundamentos e sistemas de proteção", ["Legislação e convenções internacionais de direitos humanos", "Fundamentos constitucionais dos direitos humanos"]),
    ("Desigualdades e grupos vulneráveis", ["Concentração de renda: dimensões sociais, espaciais e políticas", "População em situação de rua", "Interseccionalidade: raça, gênero, idade, deficiência e população LGBTQIA+"]),
    ("Igualdade racial", ["Racismo estrutural, escravidão, pobreza e violência", "Movimento negro, antirracismo e políticas afirmativas", "Dados da desigualdade racial: renda, saúde, educação e violência"]),
    ("Segurança pública e direitos humanos", ["Letalidade policial e ADPF 635", "Caso Favela Nova Brasília na Corte Interamericana", "Violência contra a mulher"]),
    ("Povos e grupos protegidos", ["Indígenas e quilombolas: diversidade, terras e demarcação", "Pessoa idosa: Política Nacional e Estatuto", "Pessoa com deficiência: LBI e Convenção"]),
])

# Treino da 2ª etapa. Aqui cada etapa já é prática, então não há etapa extra de exercícios (False).
DISCURSIVA = ("disc", "Prova Discursiva", 2, [
    ("Técnica da resposta discursiva", ["Como a Cesgranrio corrige: padrão de resposta e espelho", "Estrutura de uma resposta de até 30 linhas"], False),
    ("Discursiva de Direito Administrativo", ["Treino: 1 questão em 30 linhas", "Correção pelo espelho e reescrita"], False),
    ("Discursiva de Direito Constitucional", ["Treino: 1 questão em 30 linhas", "Correção pelo espelho e reescrita"], False),
    ("Discursiva de Direito Penal", ["Treino: 1 questão em 30 linhas", "Correção pelo espelho e reescrita"], False),
    ("Discursiva de Direito Processual Penal", ["Treino: 1 questão em 30 linhas", "Correção pelo espelho e reescrita"], False),
    ("Simulado discursivo", ["4 questões em 3 horas, como no dia da prova", "Correção do simulado e pontos a reforçar"], False),
])

MATERIAS = [ADMINISTRATIVO, CONSTITUCIONAL, PENAL, PROCESSO_PENAL, PENAL_MILITAR, DIREITOS_HUMANOS, DISCURSIVA]


def gerar():
    disc = []
    for did, nome, peso, assuntos in MATERIAS:
        us = []
        for i, item in enumerate(assuntos, 1):
            assunto, subtemas = item[0], item[1]
            com_exerc = item[2] if len(item) > 2 else True
            uid = "%s-%d" % (did, i)
            minutos = MIN_TEORIA if com_exerc else MIN_DISC
            etapas = [["%s-e%d" % (uid, k), t, minutos * 60, 0, 0] for k, t in enumerate(subtemas, 1)]
            if com_exerc:
                etapas.append(["%s-ex" % uid, "Exercícios: " + assunto, MIN_EXERC * 60, 0, 0])
            us.append({"id": uid, "n": assunto, "q": "", "l": [], "a": etapas})
        disc.append({"id": did, "nome": nome, "nomeGran": nome, "peso": peso, "q": "", "u": us})
    ids = [d["id"] for d in disc]
    assert len(ids) == len(set(ids))
    dados = {"curso": "", "profs": ["Equipe TAOS"], "disc": disc}
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), CID)
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "dados.js"), "w", encoding="utf-8") as f:
        f.write("/* PMERJ Oficiais (QOEM) · plano organizado pela equipe TAOS com base no Edital nº 001/2026 (Cesgranrio).\n")
        f.write("   Gerado por cursos/pmerj-gerar.py. Não edite à mão: edite o pmerj-gerar.py e rode de novo. */\n")
        f.write("window.GRAN=" + json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + ";\n")
    mat = os.path.join(pasta, "materiais.js")
    if not os.path.exists(mat):  # não apaga a lista de PDFs já cadastrada
        with open(mat, "w", encoding="utf-8") as f:
            f.write("/* PDFs da PMERJ Oficiais: nenhum por enquanto. */\nwindow.TATICO_PDF = {};\n")
    n_un = sum(len(d["u"]) for d in disc)
    n_et = sum(len(u["a"]) for d in disc for u in d["u"])
    horas = sum(e[2] for d in disc for u in d["u"] for e in u["a"]) / 3600
    print("%-16s matérias: %2d  assuntos: %2d  etapas: %3d  horas: %.0f" % (CID, len(disc), n_un, n_et, horas))


if __name__ == "__main__":
    gerar()
