from sqlalchemy import create_engine, text

engine = create_engine(
    "mssql+pyodbc://@localhost\\SQLEXPRESS/SalesDW"
    "?driver=ODBC+Driver+18+for+SQL+Server"
    "&trusted_connection=yes&TrustServerCertificate=yes"
)
with engine.connect() as con:
    print(con.execute(text("SELECT @@VERSION")).scalar())
