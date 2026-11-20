# Vídeo de demonstração

O vídeo mantido no projeto é `corredor_armazem.mp4`: duas pessoas caminhando
pelo corredor de um armazém, em 1920 × 1080, com aproximadamente 14 segundos.

Ele é uma cópia do arquivo `10817415-hd_1920_1080_30fps.mp4` escolhido para a capa.
A prévia animada em `../docs/images/capa-corredor-armazem.gif` usa um trecho desse clipe.
O MP4 é o vídeo de entrada, sem as anotações do detector.

Para abrir a demonstração com análise de EPI:

```bash
./iniciar.sh demo
```

Para salvar o resultado anotado:

```bash
python render.py demo/corredor_armazem.mp4 output/corredor_armazem_epi.mp4
```
