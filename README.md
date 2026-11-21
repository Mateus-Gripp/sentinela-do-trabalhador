<div align="center">
  <img src="static/brand-mark.svg" width="76" height="76" alt="Escudo com capacete do Sentinela do Trabalhador">
  <h1>Sentinela do Trabalhador</h1>
  <p><strong>Monitoramento visual de equipamentos de proteção individual.</strong></p>
  <p>Colete e capacete em vídeo, com painel de monitoramento<br>e avaliação experimental de luvas.</p>
  <p>
    <a href="pyproject.toml"><img src="docs/badges/python.svg" alt="Python 3.10 ou superior"></a>
    <a href="docs/README.md"><img src="docs/badges/interface.svg" alt="Interface web em Flask"></a>
    <a href="https://github.com/Mateus-Gripp/sentinela-do-trabalhador/actions/workflows/ci.yml"><img src="docs/badges/ci.svg" alt="Testes e lint no GitHub Actions"></a>
    <a href="LICENSE"><img src="docs/badges/licenca.svg" alt="Licença AGPL 3.0"></a>
  </p>
  <p>
    <a href="#inicio-rapido">Começar agora</a> ·
    <a href="#demonstracoes">Ver demonstrações</a> ·
    <a href="docs/README.md">Explorar a documentação</a>
  </p>
</div>

[![Identificação de EPI no corredor de um armazém](docs/images/capa-corredor-armazem.gif)](demo/corredor_armazem_identificado.mp4)

<p align="center"><sub>Clique na prévia para abrir o vídeo identificado completo.</sub></p>

**Experimente na CPU, com o vídeo incluído no projeto.** O painel também aceita
webcam, arquivos próprios e câmeras IP. O uso de GPU local ou do Kaggle é opcional.

## Neste guia

[Início rápido](#inicio-rapido) · [Painel](#painel-de-monitoramento) ·
[Demonstrações](#demonstracoes) · [Recursos](#recursos) ·
[Documentação](#documentacao) · [Desenvolvimento](#desenvolvimento) ·
[Limitações](#limites-da-avaliacao) · [Licença](#licenca)

<a id="inicio-rapido"></a>
## Início rápido

### 1. Baixe o projeto

Você precisa de **Git**, **Python 3.10 ou superior** e conexão com a internet para
instalar as dependências e baixar o modelo na primeira execução. O ambiente de
desenvolvimento usa Python 3.12; o CI verifica Python 3.10 e 3.12.

```bash
git clone https://github.com/Mateus-Gripp/sentinela-do-trabalhador.git
cd sentinela-do-trabalhador
```

Enquanto o repositório estiver privado, a conta usada no Git precisa ter acesso.

### 2. Prepare o ambiente e abra a demonstração

Escolha o seu sistema. Os comandos abaixo usam o Python do ambiente virtual
diretamente, sem precisar ativá-lo no terminal.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py --host 127.0.0.1 --source demo/corredor_armazem.mp4
```

O arquivo [`iniciar.bat`](iniciar.bat) também oferece um menu para webcam, painel e
exportação de vídeo, com preparação do ambiente na primeira execução.

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py --host 127.0.0.1 --source demo/corredor_armazem.mp4
```

No Linux, depois de instalar as dependências, o atalho `./iniciar.sh demo` abre a
mesma demonstração.

</details>

### 3. Veja o resultado no navegador

Abra **[localhost:5000](http://localhost:5000)** e aguarde a câmera e o modelo
ficarem prontos. O vídeo incluído reinicia ao chegar ao fim.

| Quero fazer | Onde encontrar |
|---|---|
| Analisar outro arquivo | **Abrir vídeo**, no topo do painel |
| Acompanhar o ritmo original | **Tempo real**, no seletor abaixo do vídeo |
| Analisar cada quadro | **Quadro a quadro**, no mesmo seletor |
| Definir equipamentos por área | **Zonas**, acima do vídeo |
| Ajustar detecção ou processamento | **Ajustes**, acima do vídeo |
| Encerrar o servidor | `Ctrl+C` no terminal |

O primeiro início pode demorar enquanto o modelo é baixado. Se precisar de ajuda,
consulte o [guia de execução e solução de problemas](COMO_RODAR.md).

## Painel de monitoramento

![Painel do Sentinela do Trabalhador com indicadores e vídeo anotado](docs/images/painel-monitoramento.png)

O painel reúne pessoas monitoradas, conformidade, alertas e desempenho. Os
controles de vídeo ficam fora da imagem; a avaliação de luvas e os eventos têm
áreas próprias. O layout se adapta ao computador e ao celular.

[Ver a interface no celular](docs/images/painel-monitoramento-mobile.png) ·
[Conhecer as referências de design](docs/design.md)

<a id="demonstracoes"></a>
## Demonstrações

As três versões usam o mesmo clipe do corredor de um armazém:

| Versão | O que você verá | Duração |
|---|---|---|
| [Tempo real na CPU](demo/corredor_armazem_tempo_real.mp4) | Captura do sistema em execução, com relógio e taxas de análise e exibição | 12 s |
| [Vídeo identificado](demo/corredor_armazem_identificado.mp4) | Resultado processado com marcações de EPI, esqueleto e painel | Cerca de 14 s |
| [Vídeo original](demo/corredor_armazem.mp4) | Arquivo de entrada para reproduzir a análise | Cerca de 14 s |

Na gravação em tempo real, o arquivo avançou **11,98 segundos em 12 segundos de
captura**. As medianas registradas foram **8 análises/s** e **12 quadros/s na
exibição**, usando CPU local. Esses valores descrevem essa gravação.

[Detalhes dos vídeos](demo/README.md) ·
[Medições da captura](demo/corredor_armazem_tempo_real.json) ·
[Entender os modos e o desempenho](docs/desempenho.md)

## Recursos

| Recurso | Como ajuda na operação |
|---|---|
| **Colete e capacete** | Avaliações independentes por pessoa, com regiões estimadas a partir da pose |
| **Marcações no vídeo** | Esqueleto e rótulos indicam a região e o estado de cada equipamento |
| **Rastreamento** | IDs temporários e estabilização dos resultados entre quadros |
| **Zonas de segurança** | Polígonos com requisitos de colete, capacete e luvas por área |
| **Painel web** | Indicadores, alertas, eventos da sessão e controles de reprodução |
| **Diferentes fontes** | Webcam, arquivo de vídeo ou câmera IP via RTSP |
| **Exportação** | Gravação de um arquivo MP4 com as anotações do detector |
| **Processamento opcional na GPU** | Análise local ou em uma sessão do Kaggle, mantendo a interface no computador |
| **Luvas experimentais** | Avaliação de luvas azuis com estados de presença, ausência provável e não avaliado |

A análise combina **YOLOv8-pose**, regras de cor e forma e estabilização temporal.
O modelo de pose localiza as pessoas e seus pontos do corpo; as regras do projeto
avaliam as regiões dos equipamentos.
[Veja o fluxo de detecção](docs/deteccao.md).

<a id="documentacao"></a>
## Documentação

| Seu objetivo | Guia |
|---|---|
| Instalar, executar e resolver os problemas mais comuns | [Guia de execução](COMO_RODAR.md) |
| Navegar por todos os assuntos | [Central da documentação](docs/README.md) |
| Adaptar câmera, limites e luvas ao seu ambiente | [Configuração](docs/configuracao.md) |
| Entender a análise dos equipamentos | [Detecção de EPI](docs/deteccao.md) |
| Escolher modo de reprodução e avaliar o desempenho | [Tempo real e desempenho](docs/desempenho.md) |
| Usar uma sessão de GPU remota | [Integração com o Kaggle](integrations/kaggle/README.md) |
| Integrar ou modificar o código | [API HTTP](docs/api.md) e [arquitetura](docs/arquitetura.md) |
| Entender a organização visual | [Direção visual e 10 referências](docs/design.md) |

<details>
<summary><strong>Mapa do projeto</strong></summary>

```text
sentinela-do-trabalhador/
├── server.py              Painel web, transmissão e APIs
├── detect.py              Janela local para webcam, arquivo ou RTSP
├── render.py              Exportação de vídeo anotado
├── config.py              Valores padrão e ajustes locais
├── core/                  Detecção, rastreamento, captura e movimento
├── templates/             Estrutura do painel
├── static/                Estilos, interações, ícones e marca
├── integrations/kaggle/   Notebook, serviço remoto e preparação do pacote
├── demo/                  Vídeos e medições de demonstração
├── docs/                  Guias e imagens
└── tests/                 Testes automatizados
```

</details>

## Desenvolvimento

O fluxo de contribuição inclui ambiente virtual, dependências de desenvolvimento,
lint e testes automatizados. Os comandos de preparação para cada sistema estão
em [CONTRIBUTING.md](CONTRIBUTING.md).

[Histórico de mudanças](CHANGELOG.md) ·
[Execuções do CI](https://github.com/Mateus-Gripp/sentinela-do-trabalhador/actions/workflows/ci.yml) ·
[Relatar um problema de segurança](SECURITY.md)

<a id="limites-da-avaliacao"></a>
## Limites da avaliação

O projeto é uma ferramenta de apoio à observação de EPI. As regras dependem da
aparência dos equipamentos, iluminação, tamanho e visibilidade das pessoas.
O resultado deve ser conferido por quem acompanha a operação.

- A detecção de colete e capacete usa heurísticas; as demonstrações não constituem
  uma avaliação de precisão em campo.
- A análise de luvas é um protótipo por cor. Nos três equipamentos, **não avaliado**
  significa que faltou informação para decidir e não equivale à ausência.
- Os IDs de rastreamento são temporários. O projeto não realiza reconhecimento
  facial nem vincula detecções a uma identidade pessoal.

Os critérios e limitações estão detalhados no [guia de detecção](docs/deteccao.md).
O [protocolo de avaliação](evaluation/README.md) separa a evidência histórica das
novas medições. Os [documentos acadêmicos](docs/academico/README.md) reúnem a
proposta e o relatório com suas pendências de preenchimento.

<a id="licenca"></a>
## Licença

Distribuído sob **AGPL-3.0-or-later**. Consulte o texto da [licença](LICENSE) e os
[avisos de autoria](NOTICE). Os ícones Lucide têm seus próprios
[avisos de licença](static/icons/LICENSE).

<p align="center"><sub>Sentinela do Trabalhador · Visibilidade para acompanhar a segurança.</sub></p>
