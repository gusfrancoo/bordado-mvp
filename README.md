# Conversor de bordado

MVP web local para converter uma arte ou foto em PNG/JPEG em uma matriz de bordado. Confira a arte preparada, escolha a largura e o formato da matriz e veja os pontos do arquivo antes de baixar.

## Rodar no Windows

Na pasta do projeto, com o ambiente e o front preparados, execute:

~~~powershell
.\iniciar.ps1
~~~

Abra [http://127.0.0.1:8765](http://127.0.0.1:8765). Clique em **Usar imagem de teste**, deixe a largura em 6 cm, escolha **Formato da matriz** e selecione **Gerar matriz**. Pare o processo com Ctrl+C.

O servidor escreve o andamento das requisições no terminal e em `.local/servidor.log`. Para acompanhar a instância que já está rodando em outro terminal, use `Get-Content .\.local\servidor.log -Tail 30 -Wait` na pasta do projeto.

O Ink/Stitch tem 300 segundos para gerar a matriz. Para usar outro prazo, defina a variável antes de iniciar o backend e recarregue a tela depois do reinício. O navegador usa o prazo enviado pelo backend e dá mais 30 segundos para as demais etapas da requisição.

~~~powershell
$env:INKSTITCH_TIMEOUT_SECONDS = '600'
.\iniciar.ps1
~~~

O Ink/Stitch 3.3.0 instalado exporta `.pes` (padrão), `.pec`, `.dst`, `.exp`, `.jef`, `.sew`, `.vp3`, `.xxx`, `.u01`, `.tbf` e `.gcode`. O `.pes` usa a versão 6 para gravar os tons da arte preparada. Confira se o modelo da máquina aceita a extensão e a versão escolhidas. A prévia usa os pontos do formato selecionado. Quando a tela mostra **Cores de referência**, use a sequência exibida para preparar as linhas.

## Preparar outro ambiente

1. Use Python 3.11, Node.js compatível com a versão do Vite do projeto e npm.
2. Baixe o ZIP Windows do [Ink/Stitch 3.3.0](https://github.com/inkstitch/inkstitch/releases/tag/v3.3.0) e extraia a pasta `inkstitch` para `.tools/`. O executável fica em `.tools/inkstitch/bin/inkstitch.exe`. Para usar outra instalação, configure `INKSTITCH_EXECUTABLE` com o caminho completo do binário.
3. Prepare o backend e compile o front.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix web ci
npm.cmd --prefix web run build
.\iniciar.ps1
~~~

Para editar o front com recarga automática, mantenha o backend na porta 8765 e execute `npm.cmd --prefix web run dev` em outro terminal. A rota `/api` será encaminhada pelo Vite.

## Converter sem a interface

~~~powershell
$env:PYTHONPATH = 'backend'
.\.venv\Scripts\python.exe -m app.cli web/public/amostra.png --width-mm 60 --output amostra.pes
~~~

Para exportar outro formato no CLI, altere a extensão de `--output`, por exemplo, para `amostra.jef`.

Use `--width-mm` para definir a largura final. Acrescente `--height-mm` para encaixar a arte numa área retangular ou use `--diameter-mm` para uma área circular. `--fill-density` aceita `open`, `standard` e `dense`.

O CLI e a API usam a mesma função de conversão. Use `--ignore-background` no CLI para ignorar tecido de cor uniforme na borda. A API recebe a imagem e a opção de fundo em `POST /api/arte` para mostrar o desenho preparado. `GET /api/formatos` lista as extensões. `POST /api/matrizes` recebe também a largura em milímetros e o campo opcional `matrix_format` (por exemplo, `jef`) e devolve `matrix_base64`, a extensão em `matrix_format`, as prévias, o tamanho, a contagem de pontos e a sequência de linhas. Cada conversão usa um diretório temporário e o serviço fica disponível apenas na própria máquina.

A preparação agrupa pixels vizinhos de tons próximos. No teste atual, se o agrupamento deixar mais de 12 cores, o conversor aproxima os tons da imagem para montar uma paleta de até 12 cores antes de extrair os contornos. A mesma regra é usada na arte preparada e na geração da matriz. A paleta gravada na matriz depende do formato da máquina. A opção **Ignorar fundo da borda** usa a cor ao redor da imagem como referência e funciona melhor com tecido uniforme e contrastante. Compare **Original** e **Arte preparada** para conferir o que será bordado.

Na etapa **Matriz**, escolha a largura do desenho ou informe a área disponível, retangular ou circular. As medidas configuráveis vão de 1 a 20 cm, e o conversor mantém a proporção da arte. A densidade pode ser **Aberto**, **Padrão** ou **Mais fechado**. Confira o tamanho real na aba **Pontos** antes de levar a matriz à máquina.

O piloto aceita JPEG e PNG, com ou sem transparência. Arquivos de até 24 MB e 64 megapixels são reduzidos se necessário para o processamento. Regiões de uma cor são agrupadas e os vazados transparentes são preservados.

## Documentação

- [Convenções de implementação](AGENTS.md)
- [Plano e validações](PLANO-MVP.md)
