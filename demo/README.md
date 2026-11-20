# Vídeos de demonstração

O clipe escolhido mostra duas pessoas caminhando pelo corredor de um armazém,
com aproximadamente 14 segundos.

| Arquivo | Conteúdo |
|---|---|
| [`corredor_armazem_tempo_real.mp4`](corredor_armazem_tempo_real.mp4) | Captura de 12 segundos do pipeline em modo tempo real, com CPU local |
| [`corredor_armazem_identificado.mp4`](corredor_armazem_identificado.mp4) | Versão processada, com marcações de EPI, esqueleto e painel de resultados |
| [`corredor_armazem.mp4`](corredor_armazem.mp4) | Vídeo original, em 1920 × 1080, usado como entrada do detector |

O original é uma cópia de `10817415-hd_1920_1080_30fps.mp4`, escolhido para a capa.
A [prévia animada](../docs/images/capa-corredor-armazem.gif) usa um trecho da versão
identificada. O MP4 processado usa H.264 para reprodução em navegadores.

A exportação incluída usa resolução de inferência 1280 e `CONF_THRESH=0.50` para
filtrar detecções de baixa confiança nesta cena. Esse limiar pode ser definido em
`settings_local.json` para reproduzir a configuração.

As marcações são resultados do detector; a avaliação de luvas é experimental.

## Gravação em tempo real

A versão `corredor_armazem_tempo_real.mp4` registra a saída do pipeline enquanto
o vídeo original avança no ritmo normal. O rodapé identifica a fonte como arquivo
e mostra o tempo da gravação, a posição no vídeo, os FPS da IA e os FPS da exibição.

A captura usa CPU local, inferência em 768, imagem limitada a 1280 pixels no maior
lado, `CONF_THRESH=0.50` e exibição configurada para 12 FPS. As marcações acompanham
o movimento entre análises. O desempenho observado está registrado em
[`corredor_armazem_tempo_real.json`](corredor_armazem_tempo_real.json).

A duração da gravação e o avanço da fonte são medidos pelo relógio durante a
captura. O MP4 preserva esse ritmo e usa H.264 para reprodução em navegadores.

## Executar a demonstração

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
