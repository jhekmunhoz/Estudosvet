KINDS = [('disease', 'Doença'), ('drug', 'Fármaco'), ('sign', 'Sinal ou síndrome')]
SPECIES = [('both', 'Cães e gatos'), ('dog', 'Cães'), ('cat', 'Gatos')]
STATUSES = [('draft', 'Rascunho'), ('pending', 'Aguardando revisão'), ('reviewed', 'Revisado'), ('outdated', 'Desatualizado')]
SECTIONS = {
    'disease': ['Definição', 'Etiologia', 'Epidemiologia e fatores predisponentes', 'Fisiopatologia',
                'Sinais clínicos', 'Alterações laboratoriais e de imagem', 'Diagnósticos diferenciais',
                'Métodos diagnósticos e limitações', 'Tratamento e manejo', 'Prognóstico', 'Complicações', 'Prevenção'],
    'drug': ['Nome genérico e sinônimos', 'Classe farmacológica', 'Mecanismo de ação', 'Farmacocinética',
             'Indicações clínicas', 'Posologia por espécie, indicação e via', 'Efeitos adversos',
             'Contraindicações', 'Precauções e comorbidades', 'Interações medicamentosas',
             'Monitoramento', 'Orientações farmacotécnicas'],
    'sign': ['Definição', 'Contexto e investigação', 'Achados associados', 'Hipóteses e limitações'],
}
EVIDENCE = [('unverified', 'Informação não verificada'), ('established', 'Bem estabelecida'),
            ('conditional', 'Recomendação condicional'), ('limited', 'Evidência limitada'), ('controversial', 'Controvérsia')]
