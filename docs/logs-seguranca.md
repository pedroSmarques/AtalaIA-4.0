# Logs de segurança — tabela `EventoSeguranca`

Registra tentativas suspeitas e defesas acionadas. **Só registra**: a proteção continua sendo a de sempre (SQLAlchemy com parâmetros, escape automático do Jinja, CSRF do JWT, bcrypt). Código: `app/seguranca/` (detecção e registro), `src/models/evento_seguranca.py`, `src/dao/evento_seguranca_dao.py`. Tela: Técnico de TI → **Segurança** (`/tecnico/logs`).

| Campo | Tipo | Conteúdo |
|---|---|---|
| `id_evento` | INT PK | identificador |
| `tipo` | VARCHAR(30) | um dos tipos abaixo |
| `gravidade` | ENUM `baixa`, `media`, `alta`, `critica` | definida pelo tipo |
| `ip_origem` | VARCHAR(100) | IP de quem fez a requisição |
| `metodo` / `rota` | VARCHAR(10) / VARCHAR(255) | ex.: `POST` `/login` (sem query string) |
| `trecho_entrada` | VARCHAR(200) | `campo=valor` que disparou o evento, até 200 caracteres. Campos de senha/token/CSRF nunca são lidos; JWTs e `senha=...` dentro do texto viram `[removido]`. Guardado cru e **sempre escapado** na tela |
| `data_hora` | DATETIME | quando aconteceu |
| `fk_Usuarios_id_usuario` | INT NULL | usuário do cookie de sessão, se houver |

**Tipos e gravidade**

- `SQL_INJECTION` (alta), `XSS` (alta): padrões encontrados em parâmetros da URL ou campos de formulário (`app/seguranca/deteccao.py`).
- `RATE_LIMIT` (alta): login bloqueado após 5 falhas do mesmo IP em 5 min, ou troca de senha bloqueada.
- `LOGIN_FALHO_REPETIDO` (média): a partir da 3ª falha de login do mesmo IP em 5 min.
- `CSRF_INVALIDO` (média): POST sem token CSRF válido (recusado com 403).
- `JWT_INVALIDO` (média): cookie de sessão adulterado ou malformado. `JWT_EXCESSO` (alta): 5 tokens recusados (inválidos ou vencidos) do mesmo IP em 5 min.
- `SESSAO_REVOGADA` (média): token de conta desativada (ou com cargo alterado) usado depois da desativação.
- `ACESSO_NEGADO` (baixa): qualquer resposta 403 (ex.: técnico abrindo incidentes).
- `UPLOAD_RECUSADO` (média): arquivo que não é imagem de verdade ou maior que o limite.

**Alerta:** quando o mesmo IP passa de N eventos em 5 min (N padrão 10, ajustável em Técnico → Configurações, tabela `ConfiguracaoSistema`, chave `alerta_ip_limite`), os técnicos recebem uma notificação push (no máximo uma por IP a cada 5 min).

**Tabelas relacionadas:** `HistoricoConta` (desativações/reativações de contas: `acao`, `motivo`, `solicitado_por`, conta alterada e técnico que executou) e `logs` (auditoria geral, ações como `USUARIO_DESATIVADO`, `CAMERA_DEFEITO`, `COMUNICADO_SIMULADO`).

**Consultas úteis para relatório**

```sql
-- eventos por tipo no período
SELECT tipo, gravidade, COUNT(*) FROM EventoSeguranca
WHERE data_hora BETWEEN :inicio AND :fim GROUP BY tipo, gravidade;
-- IPs mais frequentes
SELECT ip_origem, COUNT(*) total FROM EventoSeguranca
WHERE data_hora BETWEEN :inicio AND :fim GROUP BY ip_origem ORDER BY total DESC LIMIT 5;
```

No código, `EventoSegurancaDAO` já oferece `contar_por_tipo`, `contar_por_gravidade`, `ips_mais_frequentes` e `listar`, todos com filtros `tipo`, `gravidade`, `ip`, `de`, `ate`.
