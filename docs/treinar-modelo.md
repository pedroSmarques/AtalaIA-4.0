# Retreinar o modelo (capacete e óculos)

O modelo atual foi treinado com só 30 fotos. Os filtros reduzem alertas errados, mas só mais fotos fazem o
óculos transparente ser detectado.

## 1. Coletar
`.venv\Scripts\python.exe visao_computacional\coletar_dataset.py` (a lista do que fotografar aparece no início).
Meta: 300 fotos ou mais. Autorização de imagem das pessoas fotografadas é obrigatória.

## 2. Rotular no Roboflow (plano grátis; confira se o projeto é privado, no plano grátis ele pode ser público)
1. Abra o projeto atual e envie as fotos de `visao_computacional/dataset_coleta/` (as antigas continuam nele).
2. Classes **exatamente** `CAPACETE` e `OCULOS`. Caixa justa; óculos comum, estojo e objetos parecidos **não**
   recebem caixa: marque a foto como *null* (é o exemplo negativo).
3. Divisão 70/20/10. Fotos em sequência quase iguais devem ficar na mesma parte.
4. Pré-processamento: *Auto-Orient* e *Resize 640x640 **Fit (black edges)***. Não use *Stretch* (a versão anterior
   usou, e deforma capacete e óculos). Aumentos: brilho ±20%, rotação ±10°.
5. *Export* → formato **YOLOv8** → baixar o zip.

## 3. Ajuste fino no Google Colab (GPU grátis)
*Ambiente de execução → Alterar tipo → GPU T4*. Envie o zip e o `best.pt` atual
(`visao_computacional/runs/detect/train/weights/best.pt`).

```bash
!pip install ultralytics
!unzip -q dataset.zip -d /content/dataset
!yolo detect train model=/content/best.pt data=/content/dataset/data.yaml epochs=100 imgsz=640 batch=16 patience=25 name=ajuste
!yolo detect val model=/content/runs/detect/ajuste/weights/best.pt data=/content/dataset/data.yaml imgsz=640 split=test
```

## 4. Conferir
- `data.yaml`: `names: ['CAPACETE', 'OCULOS']`.
- **mAP50** de cada classe (alvo ≥ 0,85) e recall do `OCULOS`. Compare com o atual no mesmo conjunto de teste.
- `runs/detect/ajuste/confusion_matrix_normalized.png`: a diagonal deve ser alta; olhe a confusão entre as duas
  classes e a coluna *background* (falsos positivos).

## 5. Trocar no projeto
1. Salve o novo arquivo em `visao_computacional/runs/detect/ajuste/weights/best.pt` (não apague o antigo).
2. Em `visao_computacional/config_deteccao.yaml`, aponte `modelo:` para ele.
3. Rode `avaliar_modelo.py` na câmera, ajuste `confianca_por_classe` se preciso e reinicie o servidor.
4. Piorou? Volte a linha `modelo:` para o caminho anterior.

Arquivos `.pt` não vão para o Git: guarde uma cópia no Drive. Como as fotos novas não são esticadas, os limites de
`filtros:` podem precisar de ajuste (as recusas aparecem com o motivo no diagnóstico).
