# Desertos de transporte em Pirituba

Mapa do atendimento de ônibus e trem em Pirituba (São Paulo), feito com dados abertos. O projeto mede, para cada um dos 478 setores censitários do distrito, a distância até a parada mais próxima e quantas partidas passam por perto num dia útil. Depois classifica cada setor duas vezes, uma pela distância e outra pela quantidade de ônibus e trens, sempre comparando com a cidade inteira.

Projeto Extensionista da disciplina Ciência de Dados 1.

![Mapa do atendimento de transporte em Pirituba](saida/figuras/01_mapa_classes.png)

## O que encontramos

Pirituba tem 179.724 moradores em 13,6 km² (Censo 2022).

- **Quase todos moram perto de um ponto.** A distância mediana até a parada mais próxima é de 116 m, e só 4,6% dos moradores estão a mais de 300 m. Pela distância, só 7,5% dos moradores estão entre os 10% piores da cidade.
- **O problema é quanto transporte passa.** Pela frequência, 23,6% dos moradores (42.353 pessoas, 132 setores) estão entre os 10% com menos ônibus e trens por perto em São Paulo, mais que o dobro do esperado.
- **Pirituba fica na metade de baixo da cidade.** Pela nota combinada, ocupa a 68ª posição entre os 96 distritos (1 é o melhor atendido).
- **No ponto de ônibus mais próximo, passa pouco.** Para 50% dos moradores, o ponto mais próximo tem até 5 ônibus por hora (a mediana da cidade é 10). Cada estação de trem tem 18 trens por hora, somando os dois sentidos.
- **O trem alcança poucos.** 11% dos moradores vivem a até 500 m de uma estação. Nessa faixa a oferta média é de 3.356 ônibus por dia perto de casa, contra 7.781 para quem mora a mais de 2 km. Uma hipótese, que não testamos, é que os corredores de ônibus mais movimentados ficam longe das estações.
- **A prioridade se concentra.** 40 setores, com 20.734 moradores (11,5% do distrito), têm população acima da mediana e oferta entre as 25% mais baixas.
- **Do ponto mais isolado até o centro.** Saindo do setor mais distante de qualquer parada (442 m), o Google Maps dá 33 min até a Barra Funda, 1 h 12 até a Sé e 1 h 20 até Pinheiros (passando pela Luz nos dois últimos), e 24 min são a pé até a estação Pirituba (consulta única, em [`saida/benchmark_tempos.csv`](saida/benchmark_tempos.csv)).
- **Proposta.** Uma linha de micro-ônibus por estação (Piqueri, Pirituba e Vila Clarice) ligando os 40 setores prioritários ao trem, mais reforço dos ônibus atuais. Meta: +636 saídas por dia a 500 m de casa. Detalhes na seção 10 do notebook e na documentação.
- **Trem e metrô.** A ferrovia Santos–Jundiaí foi construída entre 1862 e 1867; a estação Pirituba abriu em 1885, Vila Clarice em 1955 e Piqueri em 1960 (fonte: Estações Ferroviárias do Estado de São Paulo). Não há metrô no distrito.

A tabela com os 10 setores mais críticos está em [`saida/top10_setores_carga.csv`](saida/top10_setores_carga.csv). O mapa interativo está em [`saida/mapa_pirituba.html`](saida/mapa_pirituba.html): abra no navegador, pinte os setores por distância, quantidade de ônibus e trens ou índice de acesso, aplique filtros (por exemplo, só os setores com parada a mais de 200 m) e veja o resumo de moradores se atualizar. Também dá para ver Pirituba junto com a cidade toda, com os outros 95 distritos coloridos pelo índice de acesso. Para refazê-lo sem rodar o notebook inteiro: `python notebooks/gerar_mapa_interativo.py`.

## Conteúdo do repositório

```
.
├── notebooks/
│   └── Desertos_Transporte_Pirituba.ipynb   análise completa, já executada
├── docs/
│   └── Documentacao_Tecnica_Pirituba.docx   relatório técnico (4 páginas)
├── apresentacao/
│   ├── index.html                           slides para público leigo, 17 slides, para 15 minutos (abre no navegador)
│   ├── mapa_pirituba_real.png               mapa de ruas da capa (© colaboradores do OpenStreetMap)
│   └── gerar_mapa_capa.py                   refaz o mapa da capa (precisa de internet)
├── saida/
│   ├── figuras/                             gráficos em PNG
│   ├── mapa_pirituba.html                   mapa interativo
│   ├── setores_pirituba.csv / .gpkg         resultado por setor (o .gpkg abre no QGIS)
│   ├── top10_setores_carga.csv              10 setores prioritários
│   ├── top10_setores_indice.csv             10 setores com pior nota combinada
│   ├── ranking_distritos.csv                96 distritos comparados
│   ├── robustez.csv                         teste com 9 cenários
│   └── indicadores.json                     números usados nos textos
├── identidade/                              brasão da PUC-SP usado na apresentação e na documentação
├── dados/                                   arquivos de entrada (não versionados, veja abaixo)
├── requirements.txt
└── README.md
```

## Como reproduzir

1. Instale o Python 3.10 ou mais novo e as bibliotecas:

   ```bash
   pip install -r requirements.txt
   ```

2. Baixe os arquivos de entrada (tabela abaixo) e coloque todos na pasta `dados/`.

3. Abra o notebook e execute tudo em ordem:

   ```bash
   jupyter lab notebooks/Desertos_Transporte_Pirituba.ipynb
   ```

   Ou rode sem abrir a interface:

   ```bash
   jupyter nbconvert --to notebook --execute --inplace notebooks/Desertos_Transporte_Pirituba.ipynb
   ```

   Em um computador comum a execução leva alguns minutos. Os resultados vão para `saida/`.

### Dados de entrada

Os arquivos brutos não estão no repositório. O do IBGE tem 182 MB, acima do limite de 100 MB por arquivo do GitHub, e os GTFS são grandes.

| Arquivo | O que é | Onde baixar |
|---|---|---|
| `SP_setores_CD2022.gpkg` | Setores censitários com população (Censo 2022) | IBGE: `ftp.ibge.gov.br` > Censo_Demografico_2022 > Agregados_por_Setores_Censitarios > malha_com_atributos > setores > gpkg > UF > SP |
| `_gtfs.zip` | Paradas, linhas e horários de ônibus, metrô e trem da cidade | SPTrans Desenvolvedores: `sptrans.com.br/desenvolvedores` (cadastro gratuito) |
| `artesp_gtfs.zip` | Horários dos ônibus intermunicipais | Dados abertos da ARTESP |
| `geoportal_distrito_municipal_v2.gpkg` | Limites dos distritos | GeoSampa: `geosampa.prefeitura.sp.gov.br` |
| `geoportal_estacao_metro_v2.gpkg`, `geoportal_estacao_trem_v2.gpkg` | Estações | GeoSampa |
| `geoportal_terminal_onibus_v2.gpkg`, `geoportal_ponto_onibus.gpkg` | Terminais e pontos de ônibus (usados para conferir o GTFS) | GeoSampa |

## Como a classificação funciona

Para cada setor censitário medimos duas coisas:

1. **Distância**: metros, em linha reta, do centro do setor até a parada mais próxima.
2. **Frequência**: soma das partidas de um dia útil (quarta-feira) nas paradas a até 500 m. Linhas descritas por intervalo no GTFS entram pela divisão da duração da faixa pelo intervalo.

Cada medida tem a sua própria classificação, e as duas comparam o setor com a cidade inteira, contando moradores (não setores). Ordenamos os moradores de São Paulo do melhor ao pior e cortamos em 50%, 30%, 10% e 10%:

| Classe | Quem entra | Distância | Frequência (ônibus e trens por dia a 500 m) |
|---|---|---|---|
| Bem atendido | Melhor metade da cidade | até 117 m | mais de 5.617 |
| Atendimento regular | Os 30% seguintes | de 117 a 187 m | de 3.003 a 5.617 |
| Atenção | Os 10% seguintes | de 187 a 239 m | de 1.935 a 3.003 |
| Deserto relativo | Os 10% piores | acima de 239 m | até 1.935 |

"Relativo" quer dizer comparado ao resto de São Paulo: um setor em deserto relativo não fica sem transporte, está entre os 10% piores da cidade naquela medida.

### Nota combinada (só para ordenar)

Para montar listas únicas (ranking dos distritos, setores de maior carga, teste de robustez), usamos também uma nota de 0 a 1 que junta as duas medidas. Ela não define nenhuma classe.

- **Nota de distância** = distância / 1.500 m, limitada a 1.
- **Nota de frequência** = 1 − log(1 + partidas) / log(1 + P95 da cidade), limitada entre 0 e 1.
- **Nota combinada** = 0,5 × nota de distância + 0,5 × nota de frequência. Vai de 0 (bem atendido) a 1 (deserto).
- **Carga** = nota combinada × população, usada para ordenar os setores prioritários.

Também reportamos o **deserto absoluto**, com nota combinada a partir de 0,6. Pirituba não tem nenhum setor nessa faixa.

### Checagem dos dados e teste de robustez

- O GTFS foi comparado ao cadastro do GeoSampa: 100% das estações de metrô, 94,9% das de trem e 99,5% dos pontos de ônibus têm uma parada do GTFS a até 150 m (50 m para ônibus).
- O cálculo foi refeito com raios de 300, 500 e 800 m e três combinações de peso. A correlação de Spearman com o ranking base fica em 0,89 ou mais. A lista exata dos 10% de setores mais críticos varia: entre 51% e 100% dos setores se repetem.

## Limitações

- A distância é em linha reta. O caminho real é maior, e a ferrovia, os córregos e os morros pesam em Pirituba.
- O setor é representado pelo centroide. Em setores grandes, quem mora na ponta pode estar mais longe.
- O GTFS traz a oferta programada. Atraso, lotação e viagem cancelada não entram.
- Só entra o dia útil. Sábado, domingo e feriado não foram analisados.
- Fretados e linhas fora dos feeds da SPTrans e da ARTESP não contam.
- Raio, pesos e cortes são escolhas do grupo. O teste de robustez mostra o efeito delas, mas não as elimina.
- Os números não substituem o conhecimento de quem mora no bairro.

## Próximos passos

- Trocar a linha reta pela distância a pé na rede de ruas (OpenStreetMap, biblioteca `osmnx`).
- Incluir sábado e domingo.
- Cruzar as classificações com renda e idade dos moradores, que o Censo também traz.
- Verificar em campo os 10 setores prioritários.

## Licença e créditos

A apresentação e a documentação seguem o [Manual de Identidade Visual da PUC-SP](https://pucsp.br/universidade/manual-de-identidade-visual) (azul #3F77B4, amarelo #E4C023, fonte Georgia em negrito nos títulos). O brasão pertence à PUC-SP.

Os dados são abertos e pertencem a IBGE, SPTrans, ARTESP e Prefeitura de São Paulo (GeoSampa). O código deste repositório pode ser reutilizado com citação do projeto.
