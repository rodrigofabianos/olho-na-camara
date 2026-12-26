# Olho na Câmara — Pará de Minas

Site cidadão e original de transparência da Câmara Municipal, feito só com
dados públicos oficiais do SAPL (Sistema de Apoio ao Processo Legislativo) e
somente com a biblioteca padrão do Python 3.11+. Sem dependências, sem conta,
sem chave de API, sem enviar dado pessoal a lugar nenhum.

Ele mostra, para a legislatura configurada:

- totais de matérias por categoria, com a regra de classificação pública;
- busca por bairro, rua ou palavra na ementa;
- pedidos repetidos para o mesmo lugar (com o aviso de que repetição não
  prova descaso);
- cartões dos vereadores com partido, presença registrada nas sessões e
  contagens por categoria;
- página de cada vereador com suas matérias;
- link para o documento oficial de cada matéria, para conferir na fonte.

## Começar

Linux/macOS:

```bash
./install.sh            # usa o banco de demonstração, ou coleta de teste
./install.sh --completo # coleta completa e gera o site
```

Windows (PowerShell):

```powershell
.\install.ps1
.\install.ps1 -Completo
```

Depois abra `site/para-de-minas/index.html` no navegador, ou pré-visualize:

```bash
python3 -m olho_na_camara servir --cidade para-de-minas
```

## Atualizar os dados e republicar

```bash
python3 -m olho_na_camara atualizar --cidade para-de-minas
```

Isso relê a API pública do SAPL (com cache e pausa entre requisições, para
não sobrecarregar a Câmara), atualiza o banco SQLite e regenera o site
estático em `site/para-de-minas/`. Publique essa pasta em qualquer hospedagem
estática gratuita, como o GitHub Pages.

## Publicar gratuitamente no GitHub Pages

O projeto já vem preparado para o GitHub Pages com atualização automática:

1. Crie uma conta gratuita no GitHub, se ainda não tiver, e um repositório
   **público** novo, por exemplo `olho-na-camara`.
2. Envie para ele os arquivos deste projeto (pela página do repositório, com
   "Add file" e "Upload files", ou com `git push`). Inclua a pasta
   `.github/workflows/`, que é o robô de publicação. Não envie a pasta
   `cache/` nem a pasta `site/`: o robô gera o site de novo a cada
   publicação, a partir de uma coleta fresca.
3. No repositório, abra **Settings**, depois **Pages**, e em **Source**
   escolha **GitHub Actions**.
4. Abra a aba **Actions**, escolha o workflow **Publicar no GitHub Pages** e
   clique em **Run workflow** para a primeira publicação. Depois disso ele
   roda sozinho a cada push na branch principal e todo dia às 06:00 no
   horário de Brasília.
5. O endereço público fica no formato
   `https://SEU-USUARIO.github.io/olho-na-camara/` (troque pelo seu usuário
   e pelo nome do repositório). O site usa só links relativos, então
   funciona nesse subcaminho. Domínio próprio é opcional e pago à parte;
   sem ele, o endereço gratuito funciona.

Se a coleta diária falhar, o workflow fica vermelho na aba Actions e nada
novo é publicado: o site anterior continua no ar, com a data da última
coleta boa visível na página. Nunca publicamos dado velho fingindo que é
novo. Para desligar a atualização automática, desative o workflow na aba
Actions (ou apague o arquivo `.github/workflows/publicar.yml`); o site
publicado continua no ar até você desligar o Pages em Settings > Pages.

Atenção: repositório público expõe o código e os dados coletados para
qualquer pessoa. Neste projeto isso é intencional — os dados são públicos
oficiais da Câmara —, mas nunca coloque senha, token ou dado pessoal no
repositório. O passo a passo completo está na seção 4 do
[MANUAL.md](MANUAL.md).

## Estrutura

```text
config/cidades/para-de-minas.json  configuração da cidade e da classificação
olho_na_camara/
  coletor.py        lê a API pública do SAPL (paginação, cache, limites)
  banco.py          esquema SQLite e migrações (várias cidades no mesmo banco)
  classificacao.py  regra transparente de categorias, vinda do JSON
  texto.py          normalização, busca e agrupamento de pedidos repetidos
  gerador.py        gera o site estático (HTML/CSS/JS próprios)
  cli.py            comandos: coletar, gerar, atualizar, servir, resumo
dados/              banco SQLite de demonstração e relatório da coleta
site/               site estático gerado (não vai para o repositório)
cache/              respostas da API em cache (pode apagar; nunca publicar)
.github/workflows/  robô que coleta, gera e publica no GitHub Pages
tests/              testes automatizados (dados fictícios)
install.sh / install.ps1
MANUAL.md / MANUAL.html
```

## Testes

```bash
python3 -m unittest discover -s tests -v
```

## Adicionar outra cidade

Copie `config/cidades/para-de-minas.json`, troque nome, UF e URL do SAPL,
ajuste a classificação e rode a coleta com o novo slug. O passo a passo
completo, com conferência de amostragem e boas práticas, está no
[MANUAL.md](MANUAL.md).

## Limitações honestas

- A classificação é uma regra de texto simples e pública; ela pode errar.
  Confira sempre no documento oficial linkado.
- O agrupamento de pedidos repetidos lê a ementa; não é geocodificação.
- Presença é o registro do SAPL; justificativas e licenças estão nas atas.
- O contador de subsídios só aparece se o valor mensal e a fonte oficial
  forem preenchidos na configuração. Sem fonte, nada é estimado.
