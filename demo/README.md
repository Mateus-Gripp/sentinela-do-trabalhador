# Vídeo de demonstração

O clipe escolhido mostra duas pessoas caminhando pelo corredor de um armazém,
com aproximadamente 14 segundos.

| Arquivo | Conteúdo |
|---|---|
| [`corredor_armazem_identificado.mp4`](corredor_armazem_identificado.mp4) | Versão processada, com marcações de EPI, esqueleto e painel de resultados |
| [`corredor_armazem.mp4`](corredor_armazem.mp4) | Vídeo original, em 1920 × 1080, usado como entrada do detector |

O original é uma cópia de `10817415-hd_1920_1080_30fps.mp4`, escolhido para a capa.
A [prévia animada](../docs/images/capa-corredor-armazem.gif) usa um trecho da versão
identificada. O MP4 processado usa H.264 para reprodução em navegadores.

A exportação incluída usa resolução de inferência 1280 e `CONF_THRESH=0.50` para
filtrar detecções de baixa confiança nesta cena. Esse limiar pode ser definido em
`settings_local.json` para reproduzir a configuração.

As marcações são resultados do detector; a avaliação de luvas é experimental.

Para abrir o original com análise de EPI ao vivo:

```bash
./iniciar.sh demo
```

Para gerar novamente o resultado anotado, basta usar a CPU local:

```bash
mkdir -p output
python render.py demo/corredor_armazem.mp4 output/corredor_armazem_epi.mp4 --imgsz 1280
```

Para converter o resultado para H.264 com FFmpeg:

```bash
ffmpeg -i output/corredor_armazem_epi.mp4 -an -c:v libx264 -crf 23 -pix_fmt yuv420p -movflags +faststart demo/corredor_armazem_identificado.mp4
```
