[Projeto](../../README.md) / [Documentação](../../docs/README.md) / GPU do Kaggle

# Usar a GPU do Kaggle na interface local

A interface continua em http://localhost:5000, com seleção de vídeo, zonas e
contadores. Quando você ativa **GPU do Kaggle**, o computador envia quadros JPEG
ao notebook por HTTPS e recebe as detecções. A captura, o acompanhamento entre
quadros e a exibição continuam locais. Os quadros recebidos pelo serviço são
processados em memória, sem gravar cópias do vídeo no Kaggle.

## Preparar os arquivos

Na interface, abra **Ajustes → Processamento**, selecione **GPU do Kaggle**
e use **baixar notebook** e **baixar pacote ZIP**.

Também é possível gerar os dois arquivos pelo terminal:

```bash
./iniciar.sh kaggle
```

Os arquivos ficam em `output/kaggle/`:

- `Sentinela_do_Trabalhador_GPU.ipynb`: notebook que inicia a GPU e a conexão temporária.
- `sentinela-do-trabalhador-gpu.zip`: versão atual do código de análise e suas dependências.

O ZIP inclui somente código e licença. Não inclui vídeos, `settings_local.json`,
zonas, credenciais, `.venv` ou pesos do modelo. Gere novamente depois de alterar
o detector para manter computador e notebook com a mesma versão.

## Publicar automaticamente na sua conta (recomendado)

Em vez de criar o dataset e importar o notebook pela web, use a API oficial do Kaggle:

```bash
uv pip install --python .venv/bin/python kaggle   # uma vez
# Gere um token em https://www.kaggle.com/settings/api → Create New Token
mkdir -p ~/.kaggle && chmod 700 ~/.kaggle
nano ~/.kaggle/access_token && chmod 600 ~/.kaggle/access_token  # cole o token
./iniciar.sh kaggle-publicar
```

O comando gera o ZIP, cria o dataset **privado** `<usuário>/sentinela-do-trabalhador-gpu` (ou envia
uma nova versão quando o código mudou) e salva o notebook **privado**
`<usuário>/sentinela-do-trabalhador-gpu-service` com GPU T4 ×2, Internet e o dataset já anexados. O notebook
é salvo sem executar (equivalente a *Quick Save*), sem gastar cota de GPU. No fim, o
comando mostra o link do editor: abra-o, confira em **Settings** que GPU e Internet
estão ativas e use **Run All**; depois siga para *Conectar pela interface*.

Execute de novo sempre que alterar o detector. Se o código não mudou, o dataset não
recebe nova versão; use `--force` para enviar mesmo assim. O token de API da conta fica
somente em `~/.kaggle`; ele não entra no ZIP, no notebook nem em `settings_local.json`.
A Internet em notebooks exige conta com telefone verificado no Kaggle.

## Executar no Kaggle manualmente

1. Acesse [Kaggle Code](https://www.kaggle.com/code) na sua conta e importe o notebook.
   Mantenha-o privado.
2. Crie um dataset privado com `sentinela-do-trabalhador-gpu.zip` e adicione esse dataset às
   entradas do notebook. A preparação aceita tanto o arquivo ZIP quanto a pasta
   extraída automaticamente pelo Kaggle.
3. Nas configurações do notebook, ative **GPU T4 ×2** e **Internet**. O código usa
   uma GPU, `cuda:0`. Se a opção estiver indisponível, confira as cotas e os
   requisitos da sua conta no Kaggle.
4. Execute as células na ordem, ou use **Run All**. A primeira execução prepara
   as dependências e baixa `yolov8n-pose.pt`.
5. Aguarde aparecerem **URL** e **Token** na saída da célula de conexão.
   Mantenha a sessão interativa ativa enquanto usar a interface.

O notebook verifica CUDA e preserva as versões de PyTorch e torchvision fornecidas
pelo Kaggle. Não execute as instruções de instalação de PyTorch CPU do computador
local dentro do notebook.

## Conectar pela interface

1. Volte a http://localhost:5000 e abra **Ajustes → Processamento**.
2. Escolha **GPU do Kaggle**, cole a **URL do notebook** e o **Token do notebook**.
3. Clique em **Testar conexão**. A mensagem deve identificar a GPU.
4. Clique em **Aplicar processamento**. A troca acontece sem reiniciar o servidor
   ou enviar novamente o arquivo de vídeo. O cabeçalho mostra **IA: GPU Kaggle**.
5. Use **Tempo real** para acompanhar o vídeo, ou **Quadro a quadro** para aguardar
   a análise de cada imagem.

Esse token é gerado pelo notebook e autentica somente este serviço temporário.
Ele **não** é uma chave da API da sua conta Kaggle. Os dados são salvos no arquivo
local `settings_local.json`, ignorado pelo Git e com permissões restritas ao
usuário. As consultas da interface não devolvem o token salvo. Para manter o mesmo
token numa configuração existente, deixe o campo vazio sem alterar a URL.

## Encerrar e reconectar

Para voltar à CPU, selecione **Este computador** e clique em **Aplicar
processamento**. No notebook, altere `ENCERRAR = True` na última célula e execute-a
para parar o serviço e o túnel.

A conexão termina quando a sessão Kaggle ou o túnel é encerrado. Ao executar
novamente, copie a nova URL e o novo token. O serviço não reinicia sessões para
contornar limites do Kaggle. A interface informa falhas de conexão; ela não troca
para CPU sem você escolher essa opção.

A saída do notebook contém o token. Limpe as saídas antes de compartilhar ou
publicar uma cópia. O túnel é temporário e adequado ao experimento, sem garantia
de disponibilidade. Consulte [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks)
e [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Desempenho e limites

A GPU acelera a inferência do YOLO. A internet, a leitura do vídeo e o desenho na
CPU continuam influenciando o tempo total.

Dois tempos diferentes aparecem nesse caminho:

- `inference_ms`, devolvido por `/detect`, mede apenas `detect()` no serviço
  (o YOLO e as regras de EPI na T4). Não inclui decodificação da imagem, JSON,
  espera pelo lock do serviço, túnel ou internet.
- A **duração total da requisição** vai do envio pelo cliente local até a
  resposta. Ela já contém o `inference_ms`; as duas parcelas não se somam.

O registro histórico, sem dados brutos preservados, declara `inference_ms` de
cerca de 60 ms e duração total de 250 a 450 ms por requisição. Uma redação
anterior deste arquivo citava 250 a 400 ms para a ida e volta; sem registro bruto
para decidir, a documentação adota a faixa declarada mais ampla. São observações
pontuais com internet residencial, não medições repetidas nem garantia.
Para gerar um registro bruto por requisição com esses tempos separados, use
`python3 -m evaluation.remote_timing`, descrito em `evaluation/README.md`.

Para não deixar a GPU ociosa, a interface mantém até `REMOTE_PARALLEL` análises em
andamento (padrão 4; o servidor aceita de 1 a 8), reaproveita a conexão HTTPS e, no
modo Tempo real, envia a imagem já reduzida ao tamanho de entrada desse modo
(`min(INPUT_SIZE, INPUT_SIZE_NEAR)`, 768 px na configuração padrão). Respostas que
chegam fora de ordem são descartadas; o tracker nunca volta no tempo. No ensaio
histórico declarado com o vídeo de demonstração e quatro requisições simultâneas,
a taxa passou de ~2 para ~12 análises/s (um comentário do código registra ~11),
com o vídeo a ~11 FPS e resultados cerca de 0,4 s atrás do quadro exibido. A imagem reduzida também reduz o
detalhe das mãos, então luvas pequenas ficam mais vezes como "não avaliadas".

Para ajustar, adicione `"REMOTE_PARALLEL": 2` (de 1 a 8) a `settings_local.json` e
reinicie. Valores maiores só ajudam enquanto a GPU e o seu upload tiverem folga;
com a CPU local o paralelismo não é usado. Compare os indicadores **Análises de IA**
e **Exibição do vídeo** na interface; não há garantia de 25/30 FPS pela rede.
O stream usa o alvo configurado em `STREAM_FPS` (padrão 12).

Os vereditos e as zonas são processados com os ajustes locais enviados a cada
análise. O tracker e os IDs permanecem no computador. O envio usa compressão JPEG,
que pode mudar levemente as leituras de cor em relação à análise local.

## Verificação

Os testes automatizados exercitam o cliente, o serviço HTTP, autenticação,
serialização, troca de processamento e preparação do pacote. Eles usam um serviço
injetado para verificar o protocolo sem depender de GPU. A execução com GPU real
precisa ser validada na sua sessão Kaggle depois da ativação.
