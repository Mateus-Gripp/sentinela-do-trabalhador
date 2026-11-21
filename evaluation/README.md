# Avaliação reproduzível

Esta pasta separa a **recontagem de evidências antigas** de uma **nova avaliação
do código atual**. As cópias em `results/historical/` preservam os arquivos que
estavam apenas em `output/relatorio/`. Não foram feitas novas medições de acurácia
ao criar esta pasta.

## Conferir os resultados históricos

Na raiz do projeto, sem carregar YOLO nem acessar a rede:

```bash
python3 -m evaluation.evaluate historical
python3 -m evaluation.evaluate historical --output output/recontagem-historica.json
```

O comando reconta as linhas de `avaliacao.json`, com **positivo = EPI ausente**.
Na seleção automática original (galpão a 768 px e obra a 1280 px), o colete tem
TP 211, FP 0, FN 0 e TN 527 entre os pares pessoa–quadro atribuídos. O capacete
tem TN 738 e nenhum caso de ausência: a revocação de ausência é `null`, não 100%.
As detecções extras são apresentadas separadamente:

| Vídeo / entrada | Quadros com detecção extra | Quadros com alerta falso no extra |
|---|---:|---:|
| Galpão / 768 | 8 de 211 | 0 |
| Galpão / 1280 | 2 de 211 | 2 |
| Obra / 768 | 13 de 158 | 13 |
| Obra / 1280 | 4 de 158 | 2 |

São quatro pessoas em dois clipes (~27 s), com quadros correlacionados e somente
uma pessoa sem colete. O procedimento original atribuía as duas maiores caixas
às pessoas da esquerda e direita. Não havia caixas manuais independentes para
verificar essa associação. Os 738 pares não são 738 pessoas ou cenas independentes.

O [manifesto](results/historical/manifest.json) identifica os arquivos por SHA256
e registra as lacunas de proveniência. `tempos.json` contém a medição usada na
Tabela 5 do relatório; `resultados.json` contém medições anteriores em vídeos de
demonstração, não uma avaliação de acurácia. As versões exatas das bibliotecas e
a revisão do código da coleta histórica não foram registradas. Não se atribuem
as versões do ambiente atual àquela coleta.

## Avaliar o código atual com referência humana

Separe vídeos de ajuste e de avaliação antes de escolher limiares. Inclua cenas
e indivíduos diferentes, pessoas com e sem cada EPI, oclusões, distância e
iluminação variadas. Anote manualmente **todas as pessoas de cada quadro
selecionado**, inclusive quando não usam EPI. Quadros sem pessoas usam `people: []`.

Salve um JSON com `schema_version: 1` e a lista `frames`. Os índices são baseados
em zero no **vídeo original**, e `box` usa pixels originais `[x1,y1,x2,y2]`.
Use `true` para presente, `false` para ausente e `null` para não observável.
Mantenha um `id` textual por pessoa. `vest` e `helmet` são obrigatórios;
`gloves` pode ser omitido ou `null` se não for rotulado.

Este trecho é **apenas um exemplo de formato**, sem relação com qualquer pessoa
ou rótulo real dos vídeos distribuídos:

```json
{
  "schema_version": 1,
  "frames": [
    {
      "frame": 0,
      "people": [
        {"id": "pessoa-a", "box": [100, 80, 220, 400],
         "vest": true, "helmet": false, "gloves": null}
      ]
    },
    {"frame": 30, "people": []}
  ]
}
```

Opcionalmente inclua `video_sha256` na raiz para impedir o uso das anotações com
outro vídeo. A origem dos vídeos e as condições de anotação devem acompanhar o
conjunto, além de uma revisão humana das caixas e dos casos inconclusivos.

Depois de instalar as dependências do projeto e ter os pesos baixados localmente:

```bash
.venv/bin/python -m evaluation.evaluate video \
  --video /caminho/video-original.mp4 \
  --annotations /caminho/referencia-manual.json \
  --model yolov8n-pose.pt \
  --config evaluation/config.json \
  --imgsz 768 --max-dim 1280 --iou 0.5 \
  --output output/avaliacao-atual.json
```

No Windows, substitua `.venv/bin/python` por `.venv\Scripts\python.exe` e coloque
o comando em uma linha. O avaliador exige os arquivos locais de entrada e não
baixa modelos. A execução é em CPU e não envia imagens a serviços externos.

`config.json` fixa os parâmetros de análise, rastreamento e votação, sobrescrevendo
os ajustes locais que poderiam afetar esta execução. Para testar outra votação,
copie esse arquivo e modifique `STABILIZE_WINDOW` / `STABILIZE_RATIO`. O resultado
inclui a configuração efetiva, regras de cor, versões de bibliotecas, hashes do
código, modelo, vídeo e anotações. Parâmetros de câmera, URLs e tokens locais não
são exportados. Não altere os registros históricos para representar resultados novos.

## Como ler uma nova avaliação

- A associação usa IoU decrescente, de forma gulosa e um-a-um, com o limiar
  informado. Não usa o rótulo de EPI nem a posição esquerda/direita como referência.
  A associação pode falhar com sobreposição; inspecione os erros.
- Os resultados brutos e estabilizados aparecem separados. O tracker recebe
  somente as predições, sem usar as caixas ou identidades humanas para votar.
- `detection` contabiliza pessoas localizadas, perdidas e detecções extras.
- `conditional_on_matched_person` mede a classificação somente nos pares
  associados. Predição `null` é abstenção e fica separada da matriz; rótulo humano
  `null` não entra no cálculo de acerto.
- `end_to_end_absence` também conta pessoas perdidas e abstenções como ausências
  não sinalizadas. Alertas em caixas extras entram como falsos positivos, assumindo
  que todas as pessoas do quadro foram anotadas. Alertas em referência humana
  `null` ficam sem pontuação. Denominadores sem suporte retornam `null`.
- A janela temporal conta **quadros anotados analisados**. Se eles estão muito
  espaçados, a votação tem outro significado temporal; registre a amostragem.
- O tempo mediano inclui a primeira inferência e caracteriza apenas essa execução.
  Não é uma medição de latência do painel, zonas, cronômetro de violações ou GPU.

Este procedimento permite produzir e conferir novas medições. Ele não preenche
rótulos ausentes nem estabelece, por si só, validação em campo.
