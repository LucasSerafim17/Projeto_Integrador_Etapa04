-- EXECUTE SOMENTE NO DATABASE senai, com autorização da escola.
-- Não inclui DROP, DELETE, ALTER ou operações nas tabelas de outros grupos.
-- Se modificar DB_TABLE_PREFIX no .env, modifique estes nomes igualmente.
USE senai;

CREATE TABLE IF NOT EXISTS pi_lserafim_usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(60) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    perfil VARCHAR(20) NOT NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em DATETIME NOT NULL,
    INDEX ix_pi_lserafim_usuarios_nome (nome)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pi_lserafim_equipamentos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(80) NOT NULL UNIQUE,
    setor VARCHAR(80) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pi_lserafim_eventos_processo (
    id INT AUTO_INCREMENT PRIMARY KEY,
    data_hora DATETIME NOT NULL,
    equipamento VARCHAR(80) NOT NULL,
    evento VARCHAR(100) NOT NULL,
    usuario VARCHAR(60) NOT NULL,
    nivel VARCHAR(20) NOT NULL,
    detalhes TEXT NOT NULL,
    INDEX ix_pi_lserafim_eventos_data_hora (data_hora)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pi_lserafim_medicoes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    data_hora DATETIME NOT NULL,
    temperatura FLOAT NOT NULL,
    velocidade INT NOT NULL,
    motor_ligado BOOLEAN NOT NULL,
    sensor_ativo BOOLEAN NOT NULL,
    pecas_produzidas INT NOT NULL,
    INDEX ix_pi_lserafim_medicoes_data_hora (data_hora)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS pi_lserafim_estado_processo (
    id INT PRIMARY KEY,
    motor_ligado BOOLEAN NOT NULL DEFAULT FALSE,
    velocidade INT NOT NULL DEFAULT 0,
    temperatura FLOAT NOT NULL DEFAULT 28.0,
    sensor_ativo BOOLEAN NOT NULL DEFAULT FALSE,
    pecas_produzidas INT NOT NULL DEFAULT 0,
    ultimo_tick DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Medicoes OPC UA reais: tabela nova, sem modificar o esquema RPM/temperatura.
CREATE TABLE IF NOT EXISTS pi_lserafim_medicoes_opc (
    id INT AUTO_INCREMENT PRIMARY KEY,
    data_hora DATETIME NOT NULL,
    start BOOLEAN NOT NULL,
    motor_ligado BOOLEAN NOT NULL,
    sensor_ativo BOOLEAN NOT NULL,
    velocidade_ms FLOAT NOT NULL,
    quantidade INT NOT NULL,
    limite INT NOT NULL,
    INDEX ix_pi_lserafim_opc_data (data_hora)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

SHOW TABLES LIKE 'pi_lserafim_%';

SELECT COUNT(*) AS total_usuarios FROM pi_lserafim_usuarios;
SELECT data_hora, equipamento, evento, usuario
FROM pi_lserafim_eventos_processo
ORDER BY data_hora DESC LIMIT 20;
