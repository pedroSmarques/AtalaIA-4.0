-- ==========================================================
-- Criação do Banco de Dados: ATALAIA
-- ==========================================================
CREATE DATABASE IF NOT EXISTS atalaia
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE atalaia;

-- ==========================================================
-- 1. Criação das Tabelas Independentes (Sem Chaves Estrangeiras)
-- ==========================================================

CREATE TABLE setor (
    id_setor INT AUTO_INCREMENT PRIMARY KEY,
    nome_setor VARCHAR(60) NOT NULL,
    descricao TEXT,
    nivel_risco ENUM('baixo', 'medio', 'alto', 'critico') NOT NULL
);

CREATE TABLE usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    cpf VARCHAR(14) UNIQUE NOT NULL,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    cargo ENUM('Gestor', 'Supervisor', 'Tecnico') NOT NULL,
    status_conta ENUM('ativo', 'inativo', 'bloqueado') NOT NULL,
    token_push VARCHAR(255) NULL,
    foto_perfil VARCHAR(100) NULL, -- nome do arquivo em static/uploads/avatares/
    data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE TipoInfracao (
    id_tipo_infracao INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    gravidade ENUM('leve', 'media', 'grave', 'critica') NOT NULL,
    norma_relacionada VARCHAR(30)
);

-- ==========================================================
-- 2. Criação das Tabelas Dependentes (Com Chaves Estrangeiras)
-- ==========================================================

-- Tabela Associativa N:M (Setor <-> Usuarios)
CREATE TABLE setor_usuario (
    fk_Setor_id_setor INT NOT NULL,
    fk_Usuarios_id_usuario INT NOT NULL,
    PRIMARY KEY (fk_Setor_id_setor, fk_Usuarios_id_usuario),
    FOREIGN KEY (fk_Setor_id_setor) REFERENCES Setor(id_setor) ON DELETE CASCADE,
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario) ON DELETE CASCADE
);

CREATE TABLE camera (
    id_camera INT AUTO_INCREMENT PRIMARY KEY,
    codigo_identificador VARCHAR(50) NOT NULL,
    url_rtsp_stream VARCHAR(512) NOT NULL,
    status ENUM('ativa', 'inativa', 'manutenção') NOT NULL,
    fps_operacao INT NOT NULL,
    fk_Setor_id_setor INT NOT NULL,
    FOREIGN KEY (fk_Setor_id_setor) REFERENCES Setor(id_setor)
);

CREATE TABLE incidente (
    id_incidente INT AUTO_INCREMENT PRIMARY KEY,
    data_hora_deteccao DATETIME NOT NULL,
    caminho_snapshot VARCHAR(255) NOT NULL,
    confianca_ia FLOAT NOT NULL,
    status_atendimento ENUM('pendente', 'em atendimento', 'resolvido', 'falso positivo') DEFAULT 'pendente',
    observacao_atendimento TEXT,
    data_hora_resolucao DATETIME NULL,
    fk_Camera_id_camera INT NOT NULL,
    fk_TipoInfracao_id_tipo_infracao INT NOT NULL,
    fk_Usuarios_id_usuario INT NULL, -- NULLable pois a IA cadastra sem dono inicial
    FOREIGN KEY (fk_Camera_id_camera) REFERENCES Camera(id_camera),
    FOREIGN KEY (fk_TipoInfracao_id_tipo_infracao) REFERENCES TipoInfracao(id_tipo_infracao),
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario)
);

CREATE TABLE notificacoesPush (
    id_notificacao INT AUTO_INCREMENT PRIMARY KEY,
    data_hora_envio DATETIME NOT NULL,
    status_envio ENUM('enviado', 'entregue', 'lido', 'falha') NOT NULL,
    fk_Usuarios_id_usuario INT NOT NULL,
    fk_Incidente_id_incidente INT NOT NULL,
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario),
    FOREIGN KEY (fk_Incidente_id_incidente) REFERENCES Incidente(id_incidente) ON DELETE CASCADE
);

CREATE TABLE logs (
    id_log INT AUTO_INCREMENT PRIMARY KEY,
    acao_realizada VARCHAR(30) NOT NULL,
    tabela_afetada VARCHAR(50) NULL,
    id_registro_afetado INT NULL,
    ip_origem VARCHAR(100) NOT NULL,
    detalhes TEXT NULL,
    data_hora DATETIME DEFAULT CURRENT_TIMESTAMP,
    fk_Usuarios_id_usuario INT NULL, -- NULLable para permitir logs do próprio sistema
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario)
);

-- ==========================================================
-- 3. Alterações posteriores (para bancos já criados)
--    Quem criou o banco antes deste script rode os comandos abaixo.
--    (criar_usuarios_teste.py e o próprio app também aplicam isto sozinhos.)
-- ==========================================================

-- Foto de perfil do usuário (Meu perfil)
ALTER TABLE usuarios ADD COLUMN foto_perfil VARCHAR(100) NULL AFTER token_push;

-- Conferências de EPI por dia e câmera (indicador de conformidade do painel)
CREATE TABLE IF NOT EXISTS VerificacaoEpi (
    id_verificacao INT AUTO_INCREMENT PRIMARY KEY,
    dia DATE NOT NULL,
    pessoas_verificadas INT NOT NULL DEFAULT 0,
    pessoas_conformes INT NOT NULL DEFAULT 0,
    fk_Camera_id_camera INT NOT NULL,
    UNIQUE KEY uq_verificacao_dia_camera (dia, fk_Camera_id_camera),
    FOREIGN KEY (fk_Camera_id_camera) REFERENCES Camera(id_camera)
);

-- Aparelhos inscritos nas notificações push (um usuário pode ter vários: celular, PC...)
CREATE TABLE IF NOT EXISTS InscricaoPush (
    id_inscricao INT AUTO_INCREMENT PRIMARY KEY,
    endpoint VARCHAR(500) NOT NULL,
    chave_p256dh VARCHAR(200) NOT NULL,
    chave_auth VARCHAR(100) NOT NULL,
    navegador VARCHAR(255) NULL,
    data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP,
    fk_Usuarios_id_usuario INT NOT NULL,
    UNIQUE KEY uq_inscricao_endpoint (endpoint),
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario) ON DELETE CASCADE
);

-- Perfil Técnico de TI: senha provisória e sessão derrubada ao desativar a conta
ALTER TABLE usuarios ADD COLUMN troca_senha_obrigatoria BOOLEAN NOT NULL DEFAULT 0;
ALTER TABLE usuarios ADD COLUMN versao_sessao INT NOT NULL DEFAULT 0;

-- Manutenção de câmeras: situação "com defeito" e descrição do problema
ALTER TABLE camera MODIFY COLUMN status ENUM('ativa', 'inativa', 'manutenção', 'defeito') NOT NULL;
ALTER TABLE camera ADD COLUMN descricao_status VARCHAR(500) NULL;
ALTER TABLE camera ADD COLUMN status_desde DATETIME NULL;

-- Simulação de incidente (demonstração): marca interna, fora dos relatórios
ALTER TABLE incidente ADD COLUMN simulado BOOLEAN NOT NULL DEFAULT 0;
ALTER TABLE incidente ADD COLUMN gravidade_informada VARCHAR(10) NULL;

-- Logs de segurança (docs/logs-seguranca.md)
CREATE TABLE IF NOT EXISTS EventoSeguranca (
    id_evento INT AUTO_INCREMENT PRIMARY KEY,
    tipo VARCHAR(30) NOT NULL,
    gravidade ENUM('baixa', 'media', 'alta', 'critica') NOT NULL,
    ip_origem VARCHAR(100) NOT NULL,
    metodo VARCHAR(10) NULL,
    rota VARCHAR(255) NULL,
    trecho_entrada VARCHAR(200) NULL,
    data_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fk_Usuarios_id_usuario INT NULL,
    INDEX ix_evento_data (data_hora),
    INDEX ix_evento_ip_data (ip_origem, data_hora),
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario) ON DELETE SET NULL
);

-- Desativações e reativações de contas (a conta nunca é apagada)
CREATE TABLE IF NOT EXISTS HistoricoConta (
    id_historico INT AUTO_INCREMENT PRIMARY KEY,
    acao VARCHAR(20) NOT NULL,
    motivo VARCHAR(500) NOT NULL,
    solicitado_por VARCHAR(150) NOT NULL,
    data_hora DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fk_Usuarios_id_usuario INT NOT NULL,
    fk_Usuarios_id_tecnico INT NULL,
    FOREIGN KEY (fk_Usuarios_id_usuario) REFERENCES Usuarios(id_usuario),
    FOREIGN KEY (fk_Usuarios_id_tecnico) REFERENCES Usuarios(id_usuario)
);

-- Ajustes feitos pelo técnico na tela (e-mail do responsável, limite do alerta por IP)
CREATE TABLE IF NOT EXISTS ConfiguracaoSistema (
    chave VARCHAR(50) PRIMARY KEY,
    valor VARCHAR(255) NOT NULL
);

-- FIM DO SCRIPT
