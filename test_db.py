import pymysql

try:
    conn = pymysql.connect(
        host="164.90.143.47",
        port=3306,
        user="reportuser",
        password="cML7f4a9e2d81b5f0c6a3e9b7421fd8c0a5e6b3d9f14a8c27e0b91f6d5c2a34e8pe",
        database="asterisk",
        connect_timeout=15,
        cursorclass=pymysql.cursors.DictCursor,
    )
    print("=" * 60)
    print("CONECTADO EXITOSAMENTE")
    print("=" * 60)

    cursor = conn.cursor()

    # Version
    cursor.execute("SELECT VERSION()")
    print(f"\nVersion: {cursor.fetchone()['VERSION()']}")

    # 1. Listar TODAS las bases de datos disponibles
    print("\n" + "=" * 60)
    print("BASES DE DATOS DISPONIBLES")
    print("=" * 60)
    cursor.execute("SHOW DATABASES")
    databases = cursor.fetchall()
    for db in databases:
        print(f"  - {list(db.values())[0]}")

    # 2. Tablas en la DB 'asterisk'
    print("\n" + "=" * 60)
    print("TABLAS EN 'asterisk'")
    print("=" * 60)
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    print(f"Total: {len(tables)}")
    for t in tables:
        print(f"  - {list(t.values())[0]}")

    # 3. Buscar tablas que tengan que ver con CDR/llamadas
    print("\n" + "=" * 60)
    print("BUSCANDO TABLAS CON 'cdr', 'cel', 'call'")
    print("=" * 60)
    for t in tables:
        name = list(t.values())[0].lower()
        if "cdr" in name or "cel" in name or "call" in name:
            print(f"  ENCONTRADA: {list(t.values())[0]}")
            cursor.execute(f"SELECT COUNT(*) AS total FROM `{list(t.values())[0]}`")
            count = cursor.fetchone()["total"]
            print(f"    Registros: {count}")
            cursor.execute(f"DESCRIBE `{list(t.values())[0]}`")
            columns = cursor.fetchall()
            print(f"    Columnas:")
            for col in columns:
                print(f"      - {col['Field']} ({col['Type']})")

    # 4. Intentar con asteriskcdrdb
    print("\n" + "=" * 60)
    print("PROBANDO BASE 'asteriskcdrdb'")
    print("=" * 60)
    try:
        cursor.execute("USE asteriskcdrdb")
        cursor.execute("SHOW TABLES")
        cdr_tables = cursor.fetchall()
        print(f"Total tablas: {len(cdr_tables)}")
        for t in cdr_tables:
            name = list(t.values())[0]
            print(f"  - {name}")
            cursor.execute(f"SELECT COUNT(*) AS total FROM `{name}`")
            count = cursor.fetchone()["total"]
            print(f"    Registros: {count}")
            cursor.execute(f"DESCRIBE `{name}`")
            columns = cursor.fetchall()
            print(f"    Columnas:")
            for col in columns:
                print(f"      - {col['Field']} ({col['Type']})")
    except Exception as e:
        print(f"  No disponible: {e}")

    conn.close()
    print("\n" + "=" * 60)
    print("EXPLORACIÓN COMPLETA")
    print("=" * 60)

except Exception as e:
    print(f"ERROR: {e}")
