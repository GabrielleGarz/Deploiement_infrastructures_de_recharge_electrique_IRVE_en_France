import os
import glob
from getpass import getpass
import pandas as pd
from sqlalchemy import create_engine


def format_size(num_bytes: int) -> str:
    """Formate une taille en octets de manière lisible."""
    if num_bytes < 1024:
        return f"{num_bytes} o"
    elif num_bytes < 1024 ** 2:
        return f"{num_bytes / 1024:.1f} Ko"
    elif num_bytes < 1024 ** 3:
        return f"{num_bytes / (1024 ** 2):.2f} Mo"
    else:
        return f"{num_bytes / (1024 ** 3):.2f} Go"


def _walk_tree(dir_path: str, prefix: str = "") -> None:
    """Parcourt récursivement les dossiers et fichiers avec un affichage propre."""
    entries = sorted(
        os.listdir(dir_path),
        key=lambda name: (not os.path.isdir(os.path.join(dir_path, name)), name.lower()),
    )
    total = len(entries)

    for idx, name in enumerate(entries):
        full_path = os.path.join(dir_path, name)
        is_last = idx == total - 1
        connector = "└── " if is_last else "├── "
        next_prefix = prefix + ("    " if is_last else "│   ")

        if os.path.isdir(full_path):
            print(f"{prefix}{connector}{name}/")
            _walk_tree(full_path, next_prefix)
        else:
            try:
                size_str = format_size(os.path.getsize(full_path))
            except OSError:
                size_str = "taille inconnue"
            print(f"{prefix}{connector}{name} ({size_str})")


def print_tree(root_path: str) -> None:
    """Affiche l'arborescence détaillée complète de root_path."""
    root_name = os.path.basename(root_path)
    print(f"\n=== ARBORESCENCE COMPLÈTE : {root_name} ===")
    print(f"{root_name}/")
    _walk_tree(root_path)
    print("=" * 55 + "\n")


def read_csv_with_fallback(file_path: str) -> tuple[pd.DataFrame, str]:
    """Tente de lire un CSV en UTF-8, puis bascule sur latin1 et cp1252 si besoin."""
    encodings = ["utf-8", "latin1", "cp1252"]
    last_error = None

    for enc in encodings:
        try:
            df = pd.read_csv(file_path, sep=None, engine="python", encoding=enc)
            return df, enc
        except UnicodeDecodeError as e:
            last_error = e
        except Exception:
            raise

    raise UnicodeDecodeError(
        "utf-8", b"", 0, 1, f"Impossible de décoder {file_path} avec {encodings} : {last_error}"
    )


def main() -> None:
    # 1. Récupération automatique du dossier contenant ce script
    folder_path = os.path.dirname(os.path.abspath(__file__))
    print_tree(folder_path)

    # 2. Demande sécurisée du mot de passe PostgreSQL
    DB_USER = "postgres"
    DB_PASSWORD = getpass(f"Entrez le mot de passe PostgreSQL pour '{DB_USER}' : ")
    DB_HOST = "localhost"
    DB_PORT = "5432"
    DB_NAME = "Electrique"

    # Utilisation explicite du pilote psycopg2
    connection_string = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    engine = create_engine(connection_string)

    # 3. Recherche récursive des fichiers .csv dans les sous-dossiers
    search_pattern = os.path.join(folder_path, "**", "*.csv")
    csv_files = sorted(glob.glob(search_pattern, recursive=True))

    if not csv_files:
        print("Aucun fichier CSV trouvé dans les sous-dossiers.")
        return

    print(f"Nombre de fichiers CSV trouvés : {len(csv_files)}\n")

    imported_tables = []
    errors = []

    # 4. Importation de chaque CSV dans PostgreSQL
    for file in csv_files:
        parent_folder = os.path.basename(os.path.dirname(file))
        file_name = os.path.basename(file)

        try:
            prefix = parent_folder.lower().replace("-", "_").replace(" ", "_")
            raw_name = os.path.splitext(file_name)[0].lower().replace("-", "_").replace(" ", "_")

            table_name = raw_name if raw_name.startswith(prefix) else f"{prefix}_{raw_name}"
            table_name = table_name[:63]

            df, used_encoding = read_csv_with_fallback(file)
            df.to_sql(table_name, con=engine, if_exists="replace", index=False, chunksize=10000)

            row_count = len(df)
            imported_tables.append((table_name, row_count, used_encoding))
            print(f" [OK] {parent_folder}/{file_name} -> '{table_name}' ({row_count} lignes, encodage: {used_encoding})")
        except Exception as e:
            errors.append((f"{parent_folder}/{file_name}", str(e)))
            print(f" [ERREUR] {parent_folder}/{file_name} : {e}")

    # 5. Récapitulatif final
    total_rows = sum(rows for _, rows, _ in imported_tables)
    print("\n" + "=" * 55)
    print("RÉCAPITULATIF D'IMPORTATION — BASE 'Electrique'")
    print("=" * 55)
    print(f"Tables créées / mises à jour : {len(imported_tables)} / {len(csv_files)}")
    print(f"Total de lignes importées    : {total_rows:,}".replace(",", " "))

    if imported_tables:
        print("\nDétail par table :")
        for tbl, rows, enc in imported_tables:
            print(f"  - {tbl} : {rows:,} lignes ({enc})".replace(",", " "))

    if errors:
        print(f"\nFichiers en erreur ({len(errors)}) :")
        for fname, err in errors:
            print(f"  - {fname} : {err}")
    print("=" * 55)


if __name__ == "__main__":
    main()