# Executar o Sentinela do Trabalhador no Linux

O ambiente desta máquina foi preparado em `.venv`, com Python 3.12 e PyTorch para CPU.

## Demonstração sem webcam

```bash
cd /home/mateus/projetos/sentinela-do-trabalhador
./iniciar.sh demo
```

Abra http://localhost:5000. O vídeo de demonstração reinicia ao chegar ao fim.
A primeira execução baixa `yolov8n-pose.pt`. Encerre com Ctrl+C no terminal.

## Selecionar vídeo pela interface

Com o servidor iniciado, abra http://localhost:5000 e clique em **Abrir vídeo**,
na parte inferior da imagem. Selecione um arquivo do computador e aguarde o envio.
A análise troca para o vídeo escolhido sem reiniciar o servidor. Você pode usar o
mesmo botão para trocar de vídeo novamente.

Aceita MP4, AVI, MOV, MKV, WebM e M4V, com limite de 1 GB e codecs compatíveis
com o OpenCV instalado. Arquivos inválidos não substituem a fonte atual.
Os arquivos enviados ficam em uma pasta temporária até o servidor ser encerrado;
a seleção não é salva como fonte para a próxima execução.

## GPU do Kaggle na interface ao vivo

Abra **⚙ Configurações → Processamento → GPU do Kaggle**. Baixe o notebook e o
pacote ZIP pelos links do painel. Execute o notebook na sua conta Kaggle com GPU
e Internet ativadas; depois copie a URL e o token gerados, use **Testar conexão**
e **Aplicar processamento** na interface local.

Também é possível preparar os arquivos com `./iniciar.sh kaggle`, ou criar o dataset
e o notebook direto na sua conta com `./iniciar.sh kaggle-publicar` (requer token
de API do Kaggle). O passo a passo
está em [integrations/kaggle/README.md](integrations/kaggle/README.md).
A sessão Kaggle precisa permanecer ativa. Para voltar à CPU, selecione **Este
computador** e aplique o processamento.

## Webcam no navegador

```bash
./iniciar.sh web --source 0
```

A câmera precisa estar disponível no Linux. Em WSL, a webcam do Windows pode
não estar exposta ao ambiente; nesse caso use um arquivo de vídeo ou uma câmera RTSP.

## Janela local

```bash
./iniciar.sh webcam --source 0
```

Também aceita `--source caminho/video.mp4`. Requer interface gráfica.
Q/Esc encerra, Espaço pausa e Z alterna as regiões de análise.

## Salvar vídeo anotado

```bash
mkdir -p output
./iniciar.sh render demo/corredor_armazem.mp4 output/corredor_armazem_epi.mp4
```

## Instalar em outra máquina

Com Python 3.12 e suporte a venv instalados:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
```

Alternativamente, com `uv` instalado:

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python torch torchvision --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv/bin/python -r requirements.txt
```

Use `settings_local.json` para ajustes locais; não é necessário criar `.env`.
O código lê variáveis de ambiente exportadas, mas não carrega arquivos `.env` automaticamente.
Para reduzir o custo de CPU em cenas próximas, experimente `INPUT_SIZE: 768`.
Pessoas pequenas/distantes podem exigir resolução maior.

O editor de zonas permite registrar requisitos por área. Os contadores gerais
continuam avaliando colete e capacete em todo o quadro, além de luvas quando a
exigência global está ativada. Os resultados por zona aparecem em cada pessoa.


## Avaliar luvas

```bash
./iniciar.sh web --source 0
```

Use uma câmera próxima, com os cotovelos, punhos e as duas mãos visíveis.
O protótipo procura luvas azuis por padrão. O painel mostra o total com par
detectado, ausência provável de luva e luvas não avaliadas, além das leituras
instantâneas de cada mão (esquerda/direita anatômicas).

- **Par detectado:** as duas regiões das mãos têm a cor configurada.
- **Ausência provável:** pelo menos uma região tem aparência de pele exposta.
- **Não avaliado:** falta informação para decidir; isso não conta como ausência.

O resultado do par é estabilizado entre quadros; as leituras de cada mão são
instantâneas. Quando o par fica não avaliado, o histórico é limpo imediatamente.

Em Configurações, marque **Exigir luvas na conformidade geral** se elas forem
obrigatórias. Também é possível exigir luvas apenas nas zonas. Um resultado
pendente na zona aparece como “não avaliado”, sem virar ausência confirmada.

Para mudar a cor ou os limites, adicione estas chaves a `settings_local.json`,
preservando seus outros ajustes, e reinicie:

```json
{
  "GLOVE_HSV": [[[90, 80, 50], [135, 255, 255]]],
  "GLOVE_THRESH": 0.35,
  "GLOVE_BARE_SKIN_THRESH": 0.45,
  "GLOVE_KEYPOINT_CONF": 0.50,
  "GLOVE_MIN_RADIUS": 6,
  "REQUIRE_GLOVES": false
}
```

Cada faixa é um par `[limite_inferior, limite_superior]` em HSV do OpenCV:
H de 0 a 179, S e V de 0 a 255. Pode haver várias faixas. Os limites são iniciais,
ainda sem calibração em vídeos reais. Uma luva de outra cor pode ficar não avaliada.

A pose não fornece contorno dos dedos nem comprova que a mão está visível.
Objetos, mangas e fundos da cor-alvo podem confundir a análise, assim como a
máscara de pele. Para avaliar a precisão, grave exemplos com e sem luvas, varie
iluminação e posição e compare com rótulos manuais em vídeos distintos dos usados
para ajustar os limites. Os vídeos de demonstração existentes não validam luvas.

## Sincronização e desempenho do vídeo

O modo padrão **Tempo real** mantém o ritmo do arquivo sem esperar a IA analisar
cada quadro. Entre análises, o fluxo óptico acompanha os pontos do esqueleto.
Esse acompanhamento estima o movimento; os vereditos de EPI só mudam quando a IA
faz uma nova análise. O modo usa uma entrada menor no modelo (até 768 pixels),
podendo perder pessoas pequenas/distantes em relação ao modo Quadro a quadro.
Desenhos sem acompanhamento confiável ou muito antigos são
ocultados até uma nova detecção.

O seletor ao lado de **Abrir vídeo** também oferece **Quadro a quadro**: analisa
todos os quadros e desenha os resultados exatos daquela imagem, podendo reproduzir
em câmera lenta na CPU. A troca de modo é imediata, sem reiniciar o servidor.

O maior lado da imagem é limitado a 1280 pixels antes da análise e transmissão,
preservando a proporção. Isso reduz o custo de vídeos em 4K. Para cenas com pessoas
muito pequenas, é possível aumentar `PROCESS_MAX_DIM` em `settings_local.json`
e reiniciar o servidor; isso aumenta o custo de processamento.
