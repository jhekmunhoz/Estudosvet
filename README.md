# Estudos veterinários

Biblioteca pessoal de Medicina Veterinária em português brasileiro, com acesso por senha. O layout se adapta a computador, celular e tablet. A identidade visual é provisória.

## Estado da primeira versão

Implementados login, alteração de senha, Atlas, Bulário, biblioteca de sinais, busca e filtros, edição, fontes por seção, histórico de versões, registro de revisão técnica, favoritos, anotações e exportação de backup. A restauração é feita por comando administrativo.

O código está preparado para hospedagem. O endereço público depende de conectar a conta de hospedagem e configurar o banco PostgreSQL e o acesso inicial. O GitHub guarda o código do projeto.

Há três rascunhos iniciais. As fichas de doença renal crônica e poliúria/polidipsia contêm resumos introdutórios com referência à IRIS. A ficha de telmisartana é um roteiro vazio para preenchimento. O acervo aguarda elaboração aprofundada e revisão veterinária real. Datas de publicação desconhecidas são indicadas como não informadas.

Clínica Virtual, diferenciais automatizados, interpretação de exames, calculadoras, comparadores, revisões espaçadas e recursos de IA fazem parte das próximas etapas.

## Publicar e acessar pelo celular

1. Conecte o Render à sua conta do GitHub e selecione o repositório `jhekmunhoz/Estudosvet` como um Blueprint. A configuração está em `render.yaml`.
2. Escolha um banco PostgreSQL persistente e informe sua conexão em `DATABASE_URL`. Para conexão externa, utilize TLS conforme o provedor, por exemplo com `sslmode=require`. Verifique custo, retenção e backups antes de contratar o serviço.
3. Preencha `INITIAL_USERNAME` com seu nome de acesso e `INITIAL_PASSWORD` com uma senha exclusiva de pelo menos 12 caracteres. O Render gera `SECRET_KEY`. Esses valores pertencem ao painel de ambiente da hospedagem.
4. Inicie a implantação. O processo cria as tabelas, a primeira conta e os rascunhos. Uma conta já criada é preservada nos próximos reinícios.
5. Abra o endereço HTTPS fornecido pelo Render no computador, celular ou tablet e entre com a mesma conta.
6. Após o primeiro acesso, retire `INITIAL_PASSWORD` das variáveis do serviço. A conta permanece salva no banco. Troque a senha pela interface quando necessário.

O arquivo de configuração seleciona o serviço web gratuito e solicita um banco existente. Nenhum recurso foi contratado pela criação deste arquivo. O serviço gratuito pode demorar para abrir após inatividade. O banco gratuito do Render expira em 30 dias e deve ser tratado como temporário. A persistência definitiva depende do banco selecionado. [Limitações do Render gratuito](https://render.com/docs/free)

O processo segue a integração documentada para Django, arquivos estáticos e PostgreSQL. Domínios próprios devem ser acrescentados a `ALLOWED_HOSTS`, separados por vírgulas e sem protocolo. [Publicação de Django no Render](https://render.com/docs/deploy-django)

## Executar localmente para desenvolvimento

Requer Python 3.12 e conexão para a instalação inicial. No terminal, dentro da pasta do projeto, execute os comandos abaixo. Ative o ambiente virtual conforme seu sistema.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Crie o acesso inicial em um terminal privado. Escolha seus próprios valores para as variáveis abaixo.

```powershell
$env:INITIAL_USERNAME = 'seu-nome'
$env:INITIAL_PASSWORD = Read-Host 'Senha inicial' -MaskInput
python manage.py bootstrap
Remove-Item Env:INITIAL_PASSWORD
python serve.py
```

Abra `http://127.0.0.1:8000`. O servidor local aceita conexões somente do próprio computador. O modo de produção exige `APP_ENV=production`, chave secreta e PostgreSQL. `data/` contém o banco SQLite e a chave local. O arquivo `.env.example` documenta as variáveis, sem carregamento automático de arquivos `.env`.

## Backup e recuperação

Na plataforma, abra **Backup e dados** e escolha **Baixar backup**. O JSON inclui fichas, versões, fontes, apresentações, favoritos e anotações. Senhas e sessões ficam fora desse arquivo.

Para restaurar, a administração executa o comando abaixo no ambiente do banco de destino, depois de criar a conta. A importação é transacional, valida os registros e preserva fichas cujo identificador já exista. Para recuperar um estado anterior completo, utilize um banco novo e a conta de destino. A restauração atribui os dados à conta indicada.

```text
python manage.py restore_backup caminho/do/backup.json --username seu-nome
```

O backup exportado pertence à sua conta e deve ser guardado em local privado. Para recuperação de toda a hospedagem, configure também snapshots ou backups do PostgreSQL pelo provedor. Essa configuração depende do serviço contratado e ainda precisa ser realizada.

Se esquecer a senha, a administração pode redefini-la com `python manage.py changepassword seu-nome` em um terminal privado da hospedagem. A primeira versão não possui recuperação por e-mail.

## Revisão científica

Cada seção tem texto, fonte, data, localização no documento, classificação da evidência e indicação de uso extrabula. O formulário de revisão exige uma revisão real, com identificação profissional, data, parecer e confirmação. A aplicação registra essa declaração e não verifica automaticamente a identidade do profissional ou a correção científica.

A mudança para “Revisado” depende do preenchimento de todas as seções, referências, datas e classificações, além dos dados essenciais das apresentações cadastradas. Editar uma ficha revisada inicia uma nova versão em estado de revisão pendente. O histórico preserva a versão anterior e seu parecer.

Nesta etapa, apresentações usam campos descritivos e não alimentam cálculos. A normalização dos componentes e unidades, as regras posológicas e os bloqueios de cálculo serão implementados e testados antes da fase de calculadoras. As ligações “Mesmo tema” agrupam fichas por sistema e não representam recomendações terapêuticas.

## Verificação e organização

```text
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
python manage.py test
```

O fluxo em `.github/workflows/checks.yml` executa os testes com PostgreSQL. Localmente, o padrão é SQLite. Os testes cobrem acesso privado, anotações, edição concorrente, revisão, apresentações, escape de HTML, CSRF, limite de tentativas de login e recuperação de backup.

- `config/` contém configurações e rotas.
- `library/` contém os dados, formulários, regras e testes.
- `templates/` e `static/` contêm a interface.
- `render.yaml`, `build.sh` e `start.sh` contêm a preparação da hospedagem.

As exclusões do Git cobrem `data/`, `backups/`, bancos SQLite, segredos, logs e dependências locais. Confira os arquivos selecionados antes de enviar qualquer alteração ao repositório.
