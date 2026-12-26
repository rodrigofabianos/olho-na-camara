# Manual do Olho na Câmara

Este manual explica, para quem não programa, como instalar o site, atualizar
os dados, publicar de graça e adicionar uma nova cidade. O projeto usa só
dados públicos oficiais do SAPL, o sistema que muitas Câmaras Municipais usam
para publicar vereadores, matérias, sessões e presenças. Nenhuma conta, chave
de API ou pagamento é necessário para rodar.

## 1. O que você precisa

- Um computador com **Python 3.11 ou mais novo** instalado. Para conferir,
  abra o terminal (no Windows, o PowerShell) e digite `python3 --version`
  (no Windows, `py --version`). Se não tiver, baixe em
  [python.org](https://www.python.org/downloads/) e instale marcando a opção
  de adicionar o Python ao caminho do sistema, se ela aparecer.
- Internet só na hora de coletar os dados da Câmara. O site gerado funciona
  offline, abrindo o arquivo no navegador.

## 2. Instalação passo a passo

1. Descompacte o arquivo `olho-na-camara-para-de-minas.zip` numa pasta sua,
   por exemplo `Documentos/olho-na-camara`.
2. Abra o terminal dentro dessa pasta.
   - Linux/macOS: clique com o botão direito na pasta e procure "Abrir no
     terminal", ou abra o terminal e use `cd` até a pasta.
   - Windows: abra a pasta, clique na barra de endereço, digite `powershell`
     e aperte Enter.
3. Rode o instalador:
   - Linux/macOS: `./install.sh`
   - Windows: `.\install.ps1`
     Se o Windows bloquear o script, rode uma vez
     `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente de novo.
4. O instalador confere o Python, cria as pastas `dados`, `site` e `cache` e
   gera o site. Se o pacote trouxer o banco de demonstração, ele usa esse
   banco e não coleta de novo. Para coletar tudo do zero, rode
   `./install.sh --completo` (ou `.\install.ps1 -Completo`); pode levar
   alguns minutos, porque o coletor faz pausa entre as requisições para não
   sobrecarregar o servidor da Câmara.
5. Abra `site/para-de-minas/index.html` no navegador. Pronto: busca por
   bairro/rua, pedidos repetidos, cartões dos vereadores e página de cada um.

Para pré-visualizar como se estivesse publicado, rode
`python3 -m olho_na_camara servir --cidade para-de-minas` e abra o endereço
que aparecer no terminal. `Ctrl+C` encerra.

## 3. Atualizar os dados

Quando quiser números novos, rode um comando só:

```bash
python3 -m olho_na_camara atualizar --cidade para-de-minas
```

Ele relê a API pública do SAPL, atualiza o banco em
`dados/olho-na-camara.sqlite3`, grava um relatório em
`dados/relatorio-coleta-para-de-minas.json` e regenera o site em
`site/para-de-minas/`. Depois é só republicar essa pasta (seção 4).

Opções úteis:

- `--anos 2025,2026` limita os anos coletados.
- `--limite-paginas 2` faz uma coleta curta de teste.
- `--sem-cache` ignora o cache em disco e busca tudo de novo. Use com
  moderação: o cache existe para respeitar o servidor da Câmara.
- `python3 -m olho_na_camara resumo --cidade para-de-minas` mostra as
  contagens que estão no banco, sem coletar nada.

Se o SAPL responder **429** ou **403**, o coletor para na hora e avisa. Não
insista em seguida: espere algumas horas e tente de novo. Isso é o servidor
da Câmara pedindo calma, e respeitar esse pedido faz parte do projeto.

## 4. Publicar gratuitamente no GitHub Pages

O resultado é um site estático: arquivos HTML, CSS e JS, sem servidor
próprio. O caminho gratuito preparado neste projeto é o **GitHub Pages** com
um robô de atualização automática (o arquivo
`.github/workflows/publicar.yml`). Você não precisa coletar nem enviar o
site na mão: o robô coleta os dados da Câmara, gera o site e publica.

1. Crie uma conta gratuita no GitHub, se ainda não tiver.
2. Crie um repositório **público** novo, por exemplo `olho-na-camara`. Não
   marque a opção de criar README, para não conflitar com os arquivos que
   você vai enviar.
3. Envie para ele os arquivos deste projeto: o código, a configuração em
   `config/`, os instaladores, este manual, a pasta `dados/` com o banco de
   demonstração e, principalmente, a pasta `.github/workflows/` com o robô
   de publicação. Dá para enviar pela própria página do repositório, com
   "Add file" e "Upload files", sem instalar nada; quem usa `git` pode
   simplesmente fazer `git push` na branch principal (`main`).
   - **Não envie** a pasta `cache/` (respostas temporárias da coleta) nem a
     pasta `site/` (o robô gera o site de novo a cada publicação, a partir
     de uma coleta fresca; o arquivo `.gitignore` já deixa as duas de fora
     quando você usa `git`).
   - O banco de demonstração vai codificado em texto, em
     `dados/olho-na-camara.sqlite3.b64`: é ele que permite instalar o
     projeto e abrir o site sem coletar nada (na primeira execução ele é
     decodificado sozinho). O arquivo binário `.sqlite3` não precisa ir.
     O robô coleta numa cópia temporária e nunca sobrescreve a
     demonstração no repositório.
4. O robô já tenta ligar o GitHub Pages sozinho na primeira execução
   (`enablement: true` no workflow). Se a primeira publicação falhar
   pedindo ativação, abra **Settings**, depois **Pages**, e em **Source**
   (fonte) escolha **GitHub Actions**. Não escolha "Deploy from a branch":
   quem publica é o robô.
5. Abra a aba **Actions**, clique no workflow **Publicar no GitHub Pages** e
   depois em **Run workflow** para fazer a primeira publicação. Ele roda os
   testes, coleta os dados do SAPL, gera o site e publica. Leva alguns
   minutos.
6. O endereço público fica no formato
   `https://SEU-USUARIO.github.io/olho-na-camara/`: troque `SEU-USUARIO` pelo
   seu nome de usuário no GitHub e `olho-na-camara` pelo nome que você deu
   ao repositório. O endereço também aparece em **Settings > Pages** e no
   fim da execução do workflow. O site usa só links relativos, então
   funciona nesse subcaminho, sem precisar de domínio próprio. Domínio
   próprio é opcional e pago à parte; sem ele, o endereço gratuito funciona
   do mesmo jeito.

### Atualização automática

Depois da primeira publicação, o robô roda sozinho:

- a cada envio de código para a branch principal;
- quando você clicar em **Run workflow** na aba Actions;
- **todo dia às 06:00 no horário de Brasília** (o agendamento é escrito em
  UTC no arquivo, 09:00 UTC; o GitHub pode atrasar alguns minutos).

Se a coleta de um dia falhar — SAPL fora do ar, ou o servidor da Câmara
pedindo calma com erro 429/403 —, o workflow **falha de forma visível**,
ficando vermelho na aba Actions, e nada novo é publicado. O site que já
estava no ar continua no ar, mostrando a data da última coleta que deu
certo. Isso é de propósito: nunca publicamos dado velho fingindo que é
novo. Quando o SAPL voltar, rode o workflow de novo ou espere o dia
seguinte. Um detalhe do GitHub: em repositório público sem nenhuma
atividade por 60 dias, os agendamentos são desligados automaticamente; se
isso acontecer, reative o workflow na aba Actions ou faça um envio qualquer
para o repositório.

Para **desligar** a atualização automática, abra a aba **Actions**, escolha
o workflow, clique no menu de três pontos e em **Disable workflow** (ou
apague o arquivo `.github/workflows/publicar.yml`). O site já publicado
continua no ar; para tirar o site do ar, desligue o Pages em
**Settings > Pages**.

### O que fica público

Repositório público significa que qualquer pessoa pode ver e baixar o
código e os dados coletados que estiverem nele. Neste projeto isso é
intencional e faz parte da transparência: os dados vêm da API pública
oficial da Câmara e cada número do site linka para o documento oficial.
Mesmo assim, nunca coloque no repositório senha, token, chave de acesso ou
dado pessoal seu ou de terceiros. O robô não precisa de nenhum segredo:
ele usa só as permissões mínimas que o próprio GitHub concede para
publicar no Pages.

## 5. Adicionar uma nova cidade

O projeto foi feito para várias cidades no mesmo banco. Cada cidade é um
arquivo JSON em `config/cidades/`. Para adicionar a sua:

1. **Descubra se a Câmara usa SAPL.** Procure no site oficial da Câmara por
   "processo legislativo", "matérias" ou "SAPL". Endereços comuns são
   `sapl.cidade.uf.leg.br`. Abra o endereço e confirme que é a página oficial
   daquela Câmara.
2. **Teste a API pública no navegador.** Cole no navegador o endereço do SAPL
   seguido de `/api/parlamentares/legislatura/`. Se voltar um texto em formato
   JSON com a lista de legislaturas, a API pública está aberta. Anote o número
   da legislatura atual. Se voltar erro ou página de login, esta ferramenta
   não consegue coletar essa cidade automaticamente; não tente contornar
   login nem bloqueios.
3. **Copie a configuração.** Duplique `config/cidades/para-de-minas.json` com
   o nome da nova cidade em minúsculas e sem acentos, por exemplo
   `config/cidades/minha-cidade.json`. O nome do arquivo é o "slug" usado nos
   comandos.
4. **Edite os campos principais** no novo JSON:
   - `slug`: igual ao nome do arquivo, sem `.json`.
   - `nome` e `uf`: nome oficial da cidade e a sigla do estado.
   - `nome_site`: título que aparece no site.
   - `url_camara` e `url_sapl`: endereços oficiais, com `https://`.
   - `legislatura_numero` e `legislatura_rotulo`: os que você viu no teste.
   - `data_inicio`: primeiro dia da legislatura, por exemplo `2025-01-01`.
   - `subsidio_mensal` e `subsidio_fonte`: deixe `null` até encontrar o valor
     numa fonte oficial (lei municipal publicada ou portal oficial da Câmara).
     Só então preencha o valor e o link da fonte; o site passa a mostrar a
     estimativa rotulada como estimativa. Nunca chute esse valor.
5. **Ajuste a classificação.** Cada Câmara nomeia os tipos de matéria de um
   jeito. Abra no navegador `URL_DO_SAPL/api/materia/tipomaterialegislativa/`
   e veja as siglas que existem lá. No JSON, na parte `classificacao`, ajuste
   as siglas e palavras-chave de cada categoria:
   - pedidos para bairros e ruas: em geral indicações e requerimentos de
     melhoria;
   - homenagens: moções de aplauso, título de cidadão honorário, denominação
     de via;
   - propostas de lei e normas: projetos de lei, lei complementar, emenda à
     Lei Orgânica, resolução, decreto legislativo normativo;
   - perguntas e cobranças: requerimentos de informação e convocações;
   - outros: atas, pareceres, emendas, vetos e documentos internos.
   As regras são avaliadas na ordem em que estão no arquivo, e a primeira que
   casar decide. Por isso homenagem por palavra-chave vem antes de proposta
   de lei: um projeto que só dá nome a uma rua é homenagem, não lei comum.
6. **Rode uma coleta de teste** com limite de páginas e confira o relatório:

   ```bash
   python3 -m olho_na_camara atualizar --cidade minha-cidade --limite-paginas 2
   python3 -m olho_na_camara resumo --cidade minha-cidade
   ```

7. **Confira uma amostragem contra o site oficial.** Abra o site gerado e
   compare pelo menos 5 matérias e 3 vereadores com as fichas oficiais no
   SAPL: nome, partido, tipo, número, ano, ementa e presença. Se algo não
   bater, ajuste a configuração e colete de novo antes de divulgar.
8. **Coleta completa e publicação.** Rode sem o limite de páginas, gere o
   site e publique a pasta `site/minha-cidade/` como na seção 4.

Se algum recurso não existir naquela instância do SAPL (por exemplo, sem
endpoint de presenças), o coletor registra a limitação no relatório e o site
simplesmente não mostra aquele bloco. Dado que não existe não é inventado.

## 6. Como ler os números sem errar

- **Pedido não é obra feita.** Um requerimento ou indicação é um pedido
  formal. O SAPL não prova, sozinho, que a Prefeitura atendeu.
- **Pedido repetido não prova descaso.** Pode ser outro trecho da mesma rua,
  outro problema no mesmo bairro, ou o mesmo pedido refeito. Abra os
  documentos e leia antes de concluir.
- **Presença é registro, não julgamento.** Faltas podem ser justificadas,
  licenças e suplências existem. Confira as atas oficiais.
- **A classificação é uma regra simples.** Ela pode colocar uma matéria na
  categoria errada. A regra está publicada na página de metodologia do site,
  e cada matéria linka o documento oficial para conferência.
- **Homenagem e trabalho são categorias, não ofensas.** Mostrar quantas
  moções e quantos projetos cada vereador apresentou é informação pública;
  a interpretação é de quem lê.

## 7. Boas práticas

- Confira antes de divulgar: amostragem contra o SAPL oficial a cada coleta
  que for publicada.
- Linke sempre a fonte oficial. Quem lê tem que conseguir verificar sem
  acreditar em você.
- Corrija erros publicamente e rápido: ajuste a configuração ou recolete, e
  avise o que mudou.
- Não ataque pessoas. O alvo é o trabalho público registrado, não a vida
  privada de ninguém.
- Respeite os limites de requisição: pausa, cache e parada em 429/403 já vêm
  ligados; não os desligue para "ir mais rápido".
- LGPD e bom senso: use só dados públicos de agentes públicos no exercício do
  mandato, publicados pela própria Câmara. Não colete nem divulgue dados
  pessoais de cidadãos comuns que por acaso apareçam em documentos.
- Não se apresente como site oficial da Câmara. Deixe claro que é um site
  cidadão, como o rodapé gerado já faz.

## 8. Problemas comuns

- **"Python não encontrado"**: instale o Python 3.11+ e abra um terminal novo.
- **Coleta parou com 429/403**: espere algumas horas e rode de novo; o cache
  aproveita o que já foi baixado.
- **Vereador sem partido**: a filiação pode não estar cadastrada no SAPL. O
  site mostra "partido não registrado" em vez de chutar.
- **Busca não acha o bairro**: tente só parte do nome, sem acento, ou uma
  palavra da ementa, como "limpeza" ou "iluminação". A ementa oficial pode
  grafar o lugar de outro jeito.
- **Números diferentes dos da Câmara**: recolete; se persistir, compare a
  amostragem da seção 5 e ajuste tipos e palavras-chave da classificação.
