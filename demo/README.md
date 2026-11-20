[Projeto](../README.md) / [Documentação](../docs/README.md) / Demonstrações

# Veja o sistema em ação

As versões abaixo usam o mesmo clipe: duas pessoas caminhando pelo corredor de um
armazém. Você pode assistir ao resultado ou usar o original para executar a análise.

[![Demonstração em tempo real com marcações de EPI e taxas na tela](../docs/images/tempo-real-preview.png)](corredor_armazem_tempo_real.mp4)

**Clique na imagem para abrir a gravação em tempo real.**

## Escolha a versão

| Arquivo | Conteúdo | Duração |
|---|---|---|
| [Tempo real](corredor_armazem_tempo_real.mp4) | Captura do pipeline na CPU, com tempo de gravação, posição da fonte e FPS na tela | 12 s |
| [Identificado](corredor_armazem_identificado.mp4) | Vídeo processado com marcações de EPI, esqueleto e painel | Cerca de 14 s |
| [Original](corredor_armazem.mp4) | Entrada para reproduzir a análise, em 1920 × 1080 | Cerca de 14 s |

O original é uma cópia do arquivo `10817415-hd_1920_1080_30fps.mp4`, escolhido para a
capa. A [prévia animada do README](../docs/images/capa-corredor-armazem.gif) mostra um
trecho da versão identificada. Os dois resultados distribuídos usam H.264.

## Sobre a captura em tempo real

A gravação acompanha o ritmo do arquivo durante a execução do pipeline. O rodapé
identifica a fonte como arquivo e mostra as taxas medidas de análise e exibição.
As marcações acompanham o movimento entre as análises da IA.

| Medida | Resultado registrado |
|---|---|
| Tempo de captura | 12,0004 s |
| Avanço do arquivo | 11,98 s |
| Mediana de análise | 8 análises/s |
| Mediana de exibição | 12 quadros/s |

As [amostras e configurações](corredor_armazem_tempo_real.json) acompanham o MP4.
Consulte [modos e desempenho](../docs/desempenho.md) para interpretar os indicadores.

## Reproduzir a análise

Prepare o ambiente seguindo o [início rápido](../README.md#inicio-rapido).
Os comandos a seguir partem da raiz do repositório.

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

No Linux, o atalho é `./iniciar.sh demo`.

</details>

Abra **[localhost:5000](http://localhost:5000)**. A demonstração usa o arquivo original
para fazer novas análises durante a execução.

## Gerar um vídeo identificado

A exportação incluída usa inferência em 1280 e `CONF_THRESH=0.50`. Para reproduzir
esse limiar, defina `"CONF_THRESH": 0.50` em `settings_local.json`, preservando seus
outros ajustes. A [configuração](../docs/configuracao.md) explica esse arquivo.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
New-Item -ItemType Directory -Force output | Out-Null
.\.venv\Scripts\python.exe render.py demo/corredor_armazem.mp4 output/corredor_armazem_epi.mp4 --imgsz 1280
```

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
mkdir -p output
.venv/bin/python render.py demo/corredor_armazem.mp4 output/corredor_armazem_epi.mp4 --imgsz 1280
```

</details>

O `render.py` executa a análise local e grava o resultado em `output/`. O tempo de
processamento pode ser maior que a duração do vídeo.

<details>
<summary><strong>Compartilhar o resultado em H.264</strong></summary>

Com FFmpeg disponível no terminal, converta a saída para reprodução em navegadores:

```bash
ffmpeg -i output/corredor_armazem_epi.mp4 -an -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart output/corredor_armazem_identificado.mp4
```

</details>

## Abrir uma janela local

Para exibir o vídeo em uma janela do sistema, use o Python de `.venv` para executar
`detect.py --source demo/corredor_armazem.mp4`.

| Tecla | Ação |
|---|---|
| `Q` ou `Esc` | Encerrar |
| `Espaço` | Pausar ou continuar |
| `Z` | Alternar as regiões de análise |

As marcações são resultados do detector; a avaliação de luvas é experimental.
Os exemplos demonstram o funcionamento e não medem a precisão em campo.

[Guia de execução](../COMO_RODAR.md) · [Critérios de detecção](../docs/deteccao.md)
