# Relatório da coleta — Pará de Minas/MG

Coleta real executada em **26/12/2026, das 07:08 às 07:11 (America/Sao_Paulo)**,
somente da API pública oficial do SAPL da Câmara Municipal de Pará de Minas:
https://sapl.parademinas.mg.leg.br

Foram 85 requisições de rede, com pausa de 0,35 segundo entre elas, cache em
disco e User-Agent identificando o projeto. Nenhum erro, nenhum 429/403,
nenhuma limitação de endpoint registrada nesta coleta.

## Endpoints usados

| Recurso | Endpoint | Registros lidos |
|---|---|---:|
| Legislaturas | `/api/parlamentares/legislatura/` | 5 |
| Partidos | `/api/parlamentares/partido/` | 23 |
| Filiações | `/api/parlamentares/filiacao/` | 48 |
| Mandatos da 43ª Legislatura | `/api/parlamentares/mandato/?legislatura=43` | 17 |
| Parlamentares (todos) | `/api/parlamentares/parlamentar/` | 53 |
| Autores | `/api/base/autor/` | 121 |
| Tipos de matéria | `/api/materia/tipomaterialegislativa/` | 43 |
| Matérias de 2025 | `/api/materia/materialegislativa/?ano=2025` | 2.890 |
| Matérias de 2026 | `/api/materia/materialegislativa/?ano=2026` | 1.790 |
| Sessões da 43ª Legislatura | `/api/sessao/sessaoplenaria/?legislatura=43` | 90 |
| Presenças nas sessões coletadas | `/api/sessao/sessaoplenariapresenca/?parlamentar=<id>` | 1.441 |

## Números coletados

- **17 vereadores** da 43ª Legislatura (2025–2028), com nome parlamentar,
  nome completo e partido vindos do SAPL.
- **4.680 matérias** de 2025–2026: 2.890 em 2025 e 1.790 em 2026.
- **4.497 autorias** ligadas às matérias (coautoria conta para cada autor;
  matérias sem autor registrado no SAPL ficam sem autor).
- **90 sessões** da legislatura: 89 com data já passada até 26/12/2026 e
  1 agendada para 28/12/2026. Dessas, 86 estão marcadas como finalizadas no
  SAPL; 3 sessões passadas não têm essa marca, por isso o site conta como
  realizadas as sessões com data passada e avisa para conferir as atas.
- **1.441 registros de presença** dos 17 vereadores nessas sessões. A maior
  presença registrada é 89 de 89 sessões; a menor, 76 de 89.

### Matérias por categoria (regra pública do projeto)

| Categoria | Total |
|---|---:|
| Pedidos para bairros e ruas | 2.816 |
| Outros documentos | 1.271 |
| Propostas de lei e normas | 280 |
| Homenagens | 203 |
| Perguntas e cobranças | 110 |

### Matérias por tipo oficial (principais)

Requerimento 2.996; Parecer de Comissão 508; Projeto de Lei Ordinária 278;
Parecer Jurídico 272; Moção 155; Votação em Bloco 119; Ata de Reunião
Ordinária 86; Emenda 83; Documentos Avulsos 49; Projeto de Lei Complementar
26; Projeto de Resolução 14; Proposta de Emenda à Lei Orgânica 4; Projeto de
Decreto Legislativo 3. Não houve Indicações no período: nesta Câmara, os
pedidos para bairros e ruas entram quase todos como Requerimento.

### Pedidos repetidos

241 locais (bairro/rua extraídos da ementa) têm 3 ou mais pedidos. Os mais
citados: bairro Santos Dumont (86 pedidos), bairro Recanto da Lagoa (81),
bairro São Cristóvão (63), bairro São José (54) e bairro Padre Libério (48).
Isso é contagem de citações na ementa, não prova de descaso: pode ser outro
trecho, outro problema ou o mesmo pedido refeito. O site mostra os documentos
para leitura e faz esse aviso.

## Conferência de amostragem

Cinco matérias e três vereadores foram conferidos nas páginas oficiais do
SAPL em 26/12/2026 e bateram com o banco e o site:

- Requerimento nº 1/2025 e nº 2/2025 (03/01/2025): tipo, número, ano, data e
  ementa idênticos aos oficiais.
- Moção nº 1/2025 (27/01/2025, moção de aplausos): idêntica à oficial.
- Requerimento nº 9/2026 (15/01/2026, pedido de informações): idêntico,
  inclusive a assinatura do autor confere com a autoria coletada.
- Projeto de Lei Ordinária nº 1/2026 (14/01/2026): idêntico ao oficial.
- Camila Mão Amiga (Camila Gonçalves Araújo, PSDB), Serginho do JK (Sérgio
  Martins Vargas, PL) e Toninho Gladstone (Gladstone Correa Dias, PP): nome
  parlamentar, nome completo e partido idênticos às fichas oficiais.

## Limitações honestas

- **Subsídio não verificado.** Não foi encontrada, nesta data, fonte oficial
  atual com o valor mensal do subsídio dos vereadores de Pará de Minas. A
  configuração ficou com `subsidio_mensal: null` e o bloco de estimativa fica
  oculto no site até o valor e a fonte oficial (lei municipal ou portal da
  Câmara) serem preenchidos. Nenhum valor foi estimado sem fonte.
- A classificação é uma regra de texto simples e pública; pode errar em casos
  de fronteira. A regra está no JSON da cidade e na página de metodologia.
- O agrupamento de pedidos repetidos lê a ementa; grafias diferentes podem
  separar o mesmo lugar. Não é geocodificação.
- Presença é o registro do SAPL. Justificativas, licenças e suplências devem
  ser conferidas nas atas oficiais.
- O SAPL não informa, por si só, se um pedido foi atendido pela Prefeitura.
- Matérias de anos anteriores a 2025 não foram coletadas nesta demonstração;
  o comando aceita `--anos` para ampliar.
