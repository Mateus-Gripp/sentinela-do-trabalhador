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
