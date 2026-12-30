import sqlite3
from pathlib import Path

BANCO = Path(__file__).with_name("usuarios.db")

conexao = sqlite3.connect(BANCO)
conexao.execute("PRAGMA foreign_keys = ON")

conexao.execute("""
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    senha TEXT NOT NULL,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
""")

conexao.execute("""
CREATE TABLE IF NOT EXISTS lancamentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL CHECK (tipo IN ('entrada', 'fixa', 'variavel')),
    descricao TEXT NOT NULL,
    centavos INTEGER NOT NULL CHECK (centavos > 0),
    data TEXT NOT NULL
)
""")

conexao.execute(
    "CREATE INDEX IF NOT EXISTS idx_lanc_usuario_data "
    "ON lancamentos (usuario_id, data)"
)

conexao.commit()
conexao.close()
print("Banco usuarios.db pronto")