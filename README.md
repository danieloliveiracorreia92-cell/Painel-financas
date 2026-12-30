# 💰 Painel de Finanças

Aplicação web para controle de finanças pessoais, feita com Flask e SQLite.

## Funcionalidades

- Cadastro e login de usuários, com opção de manter-se conectado
- Lançamento de entradas, despesas fixas e despesas variáveis
- Parcelamento em até 60 vezes, com prévia do valor das parcelas
- Resumo mensal com saldo e maior gasto
- Gráfico de distribuição do mês
- Pesquisa e exclusão de lançamentos

## Tecnologias

Python, Flask, SQLite, HTML, CSS, JavaScript e Chart.js

## Segurança

- Senhas armazenadas com hash (Werkzeug)
- Consultas SQL parametrizadas
- Token CSRF nos formulários
- Cookie de sessão com `HttpOnly` e `SameSite=Lax`
- Cada usuário acessa e apaga apenas os próprios lançamentos

### Melhorias planejadas

- Limite de tentativas de login
- Testes automatizados

## Como rodar

```bash
git clone https://github.com/danieloliveiracorreia92-cell/NOME-DO-REPOSITORIO.git
cd NOME-DO-REPOSITORIO

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

python criar_banco.py
python app.py
```

Acesse http://127.0.0.1:5000

Para as sessões continuarem válidas após reiniciar o servidor, defina a variável de ambiente `SECRET_KEY`.

> O arquivo `app.py` está com `debug=True`, apenas para desenvolvimento. Desative antes de publicar.

## Estrutura

```
├── app.py
├── criar_banco.py
├── requirements.txt
├── templates/
│   ├── index-login.html
│   └── painel.html
└── static/
    ├── style.css
    └── painel.js
```

## Autor

**Daniel Oliveira Correia**
[GitHub](https://github.com/danieloliveiracorreia92-cell)
