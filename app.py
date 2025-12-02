from flask import Flask
import os
import pyodbc

app = Flask(__name__)

def get_db_connection():
    # Pobieramy string z Azure
    conn_str_azure = os.environ.get('SQLAZURECONNSTR_DB_CONNECTION_STRING')
    
    if not conn_str_azure:
        raise ValueError("Nie znaleziono zmiennej srodowiskowej SQLAZURECONNSTR_DB_CONNECTION_STRING")

    # Parsujemy Azure connection string
    params_dict = {}
    for param in conn_str_azure.split(';'):
        if '=' in param:
            key, value = param.split('=', 1)
            params_dict[key.strip()] = value.strip()
    
    # Pobierz server - Azure czasem wymaga pełnej nazwy
    server = params_dict.get('Data Source', params_dict.get('Server', ''))
    
    # Jeśli server nie ma .database.windows.net, dodaj to
    if server and '.database.windows.net' not in server and '.database.azure.com' not in server:
        server = f"{server}.database.windows.net"
    
    # Budujemy nowy ODBC connection string
    conn_str = (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server=tcp:{server},1433;"  # Dodano tcp: i port
        f"Database={params_dict.get('Initial Catalog', params_dict.get('Database', ''))};"
        f"UID={params_dict.get('User ID', params_dict.get('UID', ''))};"
        f"PWD={params_dict.get('Password', params_dict.get('PWD', ''))};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
        "Connection Timeout=30;"
        "Authentication=SqlPassword"  # Dodano explicit authentication
    )
    
    # Debug
    print(f"DEBUG: Parsed params: {params_dict}")
    print(f"DEBUG: Server: {server}")
    print(f"DEBUG: Final connection string (bez hasła): {conn_str.replace(params_dict.get('Password', 'XXX'), 'HIDDEN')}")
    
    conn = pyodbc.connect(conn_str)
    return conn

@app.route('/')
def index():
    tasks_html = "<h2>Lista zadan z bazy danych:</h2><ul>"
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT Title FROM tasks")
        rows = cursor.fetchall()
        for row in rows:
            tasks_html += f"<li>{row.Title}</li>"
        conn.close()
    except Exception as e:
        tasks_html += f"<li>Blad polaczenia z baza: {str(e)}</li>"

    tasks_html += "</ul>"
    return tasks_html