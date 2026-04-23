from flask import Flask, request, jsonify
from datetime import datetime
import sqlite3

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect("bipagem.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS registros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            operador TEXT NOT NULL,
            pedido TEXT NOT NULL,
            data_hora TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return """
    <html>
    <head>
        <meta charset="utf-8">
        <title>Sistema de Bipagem</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                text-align: center;
                margin-top: 60px;
                background: #f5f5f5;
            }
            .box {
                width: 520px;
                margin: auto;
                background: white;
                padding: 30px;
                border-radius: 12px;
                box-shadow: 0 0 12px rgba(0,0,0,0.1);
            }
            input, select {
                width: 90%;
                padding: 15px;
                font-size: 20px;
                margin-top: 20px;
            }
            .ok { color: green; font-weight: bold; margin-top: 20px; }
            .erro { color: red; font-weight: bold; margin-top: 20px; }
            .contador {
                font-size: 22px;
                font-weight: bold;
                margin-bottom: 10px;
            }
            .links {
                margin-top: 20px;
            }
            .links a {
                margin: 0 10px;
                font-size: 18px;
            }
        </style>
    </head>
    <body>
        <div class="box">
            <h1>Sistema de Bipagem</h1>
            <h2>Operador: <span id="operador_nome">Não definido</span></h2>
            <div class="contador">Total bipado nesta sessão: <span id="contador">0</span></div>

            <select id="operador_select">
                <option value="">Selecione o operador</option>
                <option value="Caio">Caio</option>
                <option value="Fabiana">Fabiana</option>
                <option value="Giullia">Giullia</option>
                <option value="Lucas">Lucas</option>
                <option value="Lidiane">Lidiane</option>
                <option value="Delmaro">Delmaro</option>

            </select>

            <input type="text" id="pedido" placeholder="Bipe o pedido aqui" autofocus>

            <div id="mensagem"></div>

            <div class="links">
                <a href="/placar" target="_blank">Ver Placar do Dia</a>
                <a href="/consulta" target="_blank">Consultar Pedido</a>
                <a href="/relatorio-mensal" target="_blank">Relatório Mensal</a>
            </div>
        </div>

        <script>
            const operadorSelect = document.getElementById("operador_select");
            const operadorNome = document.getElementById("operador_nome");
            const campoPedido = document.getElementById("pedido");
            const mensagem = document.getElementById("mensagem");
            let contador = 0;

            const operadorSalvo = localStorage.getItem("operador_fixo");
            if (operadorSalvo) {
                operadorSelect.value = operadorSalvo;
                operadorNome.innerText = operadorSalvo;
            }

            operadorSelect.addEventListener("change", function() {
                const operador = this.value;
                localStorage.setItem("operador_fixo", operador);
                operadorNome.innerText = operador || "Não definido";
                campoPedido.focus();
            });

            campoPedido.addEventListener("keypress", function(e) {
                if (e.key === "Enter") {
                    const operador = operadorSelect.value;
                    const pedido = campoPedido.value.trim();

                    if (!operador) {
                        mensagem.innerHTML = "<div class='erro'>Selecione o operador primeiro</div>";
                        campoPedido.value = "";
                        return;
                    }

                    if (!pedido) {
                        return;
                    }

                    fetch("/registrar", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/x-www-form-urlencoded"
                        },
                        body: "operador=" + encodeURIComponent(operador) + "&pedido=" + encodeURIComponent(pedido)
                    })
                    .then(res => res.json())
                    .then(data => {
                        if (data.status === "ok") {
                            contador++;
                            document.getElementById("contador").innerText = contador;
                            mensagem.innerHTML = "<div class='ok'>Pedido registrado com sucesso</div>";
                        } else if (data.status === "duplicado") {
                            mensagem.innerHTML = "<div class='erro'>Pedido já registrado</div>";
                        } else {
                            mensagem.innerHTML = "<div class='erro'>Erro ao registrar</div>";
                        }

                        campoPedido.value = "";
                        campoPedido.focus();
                    })
                    .catch(() => {
                        mensagem.innerHTML = "<div class='erro'>Erro ao registrar</div>";
                        campoPedido.value = "";
                        campoPedido.focus();
                    });
                }
            });

            window.onload = function() {
                campoPedido.focus();
            };
        </script>
    </body>
    </html>
    """

@app.route("/registrar", methods=["POST"])
def registrar():
    operador = request.form.get("operador", "").strip()
    pedido = request.form.get("pedido", "").strip()

    if not operador or not pedido:
        return jsonify({"status": "erro"})

    conn = sqlite3.connect("bipagem.db")
    c = conn.cursor()

    c.execute("SELECT id FROM registros WHERE pedido = ?", (pedido,))
    existente = c.fetchone()

    if existente:
        conn.close()
        return jsonify({"status": "duplicado"})

    data_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute(
        "INSERT INTO registros (operador, pedido, data_hora) VALUES (?, ?, ?)",
        (operador, pedido, data_hora)
    )
    conn.commit()
    conn.close()

    return jsonify({"status": "ok"})

@app.route("/placar")
def placar():
    hoje = datetime.now().strftime("%Y-%m-%d")

    conn = sqlite3.connect("bipagem.db")
    c = conn.cursor()
    c.execute("""
        SELECT operador, COUNT(*) as total
        FROM registros
        WHERE date(data_hora) = ?
        GROUP BY operador
        ORDER BY total DESC
    """, (hoje,))
    dados = c.fetchall()
    conn.close()

    html = """
    <html>
    <head>
        <meta charset="utf-8">
        <title>Placar do Dia</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background: #111;
                color: white;
                text-align: center;
                padding-top: 40px;
            }
            h1 {
                font-size: 42px;
            }
            table {
                margin: auto;
                border-collapse: collapse;
                width: 60%;
                background: white;
                color: black;
                border-radius: 10px;
                overflow: hidden;
            }
            th, td {
                padding: 18px;
                border-bottom: 1px solid #ddd;
                font-size: 24px;
            }
            th {
                background: #222;
                color: white;
            }
            .ouro { background: #ffd700; }
            .prata { background: #c0c0c0; }
            .bronze { background: #cd7f32; color: white; }
        </style>
        <script>
            setTimeout(function() {
                location.reload();
            }, 3000);
        </script>
    </head>
    <body>
        <h1>Ranking da Expedição - Hoje</h1>
        <table>
            <tr>
                <th>Posição</th>
                <th>Operador</th>
                <th>Pedidos</th>
            </tr>
    """

    for i, linha in enumerate(dados):
        classe = ""
        if i == 0:
            classe = "ouro"
        elif i == 1:
            classe = "prata"
        elif i == 2:
            classe = "bronze"

        html += f'''
            <tr class="{classe}">
                <td>{i+1}º</td>
                <td>{linha[0]}</td>
                <td>{linha[1]}</td>
            </tr>
        '''

    html += """
        </table>
    </body>
    </html>
    """
    return html

@app.route("/consulta", methods=["GET", "POST"])
def consulta():
    resultado = ""
    pedido_busca = ""

    if request.method == "POST":
        pedido_busca = request.form.get("pedido", "").strip()

        conn = sqlite3.connect("bipagem.db")
        c = conn.cursor()
        c.execute("""
            SELECT operador, pedido, data_hora
            FROM registros
            WHERE pedido = ?
        """, (pedido_busca,))
        registro = c.fetchone()
        conn.close()

        if registro:
            resultado = f"""
                <div style='margin-top:20px; font-size:22px;'>
                    <p><b>Operador:</b> {registro[0]}</p>
                    <p><b>Pedido:</b> {registro[1]}</p>
                    <p><b>Data/Hora:</b> {registro[2]}</p>
                </div>
            """
        else:
            resultado = "<div style='margin-top:20px; color:red; font-size:22px;'><b>Pedido não encontrado</b></div>"

    return f"""
    <html>
    <head>
        <meta charset="utf-8">
        <title>Consultar Pedido</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                text-align: center;
                margin-top: 60px;
                background: #f5f5f5;
            }}
            .box {{
                width: 600px;
                margin: auto;
                background: white;
                padding: 30px;
                border-radius: 12px;
                box-shadow: 0 0 12px rgba(0,0,0,0.1);
            }}
            input {{
                width: 90%;
                padding: 15px;
                font-size: 20px;
                margin-top: 20px;
            }}
            button {{
                padding: 12px 25px;
                font-size: 18px;
                margin-top: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="box">
            <h1>Consultar Pedido</h1>
            <form method="post">
                <input type="text" name="pedido" placeholder="Digite o número do pedido" value="{pedido_busca}" autofocus>
                <br>
                <button type="submit">Consultar</button>
            </form>
            {resultado}
        </div>
    </body>
    </html>
    """

@app.route("/relatorio-mensal")
def relatorio_mensal():
    mes_atual = datetime.now().strftime("%Y-%m")

    conn = sqlite3.connect("bipagem.db")
    c = conn.cursor()
    c.execute("""
        SELECT operador, COUNT(*) as total
        FROM registros
        WHERE substr(data_hora, 1, 7) = ?
        GROUP BY operador
        ORDER BY total DESC
    """, (mes_atual,))
    dados = c.fetchall()
    conn.close()

    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <title>Relatório Mensal</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #f5f5f5;
                text-align: center;
                padding-top: 40px;
            }}
            h1 {{
                font-size: 38px;
            }}
            table {{
                margin: auto;
                border-collapse: collapse;
                width: 60%;
                background: white;
                border-radius: 10px;
                overflow: hidden;
                box-shadow: 0 0 10px rgba(0,0,0,0.1);
            }}
            th, td {{
                padding: 18px;
                border-bottom: 1px solid #ddd;
                font-size: 24px;
            }}
            th {{
                background: #222;
                color: white;
            }}
        </style>
    </head>
    <body>
        <h1>Relatório Mensal - {mes_atual}</h1>
        <table>
            <tr>
                <th>Posição</th>
                <th>Operador</th>
                <th>Pedidos no Mês</th>
            </tr>
    """

    for i, linha in enumerate(dados):
        html += f"""
            <tr>
                <td>{i+1}º</td>
                <td>{linha[0]}</td>
                <td>{linha[1]}</td>
            </tr>
        """

    html += """
        </table>
    </body>
    </html>
    """
    return html

import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)