# Detecção de EPI

**Fluxo:** câmera → quadro → YOLO (EPI + pessoas) → regra → incidente no banco → painel/alertas.

**Regra** (`app/visao/epi.py`, ajustes em `visao_computacional/config_deteccao.yaml`, bloco `epi`):
o modelo `best.pt` só vê o EPI *presente*; o `yolov8n.pt` acha as pessoas. Cada capacete/óculos é ligado
à pessoa em cuja cabeça aparece. Pessoa sem o EPI exigido (já suavizado no tempo) = incidente, no máximo um por câmera + tipo a cada
`espera_segundos`, e só com confiança de pessoa ≥ `confianca_minima`.

| Falta | Tipo de infração (criado sozinho) | Gravidade padrão |
|---|---|---|
| só capacete | Sem capacete | média (`gravidade_um_epi`) |
| só óculos | Sem óculos | média |
| os dois | Sem capacete e óculos | grave = alta (`gravidade_ambos`) |

## Precisão

1. **Limiar por classe** (`epi.confianca_por_classe`): capacete 0,50; óculos 0,25.
2. **Filtros geométricos** (`app/visao/filtros.py`, bloco `filtros`): capacete grande o bastante e no alto da pessoa;
   óculos pequeno e largo na cabeça; caixa com perfil de óculos nunca vira capacete.
3. **Suavização** (`app/visao/suavizacao.py`, bloco `suavizacao`): o estado muda após 5 análises seguidas e o
   incidente só sai com 3 s de falta contínua.
4. **Diagnóstico**: `visao_computacional/avaliar_modelo.py` salva as caixas em imagens; na tela de câmeras do
   técnico, abra uma câmera e marque *Modo diagnóstico*.

Para coletar fotos e retreinar: [treinar-modelo.md](treinar-modelo.md).

## Ponto único de "novo incidente"

`app/visao/eventos.py` — chamado por `salvar_incidente` logo depois de gravar no banco.

```python
from app.visao.eventos import ao_novo_incidente

@ao_novo_incidente
def notificar(incidente):   # NovoIncidente
    ...
```

`NovoIncidente` (use `.como_dict()` para JSON): `id_incidente`, `id_camera`, `codigo_camera`, `id_setor`,
`nome_setor`, `id_tipo`, `tipo`, `gravidade` (leve/media/grave/critica), `confianca` (0–1), `data_hora`,
`foto` (caminho relativo a `static/`).
Roda na thread da câmera: seja rápido (para algo lento, abra uma thread). Erro no ouvinte vai para o log e não para a detecção.

Ouvinte já ligado: `app/notificacoes/push.py` (push para gestores e supervisores, ver [notificacoes-web-push.md](notificacoes-web-push.md)).
Também há `ao_camera_offline(funcao(id_camera, codigo, quando))`, chamado quando uma câmera online cai.

## Última detecção por câmera

`GerenciadorCameras.ultima_deteccao(id_camera)` / `ServicoCamera.ultima_deteccao` (também em `situacao()["deteccao"]`,
rota `/visao/cameras/situacao`): `hora`, `pessoas`, `epis` (`CAPACETE`/`OCULOS` = `usando` | `ausente` | `sem_pessoa` |
`nao_exigido`), `detalhes` (por pessoa: caixa, confiança, `usando`, `faltando`) e `deteccoes` (tudo que o YOLO viu).
Fica em memória; `None` até a primeira análise.

## Painel

- **Alertas hoje / em aberto**: contados direto na tabela `Incidente` (aberto = pendente + em atendimento).
- **Conformidade**: % de pessoas conferidas hoje com o EPI completo (uma conferência por pessoa por segundo, somada na
  tabela `VerificacaoEpi`). Mostra "—" até a câmera conferir alguém.
