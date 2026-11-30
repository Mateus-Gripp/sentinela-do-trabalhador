# Treino dos classificadores de aparência

Scripts usados em 29/11/2026 para gerar `models/epi_cabeca_mnv3s.pt` e
`models/epi_tronco_mnv3s.pt`. Rode dentro de uma pasta de trabalho com:

- `css/` → pasta `css-data` da base Construction Site Safety (Kaggle:
  `snehilsanyal/construction-site-safety-image-dataset-roboflow`, CC BY 4.0);
- `videos/` → vídeos de ajuste do Pexels/Mixkit, com os nomes de `rotulos.py`;
- `yolov8n-pose.pt`.

```bash
python recortes.py        # gera dados/{train,valid}/{cab,tro}/{0,1}
python treinar.py cab     # cabeça: capacete × sem capacete
python treinar.py tro     # tronco: colete × sem colete
```

`rotulos.py` lista as pessoas rotuladas por vídeo e o conjunto de cada vídeo.
Só os vídeos de ajuste novos entram no treino; os históricos e os de teste
ficam de fora. Os recortes usam `core.appearance.square_crop`, a mesma função
do sistema em uso.

## Bonés do Open Images (rede `epi_cabeca_mnv3s.pt`)

Caixas da classe "Hat" (`/m/02dl1y`) dos arquivos `validation-annotations-bbox.csv`
e `test-annotations-bbox.csv` do Open Images, sem `IsGroupOf`, `IsDepiction` nem
`IsTruncated`, com largura ≥ 6% e altura ≥ 4% da imagem. Cada caixa vira um recorte
de cabeça (do topo do chapéu para baixo, lado = 2 × a altura do chapéu) em
`dados/{train,valid}/cab/0/`. Os recortes que a rede anterior via como capacete
foram revistos à mão, e 14 capacetes rotulados como chapéu foram apagados. Depois,
`python treinar.py cab`. A rede anterior foi mantida como `epi_cabeca_lado_mnv3s.pt`.
