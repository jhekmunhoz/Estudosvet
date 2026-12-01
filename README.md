# Plataforma de estudos veterinários

Projeto pessoal de estudo de Medicina Veterinária, em português brasileiro, inicialmente voltado a cães e gatos. Nome e identidade visual aguardam definição.

## Estado do projeto

Em preparação. A aplicação ainda não foi implementada. Este repositório contém a configuração inicial de dependências e as regras de exclusão dos dados locais.

O repositório do projeto é [Estudosvet](https://github.com/jhekmunhoz/Estudosvet). A primeira proposta técnica utiliza Python, Django e SQLite, com uso local. A possibilidade de acesso pela internet ainda aguarda definição.

## Primeira entrega planejada

- Atlas com busca e filtros por espécie e sistema.
- Bulário com distinção entre princípio ativo, produto e apresentação.
- Fontes, datas e estado de revisão visíveis no conteúdo.
- Favoritos e anotações pessoais.
- Edição de fichas e histórico de versões.
- Backup dos dados pessoais.

Clínica Virtual, exames simulados, diagnósticos diferenciais, calculadoras e Central de Estudos serão desenvolvidos nas etapas seguintes.

## Regras científicas

Informações clínicas e farmacológicas precisam de fontes verificáveis e contexto de aplicação. Cada informação crítica deverá registrar sua fonte, a data da fonte e a revisão técnica.

O estado de conteúdo validado dependerá de revisão veterinária real. Conteúdos pendentes serão identificados como “Informação não verificada”. As futuras calculadoras deverão bloquear dados incompletos, não verificados ou incompatíveis.

Casos simulados terão achados e resultados previamente estruturados. Resultados fictícios serão identificados como simulação educacional.

## Dados pessoais e versionamento

O arquivo `.gitignore` exclui banco SQLite, pasta `data`, backups, arquivos de ambiente, logs e dependências instaladas. O código e as migrações poderão ser versionados sem incluir as anotações pessoais.

Antes de cada envio, conferir os arquivos selecionados. As exclusões não removem dados que já tenham sido incluídos em um commit anterior.

## Dependências iniciais

As versões de Django e Waitress estão registradas em `requirements.txt`. Instruções de instalação e inicialização serão adicionadas quando houver uma aplicação executável.
