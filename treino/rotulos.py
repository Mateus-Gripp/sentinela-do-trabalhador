# (arquivo, conjunto, regra de seleção, rótulos por pessoa: (capacete, colete)); None = não rotulado
# regra: "maior" = maior caixa; "lr2" = duas maiores, ordenadas esquerda->direita; "todas" = todas com altura > 20% do quadro
V = "videos/"
ROT = [
 ("videos_galpao.mp4", "ajuste", "lr2", [(1, 0), (1, 1)], (0, 1)),
 ("videos_obra.mp4",   "ajuste", "lr2", [(1, 1), (1, 1)], (0, 1)),
 (V+"pexels-4293960.mp4",  "ajuste", "lr2", [(0, 0), (0, 0)], (0, 1)),
 (V+"pexels-31373748.mp4", "ajuste", "todas", [(0, 0)], (0, 1)),
 (V+"pexels-38225293.mp4", "ajuste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-8471080.mp4",  "ajuste", "maior", [(1, 0)], (0.4, 1)),
 (V+"pexels-6195152.mp4",  "ajuste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-30283099.mp4", "ajuste", "maior", [(0, 1)], (0, 1)),
 (V+"pexels-36783844.mp4", "ajuste", "maior", [(None, 1)], (0, 1)),
 (V+"mixkit-778.mp4",      "ajuste", "maior", [(0, 0)], (0, 1)),
 (V+"mixkit-31136.mp4",    "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-4292299.mp4",  "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-4295734.mp4",  "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-31007051.mp4", "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-5100046.mp4",  "teste", "maior", [(1, 0)], (0.2, 1)),
 (V+"pexels-8487450.mp4",  "teste", "maior", [(0, 1)], (0, 1)),
 (V+"pexels-8964933.mp4",  "teste", "lr2", [(1, 1), (1, 1)], (0, 1)),
 (V+"pexels-35379366.mp4", "teste", "maior", [(1, 1)], (0, 1)),
 (V+"pexels-5215218.mp4",  "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-6473954.mp4",  "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-4292300.mp4",  "teste", "maior", [(0, 0)], (0, 1)),
 (V+"pexels-34572304.mp4", "teste", "maior", [(0, None)], (0, 1)),
 (V+"mixkit-4705.mp4",     "teste", "maior", [(0, 0)], (0, 1)),
]
