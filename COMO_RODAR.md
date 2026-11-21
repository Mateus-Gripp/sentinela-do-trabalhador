[Projeto](README.md) / [Documentação](docs/README.md) / Guia de execução

# Do ambiente ao primeiro vídeo

Instale as dependências, abra a demonstração e escolha como quer analisar as imagens.
Este guia atende Windows, Linux e macOS.

| Sua situação | Próximo passo |
|---|---|
| Vou instalar pela primeira vez | [Preparar o ambiente](#preparar-o-ambiente) |
| Já tenho o ambiente instalado | [Abrir o painel](#abrir-o-painel) |
| Quero trocar a câmera ou o vídeo | [Escolher a fonte](#escolher-a-fonte) |
| Algo não funcionou | [Problemas comuns](#problemas-comuns) |

## Preparar o ambiente

Tenha **Git**, **Python 3.10 ou superior** e internet para a instalação e o primeiro
download do modelo. Python 3.12 é a versão usada no ambiente de desenvolvimento.
Uma GPU é opcional.

### Baixe o código

```bash
git clone https://github.com/Mateus-Gripp/sentinela-do-trabalhador.git
cd sentinela-do-trabalhador
```

Execute os comandos seguintes nessa pasta. Se o repositório estiver privado, a
conta autenticada no Git precisa ter acesso.

### Instale as dependências

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

O menu `iniciar.bat` também prepara o ambiente na primeira execução e oferece
acesso à webcam, ao painel e à exportação de vídeos.

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Se a distribuição não disponibilizar o módulo `venv`, instale o suporte a ambientes
virtuais do Python antes de criar `.venv`.

</details>

Os exemplos usam o executável de `.venv` diretamente. A ativação do ambiente no
terminal é opcional.

## Abrir o painel

Comece pelo vídeo incluído; ele permite conhecer o sistema sem conectar uma câmera.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
.\.venv\Scripts\python.exe server.py --host 127.0.0.1 --source demo/corredor_armazem.mp4
```

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
.venv/bin/python server.py --host 127.0.0.1 --source demo/corredor_armazem.mp4
```

No Linux, o atalho equivalente é:

```bash
./iniciar.sh demo
```

</details>

1. Abra **[localhost:5000](http://localhost:5000)**.
2. Aguarde a preparação do modelo e a primeira análise.
3. Confira o vídeo anotado e os indicadores do painel.
4. Use `Ctrl+C` no terminal para encerrar o servidor.

O modelo `yolov8n-pose.pt` é baixado automaticamente quando ainda não está na
instalação. O primeiro início pode demorar; observe o terminal para acompanhar.
Se escolher outra porta, use o endereço correspondente mostrado no terminal.

## Escolher a fonte

### Outro vídeo do computador

Clique em **Abrir vídeo**, no topo do painel. Selecione o arquivo e aguarde o envio.
A fonte muda sem reiniciar o servidor.

O painel aceita MP4, AVI, MOV, MKV, WebM e M4V, com limite de 1 GB e codecs
compatíveis com o OpenCV instalado. O arquivo enviado fica temporariamente no
servidor; essa seleção não substitui a fonte da próxima inicialização.

### Webcam no navegador

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
.\.venv\Scripts\python.exe server.py --host 127.0.0.1 --source 0
```

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
.venv/bin/python server.py --host 127.0.0.1 --source 0
```

</details>

Use `1`, `2` e outros índices para selecionar outra webcam. Em WSL, a câmera do
Windows pode não estar disponível para o Linux; o vídeo de demonstração ou uma
câmera IP permitem continuar a avaliação.

### Câmera IP e configuração salva

O argumento `--source` também aceita uma URL RTSP. Use o endereço indicado pelo
fabricante da câmera, por exemplo `rtsp://192.168.0.50:554/stream1`.

Você também pode salvar a fonte em **Ajustes → Câmera**. Para usar o valor salvo,
inicie `server.py --host 127.0.0.1` sem `--source`: o argumento da linha de comando
tem prioridade sobre a configuração local.

## Conhecer os controles

| Controle | Resultado |
|---|---|
| **Tempo real** | Mantém o ritmo do arquivo e acompanha as marcações entre análises |
| **Quadro a quadro** | Aguarda a análise de cada imagem; pode reproduzir mais devagar na CPU |
| **Zonas** | Permite desenhar áreas e escolher os equipamentos exigidos em cada uma |
| **Ajustes** | Reúne fonte, processamento, desempenho e limites de detecção |
| **Ampliar vídeo** | Abre a área de vídeo em tela cheia; `Esc` retorna |

O seletor de reprodução fica abaixo do vídeo. Os botões **Zonas** e **Ajustes** ficam
acima dele. Os dialogs podem ser fechados com `Esc`.

Os contadores e alertas combinam as exigências globais com as das zonas ocupadas.
Os requisitos das zonas são adicionais. Um equipamento não avaliável mantém a
conformidade inconclusiva, a menos que outro item exigido tenha ausência provável.
Os resultados específicos das zonas aparecem em cada pessoa; consulte o
[guia de detecção](docs/deteccao.md).

## Janela local e exportação

O `detect.py` abre uma janela do sistema, e o `render.py` grava um arquivo anotado.
Os exemplos completos para cada sistema estão no [guia dos vídeos](demo/README.md).

Na janela local, `Q` ou `Esc` encerram, `Espaço` pausa e `Z` alterna as regiões de
análise. A janela requer uma sessão gráfica disponível no computador.

## GPU do Kaggle

A demonstração inicial pode ser executada na CPU. Para usar a análise remota:

1. Abra **Ajustes → Processamento** e selecione **GPU do Kaggle**.
2. Baixe o notebook e o pacote ZIP pelos links apresentados.
3. Prepare a sessão na sua conta seguindo o [guia do Kaggle](integrations/kaggle/README.md).
4. Informe a URL e o token do notebook, teste a conexão e aplique o processamento.

Para retornar à análise local, selecione **Este computador** e clique em
**Aplicar processamento**. A sessão do Kaggle precisa permanecer ativa durante
seu uso.

## Problemas comuns

| Situação | O que conferir |
|---|---|
| `python` não é encontrado | Confira a instalação do Python e sua disponibilidade no terminal; no Linux/macOS, use `python3` para criar o ambiente |
| `ModuleNotFoundError` | Instale `requirements.txt` com o mesmo Python de `.venv` usado para iniciar o programa |
| O navegador não abre o painel | Mantenha o terminal do servidor aberto, aguarde a inicialização e confira o endereço e a porta exibidos |
| A porta 5000 está ocupada | Acrescente `--port 5001` ao comando do servidor e abra `http://localhost:5001` |
| A webcam não abre | Confira o índice, a disponibilidade da câmera e se outro aplicativo a está usando |
| O vídeo parece lento | Confira o modo de reprodução e compare as taxas de exibição e análise no painel |
| A sessão do Kaggle terminou | Abra **Ajustes → Processamento**, selecione **Este computador** e aplique |
| As mãos aparecem como não avaliadas | Confira visibilidade, tamanho das mãos e cor da luva; esse estado é esperado quando falta informação |
| O novo visual não aparece após uma atualização | Reinicie o servidor e recarregue a página no navegador |

## Próximos passos

[Personalizar a instalação](docs/configuracao.md) ·
[Entender o desempenho](docs/desempenho.md) ·
[Explorar a documentação](docs/README.md)
