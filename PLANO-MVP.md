# Plano inicial do conversor de bordado

## Objetivo

Gerar uma matriz a partir de uma arte simples e validar o resultado na máquina usada no fluxo real. A primeira interface será web responsiva e executada localmente, sem autenticação.

## Arquitetura proposta

```text
CLI local ───────────────┐
                        ├── conversor Python ── OpenCV ── SVG ── Ink/Stitch ── matriz
Web React → API FastAPI ─┘
```

- O conversor coordena separação por cor, extração de contornos, preservação de vazados, escala física e exportação. Use a mesma função no terminal e na API.
- O Ink/Stitch recebe o SVG e exporta a matriz. A prévia e as medidas da interface devem refletir o arquivo ou o plano de pontos gerado.
- O primeiro caso usa PNG transparente, até duas cores chapadas, um preenchimento simples e largura expressa internamente em milímetros. Agrupe os objetos da mesma cor nas artes sem sobreposição. O painel mostra tamanho, sequência de cores e download.
- Stack proposta para a etapa web: React, TypeScript, Vite e FastAPI. Use Docker quando o teste do exportador estiver reproduzível. O primeiro deploy local pode servir a interface e a API na mesma origem.

## Ordem de implementação e validação

| Etapa | Entrega | Verificação |
| --- | --- | --- |
| Prova do exportador | SVG manual de duas cores com um vazado → `.PES` | Ler o arquivo gerado e verificar dimensões e blocos de linha. |
| Prova do conversor | PNG sintético equivalente → OpenCV → SVG → `.PES` | Preservar o vazado, a largura escolhida, a proporção e a separação das cores. |
| Teste com a bordadeira | Abrir no Embird e levar o arquivo à máquina pelo método habitual | Conferir importação, dimensões, cobertura e acabamento em retalho. Confirmar modelo, bastidor e formato utilizado. |
| MVP local | Upload, largura, prévia e download pela mesma tela web | Testar conversão e erros no navegador em desktop e largura de celular. |

As matrizes do pacote *Ganso e Cerejinhas* são referências para leitura e visualização. Para comparar uma conversão com uma matriz aprovada, use a arte original correspondente quando estiver disponível. Os JPGs do pacote são imagens de catálogo.

## Validação já realizada

- O Ink/Stitch 3.3.0 exportou um SVG manual para `.PES` pelo terminal no Windows. O arquivo foi lido com 60 × 30 mm, dois blocos de linha e 2.125 comandos de ponto.
- Um PNG sintético com duas cores passou por OpenCV, SVG e exportação. O `.PES` foi lido com 60 × 30 mm, dois blocos de linha e 2.111 comandos de ponto. A checagem confirmou a ausência de perfurações na parte central do vazado.
- O ZIP `amostra-teste-pes.zip` contém a entrada, o SVG gerado e a matriz para conferir no Embird. Importação pelo Embird, execução no container e bordado no tecido ainda precisam de validação.

## Origem das convenções de implementação

- **Fábrica de Landing Pages** e **Liveness Web** fundamentam a separação por funcionalidade, o TypeScript estrito, a centralização de HTTP e a reutilização justificada.
- **Liveness API** e **Fábrica de Landing Pages** fundamentam contratos explícitos, delegação da rota ao caso de uso e commits autorizados por responsabilidade.
- **Barbearia PWA** fundamenta a divisão web/API e a validação do fluxo no navegador. O projeto **Doutor Rafael** reforça a checagem de responsividade e acessibilidade e a distinção entre decisões aprovadas e propostas.

## Estado do MVP local

- O código está organizado em web e backend. A API e o CLI reaproveitam o mesmo conversor. O backend serve o build do React em http://127.0.0.1:8765.
- O endpoint `POST /api/matrizes` recebe `image` e as medidas em formulário multipart. Use `width_mm` para definir a largura, `width_mm` com `height_mm` para encaixar numa área retangular, ou `diameter_mm` para encaixar numa área circular. `fill_density` aceita `open`, `standard` ou `dense`. A resposta inclui dimensões observadas, densidade, cores dos blocos, contagem de pontos, prévia PNG e matriz em Base64. `GET /api/formatos` fornece a lista de formatos, com PES como padrão.
- Build e verificação de tipos do frontend passaram. O CLI e o download pelo navegador geraram a amostra de 60 × 30 mm, com dois blocos. Em viewport móvel de 390 px, o navegador exibiu o erro para um PNG inválido e gerou a matriz de 80 × 40 mm para o PNG de teste.
- A ampliação de formatos foi verificada com a exportação e leitura de 11 extensões de matriz do Ink/Stitch 3.3.0. O navegador baixou DST e JEF com a extensão selecionada. Para formatos que usam uma paleta de referência, a prévia combina os pontos do arquivo selecionado com as cores do mesmo desenho exportado em VP3.
- A próxima validação é abrir a matriz no Embird e bordar em retalho na máquina da usuária. Compatibilidade física e execução em container continuam a verificar.

## Entrada de fotos e preservação das cores

- O piloto recebe PNG e JPEG com ou sem transparência. A rota `POST /api/arte` permite conferir os contornos e o resultado da remoção opcional do fundo antes da exportação.
- A preparação agrupa tons próximos por vizinhança antes de extrair os contornos. Cada grupo usa uma cor da imagem como referência e a quantidade final de cores resulta das regiões encontradas. A remoção opcional de fundo usa a cor da borda e funciona melhor com tecido uniforme e contrastante.
- A amostra PNG original preservou 60 × 30 mm, dois blocos e o vazado. A preparação também foi exercitada no navegador a 390 px.
- A foto real da estampa passou pela preparação da arte. As sombras do tecido e as pétalas claras exigem uma separação melhor entre a estampa e o fundo. A validação no equipamento continua pendente.
- Com o agrupamento por semelhança, um JPEG sintético com variação de luminosidade passou de 32 para 11 cores na arte preparada. A matriz PES relida mediu 60 × 28 mm e teve 3.134 pontos. O PNG de referência gerou o mesmo PES de 60 × 30 mm. A amostra com 300 cores preservou a paleta tanto na arte preparada quanto no VP3 relido. A qualidade do agrupamento na foto da estampa ainda precisa ser conferida.
